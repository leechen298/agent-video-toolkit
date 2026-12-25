"""Package the public blank series starter and its license entirely in memory."""
from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED

sys.dont_write_bytecode = True
if __package__:
    from .avt_catalog import require, text
else:
    from avt_catalog import require, text


LIMIT = 256 * 1024
PREFIX = "series-project"
# The reviewed archive covers editable guides and tools. Pin the non-guide metadata here.
METADATA = {
    "LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    ".gitattributes": "1cf122ef7b6d91c8e184e0de20445943d18fb4f693586c395b32b231cb3f01ab",
    ".gitignore": "b2b7dd7e27bffda7993c1b09f7934acffa54d7d811c2f47987d40d543f9d3faa",
}


def manifest() -> dict[str, bytes | None]:
    """A closed file list independent of project data and of any working-tree scripts.

    None means public nonempty text covered by the separate archive review.
    Every creative placeholder and JSON record has an exact byte expectation.
    """
    public = [
        *METADATA, "AGENTS.md", "Make/AGENTS.md", "Materials/AGENTS.md",
        "Archive/README.md", "Materials/README.md", "Tools/README.md",
        "Tools/add_shot.py", "Tools/check.py", "Tools/stage_release.py", "Tools/verify_release.py",
        "Tools/toolkit.py", "START-HERE.html",
    ]
    public.extend(base + suffix for base in ("README", "FORMAT", "START-HERE")
                  for suffix in (".md", ".zh-CN.md", ".ja.md"))
    public.extend(f"Rules/{rule}.md" for rule in (
        "Assets", "Initialization", "Production", "Release", "Research",
        "Review", "Revision", "ShotPlanning", "Storage", "Workflow"))
    blank = [
        "Archive/AGENTS.md", "Archive/Records/README.md", "Design/AGENTS.md",
        "Design/ArtDirection.md", "Design/Brief.md", "Design/README.md", "Design/Story.md",
        "Design/Technical.md", "Design/Characters/README.md", "Design/Environments/README.md",
        "Design/References/README.md", "Design/Storyboards/README.md", "Studio/AGENTS.md",
        "Studio/decisions.md", "Tools/AGENTS.md",
    ]
    units = []
    records = {
        "Studio/project.json": dict(title="", example=False, units=units),
        "Studio/assets.json": [], "Studio/tools.json": {}, "Studio/timeline.json": {"episodes": []},
        "Archive/holds.json": [],
    }
    path, parts = "Make", []
    for kind, segment in (("season", "S01"), ("episode", "EP001"),
                          ("sequence", "Sequences/SQ010"), ("shot", "Shots/SH0010")):
        path += "/" + segment
        parts.append(segment.split("/")[-1])
        unit = "_".join(parts)
        units.append(dict(id=unit, path=path, kind=kind))
        status = dict(id=unit, kind=kind, goal="", phase="planning", feedback=[])
        records[path + "/Studio/status.json"] = status
        blank.extend([path + "/AGENTS.md", path + "/README.md"])
        if kind == "shot":
            status.update(Processing=["v001"], Finished=[], selected=None)
            records[path + "/Studio/continuity.json"] = {}
            blank.extend([path + "/Studio/brief.md", path + "/Finished/.gitkeep"])
        else:
            blank.extend([path + "/Studio/continuity.md", path + "/Studio/production.md"])
        if kind == "sequence":
            blank.append(path + "/Studio/layout.md")
        if kind == "episode":
            records[path + "/Editing/timeline.json"] = {"tracks": []}
            records[path + "/Editing/inventory.json"] = {"state": "unstarted"}
            blank.extend(path + "/" + name for name in (
                "Studio/script.md", "Studio/storyboard.md", "Editing/AGENTS.md", "Editing/README.md",
                "Delivery/AGENTS.md", "Delivery/README.md"))
            blank.extend(path + "/Editing/" + folder + "/.gitkeep"
                         for folder in ("Audio", "Cache", "Color", "Project", "Subtitles"))
    draft = path + "/Processing/v001/"
    blank.extend(draft + folder + "/.gitkeep" for folder in (
        "Cache/Proxies", "Cache/Renders", "Cache/Simulation", "Experiments",
        "Logs", "Output", "Previews", "Reports"))
    records[draft + "manifest.json"] = dict(unit=unit, version="v001", frames=0, fps=None,
                                            size=None, children=[], output=None)
    records[draft + "assets.json"] = {}
    records[draft + "tools.json"] = {}
    records[draft + "Build/recipe.json"] = dict(state="planning", decision="", steps=[], acceptance=[])
    records[draft + "Plans/plan.json"] = dict(goal="", experiments=[], budget={}, checkpoints=[])
    records[draft + "Research/sources.json"] = []
    files = dict.fromkeys(public)
    files.update(dict.fromkeys(blank, b""))
    files.update((name, (json.dumps(data, indent=2) + "\n").encode("utf-8"))
                 for name, data in records.items())
    require(len(files) == len(public) + len(blank) + len(records) == 103, "Check the series allowlist")
    return files


def stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink


def _source_bytes(root: Path, name: str, budget: int) -> bytes:
    """Check each component before opening and fail closed on file replacement."""
    relative = name if name == "LICENSE" else f"templates/{PREFIX}/{name}"
    path = root
    try:
        for part in relative.split("/"):
            require(part not in ("", ".", "..") and "\\" not in part and ":" not in part,
                    "Invalid series archive path")
            info = path.lstat()
            require(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_reparse_tag", 0),
                    f"Expected plain source directories for {name}")
            path /= part
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not getattr(before, "st_reparse_tag", 0), f"Expected a regular source file: {name}")
        require(before.st_size <= budget, "Series archive exceeds 256 KiB")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            expected = stamp(before)
            require(expected == stamp(os.fstat(stream.fileno())), f"Changed source: {name}")
            data = stream.read(budget + 1)
            require(len(data) == before.st_size and
                    expected == stamp(os.fstat(stream.fileno())) == stamp(path.lstat()),
                    f"Changed source: {name}")
    except OSError:
        raise ValueError(f"Missing or unreadable series source: {name}") from None
    return data


def build_archive(root: Path) -> bytes:
    """Return the reproducible, uncompressed starter ZIP. No output files are created."""
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED, allowZip64=False) as bundle:
        for name, expected in sorted(manifest().items()):
            data = _source_bytes(root, name, LIMIT - output.tell())
            if expected is None:
                if name in METADATA:
                    require(hashlib.sha256(data).hexdigest() == METADATA[name],
                            f"Unexpected series metadata: {name}")
                try:
                    text(data.decode("utf-8"), name, code=True)
                except UnicodeDecodeError:
                    raise ValueError(f"Expected UTF-8 series text: {name}") from None
            else:
                require(data == expected, f"Expected a pristine series placeholder: {name}")
            info = ZipInfo(f"{PREFIX}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_STORED
            info.create_system = 3
            info.create_version = info.extract_version = 20
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            bundle.writestr(info, data)
    require(output.tell() <= LIMIT, "Series archive exceeds 256 KiB")
    return output.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--stdout", action="store_true", required=True,
                        help="Write the complete ZIP to standard output")
    parser.parse_args()
    try:
        result = build_archive(Path(__file__).absolute().parents[1])
    except ValueError as error:
        print(f"Series archive stopped: {error}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
