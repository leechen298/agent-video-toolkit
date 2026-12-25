"""Draw two original paper-kite shots. Dry run verifies pixels. --write creates one MP4."""
from __future__ import annotations

import argparse
from hashlib import sha256
from math import isqrt
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from check import ROOT, digest, load_version, local, read, require

WIDTH, HEIGHT, FPS = 320, 180, 24


def draw(sky, paper, points, count):
    """Build an opaque RGB plate. Integer coordinates make the frame hash portable."""
    def color(value):
        require(re.fullmatch("[0-9a-f]{6}", value), "expected RGB hex")
        return bytes.fromhex(value)

    def span(y, x0, x1, ink):
        if 0 <= y < HEIGHT:
            left, right = max(x0, 0), min(x1, WIDTH)
            if left < right:
                start = (y * WIDTH + left) * 3
                plate[start:start + (right-left)*3] = ink * (right-left)

    def dot(cx, cy, radius, ink):
        for dy in range(-radius, radius + 1):
            dx = isqrt(radius ** 2 - dy ** 2)
            span(cy + dy, cx - dx, cx + dx + 1, ink)

    top, bottom, sun, distant, near = map(color, sky["colors"])
    light, dark, thread = map(color, paper["colors"])
    plate = bytearray()
    for y in range(HEIGHT):
        plate.extend(bytes((a*(HEIGHT-y) + b*y)//HEIGHT for a, b in zip(top, bottom)) * WIDTH)
    dot(243, 50, 25, sun)
    for x in range(WIDTH):
        for y in range(125 + (x % 170 - 85)**2//360, HEIGHT):
            span(y, x, x+1, distant)
        for y in range(143 + ((x+140) % 290 - 145)**2//860, HEIGHT):
            span(y, x, x+1, near)
    base = bytes(plate)
    require(len(points) == 3 and 2 <= count <= 240, "expected three control points and 2–240 frames")
    require(all(0 <= x < WIDTH and 0 <= y < HEIGHT for x, y in points), "kite out of bounds")
    n = count - 1
    for t in range(count):
        plate[:] = base
        x, y = [(a*(n-t)**2 + 2*b*t*(n-t) + c*t*t)//(n*n) for a, b, c in zip(*points)]
        for d in range(23):
            dx = x - d + (d * (22-d))//38
            span(y+13+d, dx-1, dx+1, thread)
            if d in (7, 16):
                span(y+13+d, dx-3, dx+4, dark)
        for d in range(-11, 16):
            half = (11+d) if d < 0 else (15-d)*11//15
            span(y+d, x-half, x, light)
            span(y+d, x, x+half+1, dark)
        yield bytes(plate)


def frames(folder, child=False):
    m, locks, tools, recipe = load_version(folder)
    require(tools["id"] == "kite-v1" and tools["sha256"] == digest("Tools/kite_v1.py"),
            "wrong renderer")
    require(m["size"] == [WIDTH, HEIGHT] and m["fps"] == [FPS, 1]
            and m["output"] == "Output/movie.mp4", "unexpected format")
    unit, stage, version = folder.split("/")[-3:]
    require(stage in ("Processing", "Finished") and m["version"] == version and m["unit"] == unit,
            "version identity mismatch")
    if m["children"]:
        require(not child and recipe["edit"] == "straight-cuts" and len(m["children"]) == 2
                and m["frames"] == 96, "expected a two-shot exercise")
        def shots():
            for ref in m["children"]:
                require(re.fullmatch("[a-z0-9-]+", ref["unit"]) and re.fullmatch("v[0-9]+", ref["version"]),
                        "unknown child path")
                base = folder.rsplit("/", 2)[0]
                yield from frames(f'{base}/Shots/{ref["unit"]}/Finished/{ref["version"]}', True)
        stream = shots()
    else:
        require(m["frames"] == 48, "expected a 48-frame shot")
        sky, paper = (read(locks[recipe[k]]["path"]) for k in ("sky", "paper"))
        stream = draw(sky, paper, recipe["curve"], m["frames"])
    sha, count = sha256(), 0
    for pixels in stream:
        sha.update(pixels)
        count += 1
        yield pixels
    require(count == m["frames"], "frame count mismatch")
    if stage == "Finished":
        require(read(folder + "/report.json")["rgb_sha256"] == sha.hexdigest(), "RGB hash mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="Project-relative version directory")
    parser.add_argument("--write", action="store_true", help="Save a new silent MP4. Requires FFmpeg + libx264.")
    options = parser.parse_args()
    folder = options.version.rstrip("/")
    require(folder.startswith("Make/"), "select a version under Make")
    raw = b"".join(frames(folder))  # Only the small built-in exercise, 16 MiB for both shots.
    print(f"{len(raw)//(WIDTH*HEIGHT*3)} frames at {FPS} fps, RGB SHA-256 {sha256(raw).hexdigest()}")
    if not options.write:
        return
    target = local(folder + "/Output/movie.mp4")
    require(not target.exists(), "output already exists")
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        new = Path(tmp) / "movie.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-n",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
                        "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                        "-crf", "16", "-threads", "1", "-pix_fmt", "yuv420p", str(new)],
                       input=raw, check=True)
        os.link(new, target)  # Never overwrite an existing delivery.
    print(target.relative_to(ROOT))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Rebuild stopped: {exc}")
