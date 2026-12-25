#!/usr/bin/env python3
"""Read a local asset manifest and inspect only explicitly listed files and dependencies."""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

VERSION = "1.0.0"
LOCAL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
PUBLIC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DIGEST = re.compile(r"[a-f0-9]{64}")
DOCUMENT_LIMIT = 32 * 1024 * 1024


class LedgerError(ValueError):
    """Invalid document or unsafe path."""


def require(condition, reason):
    if not condition:
        raise LedgerError(reason)


def local_parts(name, *, root=False):
    if root and name == ".":
        return ()
    require(isinstance(name, str) and name and not re.search(r"[\\:\x00-\x1f\x7f]", name),
            "Expected a relative slash-separated path")
    parts = name.split("/")
    require(all(p not in ("", ".", "..") for p in parts), "Path escapes or contains an empty component")
    return parts


@contextmanager
def directory(start, parts):
    """Pin each directory by descriptor without resolving symlinks, including parent components."""
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.dup(start) if isinstance(start, int) else os.open(start, flags)
    try:
        for name in parts:
            require(not stat.S_ISLNK(os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode),
                    "Symlink in directory path")
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def regular(parent, parts):
    """Refuse special files before opening and check for a concurrent change."""
    with directory(parent, parts[:-1]) as fd:
        def inspect():
            return os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        before = inspect()
        require(not stat.S_ISLNK(before.st_mode), "Symlink in file path")
        require(stat.S_ISREG(before.st_mode), "Expected a regular file")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(parts[-1], flags, dir_fd=fd), "rb") as stream:
            require(stamp(before) == stamp(os.fstat(stream.fileno())), "File changed before reading")
            yield stream
            require(stamp(before) == stamp(os.fstat(stream.fileno())) == stamp(inspect()),
                    "File changed while reading")


def _unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def load(stream):
    data = stream.read(DOCUMENT_LIMIT + 1)
    require(len(data) <= DOCUMENT_LIMIT, "JSON document exceeds 32 MiB")
    try:
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise LedgerError("Expected UTF-8 JSON") from exc
    require(isinstance(doc, dict) and type(doc.get("version")) is int and doc["version"] == 1,
            "Expected a version 1 object")
    return doc


def location(name):
    path = Path(name).absolute()
    require(len(path.parts) >= 2, "Expected a file path")
    return path.anchor, path.parts[1:-1], path.name


def catalog_ids(name):
    if name is None:
        return None
    if str(name) == "-":
        data = load(sys.stdin.buffer)
    else:
        anchor, parts, base = location(name)
        with directory(anchor, parts) as parent, regular(parent, (base,)) as stream:
            data = load(stream)
    require(isinstance(data.get("items"), list), "Expected an AVT export with an items list")
    ids = set()
    for item in data["items"]:
        require(isinstance(item, dict) and isinstance(item.get("id"), str)
                and PUBLIC_ID.fullmatch(item["id"]), "Invalid public ID")
        require(item["id"] not in ids, "Duplicate public ID")
        ids.add(item["id"])
    return ids


def check_review(record, field, asset):
    obj = record[field]
    statuses = ["pending", "reviewed"] + (["restricted"] if field == "rights" else [])
    require(isinstance(obj, dict) and set(obj) == {"status", "note"}
            and obj["status"] in statuses and isinstance(obj["note"], str) and obj["note"].strip(),
            f"{asset} needs a valid {field} status and note")


