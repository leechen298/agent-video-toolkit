"""Package the shot revision guide and its small offline exercises. No downloads."""
import argparse
from html import escape
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from avt_catalog import MAX_JSON, PRIVATE, read_array, require, safe_path, validate

LANG = {'en': '', 'zh': '.zh-CN', 'ja': '.ja'}
TOOLS = ('video-review', 'cut-trace', 'motion-compare')
DEMO = 'examples/finish-controls/demo.py'
SOURCES = (
    'LICENSE', 'tools/video-review/index.html', 'tools/video-review/review_notes.py',
    'tools/motion-compare/compare.py', 'tools/cut-trace/trace.py',
    'examples/cut-trace/ranges.csv', 'examples/video-review/review.json',
    'examples/video-review/test_review.py',
    *(f'tests/test_{name.replace("-", "_")}.py' for name in TOOLS),
    *(f'tools/{name}/README{suffix}.md' for name in TOOLS for suffix in LANG.values()),
)
PRIOR_FAILURES = {'fir-tree-uv', 'raw-street-lamp', 'crane-footprint'}
CORE = ('surface-motion', 'atmosphere-motion', 'motion-review', 'render-recovery', 'revision-handoff')
TOPICS = {
    'heat-trials': 'Hot surfaces|熔体与热光|溶融物と熱の光',
    'finish-trials': 'Paint, glass & metal|漆面、玻璃与金属|塗装・ガラス・金属',
    'outdoor-trials': 'Water, rock & foliage|水面、岩壁与植被|水面・岩肌・植生',
    'light-trials': 'Light & reflections|光照与反射|照明と反射',
    'construction': 'Buildings, seams & supports|建筑、接缝与支承|建物・継ぎ目・支え',
    'air-water': 'Shadows, spray & haze|云影、浪尖与透射|雲の影・飛沫・霞',
    'diagnostics': 'Timing, color & encoding|时序、颜色与编码|時間・色・符号化',
    'finish-controls': 'Synthetic controls|合成对照实验|合成素材での比較',
    'surface-motion': 'Surface & motion|形状、材质与运动|形状・質感・動き',
    'atmosphere-motion': 'Clouds & terrain|云雾、森林与建筑|雲・森・建物',
    'motion-review': 'Playback checks|原速复查|等速再生での確認',
    'render-recovery': 'Rendering & recovery|渲染与恢复|レンダリングと復旧',
    'revision-handoff': 'Handoff|交接|引き継ぎ',
    'more': 'Other studies|其他质感研究|その他の質感研究',
    'tools': 'Tools|工具|ツール',
    'tests': 'Test reports|测试记录|検証記録',
}
OUTCOMES = {
    'pass': 'Passed|通过|合格', 'fail': 'Failed|失败|失敗',
    'conditional': 'Conditional|有条件|条件付き', 'inconclusive': 'Inconclusive|待确认|未確定',
}


SUBTOPICS = {
    'construction': {'roof-target', 'window-span', 'wood-reveal', 'panel-breakthrough'},
    'air-water': {'cloud-shadow-receiver', 'ridge-path', 'snow-leaf', 'plume-fill', 'crest-rejection'},
    'diagnostics': {'color-tag-failure', 'compression-pulse', 'sample-interval', 'repeat-color'},
}


def collect(root):
    """Select records by topic. Only the literal allowlist can contribute source files."""
    groups = {key: [] for key in TOPICS}
    files = {}
    seen = set()
    sources = list(SOURCES)
    for folder, kind in [('recipes', 'recipe'), ('benchmarks', 'benchmark'), ('tools', 'tool')]:
        directory = safe_path(root, folder, folder=True)
        candidates = ([directory / (tool + '.json') for tool in TOOLS]
                      if kind == 'tool' else sorted(directory.glob('*.json')))
        for path in candidates:
            name = path.relative_to(root).as_posix()
            stem = path.stem
            keep = stem in (CORE if kind == 'recipe' else TOOLS)
            selected = []
            for record in read_array(root, name):
                if not keep and '质感复盘' not in record['tags'] and record['id'] not in PRIOR_FAILURES:
                    continue
                validate(root, record, kind)
                require(record['id'] not in seen, 'Duplicate guide ID')
                seen.add(record['id'])
                topic = stem if stem in TOPICS else 'more'
                if topic == 'light-trials':
                    topic = next((k for k, ids in SUBTOPICS.items() if record['id'] in ids), topic)
                if kind == 'tool':
                    topic = 'tools'
                elif kind == 'benchmark' and stem != 'finish-controls':
                    topic = 'tests'
                groups[topic].append(record)
                selected.append(record)
            if selected:
                files[name] = (json.dumps(selected, ensure_ascii=False, indent=2) + '\n').encode()
    require(PRIOR_FAILURES <= seen, 'Missing import or geometry reports')
    require(all(groups[key] for key in CORE) and set(TOOLS) <= seen, 'Incomplete core guide')
    if groups['finish-controls'] or (root / DEMO).exists():
        sources.append(DEMO)
    for name in sources:
        data = safe_path(root, name, limit=MAX_JSON).read_bytes()
        content = data.decode('utf-8')
        if name == 'examples/video-review/test_review.py':
            # The review parser's negative test contains this synthetic Windows path.
            content = content.replace(r'C:\\media\\clip', '')
        require(not PRIVATE.search(content), 'Check private data in ' + name)
        files[name] = data
    for group in groups.values():
        for record in group:
            require('entry' not in record or record['entry'] in files, 'Missing exercise source')
            if 'finish-controls/demo.py' in json.dumps(record):
                require(DEMO in files, 'Missing control exercise')
    return groups, files


