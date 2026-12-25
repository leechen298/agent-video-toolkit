"""Read the six public collections without network, installation or execution."""
from __future__ import annotations

import datetime
import ipaddress
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit


COLLECTIONS = {
    "catalog": "catalog", "tools": "tool", "recipes": "recipe",
    "benchmarks": "benchmark", "showcase": "showcase", "production-guide": "guide",
}
STAGES = (
    "pre-production generative-ai 3d-modeling asset-libraries materials environments "
    "characters animation simulation vfx 2d-animation cinematography rendering "
    "compositing audio post-production quality-control pipeline"
).split()
EVIDENCE = ("research", "official", "community", "local", "production")
VERDICTS = ("pass", "conditional", "fail", "inconclusive")
COSTS = ("free", "paid", "mixed", "unknown")
REQUIRED = "id kind type title summary categories tags evidence links related sections"
OPTIONAL = "license cost platforms version date thumbnail download entry command verdict"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_JSON = 4 * 1024 * 1024
MAX_IMAGE = 512 * 1024

# These patterns catch common disclosure mistakes. Review content and rights by hand.
PRIVATE = re.compile(
    r"(?:file|codex|library-file|chatgpt-conversation)://|"
    r"(?:^|[\s\"'(=:])(?:/(?:Users|home|root|private|var/folders|tmp)/|~/|[a-z]:[/\\])|"
    r"chatgpt\.com/(?:c/|space/)|"
    r"-----BEGIN [^\n]*PRIVATE KEY-----|"
    r"(?<![\w-])(?:github_pat_|gh[pousr]_|sk-(?:proj-)?|AKIA)[\w-]{16,}|"
    r"\b(?:authorization|cookie|api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+",
    re.IGNORECASE,
)
MARKUP = re.compile(r"</?(?:script|iframe|html|head|body|svg|img|style|link|a|div|p|span|object|embed|form|meta|br)\b[^>]*>", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, mandatory, optional=""):
    require(isinstance(obj, dict), "Expected a JSON object")
    missing = set(mandatory.split()) - obj.keys()
    extra = obj.keys() - set((mandatory + " " + optional).split())
    require(not missing, f"Missing fields {sorted(missing)}")
    require(not extra, f"Unexpected fields {sorted(extra)}")


def text(value, key, *, code=False):
    require(isinstance(value, str) and value.strip(), f"{key} needs nonempty text")
    require(not any(unicodedata.category(c) in ("Cc", "Cs") and c not in "\n\t" for c in value),
            f"Invalid characters in {key}")
    require(not PRIVATE.search(value), f"Private location or credential-like value in {key}")
    if not code:
        require(not MARKUP.search(value), f"HTML in {key}")


def localized(value, key):
    fields(value, "en zh ja")
    for lang in ("en", "zh", "ja"):
        text(value[lang], f"{key}.{lang}")


def strings(values, key, *, nonempty=False):
    require(isinstance(values, list) and (values or not nonempty), f"Invalid {key} list")
    for value in values:
        text(value, key)
    require(len(values) == len(set(values)), f"Duplicate {key}")


def https(url):
    text(url, "url")
    require(url.startswith("https://") and not re.search(r"[\s\\]|%(?![A-Fa-f0-9]{2})", url),
            "Expected an HTTPS URL")
    try:
        split = urlsplit(url)
        host = (split.hostname or "").encode("idna").decode("ascii").rstrip(".").lower()
        port = split.port
    except (ValueError, UnicodeError):
        raise ValueError("Invalid URL host or port") from None
    require(host and split.username is None and port != 0 and "%" not in split.netloc,
            "Missing host, embedded credentials or invalid port")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # Exclude browser-specific integer and abbreviated numeric hostnames.
        labels = host.split(".")
        require(len(labels) >= 2 and labels[-1] not in {"localhost", "local", "internal", "lan"}
                and not re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", labels[-1])
                and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s) for s in labels),
                "Expected a public hostname")
    else:
        require(address.is_global and not address.is_multicast, "Expected a public IP address")
    decoded = unquote(url)
    require(not PRIVATE.search(decoded) and not re.search(r"[\x00-\x1f\\]", decoded),
            "Private or invalid URL")
    for k, _ in parse_qsl(split.query, keep_blank_values=True):
        require(k.lower() not in {"token", "key", "sig", "signature", "x-amz-signature",
                                  "x-goog-signature", "auth", "session", "credential"},
                "Signed or private URL")


def safe_path(root, name, *, folder=False, limit=None):
    """Only follow plain relative paths, never a file or directory symlink."""
    text(name, "path")
    require("\n" not in name and "\t" not in name, "Invalid path characters")
    parts = name.split("/")
    require(not any(not part or part.startswith(".") or ":" in part or "\\" in part
                    for part in parts), "Invalid relative path")
    path = root
    for part in parts:
        path /= part
        require(not path.is_symlink(), "Symlink in library path")
    require(path.is_dir() if folder else path.is_file(), f"Missing library path {name}")
    if limit:
        require(path.stat().st_size <= limit, f"File too large {name}")
    return path


