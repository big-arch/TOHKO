from pathlib import Path
import importlib.util
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('live_sections', ROOT / 'scripts/build-live-sections.py')
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


def item(id='one', **extra):
    return dict(id=id, title='Tights for men', source='NYLO', sourceId='nylo',
                url='https://nylo.us/blogs/journal/'+id, excerpt='A short lead for readers.',
                publishedAt='2026-11-24T12:00:00Z', language='en', **extra)


class LiveSections(unittest.TestCase):
    def test_pending_discovery_is_not_published_as_an_external_article(self):
        source=item()
        data=live.prepare({'items':[source]}, {}, [])
        self.assertEqual(data['items'],[])

    def test_existing_full_article_wins_dedup_and_keeps_on_site_reading(self):
        original=item(summary='A complete introduction with enough detail for readers.' * 5,
                      sections=[{'heading':'Details','paragraphs':['A real paragraph containing useful source facts and explanations. ' * 10]}])
        extra={'id':'duplicate','url':original['url'],'title':'Duplicate','sourceName':'NYLO','sourceId':'nylo',
               'language':'en','excerpt':'Lead','publishedAt':original['publishedAt']}
        data=live.prepare({'items':[original]}, {'items':[extra]}, [])
        self.assertEqual(len(data['items']),1)
        self.assertTrue(data['items'][0]['ready'])
        self.assertEqual(data['items'][0]['url'],'news.html#story-one')

    def test_women_does_not_match_men_and_unsafe_links_are_rejected(self):
        source=item(summary='A complete introduction with enough detail for readers.'*5,sections=[{'heading':'Details','paragraphs':['A detailed article about a fabric and a pair of tights. '*10]}]);source.update(title="Women's tights",sourceId='brand')
        malicious=item('bad');malicious['url']='javascript:alert(1)'
        data=live.prepare({'items':[source,malicious]}, {}, [])
        self.assertEqual(len(data['items']),1)
        self.assertFalse(data['items'][0]['men'])

    def test_same_title_from_aggregator_is_not_a_second_article(self):
        direct=item(summary='A complete introduction with enough detail for readers.'*5,sections=[{'heading':'Details','paragraphs':['A detailed article about a fabric and a pair of tights. '*10]}])
        google=item('two');google['url']='https://news.google.com/articles/two'
        data=live.prepare({'items':[direct,google]}, {}, [])
        self.assertEqual(len(data['items']),1)

    def test_unprepared_google_redirect_is_not_a_reading_destination(self):
        google=item();google['url']='https://news.google.com/articles/one'
        data=live.prepare({'items':[google]}, {}, [])
        self.assertEqual(data['items'],[])

    def test_untrusted_titles_are_escaped_and_source_excerpt_is_bounded(self):
        source=item(summary='word '*90,sections=[{'heading':'Details','paragraphs':['A detailed article about a fabric and a pair of tights. '*10]}]);source['title']='<img src=x onerror=alert(1)>'
        data=live.prepare({'items':[source]}, {}, [])
        text=live.render_item(data['items'][0])
        self.assertIn('&lt;img',text)
        self.assertNotIn('<img src=x',text)
        self.assertLessEqual(len(data['items'][0]['excerpt'].split()),35)

    def test_optional_photo_stage_does_not_replace_curated_images(self):
        data=live.prepare({'items':[item()]}, {}, [{'id':'manual','origin':'user'}])
        self.assertEqual(data['photos'],[])
        self.assertEqual(data['items'],[])

    def test_same_cover_appears_once_without_hiding_articles(self):
        photo={'src':'assets/news/cover.webp','alt':'Detail','width':800,'height':600}
        details={'summary':'A complete introduction about styling and garment fit. '*5,
                 'sections':[{'heading':'Details','paragraphs':['An original paragraph about the subject. '*12]}]}
        first=item('first',illustration=photo,**details)
        second=item('second',illustration=photo,**details)
        second['title']='A different styling story'
        feed=live.prepare({'items':[first,second]},{},[])
        for audience in ['home','men','journal']:
            markup=live.block(feed,audience,'News')
            self.assertEqual(markup.count('src="assets/news/cover.webp"'),1)
            self.assertIn('data-live-item="first"',markup)
            self.assertIn('data-live-item="second"',markup)
        reserved=live.block(feed,'home','News',reserved=['assets/news/cover.webp'])
        self.assertNotIn('src="assets/news/cover.webp"',reserved)
        self.assertIn('data-live-item="first"',reserved)
        self.assertIn('data-live-item="second"',reserved)

    def test_pipeline_checks_built_data_and_no_paid_news_stage(self):
        workflow=(ROOT/'.github/workflows/pages.yml').read_text(encoding='utf-8')
        self.assertLess(workflow.index('python scripts/build-videos.py'),workflow.index('- name: Verify content and assistant'))
        self.assertIn("OPENAI_NEWS_ENABLED: 'false'",workflow)
        self.assertNotIn('secrets.OPENAI_API_KEY',workflow)
        self.assertIn('python scripts/build-live-sections.py',workflow)

    def test_bot_photo_commit_is_followed_by_explicit_publication(self):
        workflow=(ROOT/'.github/workflows/publisher-photos.yml').read_text(encoding='utf-8')
        self.assertIn("cron: '17 6 * * *'",workflow)
        self.assertIn('needs: collect',workflow)
        self.assertIn('uses: ./.github/workflows/pages.yml',workflow)
        self.assertNotIn('--force',workflow)
        self.assertNotIn('secrets.',workflow)


    def test_front_selection_avoids_repeating_a_photo_or_a_source(self):
        def row(key, source, picture, men=False):
            return dict(id=key, source=source, men=men, image={'src':picture} if picture else None)
        rows = [row("reserved","Mag","main.jpg"), row("a","NYLO","a.jpg",True),
                row("dup","Else","a.jpg",True), row("b","bracatuS","b.jpg"),
                row("same","Bracatus","extra.jpg"), row("c","Gabriella","c.jpg"),
                row("text","Text",None,True)]
        self.assertEqual(live.highlights(rows, "home", ["main.jpg"]), ["a","b","c"])
        self.assertEqual(live.highlights(rows, "men"), ["a","dup","text"])
        self.assertEqual(len(rows), 7)

    def test_preview_keeps_filters_and_only_embeds_selected_stories(self):
        items = [dict(id=str(n), men=n%2 == 0, article={"summary":"full"}, title="From feed")
                 for n in range(10)]
        data = dict(version=1, revision="current", items=items, photos=[{"id":"pic"}],
                    highlights={"men":["2","4"],"home":["1","2","3"]})
        front = live.reader_seed(data,"home")
        self.assertEqual([i["id"] for i in front["items"] if "article" in i], ["1","2","3"])
        self.assertEqual(len(front["items"]), 10)
        males = live.reader_seed(data,"men")
        self.assertEqual([i["id"] for i in males["items"]], ["0","2","4","6","8"])
        self.assertEqual(live.reader_seed(data,"gallery")["items"], [])
        self.assertTrue(all("article" in i for i in data["items"]))
        self.assertEqual(front["revision"], data["revision"])


if __name__=='__main__':unittest.main()
