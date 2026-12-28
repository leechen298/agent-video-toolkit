"""Inspect a series without changing it. Reports never authorize deletion or release."""
from __future__ import annotations

import sys

# Never import a pinned tool that happens to have a standard library module name.
if __name__ == "__main__" and not sys.flags.safe_path:
    sys.path.pop(0)

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("season", "episode", "sequence", "shot")
STAGES = ("Processing", "Finished")
PARTS = (r"S[0-9]{2,}", r"EP[0-9]{3,}", r"SQ[0-9]{3,}", r"SH[0-9]{4,}")
PIN = ("version", "path", "sha256", "depends_on")
MARKERS = {".gitkeep", ".DS_Store"}
WARNING = ("Read only. No approval inferred. Declared references cannot establish deletion safety. Check active edits, "
           "embedded references, backups, rebuildability and authorization separately.")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def fields(row, keys, label, *, exact=True):
    require(isinstance(row, dict) and set(keys) <= row.keys() and
            (not exact or set(row) == set(keys)), f"check fields in {label}")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def invalid_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def relative(name):
    if isinstance(name, Path):
        name = name.as_posix()
    require(text(name) and not re.search(r"[\\:\x00-\x1f\x7f]", name)
            and all(x not in ("", ".", "..") for x in name.split("/")), "unsafe project path")
    return name