def thumbnail(root, name):
    text(name, "thumbnail")
    require(re.fullmatch(r"benchmarks/images/[a-z0-9-]+\.(?:png|webp)", name),
            "Expected a PNG or WebP in benchmarks/images/")
    path = safe_path(root, name, limit=MAX_IMAGE)
    with path.open("rb") as source:
        header = source.read(16)
    if name.endswith(".png"):
        require(header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR",
                "Invalid PNG header")
    else:
        require(header.startswith(b"RIFF") and header[8:12] == b"WEBP", "Invalid WebP header")


def validate(root, item, kind):
    fields(item, REQUIRED, OPTIONAL)
    for key in ("id", "type"):
        text(item[key], key)
        require(SLUG.fullmatch(item[key]), f"{key} needs lowercase kebab-case")
    require(item["kind"] == kind, "Kind does not match collection")
    for key in ("title", "summary"):
        localized(item[key], key)
    for key in ("categories", "tags", "related", "platforms"):
        if key in item:
            strings(item[key], key, nonempty=key in ("categories", "tags"))
    if "manual-review" in item["tags"]:
        require("download" not in item, "A manual-review entry cannot provide a download manifest")
    require(set(item["categories"]) <= set(STAGES), "Unknown production category")
    require(all(SLUG.fullmatch(x) and x != item["id"] for x in item["related"]),
            "Invalid related ID or self-reference")
    require(item["evidence"] in EVIDENCE, "Invalid evidence")
    require(isinstance(item["sections"], list) and item["sections"], "Missing sections")
    for section in item["sections"]:
        fields(section, "heading body", "code")
        for key in ("heading", "body"):
            localized(section[key], key)
        if "code" in section:
            text(section["code"], "code", code=True)
    require(isinstance(item["links"], list), "Expected a list of links")
    for link in item["links"]:
        fields(link, "label url")
        text(link["label"], "label")
        https(link["url"])
    if kind == "catalog" or item["evidence"] in ("official", "community"):
        require(item["links"], "Missing source link")
    if kind == "catalog":
        require({"cost", "platforms", "license"} <= item.keys(),
                "Catalog requires cost, platforms and license")
    if "cost" in item:
        require(item["cost"] in COSTS, "Unexpected cost")
    for key in ("license", "version", "date", "command"):
        if key in item:
            text(item[key], key, code=key == "command")
    if "date" in item:
        require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item["date"]), "Expected YYYY-MM-DD")
        datetime.date.fromisoformat(item["date"])
    if "verdict" in item:
        require(kind == "benchmark" and item["verdict"] in VERDICTS,
                "Verdict requires a benchmark and a known outcome")
    if item["evidence"] in ("local", "production"):
        require(kind == "benchmark" and "date" in item and "verdict" in item and item["related"],
                "Measured evidence requires a dated benchmark, verdict and related IDs")
    if "entry" in item:
        safe_path(root, item["entry"], limit=MAX_JSON)
    if "thumbnail" in item:
        thumbnail(root, item["thumbnail"])
    if "download" in item:
        info = item["download"]
        fields(info, "url bytes sha256")
        https(info["url"])
        require("version" in item and type(info["bytes"]) is int and info["bytes"] > 0,
                "Downloads require a fixed version and a positive byte count")
        text(info["sha256"], "sha256")
        require(re.fullmatch(r"[a-fA-F0-9]{64}", info["sha256"]), "Malformed SHA-256")


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON object key")
    return obj


def read_array(root, name):
    path = safe_path(root, name, limit=MAX_JSON)
    try:
        items = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"Cannot read {name} as UTF-8 JSON ({error})") from None
    require(isinstance(items, list), f"{name} must be an array")
    return items


def load(root: Path):
    """Read and validate in deterministic v1 order, including reverse-reference integrity."""
    categories = read_array(root, "schemas/categories.json")
    for cat in categories:
        fields(cat, "id title")
        localized(cat["title"], "category")
    require([c["id"] for c in categories] == STAGES, "Unexpected category IDs or order")
    records = {}
    for directory, kind in COLLECTIONS.items():
        folder = root / directory
        if not folder.exists() and not folder.is_symlink():
            continue  # Git omits empty directories.
        safe_path(root, directory, folder=True)
        for source in sorted(folder.glob("*.json")):
            name = source.relative_to(root).as_posix()
            for i, item in enumerate(read_array(root, name)):
                try:
                    validate(root, item, kind)
                    require(item["id"] not in records, f"Duplicate ID {item['id']}")
                except ValueError as error:
                    raise ValueError(f"{name}[{i}] {error}") from None
                records[item["id"]] = item
    for item in records.values():
        missing = sorted(set(item["related"]) - records.keys())
        require(not missing, f"{item['id']} references missing records {missing}")
    return {"version": 1, "categories": categories, "items": list(records.values())}
