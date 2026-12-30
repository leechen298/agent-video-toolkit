"""Verify the standalone exercise, including the paths readers actually follow."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.links = []
        self.ids = []
        self.sections = set()
        self.feed(content)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if 'id' in fields:
            self.ids.append(fields['id'])
            if tag == 'details':
                self.sections.add(fields['id'])
        for key in ('href', 'src'):
            if key in fields:
                self.links.append(fields[key])


@unittest.skipUnless(sys.version_info >= (3, 11), 'Language review includes the Python 3.11 starter')
class ShareKit(unittest.TestCase):
    def export(self, path, ok=True):
        p = subprocess.run([sys.executable, '-IB', str(ROOT / 'examples/long-take/export.py'), path],
                           cwd=path.parent, capture_output=True, timeout=40)
        self.assertEqual(p.returncode == 0, ok, p.stderr.decode())

    def test_repeatable_and_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            zip1, zip2 = Path(d, 'first.zip'), Path(d, 'second.zip')
            self.export(zip1)
            self.export(zip2)
            self.assertEqual(zip1.read_bytes(), zip2.read_bytes())
            zip2.write_bytes(b'existing')
            self.export(zip2, ok=False)
            self.assertEqual(zip2.read_bytes(), b'existing')

    def test_offline_links_and_integrity(self):
        prefix = 'Long-Take-Kit/'
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, 'exercise.zip')
            self.export(path)
            with ZipFile(path) as z:
                files = {n.removeprefix(prefix): z.read(n) for n in z.namelist()}
                self.assertEqual(len(files), len(z.namelist()))
        manifest = files['SHA256SUMS.txt'].decode().splitlines()
        self.assertEqual(manifest, [f'{sha256(data).hexdigest()}  {name}'
                                    for name, data in sorted(files.items()) if name != 'SHA256SUMS.txt'])
        pages = {name: Page(data.decode()) for name, data in files.items() if name.endswith('.html')}
        self.assertEqual(len(pages['index.html'].sections), 26)
        for name in ('zh.html', 'ja.html'):
            self.assertEqual(pages[name].sections, pages['index.html'].sections)
        for name, data in files.items():
            self.assertNotIn(str(ROOT).encode(), data)
            self.assertFalse(name.startswith('/') or '..' in name.split('/'))
            if name in pages:
                page = pages[name]
                self.assertEqual(len(page.ids), len(set(page.ids)))
                links = page.links
            elif name.endswith('.md'):
                links = re.findall(r'\]\(([^)]+)\)', data.decode())
            else:
                continue
            for link in links:
                url = urlsplit(link)
                if url.scheme == 'https':
                    continue
                self.assertFalse(url.scheme or url.netloc)
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), url.path)) if url.path else name
                self.assertIn(target, files, (name, link))
                if url.fragment:
                    self.assertIn(url.fragment, pages[target].ids)


if __name__ == '__main__':
    unittest.main()
