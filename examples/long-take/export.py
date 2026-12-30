"""Build a portable long-take exercise from reviewed records and a fixed file list."""
from hashlib import sha256
from html import escape
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from avt_catalog import load, safe_path, require
from check_languages import check

TOOLS = {
    'motion-trace': ('trace.py', 'example.csv'),
    'cloud-continuity': ('check.py', 'demo.csv'),
    'pilot-plan': ('pilot_plan.py', 'example.json'),
    'packet-guard': ('packet_guard.py', 'demo.py'),
}
LANGS = {'en': ('index.html', 'README.md', 'English'),
         'zh': ('zh.html', 'README.zh-CN.md', '简体中文'),
         'ja': ('ja.html', 'README.ja.md', '日本語')}
GROUPS = [
    ('Field exercise|从一段跟拍开始|追跡撮影の練習', ('long-take',)),
    ('Four checks|四项检查|四つの検査', tuple(TOOLS)),
    ('Camera and motion|镜头与运动|カメラと動き', ('flyby-pace', 'secondary-motion', 'shutter-handoff')),
    ('Depth and light|空间与光照|奥行きと光',
     ('cloud-approach', 'particle-crossing', 'surface-handoff', 'planet-lighting')),
    ('Lettering|片头与译文|題字と翻訳', ('stroke-flow', 'title-localization')),
    ('Rendering and recovery|渲染与恢复|レンダーと復元',
     ('pilot-interleave', 'render-throughput', 'storage-recovery')),
    ('Picture and sound|换画与声音|映像の修正と音', ('patch-gop', 'cue-remap', 'playback-diagnosis')),
    ('Data sources|地形数据来源|地形データの出典', ('nasa-cgi-moon-kit', 'usgs-mercury-dem')),
    ('Test reports|实测与限制|検証結果と限界', tuple(k + '-test' for k in TOOLS)),
]
DEMO = 'examples/stroke-flow/index.html'


def render(items, lang):
    def tr(s):
        return escape(s.split('|')[list(LANGS).index(lang)])

    def local(o):
        return escape(o[lang])

    def jump(key):
        return f'<a href="#{key}">{local(items[key]["title"])}</a>'

    heading = tr('The continuous shot|长镜头制作与返修|長回しの制作と修正')
    intro = tr('Follow one move from first test to final playback. Practice on synthetic inputs.'
               '|从试拍到原速复播，跟完一次运镜。用合成样例练习，不需要原工程。'
               '|試写から等速再生まで、ひと続きの動きを追います。合成サンプルだけで試せます。')
    setup = tr('Use Python 3.10+ from the extracted folder. For the packet demo add FFmpeg and FFprobe.'
               '|解压后在包内根目录运行命令，需 Python 3.10 以上。换画示例另需 FFmpeg 和 FFprobe。'
               '|展開したフォルダーの直下で Python 3.10 以上を使います。パケットの実演には FFmpeg と FFprobe も必要です。')
    nav = ''.join(f'<a href="{name}" hreflang="{k}" aria-current="{str(k == lang).lower()}">{label}</a>'
                  for k, (name, _, label) in LANGS.items())
    demo = f'<a class="demo" href="{DEMO}?lang={lang}">▶ &nbsp; WAVE &nbsp; / &nbsp; 11 s</a>'
    start = tr('Start the exercise|试做一个镜头|練習を始める')
    checks = tr('Choose a check|选择检查工具|検査を選ぶ')
    html = [f'<!doctype html><html lang="{lang}"><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            f'<title>{heading} · Agent Video Toolkit</title><link rel="stylesheet" href="reader.css">',
            f'<header id="top"><b>Agent Video Toolkit</b><nav>{nav}</nav></header>',
            f'<main><h1>{heading}</h1><p>{intro}</p><div class="shortcuts">',
            demo, f'<a href="#long-take">{start}</a>', f'<a href="#part-2">{checks}</a></div>',
            f'<aside>{setup}<pre>python3 -B -m unittest discover -s tests</pre></aside>',
            '<nav class="chapters">']
    for n, (label, _) in enumerate(GROUPS, 1):
        html.append(f'<a href="#part-{n}"><b>{n:02}</b>{tr(label)}</a>')
    html.append('</nav>')
    for n, (label, keys) in enumerate(GROUPS, 1):
        html.append(f'<section id="part-{n}"><h2><b>{n:02}</b>{tr(label)}</h2>')
        for key in keys:
            r = items[key]
            title = start if key == 'long-take' else local(r['title'])
            html.extend([f'<details id="{key}"><summary>{title}</summary>',
                         f'<article><small>{key}</small><p>{local(r["summary"])}</p>'])
            if key == 'stroke-flow':
                html.append(demo)
            if key in TOOLS:
                manual = f'tools/{key}/{LANGS[lang][1]}'
                html.append(f'<a href="{manual}">{tr("Manual|使用手册|使い方")} · {key}</a>')
            for part in r['sections']:
                html.append(f'<h3>{local(part["heading"])}</h3><p>{local(part["body"])}</p>')
                if part.get('code'):
                    html.append('<pre>' + escape(part['code']) + '</pre>')
            for link in r['links']:
                html.append(f'<p><a href="{escape(link["url"])}">{escape(link["label"])} ↗</a></p>')
            related = [jump(k) for k in r['related'] if k in items]
            html.append('<nav>' + ''.join(related) + '</nav></article></details>')
        html.append('</section>')
    html.append('</main><footer><a href="LICENSE">Apache 2.0</a> · '
                '<a href="SHA256SUMS.txt">SHA-256</a> &nbsp; <a href="#top">↑</a></footer>')
    html.append("""<script>
function follow() {
  const item = document.getElementById(location.hash.slice(1))
  if (item && item.tagName === 'DETAILS') {
    item.open = true
    item.scrollIntoView()
  }
}
window.addEventListener('hashchange', follow)
document.addEventListener('click', event => {
  const a = event.target.closest('a')
  if (a && a.hash && a.hash === location.hash) follow()
})
follow()
</script></html>""")
    return '\n'.join(html).encode('utf-8')