def index(doc):
    require(set(doc) == {"version", "root", "assets"}, "Expected only version, root and assets")
    local_parts(doc["root"], root=True)
    require(isinstance(doc["assets"], list) and doc["assets"], "Expected a non-empty assets array")
    by_id, paths = {}, set()
    required = {"id", "kind", "depends_on", "source", "rights"}
    for number, row in enumerate(doc["assets"], 1):
        require(isinstance(row, dict) and required <= row.keys()
                and row.keys() <= required | {"public_id", "path", "bytes", "sha256"},
                f"Entry {number} has missing or unknown fields")
        key, kind, deps = row["id"], row["kind"], row["depends_on"]
        require(isinstance(key, str) and LOCAL_ID.fullmatch(key), f"Invalid ID in entry {number}")
        require(key not in by_id, f"Duplicate ID {key}")
        require(kind in ("original", "derived", "shot", "delivery"), f"Invalid kind for {key}")
        require(isinstance(deps, list) and all(isinstance(d, str) and LOCAL_ID.fullmatch(d) for d in deps)
                and len(set(deps)) == len(deps), f"Invalid or duplicate dependencies for {key}")
        require((not deps) == (kind == "original"), f"Invalid dependency count for {key}")
        for field in ("source", "rights"):
            check_review(row, field, key)
        if "public_id" in row:
            require(isinstance(row["public_id"], str) and PUBLIC_ID.fullmatch(row["public_id"]),
                    f"Invalid public ID for {key}")
        if kind in ("original", "derived") or "path" in row:
            require("path" in row, f"Missing file path for {key}")
            local_parts(row["path"])
            require(row["path"] not in paths, f"Duplicate path at {key}. Refer to the existing asset ID")
            paths.add(row["path"])
        if "bytes" in row or "sha256" in row:
            require("path" in row and type(row.get("bytes")) is int and row["bytes"] >= 0
                    and isinstance(row.get("sha256"), str) and DIGEST.fullmatch(row["sha256"]),
                    f"Expected a file path, bytes and lowercase SHA-256 together for {key}")
        by_id[key] = row
    return dict(sorted(by_id.items()))


