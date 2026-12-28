"""Optional local library link. Read public data offline without running library code."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import sys
import unicodedata

LOCAL = "Studio/toolkit.local.json"
PENDING = "Studio/.toolkit.pending"
FORMAT = "avt-local-v1"
LINK = "Run python3 -B Tools/toolkit.py link PATH with the full toolkit folder."
COLLECTIONS = {
    "catalog": "catalog", "tools": "tool", "recipes": "recipe",
    "benchmarks": "benchmark", "showcase": "showcase", "production-guide": "guide",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class InvalidCatalog(ValueError):
    """Invalid data can disable auto-linking without weakening file checks."""


def require(ok, message, error=ValueError):
    if not ok:
        raise error(message)


def directory(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_reparse_tag", 0),
            "Use plain directories without links or junctions.")


def plain_file(path, limit=4 * 1024 * 1024):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and not getattr(before, "st_reparse_tag", 0) and before.st_size <= limit,
            "Expected an ordinary, unlinked file within the size limit.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
        require(os.path.samestat(before, os.fstat(stream.fileno())), "File changed before opening.")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        require(len(raw) == before.st_size and before.st_mtime_ns == after.st_mtime_ns
                and before.st_ctime_ns == after.st_ctime_ns and os.path.samestat(before, path.lstat()),
                "File changed while reading.")
        return raw


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key.", InvalidCatalog)
    return obj


def read_json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def snapshot(root):
    """Fingerprint the lookup interface and all six collections, independent of Git."""
    require(root.is_absolute() and ".." not in root.parts and not root.anchor.startswith(("//", "\\\\")),
            "Choose a local toolkit folder.")
    for parent in [*reversed(root.parents), root]:
        directory(parent)
    digest = hashlib.sha256()

    def fetch(name):
        raw = plain_file(root / name)
        digest.update(name.encode("utf-8") + b"\0" + hashlib.sha256(raw).digest())
        return raw

    for folder in ("scripts", "schemas", "catalog"):
        directory(root / folder)
    for name in ("avt", "scripts/avt_cli.py", "scripts/avt_catalog.py"):
        fetch(name)  # Bytes only, never import a module from the linked location.
    categories = read_json(fetch("schemas/categories.json"))
    require(isinstance(categories, list) and categories, "Missing toolkit categories.", InvalidCatalog)
    stages = {row["id"]: row["title"] for row in categories}
    records = {}
    for folder, kind in COLLECTIONS.items():
        path = root / folder
        if not os.path.lexists(path):
            continue
        directory(path)
        for source in sorted(path.iterdir(), key=lambda p: p.name):
            if not source.name.endswith(".json"):
                continue
            batch = read_json(fetch(f"{folder}/{source.name}"))
            require(isinstance(batch, list), "Expected a collection of records.", InvalidCatalog)
            for item in batch:
                key = item["id"]
                require(SLUG.fullmatch(key) and key not in records and item["kind"] == kind
                        and isinstance(item["title"], dict) and all(isinstance(item["title"].get(lang), str)
                                                                   for lang in ("en", "zh", "ja"))
                        and all(isinstance(item[field], list) for field in ("tags", "categories", "related"))
                        and set(item["categories"]) <= stages.keys() and "summary" in item and "evidence" in item,
                        "Invalid or duplicate toolkit record.", InvalidCatalog)
                records[key] = item
    require(any(row["kind"] == "catalog" for row in records.values()), "Missing catalog records.", InvalidCatalog)
    return {"format": FORMAT, "root": str(root), "sha256": digest.hexdigest()}, records, stages


def current(project):
    directory(project / "Studio")
    path = project / LOCAL
    if not os.path.lexists(path):
        return None
    data = read_json(plain_file(path, 65536))
    require(isinstance(data, dict) and set(data) == {"format", "root", "sha256"}
            and data["format"] == FORMAT and isinstance(data["root"], str)
            and any(p.is_absolute() and ".." not in p.parts
                    for p in (PurePosixPath(data["root"]), PureWindowsPath(data["root"])))
            and isinstance(data["sha256"], str) and re.fullmatch("[0-9a-f]{64}", data["sha256"]),
            "Unrecognized local file. Leave it intact and inspect it manually.")
    return data


def update(project, before, after):
    """Replace only our own private record. No project register or release is edited."""
    directory(project)
    directory(project / "Studio")
    for parent in (project, *project.parents):
        require(not (os.path.lexists(parent / "scripts/avt_cli.py")
                     or (os.path.lexists(parent / "avt") and os.path.lexists(parent / "catalog"))
                     or (os.path.lexists(parent / "schemas/categories.json")
                         and os.path.lexists(parent / "templates/new_project.py"))),
                "Use your own project outside the toolkit.")
    register = read_json(plain_file(project / "Studio/project.json"))
    require(isinstance(register, dict) and isinstance(register.get("units"), list), "Missing project.")
    if after is not None:
        ignored = plain_file(project / ".gitignore").decode("utf-8").splitlines()
        require(all("/" + name in ignored for name in (LOCAL, PENDING)),
                "Restore the private Studio entries in the project .gitignore first.")
    path, pending = project / LOCAL, project / PENDING
    # A concurrent link/unlink must not overwrite a pending edit.
    fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    created = os.fstat(fd)
    try:
        with os.fdopen(fd, "wb") as out:
            if after is not None:
                out.write((json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        require(current(project) == before and os.path.samestat(created, pending.lstat()),
                "Local link changed. Check status first.")
        if after is None:
            path.unlink()
        else:
            pending.replace(path)
            pending = None
    finally:
        if pending and os.path.lexists(pending) and os.path.samestat(created, pending.lstat()):
            pending.unlink()


def link(project, library):
    before = current(project)
    data, records, _ = snapshot(library.expanduser().resolve(strict=True))
    if data != before:
        update(project, before, data)
    return {"status": "linked", "sha256": data["sha256"], "records": len(records)}


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, (list, dict)):
        for child in obj.values() if isinstance(obj, dict) else obj:
            yield from strings(child)


def search(query, records, stages):
    """Follow the public CLI's text ranking. Return compact multilingual results."""
    phrase = normalize(" ".join(query).strip())
    terms = phrase.split()
    require(terms, "Supply one or more search terms.")
    hits = []
    for item in records.values():
        key = item["id"]
        titles = list(map(normalize, item["title"].values()))
        if phrase == key or phrase in titles:
            rank = 0
        else:
            labels = [key, titles]
            compact = [*labels, item["tags"], item["summary"]]
            full = [item, [stages[c] for c in item["categories"]]]
            for rank, fields in enumerate((labels, compact, full), 1):
                body = normalize(" ".join(strings(fields)))
                if all(term in body for term in terms):
                    break
            else:
                continue
        row = {k: item[k] for k in ("id", "kind", "title", "evidence")}
        row["manual_review"] = "manual-review" in item["tags"]
        hits.append((rank, row))
    return [x for _, x in sorted(hits, key=lambda hit: hit[0])]


