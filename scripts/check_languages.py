#!/usr/bin/env python3
"""Check the three-language review against the canonical library and its public manuals."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

sys.dont_write_bytecode = True
from avt_catalog import load, localized, require, safe_path, unique_keys

ROOT = Path(__file__).resolve().parents[1]
LOCK = "schemas/languages.lock.json"
LOCALES = ("en", "zh", "ja")
# Every new tool with a manual uses siblings unless listed as a shared manual.
TEMPLATE = "templates/video-project/"
ARCHIVE = "downloads/video-project.zip"
# Website examples and previews stay outside the blank project download.
PAPER_PLANE_KIB = 160  # The offline HTML includes the 5-second MP3.
INTRO_KIB = {"highland.py": 32, "highland.mp4": 512, "highland.jpg": 256,
             "paper-plane.webp": 64, "idea.webp": 32, "camera.webp": 32, "movie.webp": 32}
MANUALS = ("README.md", "production-guide/README.md", "guides/agents.md", "guides/cli.md",
           TEMPLATE + "README.md", TEMPLATE + "FORMAT.md", TEMPLATE + "START-HERE.md",
           "guides/test-report.md", "guides/project-starter.md", "guides/architecture.md",
           "guides/adapters.md", "guides/implementation.md", "guides/languages.md")
# Several production checklists travel with the standalone starter. Read them in
# the repository or the copied project, without making each one a website page.
SHARED = ("CONTRIBUTING.md", "tools/render-queue/README.md", "web/README.md", "templates/README.md",
          *(TEMPLATE + name for name in ("Tools/README.md", "Materials/README.md", "Archive/README.md")),
          *(TEMPLATE + "Rules/" + name + ".md" for name in (
              "Assets", "Initialization", "Production", "Release", "Research", "Review",
              "Revision", "ShotPlanning", "Storage", "Workflow")))
EXAMPLES = {"examples/production/handoff.json": "brief"}
SUFFIXES = (".md", ".zh-CN.md", ".ja.md")
# Guard against empty translations or an accidental wholesale copy into a different locale.
PROSE = (r"[a-zA-Z]{3,}", r"[\u3400-\u9fff]", r"[ぁ-んァ-ヶ]")


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def record_hash(entry):
    # Check the order in source, independently of JSON object ordering in evidence.
    texts = [entry["title"]]
    if "summary" in entry:
        texts.append(entry["summary"])
        for part in entry["sections"]:
            texts.extend((part["heading"], part["body"]))
    for value in texts:
        require(tuple(value) == LOCALES, f"{entry['id']} needs en, zh, ja in source order")
    # Include shared commands, permissions and measurements since they can change the meaning.
    return fingerprint(entry)


def manual_hashes(root, manuals, shared):
    groups = {}
    for family in manuals:
        variants = list(zip(SUFFIXES, PROSE))
        if family == TEMPLATE + "README.md":
            variants.append((".zh-TW.md", r"[製檔庫鏡]"))
        names = [family.removesuffix(".md") + suffix for suffix, _ in variants]
        copies = [safe_path(root, name).read_text(encoding="utf-8") for name in names]
        require(len(set(copies)) == len(names), f"Identical manual translations in {family}")
        for name, body, (_, pattern) in zip(names, copies, variants):
            require(re.search(pattern, body), f"Check the language of {name}")
            groups[name] = fingerprint(body)
    for name in shared:
        body = safe_path(root, name).read_text(encoding="utf-8")
        require(all(re.search(pattern, body) for pattern in PROSE), f"Missing language in {name}")
        groups[name] = fingerprint(body)
    return groups


def snapshot(root):
    book = load(root)
    manuals = list(MANUALS)
    shared = []
    for name in SHARED:
        # Web and queue manuals may be split without changing the release checklist.
        siblings = [root / (name.removesuffix(".md") + s) for s in SUFFIXES[1:]]
        (manuals if any(p.exists() for p in siblings) else shared).append(name)
    for path in sorted((root / "tools").glob("*/README*.md")):
        family = (path.parent / "README.md").relative_to(root).as_posix()
        if family not in manuals and family not in shared:
            manuals.append(family)
    documents = manual_hashes(root, manuals, shared)
    if TEMPLATE + "README.md" in manuals:
        # The only agent instructions in the template are in English. The
        # project README contains the localized guidance and folder examples.
        instructions = TEMPLATE + "AGENTS.md"
        documents[instructions] = fingerprint(safe_path(root, instructions).read_text(encoding="utf-8"))
        # Review the actual public download, including the standalone tools,
        # before the site build can publish a different set of files.
        from series_archive import build_archive
        documents["docs/" + ARCHIVE] = hashlib.sha256(build_archive(root)).hexdigest()
        # A single multilingual example accompanies the site, outside the blank project.
        sample = "web/examples/paper-plane.html"
        payload = safe_path(root, sample, limit=PAPER_PLANE_KIB * 1024).read_bytes()
        require(all(re.search(pattern, payload.decode("utf-8")) for pattern in PROSE),
                "Missing language in the paper plane example")
        documents[sample] = hashlib.sha256(payload).hexdigest()
        for file, limit in INTRO_KIB.items():
            name = "web/examples/" + file
            data = safe_path(root, name, limit=limit * 1024).read_bytes()
            require(data, f"Empty example {name}")
            documents[name] = hashlib.sha256(data).hexdigest()
        for name in ("web/src/home.tsx", "web/src/firstFilm.ts", "web/src/create.tsx", "web/src/exampleDialog.tsx"):
            data = safe_path(root, name).read_bytes()
            require(all(re.search(pattern, data.decode("utf-8")) for pattern in PROSE),
                    f"Missing language in {name}")
            documents[name] = hashlib.sha256(data).hexdigest()
    for name, key in EXAMPLES.items():
        example = json.loads(safe_path(root, name).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        require(isinstance(example, dict), f"Expected a JSON object for {name}")
        value = example.get(key)
        localized(value, key)
        require(tuple(value) == LOCALES, f"{name} needs en, zh, ja in source order")
        documents[name] = fingerprint(value)
    return {
        "format": 1,
        "categories": {c["id"]: record_hash(c) for c in book["categories"]},
        "records": {r["id"]: record_hash(r) for r in book["items"]},
        "documents": documents,
    }


def differences(old, new):
    require(isinstance(old, dict) and old.keys() == new.keys() and old.get("format") == new["format"],
            "Invalid language review file")
    changed = []
    for group in ("categories", "records", "documents"):
        a, b = old[group], new[group]
        require(isinstance(a, dict), "Invalid language review group")
        for k in sorted(a.keys() | b.keys()):
            if a.get(k) != b.get(k):
                changed.append(f"{group}/{k}")
    return changed


def check(root, reviewed=False):
    current = snapshot(root)
    path = safe_path(root, "schemas", folder=True) / Path(LOCK).name
    require(not path.is_symlink(), "Refusing a symlink at the language review file")
    if reviewed:
        # This explicit acknowledgement follows a translation review. A build never writes it.
        temp = None
        try:
            with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
                temp = Path(f.name)
                json.dump(current, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
            temp.chmod(0o644)
            temp.replace(path)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
    old = json.loads(safe_path(root, LOCK).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    changes = differences(old, current)
    return {"ok": not changes, "languages": list(LOCALES), "records": len(current["records"]),
            "categories": len(current["categories"]), "documents": len(current["documents"]),
            "needs_review": changes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record-reviewed", action="store_true",
                   help="After manual review of all changes, update the translation checklist")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        result = check(ROOT, args.record_reviewed)
    except (ValueError, OSError) as error:
        message = error.strerror if isinstance(error, OSError) else str(error)
        print(json.dumps({"ok": False, "error": message}) if args.json else message, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif result["ok"]:
        print("English · 简体中文 · 日本語  {categories} stages, {records} items, "
              "{documents} documentation files reviewed".format(**result))
    else:
        print("Review English, Simplified Chinese and Japanese together for these changes", file=sys.stderr)
        for name in result["needs_review"]:
            print("  " + name, file=sys.stderr)
        print("See guides/languages.md for the review procedure.", file=sys.stderr)
    return int(not result["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
