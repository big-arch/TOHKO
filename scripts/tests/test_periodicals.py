"""Offline guarantees for the regular reader editions. No live APIs or external model."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collection_objects as museum
from editorial_topics import eligible, submission_order, topics, editorial_brief, profile_story
import market_history as prices
import periodicals


class TopicTests(unittest.TestCase):
    def test_editorial_subjects_are_separate_from_the_publisher(self):
        self.assertEqual(topics(dict(source='Hosiery Museum', title='Как выбрать цвет')), [])
        self.assertEqual(topics(dict(title='История появления колготок')), ['history'])
        self.assertEqual(topics(dict(title='How a factory in Italy makes hosiery')), ['business'])
        self.assertEqual(topics(dict(title='История бренда', displayTitle='Как менялись продажи')), ['history','business'])
        self.assertEqual(topics(dict(title='Скидки на пару колготок, цена 200 рублей')), [])
        self.assertFalse(eligible({'topics': ['business']}, 'history'))
        self.assertTrue(eligible({'topics': ['business']}, 'business'))
        self.assertTrue(eligible({'men': True, 'topics': ['history']}, 'men'))
        self.assertIn('хронологию', editorial_brief(dict(title='История чулок')))
        self.assertIn('валюту', editorial_brief(dict(title='Как менялась выручка')))

    def test_profiles_are_about_people_and_creative_teams(self):
        for title in ('Илеана и её фабрика','Как балерина показывает колготки','Meet The Makers','A Letter from Our Founder'):
            self.assertTrue(profile_story({'title':title}),title)
        self.assertTrue(profile_story({'title':'Колготки с узором','summary':'Дизайнер Анна Орлова показывает новую форму.'}))
        for title in ('Оборудование для фабрики','Знакомьтесь, новые колготки','Как выбрать балетки','Новая упаковка'):
            self.assertFalse(profile_story({'title':title,'source':'Founder Magazine'}),title)

    def test_prefer_missing_beat_then_different_sources(self):
        def item(i, publisher, title):
            return dict(id=str(i), publishedAt=f'2026-12-{i:02}', url=f'https://{publisher}.example/{i}', title=title)
        latest = item(6, 'journal', 'Мода сегодня')
        rows = [item(4, 'journal', 'Летние образы'), item(3, 'factory', 'История бренда'),
                item(2, 'archive', 'История появления колготок'), item(5, 'factory', 'Экспорт и спрос'),
                item(1, 'third', 'Плотность')]
        result = submission_order(rows, [item(7, 'report', 'Прибыль фабрики'), latest], {'3': {}})
        self.assertEqual(result[0], rows[2])
        self.assertEqual(result[1], rows[3])
        self.assertEqual(result[2], rows[4])
        self.assertCountEqual(rows, result)


    def test_recent_business_item_cannot_starve_missing_history(self):
        business={'id':'recent','title':'Переработка на фабрике','publishedAt':'2026-12-20','sourceId':'maker'}
        history={'id':'archived','title':'История чулок','publishedAt':'2025-07-10','sourceId':'archive'}
        daily={'id':'daily','title':'Фабрики Италии','publishedAt':'2026-12-21','sourceId':'fashion'}
        self.assertEqual(submission_order([daily,history],[business],{})[0],history)
        self.assertEqual(submission_order([daily,history],[business],{'archived':{}})[0],daily)


class MarketTests(unittest.TestCase):
    def setUp(self):
        self.base = dict(id='1', brand='test', productKind='колготки', den=20, priceRub=450,
                         priceCurrency='RUB', availability='in_stock')
        self.data = dict(coverage={'complete': True}, source={'id': 'loretta'}, checkedAt='2026-11-30T23:00:00Z',
                         items=[self.base, dict(self.base, id='2', priceRub=600)])

    def test_one_price_per_sku_only(self):
        data = self.data
        data['items'].append(self.base)
        for index, invalid in enumerate([dict(priceRub=True), dict(priceCurrency='USD'), dict(priceFrom=True),
                dict(priceRub=-9), dict(priceRub=float('nan')), dict(priceRub=None), dict(availability='sold_out'),
                dict(productKind='чулки')]):
            data['items'].append(dict(self.base, id=str(10+index), **invalid))
        row = prices.summary(data)
        self.assertEqual(row['groups']['20'], {'brands': 1, 'count': 2, 'median': 525, 'min': 450, 'max': 600})
        self.assertEqual(row['date'], '2026-12-01')
        self.assertIsNone(prices.summary(dict(data, checkedAt='not a timestamp')))
        self.assertIsNone(prices.summary(dict(data, source={'id': 'other'})))
        self.assertIsNone(prices.summary(dict(data, coverage={'complete': False})))
        self.assertEqual(prices.merge([row], None), [row])
        data['items'].append(dict(self.base, priceRub=777))
        self.assertIsNone(prices.summary(data))

    def test_changing_assortment_does_not_change_paired_prices(self):
        first = prices.summary(self.data)
        items = self.data['items'] + [dict(self.base, id='3', priceRub=199)]
        new = prices.summary(dict(self.data, items=items, checkedAt='2026-12-02T00:00:00Z'))
        older = prices.summary(dict(self.data, checkedAt='2026-12-01T21:30:00Z'))
        data = prices.merge([first, new], older)
        self.assertEqual(data, [first, new])
        report = prices.comparisons(data)
        self.assertNotEqual(report[0]['groups']['20']['median'], report[1]['groups']['20']['median'])
        self.assertEqual(report[0]['groups']['20']['matched'], {'up': 0, 'down': 0, 'stable': 2})
        self.assertNotIn('offers', json.dumps(report))
        self.assertIn('data-mark="20"', periodicals.report(data))

    def test_price_changes_and_reclassified_pairs(self):
        a, b = self.data['items']
        end = prices.summary(dict(self.data, items=[dict(a, priceRub=500), dict(b, priceRub=400, den=40)]))
        report = prices.comparisons([prices.summary(self.data), end])[0]['groups']
        self.assertEqual(report['all']['matched'], {'up': 1, 'down': 1, 'stable': 0})
        self.assertEqual(report['20']['matched'], {'up': 1, 'down': 0, 'stable': 0})

    def test_lossless_window_even_with_entries_removed(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        rows = []
        for i in range(55):
            data = dict(self.data, items=self.data['items'][:1+i%2], checkedAt=(start+timedelta(days=i)).isoformat())
            rows = prices.merge(rows, prices.summary(data))
        self.assertEqual(len(rows), 45)
        with TemporaryDirectory() as folder:
            site = Path(folder)
            (site / 'data').mkdir()
            prices.save(site, rows)
            self.assertEqual(prices.edition(site), rows)
            (site / 'data/catalog.json').write_text('{"coverage":{"complete":false}}', encoding='utf-8')
            self.assertEqual(prices.edition(site), rows)
        packed = list(prices.pack(rows))
        packed[0]['changes'].clear()
        with self.assertRaises(ValueError):
            list(prices.unpack(packed))

class MuseumTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(objectID=23, objectURL=museum.WEB+'23', isPublicDomain=True, department='Costume Institute',
                           title='Stockings', culture='probably French', medium='cotton and silk', accessionNumber='A.123',
                           objectDate='late 18th century', primaryImageSmall=museum.PHOTOS[0]+'test.jpg')
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.site = Path(root.name)
        (self.site / 'data').mkdir()
        self.path = self.site / 'data/museum.json'
        self.now = datetime(2026,12,21,tzinfo=timezone.utc)
        self.data = {'items':[{'number':'A.122', 'id':22, 'hash':'H'}], 'lastAddedAt':museum.iso(self.now)}
        self.path.write_text(json.dumps(self.data),encoding='utf-8')

    def test_accepts_only_clear_provenance_and_translatable_metadata(self):
        row = museum.record(self.source,23)
        self.assertEqual((row['period'],row['culture'],row['material']),
                         ('Конец XVIII века','Вероятно, Франция','хлопок, шёлк'))
        for invalid in [dict(objectID=24),dict(objectURL='https://example.com'),dict(isPublicDomain=False),
                        dict(medium='synthetic?'),dict(objectDate=None),dict(primaryImageSmall=None),
                        dict(culture=None),dict(department='Other'),dict(title='Shoes'),
                        dict(primaryImageSmall='https://images.metmuseum.org.evil.example/ci/photo.jpg')]:
            self.assertIsNone(museum.record(dict(self.source, **invalid),23))
        self.assertEqual(museum.translate_date('ca. 1887'), 'Около 1887')
        self.assertIsNone(museum.translate_date('unknown'))

    def test_one_new_item_per_week_even_when_search_repeats_objects(self):
        download = Mock(side_effect=[json.dumps({'objectIDs':[22,121563,None,23,24]}),json.dumps(self.source)])
        self.assertEqual(museum.refresh(self.site, self.now+timedelta(days=6),download),0)
        download.assert_not_called()
        with patch.object(museum,'acquire',return_value=True) as acquire:
            self.assertEqual(museum.refresh(self.site,self.now+timedelta(days=7),download),1)
            acquire.assert_called_once()
        rows = json.loads(self.path.read_text(encoding='utf-8'))['items']
        self.assertEqual([row['id'] for row in rows],[22,23])
        self.assertEqual(museum.refresh(self.site,self.now+timedelta(days=8),download),0)
        self.assertEqual(download.call_count,2)

    def test_temporary_outage_and_duplicate_scan_leave_the_original_item_intact(self):
        def run_refresh(value):
            download = Mock(side_effect=[json.dumps({'objectIDs':[23]}),value])
            self.assertEqual(museum.refresh(self.site,self.now+timedelta(days=8),download),0)
            after = json.loads(self.path.read_text(encoding='utf-8'))
            self.assertEqual(after['items'],self.data['items'])
            self.assertEqual(after['lastAddedAt'],self.data['lastAddedAt'])
        run_refresh(TimeoutError('offline'))
        run_refresh(json.dumps(dict(self.source, accessionNumber='A.122')))

    def test_duplicate_and_invalid_image_are_not_saved(self):
        from hashlib import sha256
        from PIL import Image
        raw = b'bad image'
        row = museum.record(self.source,23)
        self.assertFalse(museum.acquire(row,self.site,[dict(hash=sha256(raw).hexdigest())],Mock(return_value=raw)))
        with patch.object(Image,'open',side_effect=Image.DecompressionBombError('huge')):
            download = Mock(side_effect=[json.dumps({'objectIDs':[23]}),json.dumps(self.source),raw])
            self.assertEqual(museum.refresh(self.site,self.now+timedelta(days=7),download),0)
        self.assertFalse((self.site / 'assets').exists())


if __name__ == '__main__':
    unittest.main()
