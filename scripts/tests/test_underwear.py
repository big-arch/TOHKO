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
        cls.payload = json.loads(re.search(r'id="uw-guide"[^>]*>(.*?)</script>', cls.page, re.S)[1])

    def test_choices_and_offline_cards(self):
        self.assertEqual(len({m['code'] for m in self.models}), len(self.models))
        self.assertIn('data-reader="underwear"', self.page)
        for line in ('men', 'women'):
            group = [m for m in self.models if m['line'] == line]
            self.assertTrue({'lace', 'smooth'} <= {m['fabric'] for m in group})
            self.assertTrue({'briefs', 'shorts', 'thong'} <= {m['cut'] for m in group})
        self.assertGreaterEqual(len(self.models), 130)
        self.assertGreaterEqual(sum(m['line']=='men' and m['fabric']=='lace' for m in self.models), 15)
        self.assertEqual({m['cut'] for m in self.models}, set(underwear.CUTS))
        self.assertEqual({m['fabric'] for m in self.models}, set(underwear.FABRICS))
        for m in self.models:
            with self.subTest(model=m['code']):
                self.assertRegex(m['code'], r'^[A-Z0-9]+$')
                self.assertIn(m['line'], underwear.LINES)
                self.assertEqual(underwear.card(m), re.search(
                    rf'<article id="{m["code"]}" .*?</article>', self.page, re.S)[0])
                self.assertGreaterEqual(len(m['photos']), 2)
                self.assertIn(m['code'], m['source'])
                self.assertEqual(urlparse(m['source']).scheme, 'https')
                self.assertTrue(m['tip'] and m['material'] and m['description'])

    def test_source_photos_and_previews(self):
        files = set()
        images = [self.data['cover'], self.data['loom']]
        images.extend(p for m in self.models for p in m['photos'])
        self.assertTrue(self.data['rights'])
        self.assertEqual(len({p['original'] for p in images}), len(images))
        self.assertGreaterEqual(len(images), 398)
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
        self.assertNotRegex(code, r'sessionStorage|fetch\(|sendBeacon\(')
        self.assertEqual(code.count('localStorage.setItem'), 1)
        self.assertIn('localStorage.setItem(STORE, JSON.stringify(next))', code)
        self.assertNotRegex(code, r'(localStorage|route\(|localURL\().*(uw-hips|measure\.value)')

    def test_outfit_sources_and_fallbacks(self):
        from collections_index import combined
        items = combined(SITE, underwear.read(SITE / 'data/catalog.json'))['items']
        guide = underwear.read(underwear.HERE / 'underwear-guide.json')
        models = {m['code']: m for m in self.models}
        looks, legs = underwear.prepare_looks(guide, models, items, SITE)
        self.assertGreaterEqual(len(looks), 23)
        self.assertGreaterEqual(len([s for s in looks if models[s['code']]['line'] == 'men'
                                     and models[s['code']]['fabric'] == 'lace']), 10)
        self.assertEqual({models[x['code']]['line'] for x in looks}, set(underwear.LINES))
        self.assertEqual(len({x['id'] for x in looks}), len(looks))
        self.assertEqual(len({(x['code'],x['leg']) for x in looks}), len(looks))
        for x in looks:
            item = models[x['code']]
            leg = legs[x['leg']]
            if item['cut'] == 'belt':
                self.assertEqual(leg['kind'], 'чулки')
            self.assertTrue((SITE / leg['thumbnail']).is_file())
            self.assertTrue(leg['title'] and x['text'] and x['tip'])
            for code in x.get('extras', ()):
                self.assertIn(code, models)
        self.assertEqual(self.payload['looks'], looks)
        self.assertEqual(self.payload['legs'], legs)
        changed = [dict(i, imageNeedsReview=True) if i['id'] == looks[0]['leg'] else i for i in items]
        reduced, _ = underwear.prepare_looks(guide, models, changed, SITE)
        self.assertNotIn(looks[0], reduced)
        self.assertIn(looks[-1], reduced)
        for code, name, title, tip in guide['atlas']:
            self.assertIn(name, [p['file'] for p in models[code]['photos']])
            self.assertTrue(title and tip)
        for preset in guide['compare']:
            self.assertEqual(len(set(preset['codes'])), 2)
            for code in preset['codes']:
                self.assertIn(code, models)

    def test_chart_is_article_specific(self):
        charts = self.payload['charts']
        self.assertGreaterEqual(len(charts), 85)
        self.assertNotIn('402888', charts)
        self.assertNotIn('RGC1294', charts)
        self.assertNotIn('LL', [x[0] for x in charts['WT8822']['hips']])
        self.assertIn(['LL',102,110], charts['WT8823']['hips'])
        self.assertEqual(charts['WT3888']['waist'], [['M',76,84],['L',84,94]])
        self.assertEqual(charts['WT8000']['waist'], [['S-LL',68,104]])
        self.assertIn(['3L',104,112], charts['GF2300']['waist'])
        self.assertIn(['3L',104,114], charts['GT3111']['waist'])
        self.assertIn(['S',91,95], charts['SI70V2']['hips'])
        self.assertIn(['M',87,95], charts['PPA112']['hips'])
        for model in self.models:
            if not model.get('chart'):
                continue
            chart = charts[model['code']]
            self.assertIn(urlparse(chart['link']).hostname, ('www.intimissimi.com', 'store.wacoal.jp'))
            for size, lo, hi in chart.get('hips', []) + chart.get('waist', []):
                self.assertLess(lo, hi)
                self.assertIn(size, model['sizes'])

    def test_video_and_static_anchors(self):
        ids = re.findall(r'\sid="([^"]+)"', self.page)
        self.assertEqual(len(ids), len(set(ids)))
        for ref in re.findall(r'href="#([^"]+)"', self.page):
            self.assertIn(ref, ids)
        videos = {v['id'] for v in underwear.read(SITE/'data/videos.json') if v['provider']=='youtube'}
        links = re.findall(r'class="uw-film" href="videos.html\?video=([\w-]+)#video-player"', self.page)
        self.assertEqual(len(links), len(set(links)))
        self.assertGreaterEqual(len(links), 3)
        self.assertTrue(set(links) <= videos)
        self.assertIn('prefers-reduced-motion:reduce',(SITE/'underwear.css').read_text('utf8'))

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
