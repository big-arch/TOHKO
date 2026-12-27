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

    def test_review_of_old_source_leads_picks_without_redating_or_repeating_its_image(self):
        common=dict(summary='A full translation of a hosiery article for readers. '*5,
                    sections=[{'heading':'Details','paragraphs':['Precise review of the materials in this historic pair. '*11]}])
        older=item('archive', **common, illustration={'src':'assets/news/held.webp','alt':'archive'},
                   localSummary={'generatedAt':'2026-12-27T21:05:00Z','reviewPass':True})
        older.update(title='История колготок',publishedAt='1999-11-15')
        fresh=item('yesterday', **common, illustration={'src':'assets/news/recent.webp','alt':'recent'})
        fresh.update(title='История чулок',publishedAt='2026-12-26',checked='2026-12-29')
        data=live.prepare({'items':[fresh,older]}, {}, [])
        self.assertEqual([i['id'] for i in data['items']],['yesterday','archive'])
        self.assertIsNone(data['items'][0]['reviewedAt'])
        for topic in ('home','journal','history','men'):
            html=live.block(data,topic,'Публикации',['assets/news/held.webp'])
            self.assertLess(html.index('data-live-item="archive"'),html.index('data-live-item="yesterday"'))
            self.assertIn('Обзор ТОНКО от <time datetime="2026-12-27T21:05:00Z">28 декабря 2026</time>',html)
            self.assertIn('data-publication-date="1999-11-15"',html)
            self.assertNotIn('assets/news/held.webp',html)
            self.assertEqual(html.count('class="live-edition"'),1)

    def test_pair_uses_the_second_local_image_only_if_the_page_has_not_shown_it(self):
        cover={'src':'assets/news/portrait.webp','companion':{'src':'assets/news/threads.webp','width':640,'height':800}}
        card=item('studio',illustration=cover,summary='A full introduction to making tights. '*12,
                  sections=[{'heading':'Details','paragraphs':['A detailed paragraph on the making of stockings. '*11]}])
        data=live.prepare({'items':[card]}, {}, [])
        html=live.block(data,'business','Business')
        self.assertNotIn('class="live-pair"',html)
        html=live.block(data,'journal','Review')
        self.assertIn('class="live-pair"',html)
        self.assertEqual(html.count('src="assets/news/threads.webp"'),1)
        reserved=live.block(data,'journal','Review',['assets/news/threads.webp'])
        self.assertIn('src="assets/news/portrait.webp"',reserved)
        self.assertNotIn('assets/news/threads.webp',reserved)
        for name in ('assets/news/portrait.webp','../hidden.jpg','https://example.org/external.webp'):
            cover['companion']['src']=name
            self.assertNotIn('companion',live.prepare({'items':[card]}, {}, [])['items'][0]['image'])

    def test_review_dates_do_not_use_imports_unverified_drafts_or_impossible_dates(self):
        self.assertIsNone(live.reviewed_at({'checked':'2026-12-16','publication':{'checkedAt':'2026-12-22'}}))
        self.assertIsNone(live.reviewed_at({'localSummary':{'generatedAt':'2026-12-14'}}))
        self.assertIsNone(live.reviewed_at({'localSummary':{'generatedAt':'2026-02-30','reviewPass':True}}))
        self.assertEqual(live.reviewed_at({'localSummary':{'editorialReviewAt':'2026-11-29'}}),'2026-11-29')

    def test_recent_review_survives_the_feed_limit_even_if_the_source_is_old(self):
        rows=[]
        for n in range(183):
            record=item(str(n),summary='An introduction to hosiery made by this manufacturer. '*5,
                        sections=[{'heading':'Details','paragraphs':['A long and factual report on production in a factory. '*10]}])
            record['title']='History of tights '+str(n)
            rows.append(record)
        rows[-1].update(publishedAt='2001-01-01',localSummary={'reviewPass':True,'generatedAt':'2026-12-01'})
        data=live.prepare({'items':rows}, {}, [])
        self.assertEqual(len(data['items']),180)
        self.assertEqual(data['items'][-1]['id'],'182')
        self.assertEqual(live.highlights(data['items'],'history')[0],'182')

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
