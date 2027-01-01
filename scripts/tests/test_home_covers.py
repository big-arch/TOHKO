"""The cover schedule runs inside the static Pages build, including offline builds."""
from datetime import timedelta, timezone
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edition
import home_covers as covers
import stylebook


def article(key, date, photo="assets/news/frame.jpg"):
    summary = "Как выбрать колготки к юбке и обуви? Рассматриваем сочетание узора и цвета при разном свете."
    return dict(id=key, title="Ажур и свет", source="Журнал", url="news.html#story-" + key,
                ready=True, publishedAt=date.isoformat(), reviewedAt=None, topics=[],
                article=dict(summary=summary, sections=[dict(heading="Стиль", paragraphs=[summary * 6])]),
                image=dict(src=photo, alt="Чёрное кружево"))


class CoverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)
        (self.site / "data").mkdir()
        (self.site / "assets/news").mkdir(parents=True)
        self.book = json.loads(covers.BOOK.read_text("utf-8"))
        # Reference the real photographs for dimension checks. No generated art or network.
        self.original = edition.SITE / "assets/covers"
        self.site_news = self.site / "news.html"
        self.now = covers.START + timedelta(minutes=10)
        self.main = self.site / "data/live-feed.json"
        self.stamp = self.site / "data/feed-status.json"
        self.stamp.write_text('{"revision":"keep","issueDates":{"home":"date"}}', "utf-8")
        shutil.copyfile(self.original / "lace.jpg", self.site / "assets/news/frame.jpg")
        for name in ("read-light.html", "read-patterns.html", "underwear.html", "inspire-quant.html"):
            (self.site / name).write_text('<section id="fit"></section>', "utf-8")

    def feed(self, rows, reserved=()):
        self.main.write_text(json.dumps(dict(items=rows, highlights=dict(home=reserved))), "utf-8")
        self.site_news.write_text("".join(f'<article id="story-{r["id"]}"></article>' for r in rows), "utf-8")

    def curated(self):
        rows = []
        for entry in self.book:
            if "#story-" in entry["href"]:
                rows.append(article(entry["href"].split("#story-")[1], covers.START-timedelta(days=7), ""))
        shutil.copytree(self.original, self.site / "assets/covers")
        return rows

    def test_book_has_distinct_local_responsive_files_with_provenance(self):
        self.assertGreaterEqual(len(self.book), 15)
        for key in ("key", "credit", "href"):
            self.assertEqual(len(set(row[key] for row in self.book)), len(self.book))
        for row in self.book:
            self.assertRegex(row["key"], r"^[a-z0-9-]+$")
            self.assertRegex(row["credit"], r"^https://unsplash.com/photos/[\w-]+$")
            self.assertTrue(row["author"] and row["alt"] and row["description"])
            self.assertRegex(row["href"], r"^[\w-]+\.html(#[\w-]+)?$")
            with Image.open(self.original / (row["key"]+".jpg")) as photo:
                self.assertEqual(photo.size, (row["width"], row["height"]))
                self.assertGreaterEqual(photo.width, 1500)
                photo.verify()
            with Image.open(self.original / (row["key"]+"-sm.jpg")) as preview:
                self.assertEqual(preview.width, row["smallWidth"])
                self.assertLess(preview.width, 1000)
                self.assertAlmostEqual(preview.width/preview.height, row["width"]/row["height"], places=2)
                preview.verify()

    def test_half_days_moscow_and_no_fake_publication_dates(self):
        self.feed(self.curated())
        original = self.main.read_bytes()
        firsts = set()
        for count in range(len(self.book)):
            at = covers.START + count * covers.PERIOD
            slots, tiles = covers.select(self.site, {}, "", at.astimezone(timezone.utc))
            self.assertEqual(len(slots), 4)
            firsts.add(slots[0]["image"])
            self.assertEqual(slots[0]["key"], self.book[count]["key"])
            self.assertEqual(len(slots + tiles), len({c["href"] for c in slots + tiles}))
            self.assertEqual(len(slots + tiles), len({c["image"] for c in slots + tiles}))
            end = at + covers.PERIOD - timedelta(seconds=1)
            self.assertEqual((slots, tiles), covers.select(self.site, {}, "", end))
            self.assertNotEqual(slots[0]["href"], covers.select(self.site, {}, "", end + timedelta(seconds=1))[0][0]["href"])
        self.assertEqual(len(firsts), len(self.book))
        self.assertEqual(self.main.read_bytes(), original)

    def test_prebuilt_queue_only_uses_currently_public_articles(self):
        future = article("later", self.now + timedelta(hours=13))
        self.feed([*self.curated(), future])
        queue = list(covers.editions(self.site, {}, "", self.now))
        self.assertEqual(len(queue), 5)
        for n, (start, slides, picks) in enumerate(queue):
            self.assertEqual(start, int((covers.START + n * covers.PERIOD).timestamp() * 1000))
            self.assertNotIn(future["url"], {c["href"] for c in slides + picks})
            self.assertEqual(slides[0]["key"], self.book[n]["key"])
            self.assertEqual(len(set(c["image"] for c in slides + picks)), len(slides + picks))
        self.assertEqual(covers.select(self.site, {}, "", self.now + timedelta(hours=13))[0][0]["href"], future["url"])

    def test_embedded_editions_match_links_and_keep_their_markup_inert(self):
        page = (edition.SITE / "index.html").read_text("utf-8")
        raw = page.split('<script id="cover-editions" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", raw)
        queue = json.loads(raw)
        self.assertEqual(len(queue), 4)
        for item in queue:
            self.assertRegex(item["revision"], r"^[a-f0-9]{16}$")
            self.assertEqual(item["spreads"].count("<h1>"), 1)
            self.assertNotIn("<script", item["spreads"] + item["tiles"])
            self.assertIn('class="cover-read"', item["spreads"])
            self.assertIn("data-image=", item["tiles"])
        self.assertEqual(queue[1]["start"] - queue[0]["start"], 43200000)

    def test_fresh_review_gets_first_place_only_once(self):
        fresh = article("new", covers.START - timedelta(days=6))
        fresh["reviewedAt"] = self.now.isoformat()
        other = article("other", covers.START)  # same photo
        self.feed([*self.curated(), other, fresh])
        data = json.loads(self.main.read_text("utf-8"))
        self.assertEqual(covers.reserve_lead(self.site, data, {}, self.now), ("new", "assets/news/frame.jpg"))
        slots, tiles = covers.select(self.site, {}, "", self.now)
        self.assertEqual(slots[0]["href"], "news.html#story-new")
        self.assertEqual(sum(c["image"].endswith("/frame.jpg") for c in slots + tiles), 1)
        fallback = covers.select(self.site, {}, '<img src="assets/news/frame.jpg">', self.now)[0]
        self.assertFalse(any(c["image"].endswith("/frame.jpg") for c in fallback))
        self.assertNotEqual(covers.select(self.site, {}, "", self.now + covers.PERIOD)[0][0]["href"], fresh["url"])
        key = covers.revision(self.site, slots, tiles)
        self.assertEqual(key, covers.revision(self.site, slots, tiles))
        self.assertNotEqual(key, covers.revision(self.site, fallback, tiles))
        status = json.loads(self.stamp.read_text("utf-8"))
        self.assertEqual(status["revision"], "keep")
        self.assertEqual(status["issueDates"], {"home": "date"})

    def test_unpublished_broken_future_and_small_photos_never_displace_a_cover(self):
        invalid = [article(key, self.now) for key in ("draft", "short", "external", "future", "unlinked", "invalid")]
        invalid[0]["ready"] = False
        invalid[1]["article"]["sections"] = []
        invalid[2]["url"] = "https://example.com/"
        invalid[3]["publishedAt"] = (self.now + timedelta(minutes=1)).isoformat()
        invalid[5]["reviewedAt"] = "2027-29-01"
        self.feed(invalid)
        self.site_news.write_text(self.site_news.read_text("utf-8").replace('id="story-unlinked"', ''), "utf-8")
        self.assertEqual(covers.published(self.site, json.loads(self.main.read_text("utf-8")), self.now), [])
        shutil.copyfile(self.original / "lace-sm.jpg", self.site / "assets/news/small.jpg")
        for path in ("assets/news/small.jpg", "assets/news/missing.jpg", "assets/editorial/wolford-3.jpg",
                     "assets/news/../../secrets.jpg", "https://example.com/photo.jpg", ""):
            self.assertIsNone(covers.from_article(self.site, article("unusable", self.now, path), {}))

    def test_quiet_day_no_feed_images_and_only_html(self):
        self.curated()
        self.feed([])
        slots, tiles = covers.select(self.site, {}, "", self.now)
        self.assertEqual(len(slots), 4)
        self.assertEqual(tiles, [])
        html = "".join(covers.spread(c, i, stylebook.photo) for i, c in enumerate(slots))
        self.assertEqual(html.count("<h1>"), 1)
        self.assertEqual(html.count('fetchpriority="high"'), 1)
        self.assertEqual(html.count('loading="lazy"'), 3)
        self.assertIn('<a class="cover-read" href="read-patterns.html"', html)
        self.assertIn('class="issue-cta" href="read-patterns.html"', html)
        shell = '<title>ТОНКО</title><meta name="description" content="Русский журнал">' + html
        sharing = edition.sharing_meta(shell, self.site / "index.html", {})
        self.assertIn(edition.PUBLIC + slots[0]["image"], sharing)
        self.assertIn(slots[0]["alt"], sharing)

    def test_untrusted_title_and_cutoff_are_escaped(self):
        item = article("test", self.now)
        item["title"] = 'Пара <svg onload="x"> & шов'
        item["image"]["alt"] = 'Кадр" onerror="x'
        html = covers.spread(covers.from_article(self.site, item, {}), 0, stylebook.photo)
        self.assertNotIn('<svg onload=', html)
        self.assertNotIn(' onerror="', html)
        self.assertIn('&lt;svg', html)
        self.assertEqual(covers.opening("Фраза " * 55, "Заголовок"), "")
        sample = "У лоферов низкий вырез. Даже стоя видна полоска носка, а при движении брюки поднимаются."
        self.assertEqual(covers.opening(sample, "Обувь"), sample)