def kit():
    require(check(ROOT)['ok'], 'Run the language review first')
    book = {r['id']: r for r in load(ROOT)['items']}
    items = {k: book[k] for _, keys in GROUPS for k in keys}

    def read(name):
        return safe_path(ROOT, name, limit=512 * 1024).read_bytes()

    files = {'LICENSE': read('LICENSE'), DEMO: read(DEMO),
             'reader.css': read('examples/long-take/reader.css')}
    for lang, (page, manual, _) in LANGS.items():
        files[page] = render(items, lang)
        for key in TOOLS:
            name = f'tools/{key}/{manual}'
            doc = read(name)
            if key == 'packet-guard':
                # This edition omits an optional link outside the kit.
                note = {'en': 'Offline edition. External manual link removed.',
                        'zh': '离线版已移除包外手册链接。',
                        'ja': 'オフライン版では外部マニュアルへのリンクを省きました。'}[lang]
                doc = doc.replace(f'[Video QC](../video-qc/{manual}) · '.encode(), b'')
                doc += f'\n> {note}\n'.encode()
            files[name] = doc
    for key, names in TOOLS.items():
        for leaf in names:
            name = f'tools/{key}/{leaf}'
            files[name] = read(name)
        test = 'tests/test_' + key.replace('-', '_') + '.py'
        files[test] = read(test)
        report = [items[key + '-test']]
        files['benchmarks/' + key + '.json'] = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode()
    files['SHA256SUMS.txt'] = ''.join(
        f'{sha256(data).hexdigest()}  {name}\n' for name, data in sorted(files.items())).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New ZIP file in an existing folder')
    path = parser.parse_args().output
    if path.suffix.lower() != '.zip' or path.is_symlink():
        parser.error('Choose a new .zip path')
    try:
        files = kit()
        with ZipFile(path, 'x') as archive:
            for name, data in sorted(files.items()):
                item = ZipInfo('Long-Take-Kit/' + name)
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                archive.writestr(item, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))
    print(f'{len(files)} files · {sha256(path.read_bytes()).hexdigest()}  {path.name}')


if __name__ == '__main__':
    main()
