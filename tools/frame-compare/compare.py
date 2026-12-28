#!/usr/bin/env python3
"""Measure changes in matching opaque PNG frames. No alignment or quality score."""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import shutil
from string import Template
import struct
import subprocess
import tempfile
import zlib


SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 96 * 1024 * 1024
MAX_PIXELS = 16_777_216


def box(text: str):
    try:
        x, y, w, h = map(int, text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("expected x,y,width,height") from None
    if min(x, y) < 0 or min(w, h) <= 0:
        raise argparse.ArgumentTypeError("use nonnegative x,y and positive width,height")
    return x, y, w, h


def inputs(paths: list[Path]):
    if any(path.is_symlink() for path in paths):
        raise ValueError("input symlinks are not supported")
    if all(path.is_file() and path.suffix.lower() == ".png" for path in paths):
        return [paths]
    if not all(path.is_dir() for path in paths):
        raise ValueError("provide either individual PNGs or flat PNG directories")
    groups = []
    for directory in paths:
        files = {}
        for path in directory.iterdir():
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"expected a flat directory of regular files: {directory}")
            if path.suffix.lower() == ".png":
                files[path.name] = path
        if not files:
            raise ValueError(f"no PNGs in {directory}")
        if groups and files.keys() != groups[0].keys():
            missing = sorted(groups[0].keys() - files.keys())
            extra = sorted(files.keys() - groups[0].keys())
            raise ValueError(f"unmatched PNG names in {directory}: missing {missing[:3]}, extra {extra[:3]}")
        groups.append(files)
    return [[group[name] for group in groups] for name in sorted(groups[0])]


def png_size(data: bytes):
    # Check the container too: some decoders recover a frame even from truncated PNGs.
    if not data.startswith(SIGNATURE):
        raise ValueError("invalid PNG signature")
    view = memoryview(data)
    pos = len(SIGNATURE)
    size = None
    image_data = False
    while pos + 12 <= len(data):
        length, tag = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        if end + 4 > len(data) or zlib.crc32(view[pos + 4:end]) != struct.unpack_from(">I", data, end)[0]:
            raise ValueError("truncated PNG or invalid CRC")
        if size is None:
            if tag != b"IHDR" or length != 13:
                raise ValueError("missing PNG header")
            w, h, depth = struct.unpack_from(">IIB", data, pos + 8)
            if min(w, h) < 1 or max(w, h) > 32768 or w * h > MAX_PIXELS or depth > 8:
                raise ValueError("expected up to 8 bits, 32768 pixels per side and 16 megapixels")
            size = w, h
        elif tag in (b"IHDR", b"acTL", b"fcTL", b"fdAT"):
            raise ValueError("expected a single still PNG")
        elif tag == b"IDAT":
            image_data = True
        elif tag == b"IEND":
            if length or not image_data or end + 4 != len(data):
                raise ValueError("invalid PNG ending")
            return size
        pos = end + 4
    raise ValueError("missing PNG ending")


def decode(path: Path, expected):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"{path.name} exceeds 96 MiB")
    data = path.read_bytes()
    try:
        size = png_size(data)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    if expected and expected != size:
        raise ValueError(f"{path.name}: dimensions {size} differ from {expected}")
    # No URL, playlist, path pattern or attached source is ever passed to FFmpeg.
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-xerror",
           "-protocol_whitelist", "pipe", "-f", "png_pipe", "-noautorotate",
           "-err_detect", "explode", "-i", "pipe:0", "-frames:v", "1", "-threads", "1",
           "-pix_fmt", "rgba", "-f", "rawvideo", "pipe:1"]
    run = subprocess.run(cmd, input=data, capture_output=True, timeout=60)
    rgba = run.stdout
    count = size[0] * size[1]
    if run.returncode or run.stderr or len(rgba) != 4 * count:
        raise ValueError(f"{path.name}: PNG decode failed")
    if rgba[3::4].count(255) != count:
        raise ValueError(f"{path.name}: composite transparency onto a common background first")
    rgb = bytearray(rgba)
    del rgb[3::4]
    return size, rgb


