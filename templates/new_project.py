"""Start a clean project in a new directory. Never copy demonstration assets or history."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from json import JSONDecodeError
import os
from pathlib import Path
from runpy import run_path
import stat
import sys

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "video-project"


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
        ".gitattributes", ".gitignore", "AGENTS.md",
        "README.md", "README.zh-CN.md", "README.zh-TW.md", "README.ja.md",
        "FORMAT.md", "FORMAT.zh-CN.md", "FORMAT.ja.md",
        "Archive/README.md", "Materials/README.md", "Tools/README.md",
        "Tools/check.py", "Tools/add_shot.py", "Tools/stage_release.py", "Tools/verify_release.py",
    ]
    guides = ["START-HERE.md", "START-HERE.zh-CN.md", "START-HERE.ja.md", "START-HERE.html"]
    # A detached older starter may predate these guides. Never copy a partial set.
    if library_at(HERE.parent) or any(os.path.lexists(TEMPLATE / name) for name in guides):
        names.extend(guides)
    names += [f"Rules/{rule}.md" for rule in (
        "Assets", "Initialization", "Production", "Release", "Research", "Review",
        "Revision", "ShotPlanning", "Storage", "Workflow")]
    files = {Path(name): starter(TEMPLATE / name).read_bytes() for name in names}

    # Only load the bundled helper, never a module found on the search path.
    helper = run_path(str(starter(TEMPLATE / "Tools/add_shot.py")))
    rows = helper["hierarchy"]("S01_EP001_SQ010_SH0010")
    files.update(helper["blank_files"](rows))
    for name in (
        "Design/ArtDirection.md", "Design/Brief.md", "Design/README.md",
        "Design/Story.md", "Design/Technical.md", "Design/Characters/README.md",
        "Design/Environments/README.md", "Design/References/README.md", "Design/Storyboards/README.md",
        "Studio/decisions.md", "Archive/Records/README.md",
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
    """Check the destination. Allow leading ../ and the two standard macOS aliases."""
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


def optional_record(helper, root):
    """Only missing or malformed library data may disable the automatic link."""
    try:
        return helper["snapshot"](root)[0]
    except FileNotFoundError as exc:
        # A file vanishing during a collection scan is a conflict, not a missing installation.
        required = ("scripts", "schemas", "catalog", "avt", "scripts/avt_cli.py",
                    "scripts/avt_catalog.py", "schemas/categories.json")
        if exc.filename not in {str(root / name) for name in required}:
            raise
        return None
    except (helper["InvalidCatalog"], JSONDecodeError, UnicodeDecodeError, KeyError, TypeError, RecursionError):
        return None


def create(destination, layout=None):
    # Older callers supplied a layout. Both names now select the same blank project.
    if layout not in (None, "compact", "series"):
        raise ValueError("Unknown legacy layout")
    if Path(__file__).stat().st_nlink != 1:
        raise ValueError("Use the original generator")
    target = series_destination(destination.expanduser())
    files = series_files(target)
    tool = starter(TEMPLATE / "Tools/toolkit.py")
    files[Path("Tools/toolkit.py")] = tool.read_bytes()
    record = None
    if library_at(HERE.parent):
        helper = run_path(str(tool))
        record = optional_record(helper, HERE.parent)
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
        if record is not None:
            helper["update"](target, None, record)
        undo.pop_all()
    return target


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path, help="A new directory under an existing parent")
    cli.add_argument("--layout", choices=("compact", "series"), help=argparse.SUPPRESS)
    args = cli.parse_args()
    try:
        target = create(args.destination, args.layout)
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as exc:
        sys.exit(f"Stopped. No existing project was replaced. {exc}")
    if not (target / "Studio/toolkit.local.json").exists():
        print("No local toolkit linked. You can continue without it.")
    print(f"Created {target}\nTell your agent what you want to film. See README.md for tips on organizing your files.")


if __name__ == "__main__":
    main()
