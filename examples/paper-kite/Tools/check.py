"""Inspect a project without modifying it. Results never authorize deletion."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    mapping = dict(pairs)
    require(len(mapping) == len(pairs), "duplicate JSON key")
    return mapping


def local(name):
    """Accept only ordinary project-relative paths, including each parent."""
    require(isinstance(name, str) and not re.search(r"[\\:\x00-\x1f]", name), f"invalid path {name}")
    p = ROOT
    for part in name.split("/"):
        require(part not in ("", ".", ".."), f"invalid path {name}")
        p /= part
        require(not p.is_symlink(), f"link requires review: {name}")
    return p


def read(name):
    p = local(name)
    require(p.is_file(), f"missing {name}")
    return json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique)


def digest(name):
    p = local(name)
    require(p.is_file(), f"missing {name}")
    sha = hashlib.sha256()
    with p.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def build_locks(folder):
    """Hash portable manifests and every build input, excluding outputs, trials and caches."""
    locks = {k: digest(f"{folder}/{k}") for k in ("manifest.json", "assets.json", "tools.json")}

    def visit(name):
        for entry in sorted(local(f"{folder}/{name}").iterdir()):
            rel = f"{name}/{entry.name}"
            require(not entry.is_symlink(), f"linked build input: {rel}")
            if entry.is_dir():
                visit(rel)
            elif entry.name not in (".DS_Store", ".gitkeep"):
                locks[rel] = digest(f"{folder}/{rel}")
    visit("Build")
    return locks


def load_version(folder):
    """A release can be read independently of global indexes or unfinished work."""
    manifest = read(f"{folder}/manifest.json")
    assets = read(f"{folder}/assets.json")
    tools = read(f"{folder}/tools.json")
    recipe = read(f"{folder}/Build/recipe.json")
    require(isinstance(assets, dict) and isinstance(tools, dict), f"invalid locks in {folder}")
    for key, pin in assets.items():
        path = pin["path"]
        require(path.startswith("Materials/") and digest(path) == pin["sha256"],
                f"changed asset {key} for {folder}")
    if tools:
        require(tools["path"].startswith("Tools/") and digest(tools["path"]) == tools["sha256"],
                f"changed build tool for {folder}")
        for path, pin in tools.get("helpers", {}).items():
            require(path.startswith("Tools/") and digest(path) == pin, f"changed helper: {path}")
    if "/Finished/" in folder:
        report = read(f"{folder}/report.json")
        require(tools and report["review"] in ("example", "approved"), f"unreviewed {folder}")
        require(build_locks(folder) == report["locks"], f"changed manifests or Build files in {folder}")
    return manifest, assets, tools, recipe


def key_id(key):
    require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", key), f"invalid ID {key}")
    return key


def inspect():
    project = read("Studio/project.json")
    assets = read("Studio/assets.json")
    programs = read("Studio/tools.json")
    holds = read("Archive/holds.json")
    require(isinstance(assets, list) and isinstance(programs, dict) and isinstance(holds, list),
            "invalid global registers")
    nodes = {}
    paths = set()
    for asset in assets:
        key = key_id(asset["id"])
        path = asset["path"]
        require(key not in nodes and path not in paths, f"duplicate asset ID or path: {key}")
        require(path.startswith("Materials/") and digest(path) == asset["sha256"]
                and local(path).stat().st_size == asset["bytes"], f"changed material {key}")
        for field in ("source", "rights"):
            require(asset[field]["status"] == "reviewed" and asset[field]["note"].strip(),
                    f"review {key} {field}")
        require(asset["kind"] in ("original", "derived") and isinstance(asset["depends_on"], list)
                and (asset["kind"] == "derived") == bool(asset["depends_on"]), f"invalid inputs: {key}")
        paths.add(path)
        nodes[key] = asset
    require(all(k in nodes for k in holds), "unknown archive hold")
    for key, row in nodes.items():
        deps = row["depends_on"]
        require(len(deps) == len(set(deps)) and all(dep in nodes for dep in deps),
                f"unknown or repeated material dependency: {key}")
    locations = {}
    expected = set()
    editions = {}
    for unit in project["units"]:
        key = key_id(unit["id"])
        path = unit["path"]
        require(path.startswith("Make/") and key not in locations and path not in locations.values(),
                f"invalid or duplicate unit: {key}")
        locations[key] = path
        status = read(f"{path}/Studio/status.json")
        require(status["id"] == key and status["kind"] in ("shot", "segment", "sequence"),
                f"invalid unit status: {key}")
        seen = set()
        for stage in ("Processing", "Finished"):
            versions = status[stage]
            require(isinstance(versions, list), f"invalid versions for {key}")
            area = local(f"{path}/{stage}")
            if area.exists():
                require(area.is_dir() and {v.name for v in area.iterdir() if v.is_dir()} == set(versions),
                        f"unregistered or missing version in {path}/{stage}")
            for version in versions:
                require(re.fullmatch(r"v[0-9]{3,}", version) and version not in seen,
                        f"invalid or duplicate version: {key} {version}")
                seen.add(version)
                folder = f"{path}/{stage}/{version}"
                expected.add(folder + "/manifest.json")
                manifest, pins, tools, recipe = load_version(folder)
                require(manifest["unit"] == key and manifest["version"] == version,
                        f"incorrect unit or version in {folder}")
                if stage == "Finished" and project.get("example") is not True:
                    report = read(f"{folder}/report.json")
                    require(report["review"] == "approved" and report["approval_ref"].strip(),
                            f"record real approval in {folder}")
                for asset, lock in pins.items():
                    require(asset in nodes and all(nodes[asset][f] == lock[f] for f in ("path", "sha256")),
                            f"material lock mismatch: {asset} in {folder}")
                if tools:
                    require(programs.get(tools["id"]) == tools, f"tool lock mismatch in {folder}")
                require(tools or (stage == "Processing" and recipe.get("state") == "planning"),
                        f"missing tools in {folder}")
                for field in ("size", "fps"):
                    pair = manifest[field]
                    require(isinstance(pair, list) and len(pair) == 2
                            and all(type(n) is int and n > 0 for n in pair), f"invalid {field} in {folder}")
                require(type(manifest["frames"]) is int and manifest["frames"] >= (1 if tools else 0),
                        f"check frame count in {folder}")
                output = manifest["output"]
                require(output.startswith("Output/"), f"check output in {folder}")
                local(f"{folder}/{output}")
                name = f"{key}.{stage}.{version}"
                editions[name] = (manifest, list(pins), status["kind"], stage)
        selected = status["selected"]
        require(seen and (selected in status["Finished"] if status["Finished"] else selected is None),
                f"check selected release of {key}")
    require(locations, "missing project units")
    # Do not walk frame caches. Only inspect the managed directory structure.
    found, units = set(), set()
    def scan(path):
        for p in path.iterdir():
            require(not p.is_symlink(), f"link requires review: {p.name}")
            if not p.is_dir():
                continue
            if p.name in ("Processing", "Finished"):
                for v in p.iterdir():
                    require(not v.is_symlink(), f"linked version: {v.name}")
                    if v.is_dir():
                        found.add((v / "manifest.json").relative_to(ROOT).as_posix())
            elif p.name == "Studio":
                units.add(path.relative_to(ROOT).as_posix())
            else:
                scan(p)
    scan(local("Make"))
    require(found == expected and units == set(locations.values()), "unregistered or missing unit or version")
    for name, (m, deps, kind, stage) in editions.items():
        children = m["children"]
        require(isinstance(children, list) and not (children and kind == "shot"), f"bad child list: {name}")
        frames = 0
        for ref in children:
            key = f'{ref["unit"]}.Finished.{ref["version"]}'
            require(key in editions, f"{name} needs {key}")
            child = editions[key][0]
            require(child["fps"] == m["fps"] and child["size"] == m["size"], f"format differs: {key}")
            frames += child["frames"]
            if key not in deps:
                deps.append(key)
        require(not children or frames == m["frames"], f"frame count differs: {name}")
        if stage == "Finished":
            require(deps and (kind == "shot" or children), f"no release inputs: {name}")
        note = {"status": "reviewed", "note": "Declared version references only. No publication approval."}
        nodes[name] = dict(id=name, kind="shot" if kind == "shot" else "delivery",
                           depends_on=deps, source=note, rights=note)
    users = {key: [] for key in nodes}
    for name, row in nodes.items():
        for dep in row["depends_on"]:
            require(dep in nodes, f"{name} needs {dep}")
            users[dep].append(name)
    todo = set(nodes)
    while todo:
        ready = {k for k in todo if todo.isdisjoint(nodes[k]["depends_on"])}
        require(ready, "dependency cycle")
        todo -= ready
    caches = [p.removesuffix("manifest.json") + "Cache" for p in sorted(expected) if "/Processing/" in p]
    return nodes, users, holds, caches


def measure(path):
    """Count logical bytes, refusing links and special files. Never follow a cache outside the project."""
    count = size = 0
    for entry in path.iterdir():
        require(not entry.is_symlink(), f"linked cache entry: {entry.name}")
        if entry.is_dir():
            files, length = measure(entry)
            count += files
            size += length
        else:
            require(entry.is_file(), f"special cache entry: {entry.name}")
            if entry.name != ".gitkeep":
                count += 1
                size += entry.stat().st_size
    return count, size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ledger", action="store_true", help="Print an AVT ledger for the project root")
    mode.add_argument("--cache-report", action="store_true", help="Count draft caches without deleting")
    mode.add_argument("--locks", metavar="DRAFT", help="Print draft input hashes for review, without approving")
    args = parser.parse_args()
    nodes, users, holds, caches = inspect()
    if args.locks is not None:
        folder = args.locks.rstrip("/")
        require(folder + "/Cache" in caches, "choose a registered Processing version")
        require(read(folder + "/tools.json"), "choose a build tool before locking a plan")
        print(json.dumps({"locks": build_locks(folder)}, indent=2, ensure_ascii=False))
        return
    if args.cache_report:
        rows = []
        for name in caches:
            path = local(name)
            count, size = measure(path) if path.exists() else (0, 0)
            rows.append(dict(path=name, files=count, logical_bytes=size))
        print(json.dumps(dict(caches=rows, logical_bytes=sum(r["logical_bytes"] for r in rows),
                              warning="Read only. Active writers and rebuildability must be checked separately."),
                         indent=2, ensure_ascii=False))
        return
    if args.ledger:
        require(all(n["kind"] == "original" or n["depends_on"] for n in nodes.values()),
                "register inputs before exporting an empty plan")
        print(json.dumps(dict(version=1, root=".", assets=list(nodes.values())), indent=2, ensure_ascii=False))
        return
    print("Inventory OK. Direct consumers only. No files changed.")
    for key, refs in users.items():
        notes = ", ".join(refs) or "no declared consumers"
        if key in holds:
            notes += " [archive hold]"
        print(f"{key} -> {notes}")
    print("Review embedded references, backups and active work before any cleanup.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        sys.exit(f"STOP — inspect the project before cleanup: {exc}")