def local(name):
    """Reject links and special files, including intermediate path components."""
    path = ROOT
    for part in relative(name).split("/"):
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue  # A caller may be checking a planned or missing output.
        require(stat.S_ISDIR(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
                f"linked or special file requires review: {name}")
    return path


def regular(name):
    path = local(name)
    require(path.is_file(), f"missing file: {name}")
    return path


def read(name):
    return json.loads(regular(name).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def stamp(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@lru_cache(maxsize=2048)
def _hash(path, before):
    # An input used in many shots should only be streamed once per file revision.
    with path.open("rb") as stream:
        value = hashlib.file_digest(stream, "sha256").hexdigest()
    require(stamp(path) == before, "file changed while hashing")
    return value


def digest(name):
    path = regular(name)
    return _hash(path, stamp(path))


def entries(name):
    path = local(name)
    require(path.is_dir(), f"missing directory: {name}")
    for child in sorted(path.iterdir()):
        item = local(child.relative_to(ROOT))
        if item.name not in MARKERS:
            yield item
        else:
            require(item.is_file(), f"invalid marker in {name}")


def files(name, *, build=False):
    for item in entries(name):
        key = item.relative_to(ROOT).as_posix()
        if item.is_dir():
            if build:
                require(item.name not in {"Cache", "Experiments", "Logs", "Previews", "Reports",
                                         "Output", "__pycache__", *STAGES}, f"non-build directory: {key}")
            yield from files(key, build=build)
        else:
            yield key


def build_locks(folder):
    """Include editable files and all other effective Build inputs, never trial outputs."""
    folder = relative(folder)
    locks = {key: digest(f"{folder}/{key}") for key in ("manifest.json", "assets.json", "tools.json")}
    for item in files(folder + "/Build", build=True):
        locks[item.removeprefix(folder + "/")] = digest(item)
    require("Build/recipe.json" in locks, f"missing recipe: {folder}")
    return locks


def key_id(key):
    require(text(key) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", key), "invalid ID")
    return key


def number(name, pattern):
    return text(name) and re.fullmatch(pattern, name) and re.search("[1-9]", name)


def unit_path(key):
    parts = key_id(key).split("_")
    require(1 <= len(parts) <= 4 and all(number(s, p) for s, p in zip(parts, PARTS)),
            f"invalid unit ID: {key}")
    segments = ("Make/", "/", "/Sequences/", "/Shots/")
    return "".join(prefix + s for prefix, s in zip(segments, parts))


def version_id(version):
    require(number(version, r"v[0-9]{3,}"), "invalid version ID")
    return version


def identifiers(values, label):
    require(isinstance(values, list) and len({key_id(k) for k in values}) == len(values),
            f"invalid or repeated ID in {label}")
    return values


def dependencies(rows):
    edges = {key: identifiers(row["depends_on"], key) for key, row in rows.items()}
    for key, deps in edges.items():
        require(set(deps) <= rows.keys(), f"missing asset dependency for {key}")
    try:
        tuple(TopologicalSorter(edges).static_order())
    except CycleError as error:
        raise ValueError(f"asset dependency cycle: {' -> '.join(error.args[1])}") from None
    return edges


def check_assets(rows, *, pins=False):
    require(isinstance(rows, dict), "expected an asset map")
    seen = set()
    for key, row in rows.items():
        key_id(key)
        fields(row, PIN, key, exact=pins)
        path = relative(row["path"])
        require(path.startswith("Materials/") and path.count("/") >= 3 and text(row["version"]),
                f"expected a versioned Materials input: {key}")
        # Case and Unicode spelling can vary while addressing the same file.
        info = regular(path).stat()
        identity = info.st_dev, info.st_ino
        require(identity not in seen, f"duplicate asset path: {path}")
        seen.add(identity)
        require(digest(path) == row["sha256"], f"changed asset: {key}")
        if pins:
            continue
        require(row["kind"] in ("original", "derived") and
                (row["kind"] == "derived") == bool(row["depends_on"]), f"invalid inputs: {key}")
        require(type(row["bytes"]) is int and row["bytes"] == info.st_size,
                f"changed asset size: {key}")
        for field in ("source", "rights"):
            fields(row[field], ("status", "note"), field)
            require(row[field]["status"] == "reviewed" and text(row[field]["note"]),
                    f"review {field} for {key}")
    return dependencies(rows)


def check_tools(rows):
    require(isinstance(rows, dict), "expected a tool map")
    for key, tool in rows.items():
        fields(tool, ("id", "version", "path", "sha256", "helpers", "environment", "command"), key)
        require(key_id(key) == tool["id"] and text(tool["version"]) and text(tool["command"])
                and isinstance(tool["environment"], dict) and tool["environment"]
                and isinstance(tool["helpers"], dict), f"invalid tool: {key}")
        path = relative(tool["path"])
        require(path.startswith("Tools/") and digest(path) == tool["sha256"], f"changed tool: {key}")
        for helper, expected in tool["helpers"].items():
            require(relative(helper).startswith("Tools/") and digest(helper) == expected,
                    f"changed helper: {helper}")


def output_path(name):
    require(relative(name).startswith("Output/") and name.split("/")[-1] not in MARKERS,
            "expected a relative Output file")
    return name


def validate_report(folder, report, require_output=True):
    """Check recorded approval and the complete lock set. Never grant approval."""
    folder = relative(folder)
    fields(report, ("review", "approval_ref", "locks", "outputs"), "release report")
    require(report["review"] == "approved" and text(report["approval_ref"]),
            f"missing approval reference in {folder}")
    require(build_locks(folder) == report["locks"], f"changed manifests or Build files in {folder}")
    expected = report["outputs"]
    primary = output_path(read(folder + "/manifest.json")["output"])
    require(isinstance(expected, dict) and primary in expected, f"missing primary output in {folder}")
    for name, value in expected.items():
        path = f"{folder}/{output_path(name)}"
        require(text(value) and re.fullmatch("[a-f0-9]{64}", value), f"invalid output digest: {name}")
        if local(path).exists() or require_output:
            require(digest(path) == value, f"changed output: {name}")
    if "/Finished/" in folder and local(folder + "/Output").exists():
        present = {p.removeprefix(folder + "/") for p in files(folder + "/Output")}
        require(present <= expected.keys(), f"unexpected output in {folder}")


def load_version(folder):
    """Read and verify one version using only its frozen inputs, even in an isolated stage."""
    folder = relative(folder)
    data, assets, tools, recipe = (read(f"{folder}/{key}.json")
                                   for key in ("manifest", "assets", "tools", "Build/recipe"))
    fields(data, ("unit", "version", "frames", "fps", "size", "children", "output"), "manifest")
    base, stage, version = folder.rsplit("/", 2)
    require(stage in STAGES and unit_path(data["unit"]) == base and data["unit"].count("_") == 3
            and version_id(version) == data["version"] and data["children"] == [],
            f"shot identity mismatch: {folder}")
    fields(recipe, ("state", "decision", "steps", "acceptance"), "recipe", exact=False)
    ready = recipe["state"] == "ready"
    require(ready or (stage == "Processing" and recipe["state"] == "planning"),
            f"invalid recipe state in {folder}")
    require(isinstance(recipe["decision"], str) and (not ready or text(recipe["decision"])),
            f"missing recipe decision in {folder}")
    for key in ("steps", "acceptance"):
        values = recipe[key]
        require(isinstance(values, list) and all(map(text, values)) and (values or not ready),
                f"check recipe {key} in {folder}")
    require(type(data["frames"]) is int and data["frames"] >= int(ready), f"invalid frames: {folder}")
    for key in ("fps", "size"):
        pair = data[key]
        require((pair is None and not ready) or (isinstance(pair, list) and len(pair) == 2
                and all(type(n) is int and n > 0 for n in pair)), f"invalid {key}: {folder}")
    if ready or data["output"] is not None:
        output = local(f"{folder}/{output_path(data['output'])}")
        require(not output.exists() or output.is_file(), f"expected an output file: {folder}")
    require(not ready or (assets and tools), f"ready version requires materials and tools: {folder}")
    check_assets(assets, pins=True)
    check_tools(tools)
    if stage == "Finished":
        names = {p.name for p in entries(folder)}
        require(names <= {"manifest.json", "assets.json", "tools.json", "Build", "Output", "report.json"},
                f"unexpected release content in {folder}")
        validate_report(folder, read(folder + "/report.json"), require_output=False)
    return data, assets, tools, recipe


def layout():
    """Check only managed boundaries. Editing and delivery payloads are opaque."""
    project = read("Studio/project.json")
    records = project["units"]
    require(isinstance(records, list) and records, "missing project units")
    units, children = {}, defaultdict(set)
    for row in records:
        key = row["id"]
        path = unit_path(key)
        kind = KINDS[key.count("_")]
        require(key not in units and row["path"] == path and row["kind"] == kind,
                f"duplicate or misplaced {kind}: {key}")
        parent, name = path.rsplit("/", 1)
        children[parent].add(name)
        children[path].add("Studio")
        if kind == "episode":
            children[path].update(("Sequences", "Editing", "Delivery"))
            children.setdefault(path + "/Sequences", set())
        if kind == "sequence":
            children[path].add("Shots")
            children.setdefault(path + "/Shots", set())
        state = read(path + "/Studio/status.json")
        require(state["id"] == key and state["kind"] == kind, f"wrong status: {key}")
        for item in entries(path + "/Studio"):
            require(not item.is_dir() or (item.name not in STAGES
                    and not re.fullmatch("v[0-9]+", item.name)),
                    f"misplaced stage or version in {path}/Studio")
        units[key] = state
        if kind != "shot":
            require(not (set(STAGES) | {"selected"}) & state.keys(), f"only shots have versions: {key}")
            continue
        for stage in STAGES:
            values = identifiers(state[stage], stage)
            versions = {version_id(v) for v in values}
            folder = f"{path}/{stage}"
            if versions or local(folder).exists():
                children[path].add(stage)
                children[folder] = versions
        require(state["selected"] is None or state["selected"] in state["Finished"],
                f"unknown selected release: {key}")
    for key in units:
        require("_" not in key or key.rsplit("_", 1)[0] in units, f"missing parent: {key}")
    for folder, expected in children.items():
        items = list(entries(folder))
        require({p.name for p in items if p.is_dir()} == expected and
                (folder.split("/")[-1] not in STAGES or len(items) == len(expected)),
                f"unregistered or missing unit, stage or version under {folder}")
    return units


def timeline(units):
    root = read("Studio/timeline.json")
    selected = identifiers(root["episodes"], "episode order")
    episodes = {k for k, state in units.items() if state["kind"] == "episode"}
    require(set(selected) <= episodes, "unknown episode in Studio/timeline.json")
    for episode in sorted(episodes):
        path = unit_path(episode) + "/Editing"
        cut = read(path + "/timeline.json")
        tracks = cut["tracks"]
        require(isinstance(tracks, list), f"invalid tracks: {episode}")
        identifiers([t["id"] for t in tracks], "track IDs")
        used = set()
        for track in tracks:
            clips = track["clips"]
            require(isinstance(clips, list), f"invalid clips: {episode}")
            for clip in clips:
                unit, version = key_id(clip["unit"]), version_id(clip["version"])
                require(unit.startswith(episode + "_") and unit in units
                        and units[unit]["kind"] == "shot" and version in units[unit]["Finished"],
                        f"expected a Finished shot in {episode}: {unit}.{version}")
                used.add(f"{unit}.Finished.{version}")
        yield episode, path, used, cut == {"tracks": []}


def register(nodes, name, kind, deps):
    require(name not in nodes, f"ID collision: {name}")
    note = {"status": "reviewed", "note": "Declared references only. No publication approval."}
    nodes[name] = dict(id=name, kind=kind, depends_on=sorted(deps), source=note, rights=note)


def registry():
    items = read("Studio/assets.json")
    require(isinstance(items, list), "expected an asset list")
    assets = {key_id(row["id"]): row for row in items}
    require(len(assets) == len(items), "duplicate asset ID")
    check_assets(assets)
    tools = read("Studio/tools.json")
    check_tools(tools)
    nodes = {}
    keep = ("id", "path", "kind", "sha256", "bytes", "source", "rights", "depends_on", "public_id")
    for key, row in assets.items():
        require(type(row.get("rebuildable", False)) is bool, f"invalid rebuildable field: {key}")
        if "public_id" in row:
            require(text(row["public_id"]) and re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", row["public_id"]),
                    f"invalid public ID: {key}")
        nodes[key] = {field: row[field] for field in keep if field in row}
    holds = sorted(identifiers(read("Archive/holds.json"), "archive holds"))
    require(set(holds) <= assets.keys(), "unknown archive hold")
    fixed = [k for k, row in assets.items()
             if row["kind"] == "derived" and row.get("rebuildable") is not True]
    require({"Archive.holds", "Archive.nonrebuildable", "Archive.pending-edits"}.isdisjoint(assets),
            "reserved archive ID")
    return assets, tools, nodes, holds, fixed


def match_pins(folder, pins, programs, assets, tools):
    for key, pin in pins.items():
        require(key in assets and pin == {f: assets[key][f] for f in PIN},
                f"asset pin mismatch: {key} in {folder}")
    for key, tool in programs.items():
        # JSON booleans and integers must stay distinct inside environment records.
        require(key in tools and json.dumps(tools[key], sort_keys=True) == json.dumps(tool, sort_keys=True),
                f"tool pin mismatch: {key} in {folder}")


def check_edit(folder, empty_cut, assets, tools):
    """Check declared edit inputs. Opaque editor projects still need human review."""
    record = folder + "/inventory.json"
    inventory = read(record) if local(record).exists() else {}
    require(isinstance(inventory, dict), f"invalid editing inventory: {folder}")
    unresolved = inventory.get("unresolved", [])
    require(isinstance(unresolved, list) and all(map(text, unresolved)),
            f"list unresolved references as text in {record}")
    present = local(folder + "/assets.json").exists()
    pins = read(folder + "/assets.json") if present else {}
    programs = read(folder + "/tools.json") if local(folder + "/tools.json").exists() else {}
    check_assets(pins, pins=True)
    check_tools(programs)
    match_pins(folder, pins, programs, assets, tools)

    locks = {}
    for item in entries(folder):
        if item.name == "inventory.json" or (item.name == "Cache" and item.is_dir()):
            continue
        if item.name in ("AGENTS.md", "README.md") and item.is_file() and not item.stat().st_size:
            continue
        name = item.relative_to(ROOT).as_posix()
        for path in files(name) if item.is_dir() else (name,):
            locks[path.removeprefix(folder + "/")] = digest(path)
    proposal = dict(state="reviewed", files=locks, unresolved=unresolved)
    blank = empty_cut and set(locks) == {"timeline.json"} and inventory == {"state": "unstarted"}
    reviewed = present and not unresolved and inventory == proposal
    return pins, proposal, blank or reviewed


def check_version(folder, assets, tools, incomplete, *, relock=False, require_outputs=False):
    manifest, pins, programs, recipe = load_version(folder)
    match_pins(folder, pins, programs, assets, tools)
    if "/Processing/" in folder:
        for child in entries(folder):
            require(child.name not in STAGES and not re.fullmatch("v[0-9]+", child.name),
                    f"nested version or stage in {folder}")
        build_locks(folder)
        report = folder + "/Reports/release.json"
        # A new review may need new hashes. This exception never applies when
        # inspecting, staging, exporting or checking a previously released version.
        if local(report).exists() and not relock:
            require(recipe["state"] == "ready", f"planning cannot have a release report: {folder}")
            validate_report(folder, read(report))
        if recipe["state"] == "planning":
            incomplete.append(f"planning: {folder}")
        elif not local(folder + "/" + manifest["output"]).is_file():
            incomplete.append(f"output pending: {folder}")
    else:
        for name in read(folder + "/report.json")["outputs"]:
            if not local(folder + "/" + name).exists():
                require(not require_outputs, f"missing registered Finished output: {folder}/{name}")
                incomplete.append(f"output to restore: {folder}/{name}")
    return pins, recipe["state"]


def cache_sizes(caches):
    rows = []
    for name in sorted(caches):
        count = size = 0
        if local(name).exists():
            for path in files(name):
                count += 1
                size += local(path).stat().st_size
        rows.append(dict(path=name, files=count, logical_bytes=size))
    return dict(caches=rows, logical_bytes=sum(row["logical_bytes"] for row in rows), warning=WARNING)


def inspect(*, locks=None, edit_locks=None, ledger=False, cache_report=False, require_outputs=False):
    require(sum((locks is not None, edit_locks is not None, ledger, cache_report, require_outputs)) <= 1,
            "choose one inventory mode")
    if locks is not None:
        locks = relative(locks.rstrip("/"))
    units = layout()
    assets, tools, nodes, holds, fixed = registry()
    versions = {stage: [] for stage in STAGES}
    ready, caches, incomplete = set(), [], []
    for key, state in sorted(units.items()):
        if state["kind"] != "shot":
            continue
        if not any(state[stage] for stage in STAGES):
            incomplete.append(f"no version: {key}")
        for stage in STAGES:
            for version in sorted(state[stage]):
                name = f"{key}.{stage}.{version}"
                folder = f"{unit_path(key)}/{stage}/{version}"
                relock = stage == "Processing" and folder == locks and version not in state["Finished"]
                pins, phase = check_version(folder, assets, tools, incomplete, relock=relock,
                                            require_outputs=require_outputs)
                versions[stage].append(name)
                register(nodes, name, "shot", pins)
                if stage == "Processing":
                    caches.append(folder + "/Cache")
                    if phase == "ready":
                        ready.add(folder)
                elif version in state["Processing"]:
                    draft = f"{unit_path(key)}/Processing/{version}/Reports/release.json"
                    require(read(draft) == read(folder + "/report.json"),
                            f"draft and release reports differ: {name}")
    pending_edits, preview = [], None
    for episode, path, refs, empty_cut in timeline(units):
        caches.append(path + "/Cache")
        pins, proposal, reviewed = check_edit(path, empty_cut, assets, tools)
        refs.update(pins)
        if refs:
            register(nodes, episode + ".Editing", "delivery", refs)
        if not reviewed:
            pending_edits.append(episode)
        if episode == edit_locks:
            require("assets.json" in proposal["files"], f"Declare inputs in {path}/assets.json, even if empty.")
            preview = proposal
    if edit_locks is not None:
        require(preview is not None, "choose a registered episode ID, for example S01_EP001")
        return preview
    if locks is not None:
        require(locks in ready, "choose a registered, ready Processing version")
        return {"locks": build_locks(locks)}
    if cache_report:
        return cache_sizes(caches)
    users = {key: [] for key in nodes}
    for user, row in sorted(nodes.items()):
        for dep in row["depends_on"]:
            users[dep].append(user)
    protected = {k for k, row in assets.items() if users[k] or row["kind"] == "original"}
    protected.update(holds)
    protected.update(fixed)
    if pending_edits:
        # An unreviewed edit anywhere can use shared materials. A hold is not
        # a declared edit consumer, so keep it out of the project's users list.
        candidates = assets.keys() - protected
        if ledger and candidates:
            register(nodes, "Archive.pending-edits", "delivery", candidates)
        protected.update(candidates)
    if ledger:
        require(assets, "register materials before exporting a ledger")
        # A hold is protection, not a shot consumer. Represent it in the ledger
        # as a dependency since the generic ledger has no dedicated hold field.
        if holds:
            register(nodes, "Archive.holds", "delivery", holds)
        if fixed:
            register(nodes, "Archive.nonrebuildable", "delivery", fixed)
        # Empty plans have no input edges. Never discard a declared dependency or hold.
        rows = [row for key, row in sorted(nodes.items()) if key in assets or row["depends_on"]]
        return dict(version=1, root=".", assets=rows)

    groups = defaultdict(list)
    for key, row in sorted(assets.items()):
        groups[row["sha256"], row["bytes"]].append(key)
    duplicates = [dict(sha256=h, bytes=n, ids=ids) for (h, n), ids in groups.items() if len(ids) > 1]
    indirect = {dep for k in protected for dep in assets[k]["depends_on"]}
    counts = Counter(state["kind"] for state in units.values())
    return dict(ok=True, units={k: counts[k] for k in KINDS}, versions=versions, users=users,
                holds=holds, protected=sorted(protected), indirect=sorted(indirect),
                review_candidates=sorted(assets.keys() - protected), duplicate_content=duplicates,
                incomplete=incomplete, pending_edits=pending_edits, warning=WARNING)


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--json", action="store_true", help="Print inventory or failure as JSON")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--require-outputs", action="store_true",
                      help="Fail on any missing registered Finished output, including alternatives")
    mode.add_argument("--cache-report", action="store_true", help="Count draft and editing caches")
    mode.add_argument("--ledger", action="store_true", help="Print an AVT ledger for the project root")
    mode.add_argument("--locks", metavar="DRAFT", help="Print ready draft input hashes for review")
    mode.add_argument("--edit-locks", metavar="EPISODE", help="Preview edit inventory for human review")
    args = cli.parse_args()
    try:
        script = Path(__file__).absolute()
        require(not any(p.is_symlink() for p in (script, script.parent, script.parent.parent))
                and script.stat().st_nlink == 1, "expected a regular checker in the project Tools directory")
        result = inspect(locks=args.locks, edit_locks=args.edit_locks, ledger=args.ledger,
                         cache_report=args.cache_report, require_outputs=args.require_outputs)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        reason = f"STOP. Inventory incomplete: {exc}"
        if args.json:
            print(json.dumps(dict(ok=False, error=reason)))
        else:
            print(reason, file=sys.stderr)
        return 1
    if args.edit_locks is not None and not args.json:
        print("Read-only preview. Check declared inputs, embedded links and unresolved references before saving.",
              file=sys.stderr)
    if args.json or args.ledger or args.cache_report or args.locks is not None or args.edit_locks is not None:
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        return 0
    print("Inventory OK. No files changed.")
    print(" ".join(f"{k}={n}" for k, n in result["units"].items()))
    for key, users in sorted(result["users"].items()):
        print(f"{key} -> {', '.join(users) or 'no declared consumers'}")
    for field in ("holds", "protected", "indirect", "review_candidates", "duplicate_content",
                  "incomplete", "pending_edits"):
        print(f"{field}: {json.dumps(result[field], ensure_ascii=False)}")
    if result["pending_edits"]:
        print("Shared material candidates withheld. Review each pending Editing inventory and unresolved links.")
    print(WARNING)
    return 0


if __name__ == "__main__":
    sys.exit(main())
