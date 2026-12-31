"""Offline regression tests for the underwear chapter and its editorial photo register."""
from html import unescape
import json
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urlparse

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'tights-guide'
sys.path.insert(0, str(ROOT / 'scripts'))
import underwear


class UnderwearChapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'scripts/club/underwear.json').read_text('utf-8'))
        cls.models = cls.data['models']
        cls.page = (SITE / 'underwear.html').read_text('utf-8')

    def test_choices_and_offline_cards(self):
        self.assertEqual(len({m['code'] for m in self.models}), len(self.models))
        self.assertIn('data-reader="underwear"', self.page)
        for line in ('men', 'women'):
            group = [m for m in self.models if m['line'] == line]
            self.assertEqual({m['fabric'] for m in group}, {'lace', 'smooth'})
            self.assertEqual({m['cut'] for m in group}, {'briefs', 'shorts', 'thong'})
        for m in self.models:
            with self.subTest(model=m['code']):
                self.assertRegex(m['code'], r'^[A-Z0-9]+$')
                self.assertIn(m['line'], underwear.LINES)
                self.assertIn(underwear.card(m), self.page)
                self.assertGreaterEqual(len(m['photos']), 2)
                self.assertIn(m['code'], m['source'])
                self.assertEqual(urlparse(m['source']).scheme, 'https')
                self.assertTrue(m['tip'] and m['material'] and m['description'])

    def test_source_photos_and_previews(self):
        files = set()
        images = [self.data['cover'], self.data['loom']]
        images.extend(p for m in self.models for p in m['photos'])
        self.assertTrue(self.data['rights'])
        for p in images:
            self.assertTrue(p['alt'])
            self.assertNotIn(p['file'], files)
            for key, url in [('file', 'original'), ('preview', 'previewUrl')]:
                if key not in p:
                    continue
                with self.subTest(file=p[key]):
                    self.assertEqual(urlparse(p[url]).scheme, 'https')
                    self.assertIn(underwear.ROOT + p[key], self.page)
                    files.add(p[key])
                    with Image.open(SITE / underwear.ROOT / p[key]) as photo:
                        if key == 'file':
                            self.assertEqual(photo.size, (p['width'], p['height']))
                        self.assertGreaterEqual(photo.width, 600)
                        photo.verify()
        self.assertEqual(files, {f.name for f in (SITE / underwear.ROOT).iterdir() if f.is_file()})

    def test_comparisons_and_size_chart(self):
        codes = re.findall(r'<figure data-model="([^"]+)"', self.page)
        self.assertGreaterEqual(len(codes), 6)
        for code in codes:
            item = next(m for m in self.models if m['code'] == code)
            self.assertEqual([p['view'] for p in item['photos'][:2]], ['Спереди', 'Сзади'])
        self.assertEqual(next(m['line'] for m in self.models if m['code']=='WF1827'), 'unisex')
        rows = re.findall(r'<tr data-from="(\d+)" data-to="(\d+)"><th scope="row">(.*?)</th>', self.page)
        self.assertEqual(rows, [('87','95','S'), ('92','100','M'), ('97','105','L')])
        self.assertIn('autocomplete="off"', self.page)
        code = (SITE / 'underwear.js').read_text('utf-8')
        self.assertNotRegex(code, r'localStorage|sessionStorage|fetch\(|sendBeacon\(')

    def test_search_and_routes(self):
        html = (SITE / 'search.html').read_text('utf-8')
        index = json.loads(re.search(r'id="reading-index">(.*?)</script>', html, re.S)[1])
        self.assertEqual([row for row in index if row[3] == 'Бельё'], list(underwear.search_records()))
        self.assertEqual(len([row for row in index if row[3] == 'Бельё']), len(self.models))
        for stem, path in [('index',''), ('men','?line=men&fabric=lace#models'), ('guide','#compare'),
                           ('leggings','#fit'), ('men-stories','#lace')]:
            page = unescape((SITE / (stem + '.html')).read_text('utf-8'))
            self.assertIn('href="underwear.html' + path + '"', page)
        self.assertIn('underwear.html</loc>', (SITE / 'sitemap.xml').read_text('utf-8'))


if __name__ == '__main__':
    unittest.main()
