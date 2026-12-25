"""Preview one reviewed shot. --to creates a new rehearsal copy outside the project."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True
if __name__ == "__main__" and not sys.flags.safe_path:
    sys.path.pop(0)

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
from types import SimpleNamespace

here = Path(__file__).absolute()
scripts = (here, here.with_name("verify_release.py"))
if here.parent.is_symlink() or any(p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1 for p in scripts):
    sys.exit("Staging stopped: expected regular verification scripts")
verification = SimpleNamespace(**run_path(str(scripts[1])))
checks = verification.checks
require = checks.require


def select(folder, *, inputs_only=False, expected_report=None):
    """Return a destination-to-source plan. No file is selected by a wildcard."""
    finished = "/Finished/" in folder
    phase = "Finished" if finished else "Processing"
    unit, version = verification.shot_path(folder, phase)
    parent = folder.rsplit("/", 2)[0]
    if finished:
        # A retained release must stand on its own, even with no working indexes.
        record = folder + "/report.json"
    else:
        require(not inputs_only, "--inputs-only requires a Finished version")
        checks.inspect()
        require(any(row["id"] == unit and row["kind"] == "shot" and row["path"] == parent
                    for row in checks.read("Studio/project.json")["units"])
                and version in checks.read(parent + "/Studio/status.json")["Processing"],
                "choose a registered Processing version")
        record = folder + "/Reports/release.json"
    report_sha = checks.digest(record)
    require(expected_report is None or report_sha == expected_report, "approval report digest differs")
    report = checks.read(record)
    manifest, assets, tools, recipe = checks.load_version(folder)
    require(recipe["state"] == "ready" and assets and tools and manifest["output"],
            "complete the recipe, inputs and primary output before staging")
    checks.validate_report(folder, report, require_output=not inputs_only)
    if finished:
        # Scope this check to the selected release, never to unrelated project files.
        expected = {*report["locks"], *report["outputs"], "report.json"}
        verification.exact_tree(checks.local(folder), expected, report["outputs"] if inputs_only else ())
    require(checks.digest(record) == report_sha, "approval report changed while reading")
    release = parent + "/Finished/" + version
    plan = {name: (name, sha) for name, sha in verification.pinned_files(assets, tools).items()}
    selected = report["locks"] if inputs_only else report["locks"] | report["outputs"]
    for name, sha in selected.items():
        plan[f"{release}/{name}"] = (f"{folder}/{name}", sha)
    plan[release + "/report.json"] = (record, report_sha)
    for src, _ in plan.values():
        path = checks.local(src)
        require(path.is_file() and path.stat().st_nlink == 1, f"expected independent file: {src}")
    summary = {"mode": "inputs" if inputs_only else "complete"} if finished else {"draft": folder}
    return {**summary, "release": release, "report_sha256": report_sha,
            "outputs": report["outputs"], "files": sorted(plan)}, plan


def destination(target):
    """Require an existing, unlinked parent and a new external directory."""
    path = Path(target)
    if not path.is_absolute() and path.parts[:1] == ("..",):
        path = Path.cwd().parent.joinpath(*path.parts[1:])
    require(path.name.strip() and ".." not in path.parts, "unsafe destination")
    require(all(c.isprintable() for c in target), "invalid destination characters")
    if sys.platform != "win32":
        require("\\" not in target and ":" not in target, "invalid destination characters")
    path = path.absolute()
    # macOS exposes its system temporary directories through these aliases.
    if sys.platform == "darwin" and path.parts[1] in ("var", "tmp"):
        alias = Path("/", path.parts[1])
        if alias.resolve() == Path("/private") / alias.name:
            path = alias.resolve().joinpath(*path.parts[2:])
    require(not path.is_symlink() and not path.exists(), "destination already exists")
    for parent in path.parents:
        require(parent.is_dir() and not parent.is_symlink() and not getattr(parent.lstat(), "st_reparse_tag", 0),
                "destination needs a plain existing parent")
        require(not parent.samefile(checks.ROOT), "stage outside the working project")
        require(not (os.path.lexists(parent / "scripts/avt_cli.py")
                     or (os.path.lexists(parent / "avt") and os.path.lexists(parent / "catalog"))
                     or (os.path.lexists(parent / "schemas/categories.json")
                         and os.path.lexists(parent / "templates/new_project.py"))),
                "stage outside the toolkit")
    return path


def stage(target, plan):
    """Create each file exclusively, verify its bytes and write the report last."""
    with ExitStack() as rollback:
        target.mkdir(mode=0o700)
        rollback.callback(target.rmdir)
        made = {target}
        for name, (source, expected) in plan.items():
            src = checks.local(source)
            out = target / name
            parent = target
            for component in Path(name).parts[:-1]:
                parent /= component
                if parent not in made:
                    parent.mkdir()
                    rollback.callback(parent.rmdir)
                    made.add(parent)
                require(not parent.is_symlink() and parent.is_dir(), f"invalid output directory: {name}")
            require(src.is_file() and src.stat().st_nlink == 1, f"invalid source file: {source}")
            with src.open("rb") as reader, out.open("xb") as writer:
                rollback.callback(out.unlink)
                shutil.copyfileobj(reader, writer, 1024 * 1024)
            with out.open("rb") as copy:
                require(hashlib.file_digest(copy, "sha256").hexdigest() == expected, f"copy differs: {name}")
        verification.exact_tree(target, plan)
        rollback.pop_all()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("version", help="Project-relative Processing or Finished version")
    parser.add_argument("--to", help="Fresh staging root outside this project")
    parser.add_argument("--inputs-only", action="store_true", help="For Finished only, omit all reviewed outputs")
    parser.add_argument("--report-sha256", help="Trusted approval report digest kept outside this project")
    parser.add_argument("--json", action="store_true", help="Write one JSON object, including when staging")
    args = parser.parse_args()
    report, plan = select(args.version.rstrip("/"), inputs_only=args.inputs_only,
                          expected_report=args.report_sha256)
    if args.to is not None:
        stage(destination(args.to), plan)
    report.update(ok=True, staged=args.to is not None)
    print(json.dumps(report, ensure_ascii=False, indent=None if args.json else 2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        sys.exit(f"Staging stopped: {exc}")
