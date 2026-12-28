"""Rehearse two synthetic shots in a disposable series. No external assets or approvals."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import inspect
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
SEQ = "Make/S01/EP001/Sequences/SQ010/Shots/"
SCENES = (("SH0010", "dusk"), ("SH0020", "night"))
ART = "Materials/Palettes/harbor-v1/colors.json"
RAMP = "Materials/Palettes/ramp-v1/gradient.bin"
PROGRAM = "Tools/lantern-v1/paint.py"
HELPER = "Tools/lantern-v1/shore.json"
ORIGINAL, DERIVED = "harbor-v1", "ramp-v1"
MOVIE = "Output/harbor.png"


def paint(folder):
    """Original, indexed-colour animation for the temporary exercise only."""
    import json
    import math
    from pathlib import Path
    from struct import pack
    import zlib

    def load(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    folder = Path(folder)
    scene = load(folder / "Build/shot.json")
    light = scene["light"]
    night = light == "night"
    width, height, horizon = 480, 270, 159
    colors = load("Materials/Palettes/harbor-v1/colors.json")[light]
    gradient = Path("Materials/Palettes/ramp-v1/gradient.bin").read_bytes()
    palette = gradient[384:] if night else gradient[:384]
    palette += b"".join(bytes.fromhex(c) for c in colors[4:])
    # Four levels of lighthouse illumination over the local sky colour.
    for power in (1, 3, 6, 10):
        for y in range(28):
            offset = (70 + y*2) * 63 // horizon * 3
            palette += bytes((a*(16-power) + b*power)//16
                             for a, b in zip(palette[offset:offset+3], palette[417:420]))
    coast = load("Tools/lantern-v1/shore.json")
    picture = bytearray(width * height)

    def span(y, x0, x1, color):
        a, b = max(0, x0), min(width, x1)
        if 0 <= y < height and a < b:
            picture[y * width + a:y * width + b] = bytes([color]) * (b - a)

    def disc(x, y, radius, color):
        for dy in range(-radius, radius + 1):
            dx = math.isqrt(radius * radius - dy * dy)
            span(y + dy, x - dx, x + dx + 1, color)

    def polygon(points, color):
        edges = [sorted((a, b), key=lambda p: p[1]) for a, b in zip(points, points[1:] + points[:1])]
        for y in range(min(p[1] for p in points), max(p[1] for p in points)):
            xs = sorted(a + (b-a)*(y-c)//(d-c) for (a,c),(b,d) in edges if c <= y < d)
            for left, right in zip(xs[::2], xs[1::2]):
                span(y, left, right + 1, color)

    def frame(n):
        phase = math.tau * n / 48
        x = scene["sun"]
        for y in range(height):
            span(y, 0, width, y * 63 // horizon if y < horizon else 64 + (y-horizon)*63//110)
        if night:
            for j in range(66):
                span((j*37 + j*j*3) % 110, (j*193) % 480, (j*193) % 480 + 1, 137 if (n+j)%48 < 6 else 136)
            for dy in range(-22, 23):
                dx = math.isqrt(22*22 - dy*dy)
                edge = math.isqrt(20*20 - (dy+6)**2)-8 if abs(dy+6) <= 20 else -dx
                span(69+dy, x+max(-dx,edge), x+dx+1, 137)
        else:
            disc(x, 115, 32, 137)
            for j in range(14):
                left = (j*139) % 445 + round(5*math.sin(phase+j))
                span(32+j*7, left, left+15+j*3, 135)

        # Headland, lighthouse, changing beam and a broken reflection on the water.
        polygon([(0,horizon)] + coast + [(width,horizon)], 128)
        tower = scene["tower"]
        sign = 1 if night else -1
        for distance in range(12, 196):
            col = tower + sign*distance
            center = 99 + round(distance*math.sin(phase)/15)
            radius = 2 + distance//18
            for y in range(center-radius,center+radius+1):
                if picture[y*width + col] < 64:
                    power = min(3, (196-distance)//46)
                    picture[y*width + col] = 140 + power*28 + (y-70)//2
        polygon([(tower-5,103), (tower+5,103), (tower+9,150), (tower-9,150)], 137)
        for y in (113,130):
            for i in range(7):
                span(y+i,tower-6,tower+7,134)
        for y in range(95,105):
            span(y,tower-6,tower+7,130)
        polygon([(tower-9,95),(tower,87),(tower+9,95)],130)
        for y in (103,104):
            span(y,tower-10,tower+11,130)
        disc(tower,99,3,138)
        polygon([(tower-68,horizon),(tower-41,146),(tower-22,147),(tower-17,138),
                 (tower+14,138),(tower+46,152),(tower+62,horizon)],129)
        for j in range(80):
            left = (j*199) % 460 + round(8*math.sin(phase+j))
            span(horizon+(j*67)%110, left, left+3+(j*13)%26, 136 if j%4 else 129)
        for j in range(37):
            center = x + round((4+j//2)*math.sin(phase+j*4))
            radius = 27-j//2 + round(7*math.sin(j-phase))
            span(horizon+j*3, center-radius, center+radius, 135 if j%3 else 138)

        # A small hull pitches at anchor. The reflection breaks into shorter strips.
        scale = scene["scale"]
        bx = scene["anchor"] + round(5*math.sin(phase))
        by = scene["waterline"] + round(2*math.sin(phase*2))
        lean = round(4*math.sin(phase))
        for j in range(13):
            center = bx + round(5*math.sin(phase+j*2))
            radius = scale * (32-j*2)//100
            span(by+j*3,center-radius,center+radius,129 if j < 4 else 136)
        for points, color in (
            ([(-41,-12),(37,-12),(28,-1),(-30,0)],130),
            ([(-38,-10),(34,-10),(32,-8),(-37,-8)],134),
            ([(-2,-14),(-2,-89),(0,-89),(0,-14)],130),
            ([(2,-80),(31,-17),(2,-17)],137),
            ([(-5,-69),(-32,-20),(-5,-16)],133),
            ([(2,-80),(31,-17),(18,-17)],132),
            ([(-1,-88),(-18,-85),(-1,-82)],134),
        ):
            polygon([(bx+(dx*scale-dy*lean)//100,by+dy*scale//100) for dx,dy in points],color)
        span(by, bx-46, bx+12, 137)
        span(by+2, bx-14, bx+44, 136)
        raw = b"".join(b"\0"+picture[i:i+width] for i in range(0,len(picture),width))
        return zlib.compress(raw, 6)

    def chunk(kind, data):
        return pack(">I", len(data)) + kind + data + pack(">I", zlib.crc32(kind+data))

    output = folder / "Output"
    if output.is_symlink():
        raise ValueError("Output cannot be a link")
    output.mkdir(exist_ok=True)
    with (output / "harbor.png").open("xb") as out:
        out.write(b"\x89PNG\r\n\x1a\n")
        out.write(chunk(b"IHDR", pack(">IIBBBBB",width,height,8,3,0,0,0)))
        out.write(chunk(b"PLTE",palette))
        out.write(chunk(b"acTL",pack(">II",48,0)))
        seq = 0
        for n in range(48):
            out.write(chunk(b"fcTL",pack(">IIIIIHHBB",seq,width,height,0,0,1,24,0,0)))
            seq += 1
            data = frame(n)
            out.write(chunk(b"fdAT",pack(">I",seq)+data) if n else chunk(b"IDAT",data))
            seq += int(n != 0)
        out.write(chunk(b"IEND",b""))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get(path):
    return json.loads(path.read_text(encoding="utf-8"))


def gradient_bytes(colors):
    ramp = bytearray()
    for light in ("dusk", "night"):
        row = colors[light]
        for i in (0, 2):
            endpoints = list(zip(bytes.fromhex(row[i]), bytes.fromhex(row[i+1])))
            for step in range(64):
                ramp.extend((a*(63-step)+b*step)//63 for a, b in endpoints)
    return bytes(ramp)


def artwork(project):
    # Original endpoints and accents, plus a derived pair of 128-color ramps.
    colors = {
        "dusk": "705680 ffc38c 608c96 15384d 99637a 463952 202439 ffd499 f09362 ffc890 d95737 ffad78 86afaa fff1c8 ffea93 ffd597",
        "night": "131d40 6064a1 314e75 101a35 343c66 212842 0c132c bbcce5 969cc2 c5d9f3 f47654 5c759e 527fa1 ffedcd ffc766 827391",
    }
    colors = {name: values.split() for name, values in colors.items()}
    put(project / ART, colors)
    (project / RAMP).parent.mkdir(parents=True)
    (project / RAMP).write_bytes(gradient_bytes(colors))
    require((project / RAMP).read_bytes() == gradient_bytes(get(project / ART)),
            "could not regenerate the derived palette from the saved original")
    put(project / HELPER, [[0,139],[36,126],[88,148],[140,132],[196,151],[239,146],
                           [276,153],[349,132],[368,135],[419,120],[465,131],[480,136]])
    (project / PROGRAM).write_bytes(executable())


def executable():
    # The test owns this one fixed source. No manifest text is interpolated.
    return (inspect.getsource(paint) + "\n\nimport sys\npaint(sys.argv[1])\n").encode("utf-8")


def run(project, *args):
    cmd = [sys.executable, "-B", *map(str, args)]
    process = subprocess.run(cmd, cwd=project, text=True, encoding="utf-8", capture_output=True)
    require(process.returncode == 0, process.stderr.strip() or "exercise command failed")
    return process.stdout


def draw(project, version):
    script = project / PROGRAM
    require(not script.is_symlink() and script.read_bytes() == executable(), "unexpected renderer")
    run(project, "-I", PROGRAM, version)
    return sha(project / version / MOVIE)


def prepare(project, blank=None):
    """Create a throwaway, fully pinned two-shot example. Destination must be new."""
    run(project.parent, HERE.parent / "templates/new_project.py", project)
    run(project, "Tools/add_shot.py", "S01_EP001_SQ010_SH0020")
    if blank is not None:
        for shot, _ in SCENES:
            shutil.copytree(project / SEQ / shot / "Processing/v001", blank / shot)
    artwork(project)
    assets = []
    for key, path, deps in ((ORIGINAL, ART, []), (DERIVED, RAMP, [ORIGINAL])):
        assets.append(dict(id=key, version="v1", kind="derived" if deps else "original",
                           path=path, bytes=(project / path).stat().st_size, sha256=sha(project / path),
                           rebuildable=bool(deps),
                           depends_on=deps, source={"status":"reviewed", "note":"Synthetic exercise colors"},
                           rights={"status":"reviewed", "note":"Original local test materials"}))
    put(project / "Studio/assets.json", assets)
    pins = {a["id"]: {k: a[k] for k in ("version","path","sha256","depends_on")} for a in assets}
    tool = dict(id="lantern-v1", version="v1", path=PROGRAM, sha256=sha(project / PROGRAM),
                helpers={HELPER:sha(project / HELPER)},
                environment={"python":sys.version.split()[0], "zlib":zlib.ZLIB_RUNTIME_VERSION},
                command="python3 -I -B Tools/lantern-v1/paint.py SHOT_VERSION")
    programs = {tool["id"]:tool}
    put(project / "Studio/tools.json", programs)
    for shot, light in SCENES:
        version = SEQ + shot + "/Processing/v001"
        draft = project / version
        manifest = get(draft / "manifest.json")
        manifest.update(frames=48, fps=[24,1], size=[480,270], output=MOVIE)
        put(draft / "manifest.json", manifest)
        put(draft / "tools.json", programs)
        put(draft / "assets.json", pins)
        shot_data = (dict(light=light, sun=337, tower=81, scale=147, anchor=235, waterline=226)
                     if light == "night" else
                     dict(light=light, sun=182, tower=388, scale=93, anchor=219, waterline=199))
        put(draft / "Build/shot.json", shot_data)
        put(draft / "Build/recipe.json", {
            "state":"ready", "decision":f"Use the {light} palette with the pinned shoreline.",
            "steps":["Use the recorded Python and zlib versions and the fixed painter on this shot version."],
            "acceptance":["Compare the 48-frame APNG with the retained SHA-256 digest."],
        })
        output = draw(project, version)
        locks = json.loads(run(project, "Tools/check.py", "--locks", version))["locks"]
        put(draft / "Reports/release.json", {
            "review":"approved", "approval_ref":"SYNTHETIC TEST ONLY. No production sign-off.",
            "locks":locks, "outputs":{MOVIE:output},
        })


def rebuild(stage, release, command, expected):
    """Run only the built-in painter after checking the isolated, output-free copy."""
    inputs = json.loads(run(stage, *command, "--inputs-only"))
    require(inputs["missing_outputs"] == [MOVIE], "expected one missing delivery")
    restored = draw(stage, release)
    checked = json.loads(run(stage, *command))
    require(restored == expected and checked["ok"] and not checked["missing_outputs"], "rebuild mismatch")
    return restored


def rehearse(project, shot, stage):
    draft = SEQ + shot + "/Processing/v001"
    expected = sha(project / draft / MOVIE)
    preview = json.loads(run(project, "Tools/stage_release.py", draft, "--json"))
    record = json.loads(run(project, "Tools/stage_release.py", draft, "--to", stage, "--json"))
    require(record == dict(preview, staged=True), "review changed during staging")
    release = record["release"]
    command = ["Tools/verify_release.py", release, "--report-sha256", preview["report_sha256"], "--json"]
    movie = stage / release / MOVIE
    require(not (stage / "Studio").exists() and not (stage / SEQ / shot / "Processing").exists(),
            "the rehearsal has working files")
    require(json.loads(run(stage, *command))["ok"] and sha(movie) == expected, "copy mismatch")
    # This output belongs solely to this run in its private temporary workspace.
    movie.unlink()
    if shot == "SH0020":
        movie.parent.rmdir()  # Some input-only archives omit empty directories.
    restored = rebuild(stage, release, command, expected)
    return {"unit": "S01_EP001_SQ010_"+shot, "release":release, "frames":48, "fps":[24,1],
            "size":[480,270], "bytes":movie.stat().st_size, "sha256":restored, "identical":True}


def rehearse_adopted(project, stage, root):
    """Take both drafts, the indexes and the adopted output offline for this test."""
    release = SEQ + "SH0020/Finished/v001"
    anchor = sha(stage / release / "report.json")
    expected = sha(stage / release / MOVIE)
    restore = root / "from-finished"
    with ExitStack() as undo:
        for index, path in enumerate((SEQ + "SH0010/Processing", SEQ + "SH0020/Processing",
                                      "Studio", SEQ + "SH0020/Studio", release + "/Output")):
            source = project / path
            offline = source.rename(root / f"offline-{index}")
            undo.callback(offline.rename, source)
        args = [release, "--report-sha256", anchor, "--json"]
        report = json.loads(run(project, "Tools/stage_release.py", *args, "--inputs-only", "--to", restore))
        require(report["mode"] == "inputs" and not (restore / release / "Output").exists(),
                "expected a pure input copy")
        return rebuild(restore, release, ["Tools/verify_release.py", *args], expected) == expected


def protection(project, stage, root):
    """Exercise removal of local references and adoption only in this temporary copy."""
    def check(owners, holds=()):
        result = json.loads(run(project, "Tools/check.py", "--json"))
        actual = result["users"][DERIVED]
        require(set(actual) == set(owners), f"unexpected consumers of {DERIVED}: {actual}")
        require(set(result["holds"]) == set(holds), "unexpected archive holds")
        require({ORIGINAL, DERIVED} <= set(result["protected"]), "a shared input lost protection")
        require(sha(project / ART) == original, "the shared original changed")
        return sorted(actual)

    original = sha(project / ART)
    first, second = "S01_EP001_SQ010_SH0010", "S01_EP001_SQ010_SH0020"
    one, two = project / SEQ / "SH0010", project / SEQ / "SH0020"
    status2 = two / "Studio/status.json"
    before = check([first+".Processing.v001", second+".Processing.v001"])
    # Reset the first draft to a blank plan. Its original remains in use by the other shot.
    (one / "Processing/v001").rename(root / "retired-1")
    (root / "reset/SH0010").rename(one / "Processing/v001")
    after_unpin = check([second+".Processing.v001"])
    (two / "Processing/v001").rename(root / "retired-2")
    shutil.copytree(stage / SEQ / "SH0020/Finished/v001", two / "Finished/v001")
    previous = get(status2)
    put(status2, dict(previous, Processing=[], Finished=["v001"], selected="v001"))
    after_release = check([second+".Finished.v001"])
    finished_rebuilt = rehearse_adopted(project, stage, root)
    put(project / "Archive/holds.json", [DERIVED])
    (two / "Finished/v001").rename(root / "retired-release")
    (root / "reset/SH0020").rename(two / "Processing/v001")
    put(status2, previous)
    check([], [DERIVED])
    return {"original":ORIGINAL, "derived":DERIVED, "before":before, "after_unpin":after_unpin,
            "after_release":after_release, "archive_only":True}, finished_rebuilt


def demo(preview=None):
    """All registrations, including the synthetic approvals, stay under the temporary root."""
    if preview is not None:
        preview = Path(preview)
        if not preview.is_absolute() and preview.parts[:1] == ("..",):
            preview = Path.cwd().parent.joinpath(*preview.parts[1:])
        preview = preview.absolute()
        if sys.platform == "darwin" and preview.parts[1:2] in (("var",), ("tmp",)):
            alias = Path("/", preview.parts[1])
            if alias.resolve() == Path("/private") / alias.name:
                preview = alias.resolve().joinpath(*preview.parts[2:])
        require(not preview.exists() and not preview.is_symlink(), "preview directory already exists")
        require(preview.name.strip() and ".." not in preview.parts and preview.parent.is_dir() and
                not any(p.is_symlink() for p in preview.parents), "choose a plain existing parent")
        for source in (HERE, HERE.parent / "templates"):
            require(not source.exists() or not any(p.samefile(source) for p in preview.parents),
                    "keep the preview outside templates and examples")
        for parent in preview.parents:
            require(not getattr(parent.lstat(), "st_reparse_tag", 0), "choose a plain existing parent")
            if (os.path.lexists(parent / "scripts/avt_cli.py")
                    or (os.path.lexists(parent / "avt") and os.path.lexists(parent / "catalog"))
                    or (os.path.lexists(parent / "schemas/categories.json")
                        and os.path.lexists(parent / "templates/new_project.py"))):
                # The bundled synthetic exercise may use the kit's own ignored output/ area.
                require(parent.samefile(HERE.parent) and preview.relative_to(parent).parts[:1] == ("output",)
                        and preview.parent != parent, "keep the preview outside the toolkit")
    with tempfile.TemporaryDirectory(prefix="avt-rehearsal-") as temp:
        root = Path(temp).resolve()
        project = root / "exercise"
        prepare(project, root / "reset")
        shots = [rehearse(project, shot, root / light) for shot, light in SCENES]
        shared, finished_rebuilt = protection(project, root / "night", root)
        previews = []
        if preview is not None:
            with ExitStack() as rollback:
                preview.mkdir(mode=0o700)
                rollback.callback(preview.rmdir)
                for i, ((_, light), result) in enumerate(zip(SCENES, shots), 1):
                    name = f"{i:02d}-{light}.png"
                    with (preview / name).open("xb") as out:
                        rollback.callback((preview / name).unlink)
                        out.write((root / light / result["release"] / MOVIE).read_bytes())
                    require(sha(preview / name) == result["sha256"], "preview copy differs")
                    previews.append(name)
                rollback.pop_all()
    return {"ok":True, "synthetic":True, "shots":shots, "shared":shared,
            "finished_rebuilt":finished_rebuilt, "previews":previews}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--preview", help="Write only the two rebuilt APNGs into a new directory")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = demo(args.preview)
    if args.json:
        print(json.dumps(report))
    else:
        for shot in report["shots"]:
            print("Rebuilt", shot["unit"], "48 frames, identical SHA-256", shot["sha256"])
        print("Rebuilt the adopted second shot again without drafts, working indexes or the prior output.")
        print("Shared original protected by the remaining draft, release and archive hold in turn.")
        if report["previews"]:
            print("Previews", *report["previews"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        sys.exit(f"Rehearsal stopped: {exc}")
