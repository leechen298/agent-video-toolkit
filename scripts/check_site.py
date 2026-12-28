#!/usr/bin/env python3
"""Verify a ready-to-open site against its source data, without npm or a network."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
from avt_catalog import load, require, safe_path
from check_languages import ARCHIVE, INTRO_KIB, PAPER_PLANE_KIB, check as language_review, LOCK, LOCALES

REPOSITORY = "https://github.com/leechen298/agent-video-toolkit"


class Entrypoint(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in ("link", "img", "script"):
            return
        key = "href" if tag == "link" else "src"
        url = a.get(key) or ""
        parts = urlsplit(url)
        require(not parts.scheme and not parts.netloc and url.startswith("./"),
                f"Expected local relative {tag} asset")
        if tag == "script":
            require(a.get("type", "") in ("", "text/javascript", "application/javascript"),
                    "Offline pages require classic scripts")
            require("async" not in a and "defer" in a, "Expected ordered deferred scripts")
            self.scripts.append(parts.path[2:])
        self.files.append(parts.path[2:])


class Reader(HTMLParser):
    """Audit a generated, directly readable handbook, including its local navigation."""
    def __init__(self):
        super().__init__()
        self.lang = self.revision = None
        self.ids = set()
        self.articles = []
        self.downloads = []
        self.links = []
        self.sources = []
        self.styles = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        require(tag not in ("iframe", "base", "object", "embed", "form", "video", "audio", "source"),
                f"Unexpected manual tag {tag}")
        require(not any(k.startswith("on") or k in ("srcset", "srcdoc") for k in a),
                "Unexpected executable or embedded content in manual")
        if "id" in a:
            require(a["id"] and a["id"] not in self.ids, "Empty or duplicate manual ID")
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "article":
            require(a.get("id"), "Manual article needs an ID")
            self.articles.append(a["id"])
        elif tag == "meta":
            require("http-equiv" not in a or (a["http-equiv"] or "").lower() != "refresh",
                    "Unexpected redirect in manual")
            if a.get("name") == "avt-review":
                self.revision = a.get("content")
        elif tag == "script":
            require("defer" in a and "async" not in a and a.get("type", "") in ("", "text/javascript"),
                    "Manual scripts must be deferred and classic")
            self.scripts.append(a.get("src"))
        elif tag == "link" and a.get("rel") == "stylesheet":
            self.styles.append(a.get("href"))
        elif tag in ("link", "img"):
            require(a.get("src" if tag == "img" else "href") == "../assets/mark.svg",
                    "Expected the bundled manual icon")
        elif tag == "a":
            href = a.get("href") or ""
            parts = urlsplit(href)
            if "download" in a or parts.path == "../" + ARCHIVE:
                require(href == "../" + ARCHIVE and a.get("download") == Path(ARCHIVE).name,
                        "Unexpected manual download")
                self.downloads.append(href)
            if "data-checkout" in a:
                relative = a["data-checkout"] or ""
                folder = href.startswith(REPOSITORY + "/tree/main/")
                prefix = "/tree/main/" if folder else "/blob/main/"
                require(relative and href == REPOSITORY + prefix + relative, "Unexpected manual source")
                self.sources.append((unquote(relative.split("#", 1)[0]), folder))
            if parts.scheme:
                require(parts.scheme == "https" and parts.hostname and not parts.username,
                        "Expected HTTPS for outbound manual links")
            else:
                require(href and not parts.netloc, "Invalid manual navigation")
                self.links.append((parts.path, parts.fragment))


def check_manuals(root, out, tools):
    require(language_review(root)["ok"], "Review translations before publishing")
    lock = safe_path(root, LOCK).read_bytes()
    revision = hashlib.sha256(lock).hexdigest()
    inputs = json.loads(lock)["documents"]
    # A handbook article has three sibling sources. Shared production checklists
    # keep all languages in one file and ship only in the copied project.
    count = sum(name.endswith(".md") and name != "README.md"
                and all(name[:-3] + tag in inputs for tag in (".ja.md", ".zh-CN.md"))
                for name in inputs)
    files, pages = set(), {}
    if "docs/" + ARCHIVE in inputs:
        starter = safe_path(out, ARCHIVE, limit=256 * 1024).read_bytes()
        require(hashlib.sha256(starter).hexdigest() == inputs["docs/" + ARCHIVE],
                "Stale series starter")
        files.add(ARCHIVE)
    for asset in ("manuals/reader.css", "manuals/reader.js"):
        content = safe_path(out, asset).read_bytes()
        require(content and content == safe_path(root, "web/" + asset).read_bytes(),
                f"Stale manual asset {asset}")
        if asset.endswith(".css"):
            require(not re.search(rb"@import|url\(\s*['\"]?(?:https?:|//|/)", content, re.I),
                    "Manual styles require external files")
        files.add(asset)
    for lang in LOCALES:
        file = f"manuals/{lang}.html"
        page = Reader()
        page.feed(safe_path(out, file).read_text(encoding="utf-8"))
        page.close()
        require(page.lang == ("zh-CN" if lang == "zh" else lang), f"Wrong language in {file}")
        require(page.revision == revision, f"Stale manual translation record in {file}")
        require(page.scripts == ["./reader.js"] and page.styles == ["./reader.css"],
                f"Expected bundled manual assets in {file}")
        require(len(page.articles) == count and {"production", *tools} <= set(page.articles),
                f"Missing manual articles in {file}")
        if ARCHIVE in files:
            require({"series-project", "series-format", "first-animation"} <= set(page.articles) and
                    page.downloads == ["../" + ARCHIVE], f"Missing series template in {file}")
        for source, folder in page.sources:
            safe_path(root, source, folder=folder)
        if pages:
            require(page.articles == pages["en.html"].articles, f"Manual order differs in {file}")
        files.add(file)
        pages[f"{lang}.html"] = page
    for filename, page in pages.items():
        for path, fragment in page.links:
            if path == "../" + ARCHIVE and ARCHIVE in files:
                continue
            if path in ("../index.html", "../licenses.txt", "../tools/video-review/index.html"):
                safe_path(out, path[3:])
                continue
            target = path.removeprefix("./") or filename
            require(target in pages and (not fragment or fragment in pages[target].ids),
                    f"Broken manual link in {filename}: {path}#{fragment}")
    return files


def check(root):
    root = Path(root)
    book = load(root)
    out = safe_path(root, "docs", folder=True)
    parser = Entrypoint()
    parser.feed(safe_path(out, "index.html").read_text(encoding="utf-8"))
    parser.close()
    require(parser.scripts == ["assets/library.js", "assets/app.js"],
            "Expected library data first, then the application")
    for asset in parser.files:
        require(safe_path(out, asset).stat().st_size, f"Empty asset {asset}")
    required = {"index.html", "licenses.txt", ".nojekyll", *parser.files}
    # The review tool has its own standalone browser entry point.
    review = "tools/video-review/index.html"
    if any(x["kind"] == "tool" and x["id"] == "video-review" and x.get("entry") == review
           for x in book["items"]):
        require(safe_path(root, review, limit=512 * 1024).read_bytes() ==
                safe_path(out, review, limit=512 * 1024).read_bytes(), "Stale review page")
        required.add(review)
    terms = safe_path(out, "licenses.txt").read_text(encoding="utf-8").lower()
    for marker in ("apache license", "react ", "antd "):
        require(marker in terms, f"Missing license notice for {marker.strip()}")

    data = safe_path(out, "assets/library.js").read_text(encoding="utf-8")
    prefix = "globalThis.AVT_LIBRARY="
    require(data.startswith(prefix) and data.endswith(";\n"), "Unexpected library wrapper")
    require(json.loads(data[len(prefix):-2]) == book, "Static data out of date. Rebuild in web/.")
    styles = safe_path(out, "assets/app.css").read_text(encoding="utf-8")
    require(not re.search(r"@import|url\(\s*['\"]?(?:https?:|//|/)", styles, re.I),
            "Stylesheet depends on an external or root path")
    previews = {row["thumbnail"] for row in book["items"] if "thumbnail" in row}
    for name in previews:
        require(safe_path(out, name).read_bytes() == safe_path(root, name).read_bytes(),
                f"Stale preview {name}")
    required.update(previews)
    if (root / "web/src/manuals.ts").is_file():
        tools = {i["id"] for i in book["items"] if i["kind"] == "tool"}
        required.update(check_manuals(root, out, tools))
        example = "examples/paper-plane.html"
        require(safe_path(out, example, limit=PAPER_PLANE_KIB * 1024).read_bytes() ==
                safe_path(root, "web/" + example, limit=PAPER_PLANE_KIB * 1024).read_bytes(),
                "Stale first preview")
        required.add(example)
        for file, limit in INTRO_KIB.items():
            name = "examples/" + file
            data = safe_path(out, name, limit=limit * 1024).read_bytes()
            require(data and data == safe_path(root, "web/" + name, limit=limit * 1024).read_bytes(),
                    f"Stale or empty intro file {name}")
            required.add(name)

    size = 0
    for path in out.rglob("*"):
        require(not path.is_symlink(), "Symlink in published site")
        if path.is_dir() or path.name == ".DS_Store":
            continue
        name = path.relative_to(out).as_posix()
        require(name in required, f"Unexpected published file {name}")
        size += path.stat().st_size
    marker = out / ".nojekyll"
    require(marker.is_file() and not marker.is_symlink() and marker.stat().st_size == 0,
            "Missing or invalid .nojekyll")
    for name in required - {".nojekyll"}:
        safe_path(out, name)

    return {"ok": True, "entries": len(book["items"]), "previews": len(previews),
            "files": len(required), "bytes": size}


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--json", action="store_true")
    options = args.parse_args()
    try:
        result = check(Path(__file__).resolve().parents[1])
    except (OSError, ValueError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else exc.strerror
        print(json.dumps({"ok": False, "error": message}) if options.json else message, file=sys.stderr)
        return 1
    print(json.dumps(result) if options.json else
          "{entries} entries • {previews} previews • {files} site files • {bytes:,} bytes".format(**result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
