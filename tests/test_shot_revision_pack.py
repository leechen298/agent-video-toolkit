"""The portable revision guide must work outside the repository."""
import json
import subprocess
import sys
import tempfile
import unittest
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/shot_revision_pack.py'


class Reader(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.ids = []
        self.links = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'details':
            self.ids.append(attributes['id'])
        if tag == 'a':
            self.links.append(attributes['href'])
        if 'src' in attributes:
            raise ValueError('Guide pages must not load external resources')


class ShotRevisionPack(unittest.TestCase):
    def export(self, destination, success=True):
        run = subprocess.run([sys.executable, '-IB', str(SCRIPT), '--out', str(destination)],
                             cwd=destination.parent, capture_output=True, timeout=30)
        self.assertEqual(run.returncode == 0, success, run.stderr.decode())

    def test_portable_guide(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            out = work / 'book'
            self.export(out)
            with ZipFile(out / 'shot-revision.zip') as archive:
                self.assertIsNone(archive.testzip())
                names = archive.namelist()
                self.assertEqual(len(names), len(set(names)))
                for name in names:
                    self.assertTrue(name.startswith('shot-revision/'))
                    self.assertNotIn('..', Path(name).parts)
                    self.assertNotIn('__pycache__', name)
                archive.extractall(work / 'unpacked')
            book = work / 'unpacked' / 'shot-revision'

            def snapshot(root):
                return {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()}

            self.assertEqual(snapshot(book), snapshot(out / 'shot-revision'))
            self.assertIn('copy-clock', (book / 'tools/video-review/index.html').read_text())
            self.assertTrue((book / 'LICENSE').is_file())
            expected = set()
            for folder in ('recipes', 'benchmarks'):
                for path in (ROOT / folder).glob('*.json'):
                    for item in json.loads(path.read_text()):
                        if '质感复盘' in item['tags'] or '镜头返修' in item['tags']:
                            expected.add(item['id'])
            expected.update({'fir-tree-uv', 'raw-street-lamp', 'crane-footprint', 'finish-controls'})
            items = {}
            for folder in ('recipes', 'benchmarks', 'tools'):
                for path in (book / folder).glob('*.json'):
                    for item in json.loads(path.read_text()):
                        items[item['id']] = item
                        if 'entry' in item:
                            self.assertTrue((book / item['entry']).is_file())
            self.assertTrue(expected <= items.keys())
            self.assertTrue({'video-review', 'motion-compare', 'cut-trace'} <= items.keys())
            for lang, suffix in [('en', ''), ('zh', '.zh-CN'), ('ja', '.ja')]:
                page = (book / ('index' + suffix + '.html')).read_text()
                parsed = Reader(page)
                self.assertCountEqual(parsed.ids, list(items))
                self.assertIn('type="search"', page)
                self.assertIn('?lang=' + lang, page)
                for item in items.values():
                    self.assertIn(escape(item['title'][lang]), page)
                    for link in item['links']:
                        self.assertIn(link['url'], parsed.links)
                    if 'command' in item:
                        self.assertIn(escape(item['command']), page)
                for href in parsed.links:
                    u = urlsplit(href)
                    if u.scheme:
                        self.assertEqual(u.scheme, 'https')
                    elif u.fragment:
                        self.assertIn(u.fragment, items)
                    else:
                        self.assertTrue((book / u.path).is_file(), href)
            demo = subprocess.run([sys.executable, '-IB', 'examples/finish-controls/demo.py'],
                                  cwd=book, capture_output=True, check=True, timeout=10)
            self.assertEqual(json.loads(demo.stdout)['max_highlight_step'], 145)
            result = subprocess.run([sys.executable, '-IB', 'tools/cut-trace/trace.py',
                                     'examples/video-review/review.json', 'examples/cut-trace/ranges.csv'],
                                    cwd=book, capture_output=True, check=True, timeout=10)
            self.assertTrue(json.loads(result.stdout)['notes'])

    def test_reproducible_and_exclusive(self):
        with tempfile.TemporaryDirectory() as folder:
            one, two = Path(folder, 'one'), Path(folder, 'two')
            self.export(one)
            self.export(two)
            target = one / 'shot-revision.zip'
            self.assertEqual(target.read_bytes(), (two / target.name).read_bytes())
            target.write_bytes(b'keep this')
            self.export(one, success=False)
            self.assertEqual(target.read_bytes(), b'keep this')


if __name__ == '__main__':
    unittest.main()
