"""The guide, photo book, archive and share links should survive the next feed import."""
from html import unescape
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qsl, urlsplit
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edition
import stylebook as book


class StyleBookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = edition.SITE
        cls.looks = book.read(book.TEMPLATES / 'looks.json')
        cls.media = {p['id']: p for p in book.read(cls.site / 'data/editorial-media.json')}
        cls.media.update(book.read(book.TEMPLATES / 'inspiration-media.json'))

    def test_looks_are_unique_and_have_photographs_and_credits(self):
        self.assertGreaterEqual(len(self.looks), 12)
        self.assertEqual(set(book.GROUPS), {row['group'] for row in self.looks})
        for key in ('slug', 'image'):
            self.assertEqual(len(self.looks), len({row[key] for row in self.looks}))
        for row in self.looks:
            photo = self.media[row['image']]
            self.assertTrue((self.site / photo['image']).is_file())
            self.assertTrue(photo['author'] and photo['alt'] and photo['source'])
            self.assertEqual(row['slug'], photo['outfitSlug'])
            self.assertTrue(all(re.fullmatch(r'#[0-9A-Fa-f]{6}', color) for color in row['palette']))

    def test_every_preset_round_trips_including_both_in_a_duet(self):
        for row in self.looks:
            self.assertEqual('second' in row, row['group'] == 'duo')
            for second in range(2 if 'second' in row else 1):
                url = urlsplit(unescape(book.fit_url(row, bool(second))))
                self.assertEqual(url.path, 'fitting.html')
                q = dict(parse_qsl(url.query))
                man = second or row['group'] == 'men'
                self.assertEqual(q.pop('model', ''), 'man' if man else '')
                self.assertIn(q['cut'], ('short','regular','bermuda') if man else ('mini','midi','shorts'))
                self.assertIn(q['shoe'], ('loafers','sneakers','chelsea') if man else ('loafers','pumps','boots'))
                self.assertIn(q['tone'], ('black','coffee','wine','cherry','blue','ivory'))
                self.assertIn(q['print'], ('plain','dot','net','star','argyle'))
                self.assertIn(int(q['den']), book.DENSITIES)
                self.assertEqual(','.join(q.values()), row['second' if second else 'fit'])

    def test_feed_loss_never_borrows_a_picture_or_changes_density(self):
        row = dict(sku='1', id='one', gender='unknown', den=20, productKind='колготки',
                   availability='in_stock', title='A & B', thumbnail='a.webp', brand='A', width=320, height=400)
        gone = [dict(row, **override) for override in (
            {'gender':'kids'}, {'den':40}, {'productKind':'чулки'}, {'availability':'out_of_stock'},
            {'thumbnail':''}, {'imageNeedsReview':True})]
        self.assertNotIn('<img', book.examples(gone, 20, ('1',)))
        good = dict(row, sku='2', id='two', thumbnail='b.webp', brand='B')
        markup = book.examples([*gone,good], 20, ('1',))
        self.assertIn('catalog.html?product=two', markup)
        self.assertIn('b.webp', markup)
        self.assertNotIn('a.webp', markup)
        self.assertIn('A &amp; B', markup)
        self.assertEqual(markup.count('<img'), 1)

    def test_no_look_points_to_wrong_kind_or_sold_out_reference(self):
        items = book.read(self.site / 'data/catalog.json')['items']
        products = {i['id']: i for i in items}
        for row in self.looks:
            panel = book.look_panel(self.media, row, items, 0)
            for pid in re.findall(r'catalog\.html\?product=([\w-]+)', panel):
                item = products[pid]
                self.assertEqual(item['productKind'], 'колготки')
                self.assertEqual(item['availability'], 'in_stock')
                self.assertNotEqual(item.get('gender'), 'kids')
                self.assertEqual(item.get('gender') == 'men', row['group'] == 'men')
                self.assertEqual(str(item['den']), row['fit'].split(',')[-1])

    def test_studio_survives_expiry_of_both_news_items(self):
        with TemporaryDirectory() as root:
            test = Path(root)
            (test / 'data').mkdir()
            (test / 'news.html').write_text('<main></main>', 'utf-8')
            name = 'data/news-digests.json'
            (test / name).write_bytes((self.site / name).read_bytes())
            content = book.studio(test, self.media.copy())
            self.assertNotIn('news.html#story-', content)
            self.assertIn('href="lookbook.html"', content)
            self.assertIn('href="packaging.html"', content)
            self.assertIn('inspire-donmez.html', content)
            self.assertEqual(content.count('class="shoot-frame"'), 4)

    def test_archive_dates_and_two_way_links(self):
        archive = (self.site / 'news.html').read_text('utf-8')
        stories = re.findall(r'id="story-([^"]+)"', archive)
        self.assertTrue(stories)
        self.assertEqual(stories, re.findall(r'id="entry-([^"]+)"', archive))
        self.assertEqual(len(stories), len(set(stories)))
        for key in stories:
            self.assertIn(f'href="#story-{key}"', archive)
            self.assertIn(f'href="#entry-{key}"', archive)
        self.assertIn('href="chapters.css?v=', archive)
        self.assertIn('id="reading-query"', archive)
        self.assertNotIn('id="live-seed"', archive)

    def test_local_share_preview_and_canonical_urls(self):
        urls = ElementTree.parse(self.site / "sitemap.xml")
        seen = set()
        for el in urls.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
            self.assertTrue(el.text.startswith(edition.PUBLIC))
            self.assertNotIn(el.text, seen)
            seen.add(el.text)
            page = self.site / (el.text.removeprefix(edition.PUBLIC) or 'index.html')
            html = page.read_text('utf-8')
            self.assertIn(f'<link rel="canonical" href="{el.text}">', html)
            self.assertEqual(1, html.count('property="og:title"'))
            self.assertEqual(1, html.count('id="tonko-help-slot"'))
            self.assertNotIn('fonts.googleapis.com', html)
            self.assertNotIn('unpkg.com/@phosphor-icons', html)
            image = re.search(r'<meta property="og:image" content="([^"]+)"', html)[1]
            self.assertTrue(image.startswith(edition.PUBLIC), page.name)
            self.assertTrue((self.site / image.removeprefix(edition.PUBLIC)).is_file(), image)
        self.assertIn(edition.PUBLIC + 'style.html', seen)
        self.assertIn(edition.PUBLIC + 'inspire-donmez.html', seen)
        self.assertNotIn(edition.PUBLIC + '404.html', seen)

    def test_search_has_real_catalogue_items_and_video_script_after_rebuild(self):
        html = (self.site / "search.html").read_text("utf-8")
        match = re.search(r'<script type="application/json" id="reading-index">(.*?)</script>', html, re.S)
        self.assertIsNotNone(match)
        records = json.loads(match[1])
        self.assertEqual(len(records), len({row[2] for row in records}))
        total = sum(row[3]=="Каталог" for row in records)
        # The search index and the browser must expose the same model identities,
        # including label and archive entries outside the retail price sample.
        wrapper = (self.site / "data/catalog.js").read_text("utf-8")
        catalog = json.loads(wrapper.split(" = ",1)[1].strip().removesuffix(";"))["items"]
        ids = {i["id"] for i in catalog}
        self.assertEqual(total, len(ids))
        self.assertEqual({row[2] for row in records if row[3] == "Каталог"},
                         {"catalog.html?product=" + ident for ident in ids})
        # The retailer's next raw feed may already have landed before the page generator runs.
        manual = book.read(self.site / "data/label-collection.json")["items"]
        self.assertLessEqual({item["id"] for item in manual}, ids)
        self.assertTrue(any(i["id"].startswith("loretta-") for i in catalog))
        self.assertTrue(any(i.get("origin") == "archive" for i in catalog))
        sets = book.read(book.TEMPLATES / "outfit-guide.json")
        self.assertEqual({row[2] for row in records if row[3]=="Образы"},
                         {"style.html?look=" + look["slug"] for look in self.looks} |
                         {"style.html?set=" + look["image"] + "#wardrobe" for look in sets} |
                         {"leggings.html"})
        self.assertLess(html.index('src="data/videos.js'), html.index('src="tools.js'))
        self.assertLess(html.index('src="data/inspiration.js'), html.index('src="tools.js'))
        for title, summary, url, kind, keywords, thumbnail in records:
            self.assertTrue(title and summary)
            self.assertTrue((self.site / urlsplit(url).path).is_file())
            if thumbnail:
                self.assertTrue((self.site / thumbnail).is_file(), thumbnail)

    def test_only_one_revision_and_a_few_full_texts_in_each_section(self):
        stamp = book.read(self.site / "data/feed-status.json")
        feed = book.read(self.site / "data/live-feed.json")
        self.assertEqual(stamp["revision"], feed["revision"])
        for name, limit in [("index", 3), ("journal", 4), ("men", 4), ("lookbook", 0)]:
            html = (self.site / (name + ".html")).read_text("utf-8")
            seed = re.search(r'<script id="live-seed"[^>]*>(.*?)</script>', html, re.S)
            data = json.loads(seed[1])
            self.assertEqual(data["revision"], stamp["revision"])
            self.assertLessEqual(sum("article" in i for i in data["items"]), limit)
            if name == "index":
                news = re.search(r'<script id="news-seed"[^>]*>(.*?)</script>', html, re.S)
                self.assertNotIn("items", json.loads(news[1]))
            if name == "men":
                self.assertTrue(all(i["men"] for i in data["items"]))