def run(args):
    script = Path(__file__).absolute()
    for parent in reversed(script.parents):
        if (sys.platform == "darwin" and parent in (Path("/tmp"), Path("/var"))
                and parent.resolve(strict=True) == Path("/private") / parent.name):
            continue
        directory(parent)
    plain_file(script)
    project = script.parents[1].resolve(strict=True)
    if args.action == "link":
        return link(project, args.path)
    data = current(project)
    if args.action == "unlink" and data:
        update(project, data, None)
        data = None
    if not data:
        require(args.action in ("status", "unlink"), "No link. " + LINK)
        return {"status": "unlinked", "hint": LINK}
    try:
        actual, records, stages = snapshot(Path(data["root"]))
    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
        raise ValueError("Toolkit unavailable, moved or invalid. " + LINK) from exc
    require(data == actual, "Toolkit changed. Review the new version first. " + LINK)
    if args.action == "status":
        return {"status": "linked", "sha256": data["sha256"], "records": len(records)}
    if args.action == "search":
        return search(args.terms, records, stages)
    require(args.id in records, "Unknown record ID. Use search first.")
    return dict(records[args.id], backlinks=[r["id"] for r in records.values() if args.id in r["related"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status", help="Check this optional link")
    commands.add_parser("link", help="Link or relink a full toolkit folder").add_argument("path", type=Path)
    commands.add_parser("unlink", help="Remove only the local link")
    commands.add_parser("search", help="Find public records offline").add_argument("terms", nargs="+")
    commands.add_parser("show", help="Look up one record").add_argument("id")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
        sys.exit(f"Stopped. {exc}")


if __name__ == "__main__":
    main()
