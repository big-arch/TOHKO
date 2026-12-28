"""Exercise fresh, repeated, interrupted and unsafe storefront responses without network I/O."""
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collections_index import combined
from label_arrivals import SHOPS, cdn_prefix, refresh_labels

NOW = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
SHOP = SHOPS[0]
PHOTO = cdn_prefix(SHOP) + 'files/satin.jpg?v=2'


def product(**fields):
    return dict({
        'title': 'Satin Meggings', 'id': 17416, 'handle': 'satin-meggings',
        'published_at': '2026-12-29T06:00:00+02:00', 'images': [{'src': PHOTO}],
    }, **fields)


class ShopTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)
        (self.site / 'data').mkdir()
        self.seed = {'id': 'label-kapow-12563', 'brand': 'Kapow Meggings', 'brandSlug': 'kapow-meggings',
                     'model': 'Rib', 'source': 'https://kapowmeggings.com/products/rib', 'imageSource': PHOTO.replace('satin', 'rib')}
        (self.site / 'data/label-collection.json').write_text(json.dumps({
            'checkedAt': '2026-12-28T04:00:00Z', 'items': [self.seed],
        }), 'utf-8')
        out = BytesIO()
        Image.new('RGB', (420, 600), 'navy').save(out, format='JPEG')
        self.photo, self.calls = out.getvalue(), []

    def run_import(self, products, old=None):
        def request(url, allowed, limit):
            self.assertTrue(url.startswith(allowed[0]))
            self.calls.append(url)
            if 'products.json?' in url:
                if products is None:
                    raise TimeoutError
                return json.dumps({'products': products}).encode()
            return self.photo
        return refresh_labels(self.site, old or {}, NOW, request, shops=(SHOP,))

    def test_lossless_refresh_with_duplicate_id_and_cover(self):
        result = self.run_import([product(), product(), product(title='Black Tights', id=13425,
                                  handle='black', images=[{'src': PHOTO.replace('satin', 'black')}])])
        self.assertEqual(result['sources'][0]['added'], 1)
        row, = result['items']
        self.assertEqual((row['productKind'], row['listedAt'], row['gender']), ('легинсы', '2026-12-29', 'men'))
        self.assertIsNone(row['den'])
        self.assertIsNone(row['priceRub'])
        for field, width in [('image', 420), ('thumbnail', 320)]:
            with Image.open(self.site / row[field]) as cover:
                self.assertEqual((cover.format, cover.width), ('WEBP', width))
        previous = self.run_import([product()], result)
        self.assertEqual(previous['sources'][0]['added'], 0)
        after = self.run_import(None, previous)
        self.assertEqual(after['items'], result['items'])
        self.assertEqual(after['sources'][0]['status'], 'error')
        (self.site / 'data/publisher-feed.json').write_text(json.dumps({'labelArrivals': after}), 'utf-8')
        self.assertEqual([r['id'] for r in combined(self.site, {'items': []})['items']], [self.seed['id'], row['id']])

    def test_untrusted_images_old_publications_and_off_topic_excluded(self):
        bad = [PHOTO.replace('/1461/', '/1001/'), PHOTO.replace('/files/satin', '/files/../other'),
               PHOTO.replace('https:', 'http:'), PHOTO + '&other=1', PHOTO.replace('.jpg', '.svg')]
        products = [product(images=[{'src': src}]) for src in bad]
        products += [product(title='Kids Gloss Tights'), product(title='Cycling Vest'), product(tags=['teen']),
                     product(published_at='2026-12-28T04:00:00Z'), product(published_at='2027-01-01T00:00:00Z'),
                     product(images=[]), product(handle='a/../b'), product(id=12563), product(title='Clearance Tights'),
                     product(published_at=None), product(handle='rib'), product(title='Rib'), None]
        self.assertEqual(self.run_import(products)['items'], [])
        self.assertEqual(len(self.calls), 1)

    def test_editorial_outage_keeps_its_date_and_allows_storefronts(self):
        import auto_content
        path = self.site / 'data/publisher-feed.json'
        original = {'checkedAt':'2026-12-22T00:00:00Z','items':[{'id':'kept'}], 'sources':[]}
        path.write_text(json.dumps(original), 'utf8')
        media = self.site / 'data/editorial-media.json'
        media.write_text('[]', 'utf8')
        additions = self.run_import([product()])
        with patch.object(auto_content, 'SITE', self.site), patch.object(auto_content, 'collect', side_effect=RuntimeError), \
                patch('label_arrivals.refresh_labels', return_value=additions), patch('builtins.print'):
            auto_content.refresh()
        saved = json.loads(path.read_text('utf8'))
        self.assertEqual(saved.pop('labelArrivals'), additions)
        self.assertEqual(saved, original)
        self.assertEqual(media.read_text('utf8'), '[]')

    def test_bad_cover_does_not_publish_a_broken_card(self):
        self.photo = b'not a photograph'
        result = self.run_import([product(title='Biker Shorts')])
        self.assertEqual(result['items'], [])
        self.assertEqual(result['sources'][0]['photoErrors'], 1)
        self.assertFalse((self.site / 'assets').exists())

    def test_explicit_density_and_sport_types(self):
        for title, kind, den in [('30 denier tights', 'колготки', 30), ('Biker Shorts', 'велосипедки', None),
                                 ('Running tights', 'легинсы', None), ('10–20 DEN Tights', 'колготки', None)]:
            with self.subTest(title=title):
                row, = self.run_import([product(title=title)])['items']
                self.assertEqual((row['productKind'], row['den']), (kind, den))


if __name__ == '__main__':
    unittest.main()
