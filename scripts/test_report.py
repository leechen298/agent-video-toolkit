"""Run a fixed set of synthetic examples locally and print a compact reproduction report."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
BASIC = {
    "cut-clock": (EXAMPLES / "production/check_cut.py", EXAMPLES / "production/cut.json"),
    "asset-ledger": (EXAMPLES / "asset-ledger/demo.py", "--json"),
}
OPTIONAL = {
    "gltf-inspector": (EXAMPLES / "gltf-inspector/triangle.py",),
    "media-packager": (EXAMPLES / "media/demo.py",),
    "exr-check": (EXAMPLES / "exr-check/demo.py",),
}
LIMITS = "Local synthetic fixtures only. Review before sharing. Visual quality and production approval are out of scope."


def version(value):
    """Suppress arbitrary build metadata, e.g. a path from a custom binary."""
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,5}){0,3}(?:-dev(?:\.[0-9]{1,5}){1,3})?", value):
        return value
    return "unknown"


def count(items):
    if not isinstance(items, list):
        raise ValueError("Expected an array")
    return len(items)


def measurements(name, data, versions):
    """Project only fixed, checked numeric fields. Never forward demo text or paths."""
    if name == "cut-clock":
        touch = data["shots"]["hands"]["events"]["touch"]
        values = dict(frames=data["frames"], samples=data["samples"],
                      touch_frame=touch["frame"], touch_sample=touch["sample"])
        expected = (144, 288000, 84, 168000)
        valid = data["edit"] == "card-pass-v1"
    elif name == "asset-ledger":
        versions["asset-ledger"] = version(data["version"])
        summary = data["summary"]
        values = dict(records=summary["records"], files=summary["read_files"],
                      read_bytes=summary["logical_bytes_read"], unique_bytes=summary["unique_content_bytes"],
                      duplicate_groups=count(data["duplicate_candidates"]),
                      direct=count(data["impact"]["direct"]), indirect=count(data["impact"]["indirect"]))
        expected = (6, 3, 28, 21, 1, 2, 2)
        valid = data["ok"] is True and data["integrity_ok"] is True
    elif name == "gltf-inspector":
        versions["gltf-validator"] = version(data["validator"])
        values = dict(meshes=data["counts"]["meshes"], nodes=data["counts"]["nodes"],
                      extensions_before=len(data["before"]), extensions_after=len(data["after"]))
        expected = (1, 1, 1, 0)
        valid = data["ok"] is True and data["before"] == ["KHR_mesh_quantization"] and data["after"] == []
    elif name == "media-packager":
        values = dict(frames=data["decode"]["frames"], packets=data["timestamps"]["packets"],
                      audio_tracks=count(data["audio"]), subtitle_tracks=count(data["subtitles"]))
        expected = (48, 48, 2, 2)
        checks = ("packet_count", "packet_payloads", "packet_timing", "codec", "extradata")
        valid = (data["ok"] is True and data["video"]["mode"] == "copy"
                 and data["decode"]["ok"] is True and data["timestamps"]["ok"] is True
                 and data["inputs_unchanged"] is True and data["overwrite_refused"] is True
                 and all(data["matches"][key] is True for key in checks))
    else:
        versions.update(openexr=version(data["openexr"]), numpy=version(data["numpy"]))
        issue = data["expected_failure"]
        width, height = data["resolution"]
        values = dict(width=width, height=height, coverage=data["coverage"], opaque=data["opaque"],
                      selected=data["selected"], channels=data["all"], detected_nonfinite=issue["count"])
        expected = (6, 4, 0.666667, 0.333333, 8, 16, 1)
        valid = (data["ok"] is True and data["inputs_unchanged"] is True
                 and issue["code"] == "nonfinite" and issue["first_xy"] == [3, 1])
    if not valid or any(type(a) is not type(b) or a != b for a, b in zip(values.values(), expected, strict=True)):
        raise ValueError("Unexpected fixture result")
    return values


def call(command, env, timeout):
    return subprocess.run(command, cwd=env["TMPDIR"], env=env, capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=timeout)


def prerequisites(name, env, versions):
    if name == "gltf-inspector":
        modules = ROOT / "tools/gltf-inspector/node_modules"
        packages = ("@gltf-transform/core", "@gltf-transform/extensions", "@h00w/basis-universal-transcoder",
                    "gltf-validator", "meshoptimizer", "pngjs")
        if any(not (modules / key / "package.json").is_file() for key in packages):
            return "missing-gltf-dependencies"
        programs = ("node",)
    elif name == "media-packager":
        programs = ("ffmpeg", "ffprobe")
    else:
        return None
    for binary in programs:
        if not shutil.which(binary, path=env["PATH"]):
            return "missing-" + binary
        result = call([binary, "--version" if binary == "node" else "-version"], env, 8)
        if result.returncode:
            raise OSError("Version probe failed")
        match = re.match(r"(?:v|ff(?:mpeg|probe) version n?)([0-9.]+)(?:\s|-|$)", result.stdout.decode(errors="ignore"))
        versions[binary] = version(match.group(1) if match else None)
    return None


def run_example(name):
    args = BASIC[name] if name in BASIC else OPTIONAL[name]
    start = monotonic()
    versions = {}
    row = dict(id=name, status="failed", versions=versions)
    try:
        with TemporaryDirectory() as work:
            env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
            path = os.environ.get("PATH", os.defpath).split(os.pathsep)
            env.update(PATH=os.pathsep.join(p for p in path if os.path.isabs(p)),
                       TMPDIR=work, TEMP=work, TMP=work, HOME=work, PYTHONDONTWRITEBYTECODE="1")
            reason = prerequisites(name, env, versions)
            if reason:
                row.update(status="skipped", reason=reason)
            else:
                command = [sys.executable, "-I", "-B", *args]
                proc = call(command, env, 90)
                if proc.returncode:
                    # The EXR helper reports an unavailable binding as a structured error.
                    if name == "exr-check" and proc.returncode == 1 and is_missing_exr(proc.stdout):
                        row.update(status="skipped", reason="missing-openexr-or-numpy")
                    else:
                        row.update(reason="example-failed", exit_code=proc.returncode)
                else:
                    data = json.loads(proc.stdout)
                    row.update(status="passed", measurements=measurements(name, data, versions))
    except subprocess.TimeoutExpired:
        row.update(status="failed", reason="timeout")
    except OSError:
        row.update(status="failed", reason="environment-error")
    except (ValueError, KeyError, TypeError, IndexError, RecursionError):
        row.update(status="failed", reason="unexpected-result")
    if row["status"] == "failed":
        row.pop("measurements", None)
    row["duration_ms"] = round((monotonic() - start) * 1000)
    return row


def is_missing_exr(raw):
    try:
        data = json.loads(raw)
        return data["ok"] is False and data["issues"][0]["code"] == "dependencies"
    except (ValueError, TypeError, KeyError, IndexError):
        return False


def report(extended=False):
    machine = platform.machine().lower()
    env = dict(system={"linux": "Linux", "darwin": "macOS", "win32": "Windows"}.get(sys.platform, "other"),
               arch=machine if machine in {"amd64", "x86_64", "arm64", "aarch64", "i386", "i686"} else "other",
               python=".".join(map(str, sys.version_info[:3])))
    examples = {**BASIC, **OPTIONAL} if extended else BASIC
    date = datetime.now(timezone.utc).date().isoformat()
    results = [run_example(name) for name in examples]
    summary = {key: sum(row["status"] == key for row in results) for key in ("passed", "failed", "skipped")}
    return dict(version=1, date_utc=date, scope="all" if extended else "basic",
                environment=env, results=results, summary=summary, limits=LIMITS)


def human(data):
    env = data["environment"]
    lines = [f"AVT v1 | {data['date_utc']} UTC | {data['scope']} | {env['system']} {env['arch']} Python {env['python']}"]
    for result in data["results"]:
        details = {**result["versions"], **result.get("measurements", {})}
        if "exit_code" in result:
            details["exit_code"] = result["exit_code"]
        values = " ".join(f"{k}={v}" for k, v in details.items())
        reason = f" {result['reason']}" if "reason" in result else ""
        lines.append(f"{result['status']:7} {result['id']} {result['duration_ms']}ms{reason} {values}".rstrip())
    lines.append("  ".join(f"{n} {status}" for status, n in data["summary"].items()))
    return "\n".join([*lines, data["limits"]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage()
        self.exit(2)


def main(argv=None):
    parser = Parser(prog="test_report.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--all", action="store_true", help="Also try the local glTF, media and EXR examples.")
    parser.add_argument("--json", action="store_true", help="Print a single machine-readable JSON object.")
    options = parser.parse_args(argv)
    data = report(options.all)
    print(json.dumps(data, allow_nan=False, separators=(",", ":")) if options.json else human(data))
    return 1 if data["summary"]["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
