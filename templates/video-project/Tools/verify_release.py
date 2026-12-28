"""Check one isolated rehearsal copy. Never render, install, activate or modify it."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True
# Pinned tools in this directory must not shadow standard library modules.
if __name__ == "__main__" and not sys.flags.safe_path:
    sys.path.pop(0)

import argparse
import json
from pathlib import Path
import re
from runpy import run_path
from types import SimpleNamespace

# Load only this sibling. Do not search installed packages or a project tool directory.
here = Path(__file__).absolute()
scripts = (here, here.with_name("check.py"))
if here.parent.is_symlink() or any(p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1 for p in scripts):
    sys.exit("Check stopped: expected regular verification scripts")
checks = SimpleNamespace(**run_path(str(scripts[1])))
require = checks.require


def shot_path(folder, phase):
    """Resolve a complete shot identity even when the indexes are unavailable."""
    match = re.fullmatch(
        r"Make/(S[0-9]{2,})/(EP[0-9]{3,})/Sequences/(SQ[0-9]{3,})/Shots/(SH[0-9]{4,})/"
        + phase + r"/(v[0-9]{3,})", folder)
    require(match and all(re.search("[1-9]", s) for s in match.groups()),
            f"expected a project-relative shot {phase} version")
    checks.local(folder)
    *parts, version = match.groups()
    return "_".join(parts), version


def pinned_files(assets, tools):
    """Include the complete locked inputs and the two fixed verifier files."""
    files = {}

    def add(path, sha):
        require(files.setdefault(path, sha) == sha, f"conflicting digests for {path}")

    for pin in assets.values():
        add(pin["path"], pin["sha256"])
    for tool in tools.values():
        add(tool["path"], tool["sha256"])
        for path, sha in tool["helpers"].items():
            add(path, sha)
    for path in ("Tools/check.py", "Tools/verify_release.py"):
        add(path, checks.digest(path))
    return files


def exact_tree(root, files, optional=()):
    """Reject unexpected files, empty directories, links and special files."""
    expected = set(files)
    parents = {p.as_posix() for name in expected for p in Path(name).parents}
    present = set()
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            require(not path.is_symlink(), f"linked file or directory: {name}")
            if path.is_dir():
                require(name in parents, f"unexpected directory: {name}")
                pending.append(path)
            else:
                require(name in expected, f"unexpected file: {name}")
                require(path.is_file() and path.stat().st_nlink == 1, f"expected independent file: {name}")
                present.add(name)
    missing = expected - present
    require(missing <= set(optional), "missing required release files")
    return missing


def verify(folder, inputs_only=False, expected_report=None):
    unit, version = shot_path(folder, "Finished")
    record = folder + "/report.json"
    report_sha = checks.digest(record)
    require(expected_report is None or report_sha == expected_report, "approval report digest differs")
    manifest, assets, tools, recipe = checks.load_version(folder)
    require((manifest["unit"], manifest["version"]) == (unit, version) and recipe["state"] == "ready",
            "the locked shot does not match the requested release")
    report = checks.read(record)
    require(report_sha == checks.digest(record), "approval report changed while reading")
    outputs = report["outputs"]
    files = set(pinned_files(assets, tools))
    files.update(f"{folder}/{name}" for name in (*report["locks"], *outputs, "report.json"))
    optional = {f"{folder}/{name}" for name in outputs} if inputs_only else set()
    # load_version validates every digest, permitting only absent outputs.
    missing = exact_tree(checks.ROOT, files, optional)
    return {"ok": True, "release": folder, "report_sha256": report_sha,
            "mode": "inputs" if inputs_only else "complete", "files_checked": len(files) - len(missing),
            "outputs": outputs, "missing_outputs": sorted(name.removeprefix(folder + "/") for name in missing)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("release", help="Project-relative Finished version in this isolated copy")
    parser.add_argument("--inputs-only", action="store_true", help="Allow missing outputs before rebuilding")
    parser.add_argument("--report-sha256", help="Trusted report digest from the original release preview")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable summary")
    args = parser.parse_args()
    result = verify(args.release.rstrip("/"), args.inputs_only, args.report_sha256)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print("Verified", result["mode"], result["release"])
        print("Report SHA-256", result["report_sha256"])
        for name, sha in result["outputs"].items():
            print("Missing" if name in result["missing_outputs"] else "Verified", name, sha)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        sys.exit(f"Verification stopped: {exc}")
