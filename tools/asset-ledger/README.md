# Asset ledger

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Schema](manifest.schema.json) · [Demo](../../examples/asset-ledger/demo.py) · [Tests](../../examples/asset-ledger/test_ledger.py) · [Measured results](../../benchmarks/asset-ledger.json)

Trace the impact of replacing a file, from its immediate derivatives to every declared shot and delivery that uses it. Keep one local manifest per project. This reader does not scan directories, follow links, change files or make deletion decisions.

## Run

Use Python 3.10+ on POSIX with directory descriptors and O_NOFOLLOW. Tested on macOS arm64. No pip packages, setup, network calls or project database. Run from the repository root.

```sh
python3 -B examples/asset-ledger/demo.py
python3 -B examples/asset-ledger/demo.py --sample
python3 -B examples/asset-ledger/test_ledger.py -v
```

The demo creates six records in a temporary project and cleans up. The second command only prints the corresponding sample manifest. For your own inventory, save an adapted manifest in the private project, then replace the example path below.

```sh
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --impact palette
python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --json
python3 -B avt export | python3 -B tools/asset-ledger/asset_ledger.py project/ledger.json --catalog - --json
```

## First inventory

Here is a smaller manifest for one local file and one logical shot. Replace the path, origin and review notes. The example deliberately omits the size and digest. The first run prints the actual values and returns 1 so the operator can review the source and record a baseline. Never automatically replace a trusted baseline after an unexpected mismatch.

```json
{
  "version": 1,
  "root": ".",
  "assets": [
    {
      "id": "palette",
      "kind": "original",
      "path": "palette.txt",
      "source": {"status": "pending", "note": "Confirm the supplied revision"},
      "rights": {"status": "pending", "note": "Check allowed uses"},
      "depends_on": []
    },
    {
      "id": "intro",
      "kind": "shot",
      "source": {"status": "reviewed", "note": "Local shot plan"},
      "rights": {"status": "pending", "note": "Review input terms"},
      "depends_on": ["palette"]
    }
  ]
}
```

| Field | Rule |
| --- | --- |
| `version`, `root` | Version 1. Root is the manifest folder (`.`) or one of its subfolders. |
| `id` | Unique local key. Start with an ASCII letter or digit. Later characters may also include a period, hyphen or underscore. |
| `kind`, `depends_on` | `original` has no dependencies. For `derived`, `shot` and `delivery`, list at least one direct input ID without duplicates. |
| `path` | Unique regular file below root. Required for originals and derivatives. Shots and deliveries may be logical records. |
| `bytes`, `sha256` | For a file, supply both a nonnegative byte count and a 64-character lowercase hexadecimal digest. Omit both for the initial measurement. |
| `source`, `rights` | Each needs a nonempty `note` and a `status` of `pending` or `reviewed`. Rights can also be `restricted`. |
| `public_id` | Optional AVT record ID. A link is a reference only. |

## Read the results

- `--impact ID` returns immediate consumers and all other reachable consumers. A node reached directly and indirectly appears once as direct. The tool reports missing dependencies and actual cycle members. Unlisted files or uses inside other formats are unknown.
- `--catalog FILE` or `--catalog -` checks optional public IDs against one explicit AVT v1 export. Without an export, any such links stay unchecked. A match confirms ID membership only. It cannot establish file identity, license validity, or compatibility.
- `--json` prints a deterministic report. A valid inventory distinguishes `errors` from `reviews`. `integrity_ok` means no detected errors. Exit 0 and `ok` require no errors or pending reviews. Exit 1 covers findings or unreadable inputs. Argument syntax errors return 2. `--version` prints the version and exits.
- Duplicate candidates use the measured size and SHA-256 of readable files. Logical bytes count each listed path. Unique content bytes count a size/digest pair once. Clones, hard links, filesystem overhead, distinct rights and unrecorded consumers prevent inferring savings or safe removal.

## Python API

Add `tools/asset-ledger` to the module path and call `asset_ledger.audit(manifest, impact=None, catalog=None)`. The last two arguments are keyword-only. Invalid configuration can raise `ValueError` or `OSError`.

Use trusted, stable local directories. Supply physical paths to the manifest and optional export. The reader refuses symlinks in any component, including system aliases. For relative asset names use forward slashes without dot segments. Each JSON input is limited to 32 MiB. Asset bytes are streamed. No project-wide snapshot is taken. Keep reports private because they include relative names, checksums and relationships. Review notes are read for completeness but omitted from reports.