def components(edges, users):
    """Iterative strongly connected components, excluding downstream non-cycle nodes."""
    visited, order = set(), []
    for first in edges:
        if first in visited:
            continue
        stack = [(first, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
            elif node not in visited:
                visited.add(node)
                stack.append((node, True))
                stack.extend((dep, False) for dep in edges[node] if dep in edges)
    assigned, cycles = set(), []
    for first in reversed(order):
        if first in assigned:
            continue
        group = []
        stack = [first]
        while stack:
            node = stack.pop()
            if node not in assigned:
                assigned.add(node)
                group.append(node)
                stack.extend(users[node])
        if len(group) > 1 or first in edges[first]:
            cycles.append(sorted(group))
    return sorted(cycles)


def impact_of(key, users):
    require(key in users, "Unknown impact ID")
    distance = {key: 0}
    queue = deque([key])
    while queue:
        current = queue.popleft()
        for consumer in users[current]:
            if consumer not in distance:
                distance[consumer] = distance[current] + 1
                queue.append(consumer)
    return {"id": key, "direct": sorted(i for i, d in distance.items() if d == 1),
            "indirect": sorted(i for i, d in distance.items() if d > 1)}


def measure(root, name):
    digest, length = hashlib.sha256(), 0
    with regular(root, local_parts(name)) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
            length += len(block)
    return length, digest.hexdigest()


def inventory(rows, root, public, impact):
    errors, reviews, files = [], [], []
    users = {key: [] for key in rows}
    edges, groups, links = {}, defaultdict(list), defaultdict(list)
    for key, row in rows.items():
        edges[key] = sorted(row["depends_on"])
        for dependency in edges[key]:
            if dependency in users:
                users[dependency].append(key)
            else:
                errors.append({"id": key, "code": "missing_dependency", "dependency": dependency})
        if "public_id" in row:
            links[row["public_id"]].append(key)
        for field in ("source", "rights"):
            status = row[field]["status"]
            if status != "reviewed":
                reviews.append({"id": key, "code": field + "_" + status})
        if "path" not in row:
            continue
        entry = {"id": key, "path": row["path"], "matches": None}
        files.append(entry)
        try:
            length, digest = measure(root, row["path"])
        except FileNotFoundError:
            errors.append({"id": key, "code": "missing_file"})
            continue
        except (LedgerError, OSError) as exc:
            detail = str(exc) if isinstance(exc, LedgerError) else "Cannot read regular file"
            errors.append({"id": key, "code": "unsafe_or_unreadable", "detail": detail})
            continue
        entry.update(bytes=length, sha256=digest)
        groups[length, digest].append(key)
        if "sha256" not in row:
            reviews.append({"id": key, "code": "baseline_pending"})
        else:
            entry["matches"] = True
            for field in ("bytes", "sha256"):
                if row[field] != entry[field]:
                    errors.append({"id": key, "code": field + "_mismatch", "expected": row[field]})
                    entry["matches"] = False
    cycles = components(edges, users)
    for cycle in cycles:
        errors.append({"code": "cycle", "ids": cycle})
    mappings = []
    for link, local in sorted(links.items()):
        status = "unchecked" if public is None else ("found" if link in public else "missing")
        mappings.append({"public_id": link, "ids": local, "status": status})
        if status != "found":
            (reviews if public is None else errors).append({"public_id": link, "code": "public_" + status})
    candidates = [{"bytes": n, "sha256": sha, "ids": ids}
                  for (n, sha), ids in sorted(groups.items()) if len(ids) > 1]
    return {
        "version": VERSION, "ok": not errors and not reviews, "integrity_ok": not errors,
        "summary": {"records": len(rows), "listed_files": len(files),
                    "read_files": sum(len(ids) for ids in groups.values()),
                    "logical_bytes_read": sum(n * len(ids) for (n, _), ids in groups.items()),
                    "unique_content_bytes": sum(n for n, _ in groups)},
        "files": files, "duplicate_candidates": candidates, "public_links": mappings,
        "nodes": [{"id": key, "kind": row["kind"], "depends_on": edges[key], "consumers": users[key],
                   "source": row["source"]["status"], "rights": row["rights"]["status"]}
                  for key, row in rows.items()],
        "impact": None if impact is None else impact_of(impact, users),
        "errors": errors, "reviews": reviews,
    }


def audit(manifest, *, impact=None, catalog=None):
    """Open explicit inputs only. Return deterministic findings or raise on invalid configuration."""
    require(os.open in os.supports_dir_fd and all(hasattr(os, k) for k in ("O_DIRECTORY", "O_NOFOLLOW")),
            "This tool requires POSIX no-follow and directory descriptor support")
    anchor, parts, base = location(manifest)
    with directory(anchor, parts) as parent:
        with regular(parent, (base,)) as stream:
            doc = load(stream)
        rows = index(doc)
        if impact is not None:
            require(impact in rows, "Unknown impact ID")
        public = catalog_ids(catalog)
        with directory(parent, local_parts(doc["root"], root=True)) as root:
            return inventory(rows, root, public, impact)


def human(report):
    if "error" in report:
        return "ERROR  " + report["error"]
    totals = report["summary"]
    lines = [
        "CHECKED" if report["ok"] else "NEEDS REVIEW",
        f"{totals['records']} records, {totals['read_files']}/{totals['listed_files']} files read",
        f"{totals['logical_bytes_read']} logical bytes, {totals['unique_content_bytes']} unique content bytes",
    ]
    for f in report["files"]:
        lines.append(f"FILE  {f['id']}  {f['path']}  {f.get('bytes', '?')} B  {f.get('sha256', '-')}")
    for node in report["nodes"]:
        lines.append(f"{node['kind'].upper()}  {node['id']}  used by {', '.join(node['consumers']) or '-'}")
    for row in report["public_links"]:
        lines.append(f"PUBLIC  {row['public_id']}  {row['status']}  {', '.join(row['ids'])}")
    for row in report["duplicate_candidates"]:
        lines.append("SAME CONTENT  " + ", ".join(row["ids"]))
    if report["impact"]:
        change = report["impact"]
        lines.append(f"REPLACING  {change['id']}")
        lines.append("  Direct    " + (", ".join(change["direct"]) or "-"))
        lines.append("  Indirect  " + (", ".join(change["indirect"]) or "-"))
    for label in ("errors", "reviews"):
        for row in report[label]:
            lines.append(label.upper() + "  " + "  ".join(map(str, row.values())))
    lines.append("Review candidates manually. No storage savings or deletion safety inferred.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--catalog", help="Optional AVT export file or - for stdin")
    parser.add_argument("--impact", metavar="ID", help="List direct and indirect consumers")
    parser.add_argument("--json", action="store_true", help="Print one structured object")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        report = audit(args.manifest, impact=args.impact, catalog=args.catalog)
    except (ValueError, OSError) as exc:
        reason = (str(exc) if isinstance(exc, LedgerError) else
                  "Check the manifest, optional catalogue and root directory")
        report = {"ok": False, "error": reason}
    print(json.dumps(report, sort_keys=True) if args.json else human(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