def save_rgb(path: Path, size, rgb):
    """Write only normalized RGB pixels, without source metadata or profiles."""
    w, h = size
    stride = 3 * w
    with path.open("xb") as out:
        def chunk(tag, payload):
            out.write(struct.pack(">I", len(payload)))
            out.write(tag)
            out.write(payload)
            out.write(struct.pack(">I", zlib.crc32(payload, zlib.crc32(tag))))

        out.write(SIGNATURE)
        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        encoder = zlib.compressobj(2)
        for row in range(0, len(rgb), stride):
            block = encoder.compress(b"\0" + rgb[row:row + stride])
            if block:
                chunk(b"IDAT", block)
        chunk(b"IDAT", encoder.flush())
        chunk(b"IEND", b"")


def difference(a, b):
    delta = bytes(abs(u - v) for u, v in zip(a, b))
    return delta, bytes(map(max, delta[::3], delta[1::3], delta[2::3]))


def compare_frame(paths, size, out, number, args):
    size, original = decode(paths[0], size)
    w, h = size
    for x, y, width, height in args.target + args.protect:
        if x + width > w or y + height > h:
            raise ValueError(f"box {(x, y, width, height)} exceeds {size}")
    _, candidate = decode(paths[1], size)
    delta, peak = difference(original, candidate)
    if args.baseline:
        _, repeat = decode(paths[2], size)
        noise = difference(original, repeat)[1]
        changed = bytes(d > args.tolerance and d > n for d, n in zip(peak, noise))
    else:
        noise = None
        changed = peak.translate(bytes(v > args.tolerance for v in range(256)))

    def measure(area):
        x, y, width, height = area
        count = width * height
        changed_count = total = maximum = floor = 0
        for row in range(y, y + height):
            start = row * w + x
            end = start + width
            total += sum(delta[3 * start:3 * end])
            maximum = max(maximum, max(peak[start:end]))
            changed_count += changed.count(1, start, end)
            if noise is not None:
                floor = max(floor, max(noise[start:end]))
        return dict(box=area, pixel_count=count, changed_pixels=changed_count,
                    mae=round(total / (3 * count), 6), max_delta=maximum,
                    baseline_max_delta=floor if noise is not None else None)

    targets = list(map(measure, args.target))
    protected = list(map(measure, args.protect))
    evidence = {name: f"{number:06d}-{name}.png" for name in ("before", "after", "diff")}
    save_rgb(out / evidence["before"], size, original)
    save_rgb(out / evidence["after"], size, candidate)
    save_rgb(out / evidence["diff"], size, delta.translate(bytes(min(255, 4*v) for v in range(256))))
    frame = dict(name=paths[0].name, after_name=paths[1].name,
                 baseline_name=paths[2].name if args.baseline else None,
                 full=measure((0, 0, w, h)), targets=targets, protected=protected,
                 target_unchanged=any(r["changed_pixels"] == 0 for r in targets),
                 protected_changed=any(r["changed_pixels"] > 0 for r in protected),
                 evidence=evidence)
    return size, frame


