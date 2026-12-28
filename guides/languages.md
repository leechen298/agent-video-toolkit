# Languages

English · [简体中文](languages.zh-CN.md) · [日本語](languages.ja.md) · [Contributing](../CONTRIBUTING.md)

English is the primary language for code, public names, documentation, the CLI and the initial website view. Website links with an explicit language override a saved preference. Consumer projects keep their own interface language.

- Keep one public ID across English (`en`), Simplified Chinese (`zh`, document suffix `.zh-CN.md`) and Japanese (`ja`, document suffix `.ja.md`). Record titles, summaries, section headings and paragraphs are localized. A canonical value has keys `en`, `zh`, `ja` in that order. Use one shared set of URLs, code snippets, identifiers, evidence, units and numbers. English source text is authoritative. Keep commands literal.
- Translate the meaning. In Japanese, use clear technical Japanese familiar to filmmakers. Prefer short direct headings, concise prose and consistent names. Avoid literal translations of measurements or license codes. Retain all exceptions, negative findings, review limitations and price qualifications. Never promote a lead into a tested item through translation.
- Mirror user-facing manuals with sibling files or language sections. Publish the technical guides in all three languages. Keep machine-readable schemas, licenses and agent instructions in their original language. Clearly identify technical IDs and upstream source text. Follow the public contribution checklist before publishing.
- The blank project has a single English `AGENTS.md` at its root. Keep its separate folder guide in all three languages and Traditional Chinese (`README.zh-TW.md`).
- Compare three languages in the same change. Missing translations or unreviewed changes must be resolved before a public build. The local publishing checks do not replace a human review of meaning.

## Review format

A translator can prepare an offline draft under the ignored `output/i18n/` directory. Use one JSON object per assigned batch. Each key is an existing entry ID and its value is an array of strings in this order.

```json
{"example-id":["タイトル","要約","第1節の見出し","第1節の本文","第2節の見出し","第2節の本文"]}
```

The number of values is exactly two plus twice the section count. No fields for links, tags or code. Review and merge translations into the canonical records. Never ship a separate draft or a machine-specific path.

## Keep a review in sync

1. Run `python3 -B scripts/check_languages.py --json` to list new, changed and removed IDs and manual paths against the last reviewed version. Missing languages fail validation. A record digest covers shared measurements, commands, terms and links too. A harmless reformat of JSON does not change the digest.
2. Read the English original and both translations together. Confirm technical language with the actual tool. Compare frame ranges, units, versions, commands, permissions, warnings and limitations. A wording change may require no edits to the translations. Decide this by reading each affected record. Review deleted material too.
3. After this review, run `python3 -B scripts/check_languages.py --record-reviewed`. This replaces the local checklist for **all** pending changes. Inspect its diff. Missing translations, identical sibling manuals and malformed data cannot be acknowledged. This action records a review decision. It does not evaluate translation quality.
4. Run the check without write options, then build the site. The build stops on an unreviewed change. The checklist covers the six public collections, the 18 production stages, the multilingual handoff example, the guides, the project and contributor READMEs and the tool and website manuals. A new standalone tool manual defaults to three sibling files. Shared manuals have all three languages in one file. Extend the checklist for a new type of user guide.

Review the blank project download as well. The checklist records the SHA-256 of the exact ZIP built from the blank template. Inspect the changed files, including helper scripts and empty creative documents, before acknowledging that digest. The site build refuses a changed template until review.
