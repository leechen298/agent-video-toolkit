"""Start a clean project in a new directory. Never copy demonstration assets or history."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
from runpy import run_path
import stat
import sys

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "video-project"
SERIES = HERE / "series-project"


def starter(source):
    """Allow only regular files under the fixed starter directories."""
    path = HERE
    for part in source.relative_to(HERE).parts:
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0):
            raise ValueError("Use the original starter without links")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"Expected a regular starter file: {source.name}")
    return path


def series_files(target):
    # No recursive copy. Only the shipped instructions and programs are inputs.
    # Build new records from the same blank defaults as Tools/add_shot.py.
    names = [
        ".gitattributes", ".gitignore", "AGENTS.md", "Make/AGENTS.md", "Materials/AGENTS.md",
        "Archive/README.md", "Materials/README.md", "Tools/README.md",
        "Tools/check.py", "Tools/add_shot.py", "Tools/stage_release.py", "Tools/verify_release.py",
    ]
    names += [title + suffix for title in ("README", "FORMAT")
              for suffix in (".md", ".zh-CN.md", ".ja.md")]
    guides = ["START-HERE.md", "START-HERE.zh-CN.md", "START-HERE.ja.md", "START-HERE.html"]
    # A detached older starter may predate these guides. Never copy a partial set.
    if library_at(HERE.parent) or any(os.path.lexists(SERIES / name) for name in guides):
        names.extend(guides)
    names += [f"Rules/{rule}.md" for rule in (
        "Assets", "Initialization", "Production", "Release", "Research", "Review",
        "Revision", "ShotPlanning", "Storage", "Workflow")]
    files = {Path(name): starter(SERIES / name).read_bytes() for name in names}

    # Only load the bundled helper, never a module found on the search path.
    helper = run_path(str(starter(SERIES / "Tools/add_shot.py")))
    rows = helper["hierarchy"]("S01_EP001_SQ010_SH0010")
    files.update(helper["blank_files"](rows))
    for name in (
        "Design/AGENTS.md", "Design/ArtDirection.md", "Design/Brief.md", "Design/README.md",
        "Design/Story.md", "Design/Technical.md", "Design/Characters/README.md",
        "Design/Environments/README.md", "Design/References/README.md", "Design/Storyboards/README.md",
        "Studio/AGENTS.md", "Studio/decisions.md", "Tools/AGENTS.md",
        "Archive/AGENTS.md", "Archive/Records/README.md",
    ):
        files[Path(name)] = b""
    for name, data in (
        ("Studio/assets.json", []), ("Studio/tools.json", {}), ("Archive/holds.json", []),
        ("Studio/timeline.json", {"episodes": []}),
        ("Studio/project.json", {"title": target.name, "example": False, "units": rows}),
    ):
        files[Path(name)] = helper["encode"](data)

    return files


def library_at(folder):
    # A detached templates/ directory can sit in a user's home. A full library
    # has its own CLI and catalog markers even when downloaded without Git.
    return (os.path.lexists(folder / "scripts/avt_cli.py") or
            (os.path.lexists(folder / "avt") and os.path.lexists(folder / "catalog")) or
            (os.path.lexists(folder / "schemas/categories.json")
             and os.path.lexists(folder / "templates/new_project.py")))


def series_destination(destination):
    """Check both layouts. Allow leading ../ and the two standard macOS aliases."""
    parts = list(destination.parts)
    while parts and parts[0] == "..":
        parts.pop(0)
    if (not parts or (destination.drive and not destination.is_absolute())
            or any(p == ".." or not p.strip() or any(ord(c) < 32 or c in "\\:\x7f" for c in p)
                   for p in parts if p != destination.anchor)):
        raise ValueError("Choose a regular project path")
    target = destination.absolute()
    for parent in reversed(target.parents):
        info = parent.lstat()  # Every parent must already exist.
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_reparse_tag", 0):
            if (sys.platform == "darwin" and parent in (Path("/tmp"), Path("/var"))
                    and parent.resolve(strict=True) == Path("/private") / parent.name):
                continue
            raise ValueError("Use a real parent directory without symlinks")
    if os.path.lexists(target):
        raise ValueError("destination already exists")
    target = target.parent.resolve(strict=True) / target.name
    boundary = HERE.parent if library_at(HERE.parent) else HERE
    # samefile catches case aliases and alternate spellings of a directory.
    if any(parent.samefile(boundary) or library_at(parent) for parent in target.parents):
        raise ValueError("Choose a destination outside the entire toolkit and templates")
    return target


def compact_files(target):
    copies = {
        TEMPLATE / name: name for name in
        ("AGENTS.md", "FORMAT.md", ".gitignore", ".gitattributes", "Materials/AGENTS.md", "Archive/README.md",
         "Rules/Production.md", "Rules/Assets.md", "Rules/Release.md",
         "Tools/check.py", "Tools/stage_release.py")
    }
    copies[HERE / "START.md"] = "README.md"
    files = {Path(name): starter(source).read_bytes() for source, name in copies.items()}

    def write(name, value):
        files[Path(name)] = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    def empty(name):
        files[Path(name) / ".gitkeep"] = b""

    write("Studio/assets.json", [])
    write("Studio/tools.json", {})
    write("Archive/holds.json", [])
    segment = "Make/SEQ01/open"
    units = [{"id": "open", "path": segment}, {"id": "first", "path": segment + "/Shots/first"}]
    write("Studio/project.json", {"title": target.name, "example": False, "units": units})
    for unit in units:
        path = unit["path"]
        write(path + "/Studio/status.json", {
            "id": unit["id"], "kind": "segment" if path == segment else "shot",
            "goal": "", "feedback": [], "Processing": ["v001"], "Finished": [], "selected": None,
        })
        empty(path + "/Finished")
        draft = path + "/Processing/v001"
        write(draft + "/manifest.json", {
            "unit": unit["id"], "version": "v001", "frames": 0, "fps": [24, 1],
            "size": [1920, 1080], "children": [], "output": "Output/movie.mp4",
        })
        write(draft + "/assets.json", {})
        write(draft + "/tools.json", {})
        write(draft + "/Build/recipe.json", {
            "state": "planning", "decision": "", "steps": [], "acceptance": [],
        })
        write(draft + "/Research/sources.json", [])
        write(draft + "/Plans/plan.json", {"goal": "", "experiments": [], "budget": {}, "checkpoints": []})
        for subdir in ("Experiments", "Cache/Simulation", "Cache/Renders", "Cache/Proxies",
                       "Previews", "Reports", "Logs", "Output"):
            empty(draft + "/" + subdir)
    return files


def create(destination, layout="compact"):
    if layout not in ("compact", "series"):
        raise ValueError("Choose compact or series")
    if Path(__file__).stat().st_nlink != 1:
        raise ValueError("Use the original generator")
    target = series_destination(destination.expanduser())
    files = series_files(target) if layout == "series" else compact_files(target)
    linked = library_at(HERE.parent)
    tool = SERIES / "Tools/toolkit.py"
    # Older detached copies may only have the compact starter.
    if linked or os.path.lexists(tool):
        files[Path("Tools/toolkit.py")] = starter(tool).read_bytes()
    link = run_path(str(starter(tool)))["link"] if linked else None
    with ExitStack() as undo:
        target.mkdir(mode=0o700)
        undo.callback(target.rmdir)
        for name, content in files.items():
            parent = target
            for part in name.parts[:-1]:
                parent /= part
                if not os.path.lexists(parent):
                    parent.mkdir()
                    undo.callback(parent.rmdir)
                info = parent.lstat()
                if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_reparse_tag", 0):
                    raise ValueError("Unexpected link in project")
            path = target / name
            with path.open("xb") as out:
                undo.callback(path.unlink)
                out.write(content)
        if link is not None:
            link(target, HERE.parent)
        undo.pop_all()
    return target


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path, help="A new directory under an existing parent")
    cli.add_argument("--layout", choices=("compact", "series"), default="compact",
                     help="Compact video (default) or multi-episode series")
    args = cli.parse_args()
    try:
        target = create(args.destination, args.layout)
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as exc:
        sys.exit(f"Stopped. No existing project was replaced. {exc}")
    print(f"Created {target}\nRead README.md and AGENTS.md. Run python3 -B Tools/check.py there.")


if __name__ == "__main__":
    main()
