"""Read and filter a v1 collection with Python's standard library."""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import sys
import unicodedata
from collections import Counter

from avt_catalog import COLLECTIONS, COSTS, EVIDENCE, STAGES, VERDICTS, load


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Use a positive count.")
    return number


def parser():
    top = argparse.ArgumentParser(
        prog="avt", description="Browse Agent Video Toolkit locally. No installs or network requests."
    )
    commands = top.add_subparsers(dest="action", required=True)

    def sub(name, description):
        p = commands.add_parser(name, help=description, description=description)
        p.add_argument("--json", action="store_true", help="Emit UTF-8 JSON")
        p.add_argument("--lang", choices=("en", "zh", "ja"), default="en",
                       help="Plain text language (default: en)")
        return p

    sub("export", "Output the complete validated v1 JSON to stdout.")
    sub("check", "Validate public records, local paths and references.")
    sub("categories", "List production stages and record counts.")
    sub("doctor", "Check common command names on PATH without running them.")
    sub("show", "Read a record and its incoming references.").add_argument("id")
    p = sub("related", "List unique incoming and outgoing neighbors of one record.")
    p.add_argument("id")
    p.add_argument("--kind", choices=COLLECTIONS.values())
    p = sub("search", "Search all languages. Filters and search terms use AND.")
    p.add_argument("query", nargs="*", help="Words to match anywhere in a record")
    p.add_argument("--kind", choices=COLLECTIONS.values())
    p.add_argument("--category", choices=STAGES)
    p.add_argument("--tag", help="Exact tag")
    p.add_argument("--exclude-manual", action="store_true",
                   help="Exclude manual-review entries. Always verify terms before use.")
    p.add_argument("--type", help="Subtype, such as software")
    p.add_argument("--platform", help="Exact platform, such as macOS")
    p.add_argument("--cost", choices=COSTS)
    p.add_argument("--evidence", choices=EVIDENCE)
    p.add_argument("--verdict", choices=VERDICTS, help="Only reports with this conclusion")
    p.add_argument("--tested", action="store_true",
                   help="Has a local or production benchmark, including unsuccessful tests")
    p.add_argument("--limit", type=positive, help="Maximum number of matches")
    return top


def normalize(value):
    return unicodedata.normalize("NFKC", value).casefold()


def values(obj):
    if isinstance(obj, list):
        for entry in obj:
            yield from values(entry)
    elif isinstance(obj, dict):
        for entry in obj.values():
            yield from values(entry)
    elif isinstance(obj, str):
        yield obj


def search(data, args):
    """Exact metadata filters, then full text. Prefer direct ID and title matches."""
    tested = {
        rid for x in data["items"] if x["evidence"] in ("local", "production")
        for rid in x["related"]
    }
    stages = {s["id"]: " ".join(s["title"].values()) for s in data["categories"]}
    phrase = normalize(" ".join(args.query).strip())
    terms = phrase.split()
    hits = []
    for item in data["items"]:
        if any(getattr(args, key) and getattr(args, key) != item.get(key)
               for key in ("kind", "type", "cost", "evidence", "verdict")):
            continue
        if args.tested and item["id"] not in tested:
            continue
        if args.exclude_manual and "manual-review" in item["tags"]:
            continue
        if args.category and args.category not in item["categories"]:
            continue
        if args.tag and normalize(args.tag) not in map(normalize, item["tags"]):
            continue
        if args.platform and normalize(args.platform) not in map(normalize, item.get("platforms", [])):
            continue
        rank = 0
        if terms:
            titles = list(map(normalize, item["title"].values()))
            if phrase == item["id"] or phrase in titles:
                rank = 0
            elif all(t in " ".join([item["id"], *titles]) for t in terms):
                rank = 1
            else:
                compact = [item["id"], item["title"], item["tags"], item["summary"]]
                if all(t in normalize(" ".join(values(compact))) for t in terms):
                    rank = 2
                else:
                    body = normalize(" ".join([*values(item), *(stages[c] for c in item["categories"])]))
                    if not all(t in body for t in terms):
                        continue
                    rank = 3
        hits.append((rank, item))
    hits.sort(key=lambda pair: pair[0])
    return [x for _, x in hits[:args.limit]]


