"""Exercise drift and file isolation using a synthetic, offline publication."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_site import check, REPOSITORY
from avt_catalog import load


class CheckSite(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.site = self.root / "docs"
        self.assets = self.site / "assets"
        self.assets.mkdir(parents=True)
        (self.root / "schemas").mkdir()
        shutil.copy(ROOT / "schemas/categories.json", self.root / "schemas")
        (self.site / "index.html").write_text(
            '<link href="./assets/app.css" rel="stylesheet">'
            '<script src="./assets/library.js" defer></script>'
            '<script src="./assets/app.js" defer></script>', encoding="utf-8")
        (self.assets / "app.css").write_text("body{color:black}", encoding="utf-8")
        (self.assets / "app.js").write_text("void 0", encoding="utf-8")
        (self.site / "licenses.txt").write_text("Apache License\nantd 0\nReact 0", encoding="utf-8")
        (self.site / ".nojekyll").touch()
        self.data = self.assets / "library.js"
        self.data.write_text("globalThis.AVT_LIBRARY=" + json.dumps(load(self.root)) + ";\n", encoding="utf-8")

    def test_self_contained(self):
        self.assertEqual(check(self.root)["files"], 6)

    def test_source_drift(self):
        self.data.write_text("globalThis.AVT_LIBRARY={};\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "out of date"):
            check(self.root)

    def test_external_or_unordered_scripts(self):
        index = self.site / "index.html"
        html = index.read_text(encoding="utf-8")
        for src in ("https://example.org/site.js", "/outside.js", "./../outside.js"):
            with self.subTest(url=src):
                index.write_text(html.replace("./assets/app.js", src), encoding="utf-8")
                with self.assertRaises(ValueError):
                    check(self.root)
        index.write_text(html.replace(" defer", " async"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ordered"):
            check(self.root)

    def test_no_other_files(self):
        (self.assets / "debug.map").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected published"):
            check(self.root)

    def test_standalone_review_copy_is_exact_and_only_for_its_record(self):
        name = 'tools/video-review/index.html'
        for base in (self.root, self.site):
            (base / name).parent.mkdir(parents=True)
            (base / name).write_text('<title>Review</title>', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Unexpected published'):
            check(self.root)
        pair = {'en': 'Review', 'zh': '审片', 'ja': '映像確認'}
        entry = dict(id='video-review', kind='tool', type='quality-control',
                     title=pair, summary=pair, categories=['quality-control'], tags=['review'],
                     evidence='research', links=[], related=[], entry=name,
                     sections=[dict(heading=pair, body=pair)])
        (self.root / 'tools' / 'review.json').write_text(json.dumps([entry]), encoding='utf-8')
        self.data.write_text('globalThis.AVT_LIBRARY=' + json.dumps(load(self.root)) + ';\n', encoding='utf-8')
        self.assertEqual(check(self.root)['files'], 7)
        (self.site / name).write_text('changed', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Stale review page'):
            check(self.root)

    def test_no_dependencies_on_website_root(self):
        (self.assets / "app.css").write_text("body{background:url('/picture.png')}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "root path"):
            check(self.root)

    def test_publish_marker(self):
        (self.site / ".nojekyll").unlink()
        with self.assertRaisesRegex(ValueError, "nojekyll"):
            check(self.root)


class CheckManuals(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "docs"
        (self.root / "schemas").mkdir()
        self.folder = self.out / "manuals"
        self.folder.mkdir(parents=True)
        (self.root / "web/manuals").mkdir(parents=True)
        lock = json.dumps({"documents": {
            "production-guide/README.md": "test", "production-guide/README.zh-CN.md": "test",
            "production-guide/README.ja.md": "test", "README.md": "test",
            "templates/series-project/Rules/Workflow.md": "shared",
        }}).encode()
        (self.root / "schemas/languages.lock.json").write_bytes(lock)
        self.digest = hashlib.sha256(lock).hexdigest()
        for name in ("reader.css", "reader.js"):
            for base in (self.folder, self.root / "web/manuals"):
                (base / name).write_bytes(b"/* local */")
        for lang, code in (("ja", "ja"), ("en", "en"), ("zh", "zh-CN")):
            (self.folder / (lang + ".html")).write_text(
                f'<html lang="{code}"><head><meta name="avt-review" content="{self.digest}">'
                '<script src="./reader.js" defer></script><link rel="stylesheet" href="./reader.css">'
                '</head><body><article id="production"><a href="./ja.html#production">JP</a>'
                '</article></body></html>', encoding="utf-8")

    def verify(self, reviewed=True):
        from check_site import check_manuals
        with patch("check_site.language_review", return_value={"ok": reviewed}):
            return check_manuals(self.root, self.out, set())

    def test_complete_and_current(self):
        self.assertEqual(len(self.verify()), 5)
        with self.assertRaisesRegex(ValueError, "Review translations"):
            self.verify(False)
        (self.folder / "ja.html").unlink()
        with self.assertRaisesRegex(ValueError, "ja.html"):
            self.verify()

    def test_stale_styles(self):
        (self.folder / "reader.css").write_bytes(b"/* changed */")
        with self.assertRaisesRegex(ValueError, "Stale manual asset"):
            self.verify()

    def test_local_starter_requires_one_reviewed_link_per_language(self):
        # The archive builder tests check its bytes. Here the test starts with a reviewed digest.
        path = self.out / "downloads/series-project.zip"
        path.parent.mkdir()
        path.write_bytes(b"synthetic source archive")
        lock = self.root / "schemas/languages.lock.json"
        data = json.loads(lock.read_bytes())
        for base in ("README", "FORMAT", "START-HERE"):
            for ext in (".md", ".zh-CN.md", ".ja.md"):
                data["documents"]["templates/series-project/" + base + ext] = "test"
        data["documents"]["docs/downloads/series-project.zip"] = hashlib.sha256(path.read_bytes()).hexdigest()
        lock.write_text(json.dumps(data), encoding="utf-8")
        updated = hashlib.sha256(lock.read_bytes()).hexdigest()
        link = '<a href="../downloads/series-project.zip" download="series-project.zip">ZIP</a>'
        for lang in ("zh", "en", "ja"):
            page = self.folder / (lang + ".html")
            content = page.read_text(encoding="utf-8").replace(self.digest, updated)
            content = content.replace("</body>", f'<article id="series-project">{link}</article>'
                                      '<article id="first-animation"></article>'
                                      '<article id="series-format"></article></body>')
            page.write_text(content, encoding="utf-8")
        self.assertIn("downloads/series-project.zip", self.verify())
        page.write_text(content.replace('id="first-animation"', 'id="wrong-starter"'), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Missing series template"):
            self.verify()
        for invalid in ("", link * 2, link.replace("../", "/"), link.replace("download=", "title="),
                        link.replace(".zip\"", ".zip?redirect=https://example.org\"")):
            page.write_text(content.replace(link, invalid), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify()
        page.write_text(content, encoding="utf-8")
        path.write_bytes(b"stale file")
        with self.assertRaisesRegex(ValueError, "Stale series starter"):
            self.verify()

    def test_offline_source_links_need_matching_repository_files(self):
        page = self.folder / "en.html"
        original = page.read_text(encoding="utf-8")
        path = "schemas/languages.lock.json"
        url = REPOSITORY + "/blob/main/" + path
        link = f'<a href="{url}" data-checkout="{path}">Source</a>'
        html = original.replace("</article>", link + "</article>")
        page.write_text(html, encoding="utf-8")
        self.verify()
        for changed in (html.replace(path, "missing.py"), html.replace(url, "#production"),
                        html.replace(path, "../outside"), html.replace(path, "tools/%2e%2e/file")):
            page.write_text(changed, encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify()

    def test_reject_stale_unsafe_and_broken_navigation(self):
        path = self.folder / "zh.html"
        html = path.read_text(encoding="utf-8")
        for before, after in ((self.digest, "stale"), ("zh-CN", "ja"),
                              ("#production", "#missing"), ("./reader.js", "https://example.org/a.js"),
                              ("./ja.html#production", "javascript:void(0)"),
                              ("<article ", '<article onclick="x()" '), ('id="production"', 'id="other"')):
            with self.subTest(before=before, after=after):
                path.write_text(html.replace(before, after), encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.verify()


if __name__ == "__main__":
    unittest.main()