STYLE = """
*{box-sizing:border-box}body{margin:auto;max-width:52rem;padding:2rem 5% 5rem;color:#1e3536;background:#f6f5ef;
font:16px/1.72 system-ui,sans-serif;overflow-wrap:anywhere}a{color:#04665c;margin-right:1em;text-underline-offset:4px}
nav,.line,summary{font-weight:600}header{margin:2rem 0 1rem;border-top:3px solid #1e3536;padding-top:1rem}
small{color:#875031;letter-spacing:.08em}h1{font-size:clamp(1.8rem,5vw,2.8rem);margin:.2em 0;line-height:1.3}
h2{font-size:1.25rem;margin:1.8em 0 .6em}h3{font-size:1rem;color:#04665c;margin-bottom:.25rem}
p{white-space:pre-wrap;margin:.45rem 0 1rem}details{background:white;border-bottom:1px solid #dedfd7;padding:.9em 1em}
details[open]{border-left:3px solid #b46b36}summary{cursor:pointer}summary::marker{color:#a75928}
input{width:100%;padding:.75rem 1rem;border:1px solid #869b98;border-radius:.5rem;font:inherit;margin:.5em 0}
code{display:block;white-space:pre-wrap;background:#163a3b;color:#fff;padding:1em;border-radius:.4rem;margin:.6em 0}
.line{padding:.35em .85em;background:#04665c;color:#fff;border-radius:.35em;display:inline-block;text-decoration:none}
.quick{display:flex;flex-wrap:wrap;gap:.4rem .9rem;margin:.9rem 0}.quick a{font-size:.9rem;margin:0}
footer{margin-top:3rem}details a{display:inline-block}details:target{outline:2px solid #04665c}
"""
SCRIPT = """
const search=document.querySelector('input');
function filter(){
 const terms=search.value.toLowerCase().trim().split(/\\s+/);
 let count=0;
 for(const section of document.querySelectorAll('section')){
   let shown=0;
   for(const d of section.querySelectorAll('details')){
     const text=[d.id,d.dataset.tags,d.textContent,section.querySelector('h2').textContent].join(' ').toLowerCase();
     d.hidden=!terms.every(term=>text.includes(term));
     if(!d.hidden)shown++;
   }
   section.hidden=!shown;
   count+=shown;
 }
 document.querySelector('output').textContent=count+' / '+document.querySelectorAll('details').length;
}
function follow(){
 const d=document.getElementById(location.hash.slice(1));
 if(d?.tagName==='DETAILS'){search.value='';filter();d.open=true;d.scrollIntoView();}
}
search.addEventListener('input',filter);
document.addEventListener('click',event=>{
 const link=event.target.closest('a[href^="#"]');
 if(link && link.hash===location.hash && !event.ctrlKey && !event.metaKey && !event.shiftKey){
   event.preventDefault();follow();
 }
});
window.addEventListener('hashchange',follow);
filter();follow();
"""


