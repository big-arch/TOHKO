"""The wardrobe, catalogue and film sections share the same stable identifiers."""
import json
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import parse_qs, urlsplit
from html import unescape

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'tights-guide'
sys.path.insert(0, str(ROOT / 'scripts'))
import runway
from collections_index import combined
from video_feed import classify, shelves, validate_config


class WardrobeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.labels, clips, cls.looks = runway.load(SITE)
        cls.clips = {c['id']: c for c in clips}

    def test_wardrobe_scenes_and_cross_links(self):
        ids = {item['image'] for item in self.looks}
        self.assertEqual(len(ids), len(self.looks))
        self.assertGreaterEqual(len(ids), 55)
        self.assertTrue(ids <= self.labels.keys() | runway.ART.keys())
        for look in self.looks:
            self.assertIn(look['video'], self.clips)
            self.assertTrue(set(look['scenes']) <= runway.SCENES.keys())
            self.assertTrue(set(look['tags']) & runway.PIECES.keys())
            self.assertGreater(len(look['wear']), 55)
            self.assertGreater(len(look['fit']), 36)
        for who in ('men', 'women'):
            outfits = [o for o in self.looks if o['sex'] == who]
            self.assertTrue(all(any(scene in o['scenes'] for o in outfits) for scene in runway.SCENES))
            self.assertTrue(all(any(piece in o['tags'] for o in outfits) for piece in runway.PIECES))
        for page in ('style', 'leggings', 'men'):
            text = (SITE / f'{page}.html').read_text('utf-8')
            for anchor in ('rw-viewer', 'cinema', 'wardrobe', 'new-models'):
                self.assertEqual(text.count(f'id="{anchor}"'), 1, (page, anchor))
            expected = {row['image'] for row in self.looks
                        if page == 'style' or (page == 'men' and row['sex'] == 'men')
                        or (page == 'leggings' and set(row['tags']) & {'cycling', 'leggings'})}
            displayed = re.findall(r'<article class="rw-card" data-set="([^"]+)"', text)
            self.assertEqual(set(displayed), expected)
            self.assertEqual(len(displayed), len(expected))
            for link in re.findall(r'href="(videos\.html\?video=[^"]+)"', text):
                params = parse_qs(urlsplit(unescape(link)).query)
                self.assertIn(params['video'][0], self.clips)
                if params.get('section'):
                    self.assertIn(params['section'][0], shelves(self.clips[params['video'][0]]))

    def test_real_dates_and_media_for_the_new_collections(self):
        for which in ('leggings', 'men', 'style'):
            view = runway.newest(self.labels, which)
            for key, html in re.findall(r'<div data-sample="(\w+)">(.*?)</a></div>', view, re.S):
                ids = re.findall(r'catalog\.html\?product=([\w-]+)', html)
                self.assertEqual(len(ids), len(set(ids)))
                rows = [self.labels[ident] for ident in ids]
                dates = [row['listedAt'] for row in rows]
                self.assertEqual(dates, sorted(dates, reverse=True))
                for row in rows:
                    self.assertEqual(row['productKind'], runway.PIECES[key].lower())
                    if which == 'men':
                        self.assertEqual(row['gender'], 'men')
        for key in runway.ART:
            for suffix in ('', '-480'):
                self.assertTrue((SITE / f'assets/runway/{key}{suffix}.webp').is_file())

    def test_storefront_assets_and_separate_retail_prices(self):
        retail = runway.read(SITE / 'data/catalog.json')
        combined_items = combined(SITE, retail)['items']
        self.assertEqual(len(combined_items), len({v['id'] for v in combined_items}))
        self.assertTrue(set(self.labels) <= {item['id'] for item in combined_items})
        self.assertGreaterEqual(len(self.labels), 504)
        for item in combined_items:
            if item.get('origin') not in ('archive', 'label'):
                continue
            self.assertIsNone(item['priceRub'])
            self.assertTrue(item['source'].startswith('https://'))
            for photo in [item, *item.get('photos', [])]:
                for path in (photo['image'], photo['thumbnail']):
                    self.assertTrue((SITE / path).is_file(), path)
        self.assertFalse(any(item.get('origin') in ('label', 'archive') for item in retail['items']))

    def test_shelves_and_direct_playable_guides(self):
        validate_config(runway.read(SITE / 'data/video-sources.json'))
        for guide, section in (('tonko-men','men'), ('tonko-layers','cycling'), ('tonko-light','shine')):
            row = self.clips[guide]
            self.assertIn(section, shelves(row))
            self.assertEqual(row['provider'], 'native')
            self.assertEqual(row['streamUrl'], f'assets/video/{guide}.mp4')
            self.assertIn(b'ftyp', (SITE / row['streamUrl']).read_bytes()[:24])
        cases = {
            'Мужские велосипедки в зале': {'leggings','men','cycling'},
            'Men’s running half tights': {'leggings','cycling','men'},
            'Обзор блестящих колготок': {'tights','shine'},
            'Лосины поверх колготок': {'leggings','tights'},
            'Мужские тайтсы для бега': {'leggings','men'},
            'Ladies shiny leggings': {'leggings','shine'},
            'Велосипед и летние шорты': set(),
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                self.assertEqual(set(shelves({'id':'x','title':title})), expected)
        self.assertFalse(classify('Kids leggings for school'))
        self.assertFalse(classify('30% off new running tights'))
        self.assertFalse(classify('Блузки и юбки', description='В продаже колготки'))
        self.assertTrue(classify('Как выбрать леггинсы для дома'))
        self.assertTrue(classify('Biker shorts try-on', profile='fashion-review'))


if __name__ == '__main__':
    unittest.main()
