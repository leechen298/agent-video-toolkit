"""Register one blank shot, creating only the missing parents in this project."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sys


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def hierarchy(identifier):
    match = re.fullmatch(r"(S[0-9]{2,})_(EP[0-9]{3,})_(SQ[0-9]{3,})_(SH[0-9]{4,})", identifier)
    if not match or any(not re.search("[1-9]", part) for part in match.groups()):
        raise ValueError("Use four positive IDs, for example S01_EP001_SQ010_SH0020")
    s, ep, seq, shot = match.groups()
    path = Path("Make")
    rows = []
    for kind, part in (("season", s), ("episode", ep),
                       ("sequence", "Sequences/" + seq), ("shot", "Shots/" + shot)):
        path /= part
        rows.append({"id": "_".join(match.groups()[:len(rows) + 1]),
                     "path": path.as_posix(), "kind": kind})
    return rows


def blank_files(rows):
    """Generate from defaults, never from another shot's mutable files."""
    files = {}
    for row in rows:
        path, kind = Path(row["path"]), row["kind"]
        status = dict(id=row["id"], kind=kind, goal="", phase="planning", feedback=[])
        blanks = ["AGENTS.md", "README.md"]
        if kind == "shot":
            status.update(Processing=["v001"], Finished=[], selected=None)
            blanks += ["Studio/brief.md", "Finished/.gitkeep"]
            files[path / "Studio/continuity.json"] = encode({})
            draft = path / "Processing/v001"
            files[draft / "manifest.json"] = encode(dict(
                unit=row["id"], version="v001", frames=0, fps=None, size=None,
                children=[], output=None))
            files[draft / "assets.json"] = files[draft / "tools.json"] = encode({})
            files[draft / "Build/recipe.json"] = encode(dict(
                state="planning", decision="", steps=[], acceptance=[]))
            files[draft / "Plans/plan.json"] = encode(dict(
                goal="", experiments=[], budget={}, checkpoints=[]))
            files[draft / "Research/sources.json"] = encode([])
            for name in ("Experiments", "Cache/Simulation", "Cache/Renders", "Cache/Proxies",
                         "Previews", "Reports", "Logs", "Output"):
                files[draft / name / ".gitkeep"] = b""
        else:
            blanks += ["Studio/continuity.md", "Studio/production.md"]
            if kind == "episode":
                blanks += ["Studio/script.md", "Studio/storyboard.md", "Editing/AGENTS.md",
                           "Editing/README.md", "Delivery/AGENTS.md", "Delivery/README.md"]
                files[path / "Editing/timeline.json"] = encode({"tracks": []})
                files[path / "Editing/inventory.json"] = encode({"state": "unstarted"})
                blanks += [f"Editing/{name}/.gitkeep"
                           for name in ("Audio", "Cache", "Color", "Project", "Subtitles")]
            elif kind == "sequence":
                blanks.append("Studio/layout.md")
        files[path / "Studio/status.json"] = encode(status)
        files.update((path / name, b"") for name in blanks)
    return files


def write_fresh(root, files, undo):
    """Only create new files. Roll back our own paths on ordinary I/O errors."""
    for name, data in files.items():
        path = root / name
        parent = root
        for part in name.parts[:-1]:
            parent /= part
            if parent.is_symlink():
                raise ValueError(f"Linked directory: {parent}")
            if not parent.exists():
                parent.mkdir()
                undo.callback(parent.rmdir)
        with path.open("xb") as stream:
            undo.callback(path.unlink)
            stream.write(data)


def add_shot(identifier):
    rows = hierarchy(identifier)
    tools = Path(__file__).absolute().parent
    root = tools.parent.resolve()
    # The chosen script determines the project, even from a different working directory.
    for parent in (root, *root.parents):
        if (os.path.lexists(parent / "scripts/avt_cli.py")
                or (os.path.lexists(parent / "avt") and os.path.lexists(parent / "catalog"))
                or (os.path.lexists(parent / "schemas/categories.json")
                    and os.path.lexists(parent / "templates/new_project.py"))):
            raise ValueError("Open your project outside the toolkit and run its own Tools/add_shot.py")
    checker = tools / "check.py"
    if (tools.parent.is_symlink() or tools.is_symlink() or Path(__file__).is_symlink() or
            checker.is_symlink() or not checker.is_file() or checker.stat().st_nlink != 1):
        raise ValueError("Use the project's regular Tools directory and checker")
    # Resolve this particular bundled helper, never a module supplied on PYTHONPATH.
    check = run_path(str(checker))

    # This exclusive, short-lived file doubles as the pending new registry.
    # A second writer must not discard the first writer's newly registered shot.
    registry = check["local"]("Studio/project.json")
    if not registry.is_file() or not (registry.stat().st_mode & 0o222):
        raise ValueError("Use a writable, regular Studio/project.json")
    pending = registry.with_name(".add_shot.pending")
    with ExitStack() as undo:
        with pending.open("xb") as out:
            undo.callback(pending.unlink)
            mode = registry.stat().st_mode & 0o777
            pending.chmod(mode)
            before = registry.read_bytes()
            check["inspect"]()
            project = check["read"]("Studio/project.json")
            existing = {row["id"] for row in project["units"]}
            if identifier in existing:
                raise ValueError(f"Shot already exists: {identifier}")
            # Asset IDs and shot-version consumers share the exported ledger namespace.
            version_id = identifier + ".Processing.v001"
            if any(asset["id"] == version_id for asset in check["read"]("Studio/assets.json")):
                raise ValueError(f"Asset already uses the proposed shot version ID: {version_id}")
            new = [row for row in rows if row["id"] not in existing]
            branch = check["local"](new[0]["path"])
            if branch.exists():
                raise ValueError(f"Unit path already exists: {new[0]['path']}")
            project["units"].extend(new)
            updated = encode(project)
            out.write(updated)
        # Claim the whole new subtree exclusively, even for an empty existing folder.
        if not branch.parent.exists():
            branch.parent.mkdir()
            undo.callback(branch.parent.rmdir)
        branch.mkdir()
        undo.callback(branch.rmdir)
        write_fresh(root, blank_files(new), undo)
        if check["local"]("Studio/project.json").read_bytes() != before:
            raise ValueError("Project registry changed during this operation")
        if check["local"]("Studio/.add_shot.pending").read_bytes() != updated:
            raise ValueError("Pending registry changed during this operation")
        pending.replace(registry)
        undo.pop_all()
    return rows[-1]["path"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id", help="Full shot ID, for example S01_EP001_SQ010_SH0020")
    args = cli.parse_args()
    try:
        print("Created", add_shot(args.id))
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"STOP: {exc}")
