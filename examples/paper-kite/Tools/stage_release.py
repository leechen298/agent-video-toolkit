"""List reviewed release files. Pass --to to assemble a new, isolated Finished tree."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
from check import ROOT, build_locks, digest, inspect, local, read, require


def select(folder):
    _, _, _, caches = inspect()
    require(folder + "/Cache" in caches, "select a registered Processing version")
    unit, _, version = folder.rsplit("/", 2)
    manifest = read(folder + "/manifest.json")
    require(read(folder + "/tools.json") and read(folder + "/Build/recipe.json").get("state") != "planning",
            "finish the production method first")
    require(manifest["children"] if read(unit + "/Studio/status.json")["kind"] != "shot"
            else read(folder + "/assets.json"), "pin the release inputs first")
    record = folder + "/Reports/release.json"
    report_sha = digest(record)
    report = read(record)
    require(digest(record) == report_sha, "report changed during review")
    demo = read("Studio/project.json").get("example") is True and report["review"] == "example"
    require(demo or (report["review"] == "approved" and report["approval_ref"].strip()),
            "record creative approval first")
    locks = build_locks(folder)
    require(locks == report["locks"], "reviewed inputs differ from the current draft")
    outputs = report.get("outputs", {})
    require(isinstance(outputs, dict) and (demo or manifest["output"] in outputs),
            "record the approved primary output and digest")
    for name, expected in outputs.items():
        require(name.startswith("Output/") and digest(folder + "/" + name) == expected,
                f"unverified delivery: {name}")
    return unit + "/Finished/" + version, {**locks, **outputs, "report.json": report_sha}


def stage(folder, target, release, files):
    destination = target.expanduser().absolute()
    require(not os.path.lexists(destination), "destination already exists")
    destination = destination.parent.resolve(strict=True) / destination.name
    for parent in destination.parents:
        require(not parent.samefile(ROOT), "stage outside the working project")
        require(not (os.path.lexists(parent / "scripts/avt_cli.py")
                     or (os.path.lexists(parent / "avt") and os.path.lexists(parent / "catalog"))
                     or (os.path.lexists(parent / "schemas/categories.json")
                         and os.path.lexists(parent / "templates/new_project.py"))),
                "stage outside the toolkit")
    destination.mkdir()  # Never overwrite a previous staging run.
    pending = destination / "pending"
    (pending / "Output").mkdir(parents=True)
    for name, expected in files.items():
        source = "Reports/release.json" if name == "report.json" else name
        path = pending / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with local(folder + "/" + source).open("rb") as src, path.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        with path.open("rb") as copy:
            require(hashlib.file_digest(copy, "sha256").hexdigest() == expected, f"copy differs: {name}")
    final = destination / release
    final.parent.mkdir(parents=True)
    pending.rename(final)
    return final


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("draft", help="Project-relative Processing version")
    cli.add_argument("--to", type=Path, help="Fresh staging root outside this project")
    args = cli.parse_args()
    folder = args.draft.rstrip("/")
    release, files = select(folder)
    print(json.dumps({"draft": folder, "release": release, "files": list(files)}, indent=2, ensure_ascii=False))
    if args.to:
        print("Staged for verification:", stage(folder, args.to, release, files))
        print("Supply pinned materials, tools and child releases separately. The source is unchanged.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        sys.exit(f"Staging stopped: {exc}")