LANGUAGES = ("en", "zh", "ja")
LABELS = {
    "tag": ("en", "zh-CN", "ja"),
    "title": ("Frame comparison", "同帧画面对照", "同一フレームの比較"),
    "intro": (
        "Select a preview to open it at full size. The difference shows absolute RGB changes before "
        "thresholds, amplified 4× and clipped at 255. Counts use the largest channel change per pixel. "
        "Check timing and alignment by eye.",
        "点击预览图查看原尺寸。差分图显示应用阈值前的 RGB 绝对差，放大 4 倍，最高截到 255。"
        "按每个像素的最大通道差统计变化。请目视确认两幅画面的时刻和位置一致。",
        "プレビューを選ぶと原寸で開きます。差分画像は、しきい値適用前の RGB の絶対差を 4 倍にし、"
        "255 で切り詰めたものです。画素ごとの最大チャンネル差で変化を集計します。"
        "タイミングと位置が一致するか目視で確認してください。",
    ),
    "frames": ("{n} frames", "{n} 帧", "{n} フレーム"),
    "tolerance": ("Tolerance", "容差", "許容差"),
    "baseline": ("Using repeat baseline", "已使用原版复渲本底", "再レンダリングを基準に使用"),
    "no_baseline": ("No repeat baseline", "未使用复渲本底", "再レンダリングの基準なし"),
    "before": ("Before", "原版", "元画像"),
    "after": ("After", "修改版", "修正版"),
    "diff": ("Difference", "差分图", "差分画像"),
    "slide": ("Slide A/B · Before on left, after on right", "滑动对比 · 左侧原版，右侧修改版",
              "スライド比較 · 左が元画像、右が修正版"),
    "coverage": ("Before image coverage", "原版显示比例", "元画像の表示割合"),
    "full": ("Full frame", "全帧", "画面全体"),
    "targets": ("Target", "目标区", "修正対象"),
    "protected": ("Protected area", "保护区", "保護範囲"),
    "changed": ("Changed pixels", "变化像素", "変化した画素数"),
    "mae": ("Mean absolute error", "平均绝对误差", "平均絶対誤差"),
    "target_unchanged": ("Target unchanged", "目标区未变化", "修正対象に変化なし"),
    "protected_changed": ("Protected area changed", "保护区有变化", "保護範囲に変化あり"),
}


# Keep the hashed script fixed. The report never interpolates input names into it.
SLIDER = """for (const panel of document.querySelectorAll('details')) {
  const range = panel.querySelector('input');
  const [after, before] = panel.querySelectorAll('img');
  function update() {
    panel.style.setProperty('--split', range.value + '%');
    range.setAttribute('aria-valuetext', before.alt + ' ' + range.value + '%, ' + after.alt + ' ' + (100 - range.value) + '%');
  }
  range.addEventListener('input', update);
  panel.addEventListener('toggle', () => {
    if (!panel.open) return;
    for (const image of panel.querySelectorAll('img[data-src]')) {
      image.src = image.dataset.src;
      image.removeAttribute('data-src');
    }
    update();
  });
  panel.hidden = false;
}"""
SCRIPT_HASH = base64.b64encode(hashlib.sha256(SLIDER.encode()).digest()).decode()


PAGE = Template("""<!doctype html><html lang="$tag"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; img-src 'self'; script-src 'sha256-$digest'; style-src 'unsafe-inline'">
<title>$title</title>
<style>
body{font:16px/1.5 system-ui;color:#203039;background:#f5f5f1;margin:3vw}
section{background:white;padding:1.5em;border-radius:14px;margin:24px 0;overflow-wrap:anywhere}
h2{margin:0}b{color:#ac3917}.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
a{color:inherit;text-decoration:none}img{width:100%;height:auto;display:block}
.row img{margin:8px 0}
details{--split:50%}summary{cursor:pointer;padding:10px 0;font-weight:600}
.wipe{position:relative;isolation:isolate;overflow:hidden}
.wipe:focus-within{outline:3px solid #096ac4;outline-offset:3px}
.wipe img+img{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--split)) 0 0)}
.wipe::before,.wipe::after{content:"";position:absolute;z-index:1;left:var(--split);
transform:translateX(-50%);background:white;box-shadow:0 0 4px #0009;pointer-events:none}
.wipe::before{height:100%;width:2px}
.wipe::after{content:"↔";top:calc(50% - 18px);width:36px;border-radius:50%;text-align:center;font:24px/36px system-ui}
.wipe input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:ew-resize;touch-action:pan-y}
@media(max-width:670px){.row{grid-template-columns:1fr}}
</style><h1>$title</h1>
<p>$intro</p>
""")