def render(groups, lang):
    def t(labels):
        return labels.split('|')[list(LANG).index(lang)]

    def local(key):
        return escape(key[lang])

    records = {r['id']: r for group in groups.values() for r in group}
    title = t('Shot revision field guide|镜头返修手册|ショット修正ガイド')
    hint = t('Search by symptom, material or tool|搜索症状、材质或工具|症状・材質・ツールを検索')
    links = ''.join(f'<a href="index{suffix}.html">{label}</a>'
                    for suffix, label in zip(LANG.values(), ['English', '简体中文', '日本語']))
    out = [f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{title}</title><style>{STYLE}</style></head><body><nav>{links}</nav>
<header><small>AGENT VIDEO TOOLKIT　/　{len(records):02d}</small><h1>{title}</h1></header>"""]
    out.append('<p>' + t(
        'Research notes suggest what to retest. Synthetic failures apply only to their stated controls. Check your own shot at playback speed. References open online when clicked. |'
        '调研条目提供复验思路。合成实验中的失败只适用于列出的对照条件。请用自己的镜头原速复核。点击参考链接才会联网。|'
        '調査記事では再確認の方法を紹介します。合成素材での失敗は記載した条件に限ります。実際のカットを等速で確認してください。参考資料はクリックするとオンラインで開きます。') + '</p>')
    out.append(f'<a class="line" href="tools/video-review/index.html?lang={lang}">▶ ' +
               t('Open player|打开审片页|プレーヤーを開く') + '</a>')
    out.append('<p>' + t(
        'Extract the folder. Click the clock to copy the time. Pause and choose Copy point for coordinates. Try the sample from the extracted folder with Python 3.10+. Video comparison needs FFmpeg, ffprobe and libx264.|'
        '先解压整个文件夹。点时间复制，暂停后选取画面坐标。用 Python 3.10 以上版本在解压目录试跑下方样例。视频对照另需 FFmpeg、ffprobe 和 libx264。|'
        'フォルダ全体を展開し、時刻を押してコピーします。一時停止中は座標を選べます。展開先で Python 3.10 以降を使って次の例を試せます。動画比較には FFmpeg、ffprobe、libx264 が必要です。') + '</p>')
    out.append('<code>' + escape(records['cut-trace']['command']) + '</code>')
    for tool in TOOLS:
        out.append(f'<a href="tools/{tool}/README{LANG[lang]}.md">{local(records[tool]["title"])}</a>')
    out.append(f'<input type="search" placeholder="{hint}" aria-label="{hint}"><output></output>')
    shortcuts = ('melt-root', 'glint-zones', 'canopy-reflection', 'sunglint-breakup',
                 'foliage-light-trial', 'window-span', 'finish-controls')
    out.append('<nav class="quick">' + ''.join(
        f'<a href="#{key}">{local(records[key]["title"])}</a>'
        for key in shortcuts if key in records) + '</nav>')
    number = 0
    for topic, rows in groups.items():
        if not rows:
            continue
        number += 1
        out.append(f'<section><h2><small>{number:02d}</small>　{t(TOPICS[topic])}</h2>')
        for r in rows:
            tags = escape(' '.join(r['tags']))
            out.append(f'<details id="{r["id"]}" data-tags="{tags}"><summary>{local(r["title"])}</summary>')
            status = t('Research|调研|調査') if r['kind'] == 'recipe' else r['id']
            if 'verdict' in r:
                status = t(OUTCOMES[r['verdict']]) + ' · ' + r.get('date', '')
            if r['id'] == 'finish-controls':
                status = t('Rejected criteria · synthetic tests|判据失效 · 合成测试|判定基準の反例・合成テスト') + ' · ' + r['date']
            out.append(f'<small>{status}</small><p>{local(r["summary"])}</p>')
            if r.get('command'):
                out.append('<code>' + escape(r['command']) + '</code>')
            for s in r['sections']:
                out.append(f'<h3>{local(s["heading"])}</h3><p>{local(s["body"])}</p>')
                if s.get('code') and s['code'] != r.get('command'):
                    out.append('<code>' + escape(s['code']) + '</code>')
            if r['links']:
                out.append('<h3>' + t('References|参考资料|参考資料') + '</h3>')
                for link in r['links']:
                    out.append(f'<a rel="noreferrer" href="{escape(link["url"])}">↗ {escape(link["label"])}</a>')
            if r['related']:
                out.append('<h3>' + t('Read next|关联阅读|関連記事') + '</h3>')
                for key in r['related']:
                    if key in records:
                        out.append(f'<a href="#{key}">{local(records[key]["title"])}</a>')
                other = [k for k in r['related'] if k not in records]
                if other:
                    out.append('<p>' + t('Search in the full library|请在完整库搜索|完全版で検索') +
                               '　' + ' · '.join(map(escape, other)) + '</p>')
            out.append('</details>')
        out.append('</section>')
    out.append(f'<footer><a href="LICENSE">Apache 2.0</a></footer><script>{SCRIPT}</script></body></html>')
    return '\n'.join(out).encode()


def build(root, out):
    groups, files = collect(root)
    for lang, suffix in LANG.items():
        files['index' + suffix + '.html'] = render(groups, lang)
    out.mkdir(parents=True, exist_ok=False)
    with ZipFile(out / 'shot-revision.zip', 'x') as archive:
        for name, data in sorted(files.items()):
            path = out / 'shot-revision' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(data)
            archive.writestr(ZipInfo('shot-revision/' + name), data, ZIP_DEFLATED)
    return sum(map(len, groups.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New directory for the guide and ZIP')
    args = parser.parse_args()
    try:
        print(f'{build(ROOT, args.out)} records · {args.out / "shot-revision.zip"}')
    except (ValueError, OSError) as error:
        parser.error(str(error))