def run(root, args):
    if args.action == "doctor":
        return {
            "python": platform.python_version(), "os": platform.system(), "arch": platform.machine(),
            "on_path": {name: bool(shutil.which(name)) for name in
                        ("blender", "ffmpeg", "ffprobe", "oiiotool", "node", "npm")},
        }
    data = load(root)
    items = data["items"]
    if args.action == "export":
        return data
    if args.action == "check":
        counts = Counter(x["kind"] for x in items)
        return {"ok": True, "version": data["version"], "items": len(items),
                "kinds": {k: counts[k] for k in COLLECTIONS.values()},
                "categories": len(data["categories"])}
    if args.action == "categories":
        counts = Counter(c for x in items for c in x["categories"])
        return [dict(c, count=counts[c["id"]]) for c in data["categories"]]
    if args.action == "search":
        return search(data, args)
    index = {x["id"]: x for x in items}
    if args.id not in index:
        raise ValueError("Unknown ID. Use 'avt search' to find a record.")
    item = index[args.id]
    incoming = [x["id"] for x in items if args.id in x["related"]]
    if args.action == "show":
        return dict(item, backlinks=incoming)
    neighbors = dict.fromkeys(item["related"] + incoming)
    return [index[k] for k in neighbors if not args.kind or index[k]["kind"] == args.kind]


def display_tag(tag, lang):
    """Keep cross-language aliases in the index, away from unrelated display text."""
    if re.search("[ぁ-ヿ]", tag):
        return lang == "ja"
    return lang == "zh" or not re.search("[㐀-鿿]", tag)


def describe(item, lang):
    print(item["title"][lang], f"({item['id']})")
    info = [item[k] for k in ("kind", "type", "evidence", "verdict", "version", "date",
                              "cost", "license") if k in item]
    print(" · ".join(info + item.get("platforms", [])))
    print(" · ".join(item["categories"] + [tag for tag in item["tags"] if display_tag(tag, lang)]))
    print("\n" + item["summary"][lang])
    if item.get("command"):
        print("\n" + item["command"])
    for part in item["sections"]:
        print("\n" + part["heading"][lang])
        print(part["body"][lang])
        if "code" in part:
            print(part["code"])
    print()
    for link in item["links"]:
        print(link["label"], link["url"])
    for key in ("entry", "thumbnail"):
        if key in item:
            print(item[key])
    if "download" in item:
        blob = item["download"]
        print(blob["url"])
        print(blob["bytes"], "bytes · SHA-256", blob["sha256"])
    if item["related"]:
        print("→", ", ".join(item["related"]))
    if item["backlinks"]:
        print("←", ", ".join(item["backlinks"]))


def render(result, args):
    if args.json or args.action == "export":
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        return
    lang = args.lang
    if args.action == "show":
        describe(result, lang)
    elif args.action == "check":
        a, b = result['categories'], result['items']
        print({"en": f"OK · {a} categories · {b} items", "zh": f"通过 · {a} 类 · {b} 条",
               "ja": f"検証済み · {a} 分類 · {b} 件"}[lang])
        print(" · ".join(f"{k} {n}" for k, n in result["kinds"].items()))
    elif args.action == "doctor":
        print(result["os"], result["arch"], "· Python", result["python"])
        for name, exists in result["on_path"].items():
            found, missing = {"en": ("on PATH", "not on PATH"), "zh": ("可在 PATH 找到", "在 PATH 中未找到"),
                              "ja": ("PATH にあり", "PATH に見つかりません")}[lang]
            print(name, found if exists else missing)
    elif args.action == "categories":
        for row in result:
            print(f"{row['id']:<20} {row['count']:>4}  {row['title'][lang]}")
    else:
        if not result:
            print({"en": "No matches", "zh": "没有匹配项", "ja": "該当する項目はありません"}[lang])
        for row in result:
            status = row["evidence"] + ("/" + row["verdict"] if "verdict" in row else "")
            if "manual-review" in row["tags"]:
                status += {"en": " · check rights", "zh": " · 需核对许可", "ja": " · 利用条件の確認が必要"}[lang]
            print(f"{row['id']}  [{row['kind']} · {status}]  {row['title'][lang]}")


def main(root):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = parser().parse_args()
    try:
        render(run(root, args), args)
    except BrokenPipeError:
        # A consuming filter exited early.
        return 0
    except (ValueError, OSError) as error:
        print(f"avt: {error}", file=sys.stderr)
        return 1
    return 0