def write_page(out, report, lang):
    i = LANGUAGES.index(lang)
    labels = {key: values[i] for key, values in LABELS.items()}
    count = report["frame_count"]
    frames = "1 frame" if lang == "en" and count == 1 else labels["frames"].format(n=count)
    baseline = labels["baseline" if report["baseline"] else "no_baseline"]
    with (out / "index.html").open("x", encoding="utf-8") as page:
        page.write(PAGE.substitute(labels, digest=SCRIPT_HASH))
        dimensions = f'width="{report["width"]}" height="{report["height"]}"'
        page.write(f"<p>{report['width']} × {report['height']} · {frames} · "
                   f"{labels['tolerance']} {report['tolerance']} · {baseline}</p>")
        for frame in report["frames"]:
            page.write(f"<section><h2>{html.escape(frame['name'])} → {html.escape(frame['after_name'])}</h2>")
            page.write('<div class="row">')
            for name, path in frame["evidence"].items():
                page.write(f'<a href="{path}">{labels[name]}<img {dimensions} loading="lazy" '
                           f'src="{path}" alt="{labels[name]}"></a>')
            page.write("</div>")
            page.write(f'<details hidden><summary>{labels["slide"]}</summary>'
                       '<div class="wipe">')
            for side in ("after", "before"):
                page.write(f'<img {dimensions} data-src="{frame["evidence"][side]}" alt="{labels[side]}">')
            page.write(f'<input type="range" min="0" max="100" value="50" aria-label="{labels["coverage"]}">'
                       '</div></details>')
            for group in ("full", "targets", "protected"):
                regions = [frame["full"]] if group == "full" else frame[group]
                for region in regions:
                    n = region["changed_pixels"]
                    label = labels[group]
                    if group == "targets" and not n:
                        label = f"<b>{labels['target_unchanged']}</b>"
                    elif group == "protected" and n:
                        label = f"<b>{labels['protected_changed']}</b>"
                    page.write(f"<p>{label} {region['box']} · {labels['changed']} {n}/{region['pixel_count']} · "
                               f"{labels['mae']} {region['mae']}</p>")
            page.write("</section>")
        page.write(f"<script>{SLIDER}</script></html>")


def run(args):
    paths = [args.before, args.after] + ([args.baseline] if args.baseline else [])
    pairs = inputs(paths)
    if args.out.exists() or args.out.is_symlink():
        raise ValueError("output must be a new directory")
    if any(path.is_dir() and path.resolve() in args.out.resolve().parents for path in paths):
        raise ValueError("choose an output outside the input directories")
    if not shutil.which("ffmpeg"):
        raise ValueError("ffmpeg is required on PATH")
    frames = []
    size = None
    # Validate and render in a sibling directory. A bad late frame leaves no partial report.
    with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
        work = Path(folder)
        for number, paths in enumerate(pairs, 1):
            size, frame = compare_frame(paths, size, work, number, args)
            frames.append(frame)
        report = dict(frame_count=len(frames), width=size[0], height=size[1],
                      tolerance=args.tolerance, baseline=bool(args.baseline),
                      target_unchanged=sum(f["target_unchanged"] for f in frames),
                      protected_changed=sum(f["protected_changed"] for f in frames))
        write_page(work, {**report, "frames": frames}, args.lang)
        (work / "report.json").write_text(json.dumps({**report, "frames": frames},
                                                      ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        args.out.mkdir()
        for file in work.iterdir():
            file.rename(args.out / file.name)
    print(json.dumps(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="reference PNG or flat PNG directory")
    parser.add_argument("after", type=Path, help="candidate PNG or matching directory")
    parser.add_argument("--out", type=Path, required=True, help="new report directory under an existing parent")
    parser.add_argument("--lang", choices=LANGUAGES, default="en", help="HTML report language (default: en)")
    parser.add_argument("--target", type=box, action="append", default=[], metavar="X,Y,W,H",
                        help="expect a change in this box (repeatable, origin at top left)")
    parser.add_argument("--protect", type=box, action="append", default=[], metavar="X,Y,W,H",
                        help="expect this box to stay unchanged (repeatable)")
    parser.add_argument("--baseline", type=Path, help="repeat of the original, for a per-pixel noise floor")
    parser.add_argument("--tolerance", type=int, default=0, help="ignore channel differences up to this value (0–255)")
    args = parser.parse_args()
    if not 0 <= args.tolerance <= 255:
        parser.error("tolerance must be in 0..255")
    try:
        run(args)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
