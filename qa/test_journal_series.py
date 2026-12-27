"""Regression checks for journal features regenerated alongside the live feed."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("journal_series", ROOT / "scripts/build-journal-series.py")
series = importlib.util.module_from_spec(spec)
spec.loader.exec_module(series)


class JournalSeriesTests(unittest.TestCase):
    def test_portraits_use_the_newest_completed_article_and_keep_original_stories(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(series,'SITE',Path(directory)):
            feed=series.SITE/'data/live-feed.json'
            feed.parent.mkdir()
            self.assertIn('data-profile-shelf hidden',series.inspiration_shelf())
            feed.write_text(json.dumps({'items':[{'id':'first','profile':True,'title':'Early'},
                                                {'id':'second','profile':True,'title':'Studio & Designer'}],
                                        'highlights':{'profiles':['second','first']}}),encoding='utf8')
            shelf=series.inspiration_shelf()
            self.assertIn('href="news.html#story-second"',shelf)
            self.assertIn('Studio &amp; Designer',shelf)
            self.assertEqual(shelf.count('<a id="inspire-'),len(series.STORIES))

    def test_rebuild_preserves_neighbouring_feed_and_emits_each_object_once(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            (site / "data").mkdir()
            for name in ("journal.html", "history.html", "business.html", "search.html", "experience.js",
                         "journal-series.js", "journal-series.css"):
                shutil.copyfile(series.SITE / name, site / name)
            journal_path = site / "journal.html"
            # A feed builder may replace the whole early section before this collection is rebuilt.
            journal_path.write_text(series.clear_block(journal_path.read_text("utf-8"), "journal-series"), "utf-8")
            with patch.object(series, "SITE", site):
                series.build()
                first = {p.name: hashlib.sha256(p.read_bytes()).digest() for p in site.glob("*.html")}
                series.build()
                self.assertEqual(first, {p.name: hashlib.sha256(p.read_bytes()).digest() for p in site.glob("*.html")})
            journal = journal_path.read_text("utf-8")
            self.assertLess(journal.index("<!-- /journal-series -->"), journal.index("<!-- live-sections -->"))
            self.assertEqual(journal.count('id="journal-series"'), 1)
            wear = (site / "five-wears.html").read_text("utf-8")
            self.assertEqual(wear.count('class="diary-day"'), 5)
            self.assertNotIn('id="live-seed"', wear)
            industry = (site / "business.html").read_text("utf-8")
            for anchor in ("factory-floor", "private-label", "batch-plan", "unit-economics"):
                self.assertEqual(industry.count(f'id="{anchor}"'), 1)
                self.assertIn(f'href="#{anchor}"', industry)
            history = (site / "history.html").read_text("utf-8")
            search = (site / "search.html").read_text("utf-8")
            index = (site / "data/inspiration.js").read_text("utf-8")
            self.assertEqual(index.count("Истории вдохновения"), len(series.STORIES))
            self.assertIn('href="#inspiration"', journal)
            self.assertLess(history.index('id="inspiration"'), history.index('class="experience-nav'))
            for page in (journal, history, industry):
                self.assertEqual(page.count('id="inspiration"'), 1)
            for page, script in ((journal, "experience.js"), (search, "tools.js")):
                self.assertEqual(page.count('src="data/inspiration.js'), 1)
                self.assertLess(page.index('src="data/inspiration.js'), page.index('src="' + script))
            self.assertEqual(search.count("<option>Журнал</option>"), 1)
            for key, story in series.STORIES.items():
                front = history if story["topic"] == "История" else industry
                self.assertEqual(front.count(f'id="feature-{key}"'), 1)
                self.assertEqual(front.count(f'aria-controls="feature-{key}"'), 1)
                self.assertIn(story["url"], front)
                self.assertEqual(journal.count('href="' + story["url"] + '"'), 1)
                self.assertEqual(index.count(story["url"]), 1)
                article = (site / story["url"]).read_text("utf-8")
                self.assertIn(f'data-reader="inspire-{key}"', article)
                self.assertIn(f'.html#feature-{key}"', article)
                self.assertEqual(article.count('data-reading-section'), 4)
                self.assertEqual(article.count('id="article-sources"'), 1)
                self.assertIn(story["sources"][0][1], article)
                self.assertIn(story["question"], article)
                self.assertNotIn("{{", article)
                for field in ("image", "inset", "portrait", "cover"):
                    if field not in story:
                        continue
                    media = series.MEDIA[story[field]]
                    self.assertTrue((series.SITE / media["image"]).is_file())
                    for desc in media["responsive"]:
                        self.assertTrue((series.SITE / desc["src"]).is_file())
            for obj in series.ARCHIVE:
                article = (site / (obj["slug"] + ".html")).read_text("utf-8")
                self.assertEqual(article.count('id="archive-viewer"'), 1)
                self.assertIn(obj["sources"][0][1], article)
                self.assertIn('href="' + obj["image"] + '"', article)
                for desc in obj["responsive"]:
                    self.assertTrue((series.SITE / desc["src"]).is_file())


if __name__ == "__main__":
    unittest.main()
