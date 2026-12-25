# Find a resource and check the evidence

English · [简体中文](cli.zh-CN.md) · [日本語](cli.ja.md) · [Production guide](../production-guide/README.md) · [Local test reports](test-report.md) · [Library contract](architecture.md) · [Agent instructions](../skills/agent-video-toolkit/SKILL.md)

From the checkout root, use Python 3.10+ with its standard library. On Unix you can also run `./avt`. The reader locates the six public collections relative to the launcher and reads them on each query. It needs no database, package installation, download, account or network connection.

## Start with a production question

A model has compressed textures. Can it be used unchanged? Search by format, follow a model’s links to its tests, then compare direct import with conversion.

```sh
python3 avt check
python3 avt categories
python3 avt search KTX2 --kind catalog --tested --exclude-manual
python3 avt show tevy-street-lamp
python3 avt related tevy-street-lamp --kind benchmark
python3 avt search 街路灯 --kind benchmark
python3 avt show raw-street-lamp
python3 avt show import-street-lamp
```

The Japanese query `街路灯` (street lamp) finds the same three reports as the model’s benchmark links. With Blender 5.2.2, the original GLB failed to import even though validation reported zero errors. The validator did not cover two compressed extensions. After conversion the lamp imported, but its base sat about 10 cm below the origin. Night lighting was never tested. Compare the **input, conversion, application version and limits** with your own shot before relying on the result.

Search checks English, Simplified Chinese and Japanese together, regardless of the display language. It normalizes case and full-width forms, requires all whitespace-separated terms and ranks ID and title matches first. Select a record kind or a stage to find production methods.

```sh
python3 avt search --kind recipe --category post-production
python3 avt search --category rendering --cost free --platform macOS
python3 avt search --kind benchmark --verdict fail
python3 avt search --kind guide --limit 5
python3 avt search --help
```

| Option | Meaning |
|---|---|
| `--kind` | `catalog`, `tool`, `recipe`, `benchmark`, `showcase` or `guide` |
| `--category` | One stage ID from `avt categories`. One record may cover several stages. |
| `--type`, `--tag`, `--platform` | Subtype, exact tag or named platform. Unknown platform support does not count as a match. |
| `--cost` | `free`, `paid`, `mixed` or `unknown`. Recheck the upstream terms and license before use. |
| `--evidence` | The record’s own provenance, one of `research`, `official`, `community`, `local` or `production`. |
| `--tested` | Items named by a local or production benchmark, including unsuccessful attempts. |
| `--exclude-manual` | Skip entries tagged `manual-review`. Keep them out of automatic selection or download. Check rights separately for the intended use of any retained entry. |
| `--verdict` | Reports marked `pass`, `conditional`, `fail` or `inconclusive`. |
| `--limit` | A positive maximum result count. |
| `--lang en`, `--lang zh`, `--lang ja` | Select English (default), Simplified Chinese or Japanese for plain text. JSON keeps all three versions of localized fields. |

Filters combine with AND. An empty result means the catalog has no match. A program outside PATH can still be installed. `python3 avt doctor` reports the host OS, architecture, Python version and the presence of several command names on PATH without launching them.

## Read from another project

Use the absolute path to the local checkout's `avt` launcher. A small client can inspect references without copying the library, writing to a shared index or evaluating commands embedded in records.

```python
import json, subprocess, sys
from pathlib import Path

def read_entry(checkout: Path, record_id: str):
    result = subprocess.run(
        [sys.executable, str(checkout / "avt"), "show", record_id, "--json"],
        capture_output=True, check=True, encoding="utf-8",
    )
    return json.loads(result.stdout)
```

| Command | Standard output with `--json` |
|---|---|
| `search` | Array of full records. With no query or filters, lists every record in canonical order. |
| `show ID` | One record plus `backlinks`, an array of incoming IDs. Plain text shows outgoing → and incoming ←. |
| `related ID` | Unique adjacent records in both directions. Optional `--kind` narrows the list. |
| `categories` | Stage IDs, names in all three languages and counts. |
| `check` | Validation status with collection and category counts. |
| `doctor` | `python`, `os`, `arch` and an `on_path` map of command names to booleans. |
| `export` | Always JSON. The v1 object contains `version`, `categories` and `items`. No computed backlinks. |

Success returns 0. Missing IDs and invalid data return 1. Invalid command arguments return 2. Diagnostics use stderr. Check the status before parsing stdout. The v1 [source collection](../schemas/collection.schema.json), [record](../schemas/record.schema.json) and [export](../schemas/export.schema.json) schemas also support offline editor integrations.

## Before sharing

Run `python3 avt check` and `python3 -B -m unittest discover -s tests -p 'test_avt*.py'`. The reader validates shape, dates, ID links, relative files, URL syntax and common disclosure mistakes. Limit each collection and referenced entry to 4 MiB and each PNG or WebP preview to 512 KiB. Keep assets upstream. Inspect metadata, evidence, links, rights and screenshots manually before publication. These checks operate offline and cannot confirm that a URL is live, a conclusion is true or a license covers a specific use.
