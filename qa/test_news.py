import sys
import unittest
import importlib.util
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from news_feed import parse_feed, merge_items, collect, safe_url
from news_editorial import apply_editorial, connect_films
from news_render import READING_TIPS, reader_template, reading_tip, story
spec=importlib.util.spec_from_file_location('update_news',Path(__file__).resolve().parents[1]/'scripts/update-news.py')
updater=importlib.util.module_from_spec(spec);spec.loader.exec_module(updater)

NOW = datetime(2026, 11, 16, tzinfo=timezone.utc)
SOURCE = {'id':'test','name':'Test','url':'https://example.org/feed','site':'https://example.org','language':'en','mode':'topic'}
def rss(title='New patterned tights', link='https://example.org/story?utm_source=rss', date='Sun, 15 Nov 2026 12:00:00 GMT'):
    return f'<rss><channel><item><title>{title}</title><link>{link}</link><pubDate>{date}</pubDate></item></channel></rss>'.encode()

class NewsTests(unittest.TestCase):
    def test_reviewed_photo_does_not_replace_ai_text_or_attribution(self):
        item={'id':'ec69a51c86814bde','publishedAt':'2026-11-15T12:00:00Z',
              'summary':'Saved original summary','sections':[{'heading':'Details','paragraphs':['Text']}],
              'ai':{'model':'test','generatedAt':'2026-11-16T00:00:00Z'}}
        import copy
        before=copy.deepcopy(item)
        apply_editorial({'items':[item]})
        self.assertIn('nicole-walker',item['illustration']['src'])
        self.assertEqual({k:v for k,v in item.items() if k!='illustration'},before)
    def test_editorial_survives_successful_feed_refresh(self):
        url='https://bracatus.com/kak-ranshe-borolis-s-neprochnostyu-chulok-kak-eto-delayut-sejchas'
        source={**SOURCE,'id':'bracatus','site':'https://bracatus.com'}
        old=collect([source],{},lambda s:rss(link=url),NOW)
        apply_editorial(old)
        updated=collect([source],old,lambda s:rss(link=url),NOW)
        apply_editorial(updated)
        item=updated['items'][0]
        self.assertEqual(len(item['sections']),3)
        self.assertEqual(item['publishedAt'],'2026-11-15T12:00:00Z')
        self.assertIn('conte-tulle-stop-runs',item['illustration']['src'])
        self.assertNotIn('ss-clara',story(item))
    def test_static_reader_escapes_text_and_keeps_source(self):
        item=parse_feed(rss(),SOURCE,NOW)[0]
        item.update(summary='<script>alert(1)</script> A complete introduction.',sections=[{'heading':'Details','paragraphs':['<b>test</b> '+'Useful editorial text explaining the reported story. '*12]}])
        rendered=story(item)
        self.assertNotIn('<script>',rendered)
        self.assertIn('&lt;script&gt;',rendered)
        self.assertIn('https://example.org/story',rendered)
    def test_story_links_only_matching_on_site_episodes_in_order(self):
        a=parse_feed(rss(),SOURCE,NOW)[0]
        a.update(summary='A complete introduction to the work of a hosiery factory.',
                 localSummary={'generatedAt':'2026-11-16T23:30:00Z','reviewPass':True},
                 illustration={'src':'assets/news/portrait.webp','companion':{'src':'assets/news/samples.webp',
                               'width':320,'height':410,'alt':'Details'}},
                 sections=[{'heading':'Weaving','paragraphs':['Useful editorial text explaining the thread and the fabric. '*10]}])
        meta={'authorUrl':a['url']+'/', 'thumbnail':'assets/video/film.jpg','duration':70,'title':'<Scene>'}
        videos=[{**meta,'id':str(n),'originalTitle':f'Episode {n}'} for n in [3,1,2,2]]
        videos.extend([{**meta,'id':'no','authorUrl':'https://example.org/different'},
                       {**meta,'id':'invalid?redirect'}, {**meta,'id':'path','thumbnail':'assets/../private.jpg'}])
        news={'items':[a]}
        connect_films(news,videos)
        self.assertEqual([f['id'] for f in a['relatedFilms']],['1','2','3'])
        html=story(a)
        self.assertIn('17 ноября 2026',html)
        self.assertIn('assets/news/samples.webp',html)
        self.assertIn('videos.html?video=1#video-player',html)
        self.assertIn('1:10',html)
        self.assertNotIn('<Scene>',html)
        self.assertNotIn('iframe',html)
        connect_films(news,[])
        self.assertNotIn('relatedFilms',a)
        self.assertNotIn('reader-films',story(a))

    def test_tip_is_separate_and_time_matches_article_length(self):
        item = parse_feed(rss(), SOURCE, NOW)[0]
        item.update(displayTitle='Колготки и мягкий блеск', summary='Введение в статью об отражениях на ткани.',
                    sections=[{'heading':'Съёмка', 'paragraphs':['Фотограф разместил источник света справа от модели. '*10]}])
        page = story(item)
        self.assertIn('1 мин чтения', page)
        self.assertIn('</section><aside class="reader-tip"', page)
        self.assertIn('href="read-light.html#section-look"', page)
        self.assertIn('</aside><footer', page)
        item['sections'][0]['paragraphs'][0] *= 4
        self.assertIn('2 мин чтения', story(item))
        item['displayTitle'] = 'Кристаллы для скульптуры'
        self.assertNotIn('reader-tip', story(item))

    def test_tip_destinations_and_dynamic_template_are_consistent(self):
        site = Path(__file__).resolve().parents[1]/'tights-guide'
        script = '<script src="news-reader.js?v=abc" defer></script>'
        rendered = reader_template(script)
        self.assertEqual(reader_template(rendered), rendered)
        self.assertEqual(reader_template(rendered.replace(script,'')), '')
        for cues, target, title, advice in READING_TIPS:
            page, section = target.split('#')
            self.assertIn('id="'+section+'"', (site/('read-'+page+'.html')).read_text('utf-8'))
            self.assertIn('data-cues="'+cues+'"', rendered)
            self.assertIn(title, rendered)
            self.assertIn(advice, rendered)
            self.assertIn(title, reading_tip({'displayTitle':cues.split()[0].upper()}))

    def test_news_layout_is_independent_and_photo_dimensions_are_safe(self):
        item=parse_feed(rss(),SOURCE,NOW)[0]
        item.update(summary='A complete introduction to this news article.',sections=[{'heading':'Details','paragraphs':['Useful editorial text explaining the reported story. '*12]}])
        item['illustration']={'src':'assets/news/cover.webp','alt':'<photo>',
                              'caption':'<caption>','source':'https://example.org/story',
                              'width':1200,'height':1680}
        rendered=story(item)
        self.assertIn('class="news-story-layout"',rendered)
        self.assertNotIn('class="reader-layout',rendered)
        self.assertIn('width="1200" height="1680"',rendered)
        self.assertIn('&lt;caption&gt;',rendered)
        item['illustration']['width']='1" onload="alert(1)'
        self.assertNotIn('onload',story(item))
    def test_publisher_announcement_wins_over_aggregator_duplicate(self):
        direct=parse_feed(rss(),SOURCE,NOW)[0]
        direct['excerpt']='A useful publisher announcement.'
        google={**direct,'id':'google','url':'https://news.google.com/story','via':'Google News','excerpt':''}
        self.assertEqual(merge_items([google,direct],NOW),[direct])
    def test_excerpt_is_short_plain_text(self):
        raw=rss().replace(b'</item>', ('<description>&lt;b&gt;'+('Fine tights for everyday outfits. '*30)+'&lt;/b&gt;</description></item>').encode())
        item=parse_feed(raw,SOURCE,NOW)[0]
        self.assertLessEqual(len(item['excerpt']),281)
        self.assertNotIn('<b>',item['excerpt'])
        self.assertTrue(item['excerpt'].endswith('…'))
    def test_rss_and_tracking(self):
        item = parse_feed(rss(), SOURCE, NOW)[0]
        self.assertEqual(item['url'], 'https://example.org/story')
        self.assertEqual(item['publishedAt'], '2026-11-15T12:00:00Z')
    def test_only_publisher_featured_image_is_used(self):
        raw=rss().replace(b'<rss>',b'<rss xmlns:media="http://search.yahoo.com/mrss/">').replace(b'</item>',b'<media:content medium="image" url="https://example.org/photo.jpg" width="800" height="1000"/></item>')
        self.assertEqual(parse_feed(raw,SOURCE,NOW)[0]['illustration']['src'],'https://example.org/photo.jpg')
        for url in [b'https://evil.org/photo.jpg',b'javascript:alert(1)',b'https://example.org/logo.jpg',b'https://user:pass@example.org/photo.jpg']:
            self.assertNotIn('illustration',parse_feed(raw.replace(b'https://example.org/photo.jpg',url),SOURCE,NOW)[0])
        self.assertNotIn('illustration',parse_feed(raw.replace(b'width="800"',b'width="1"'),SOURCE,NOW)[0])
    def test_missing_image_does_not_get_an_unrelated_gallery_photo(self):
        self.assertNotIn('illustration',parse_feed(rss(),SOURCE,NOW)[0])
    def test_atom_uses_publication_not_modified_date(self):
        raw=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>New tights</title><link href="https://example.org/story"/><published>2026-11-14T12:00:00+02:00</published><updated>2026-11-15T12:00:00Z</updated></entry></feed>'
        self.assertEqual(parse_feed(raw,SOURCE,NOW)[0]['publishedAt'],'2026-11-14T10:00:00Z')
    def test_unrelated_future_undated_rejected(self):
        self.assertEqual(parse_feed(rss('The new denim collection'),SOURCE,NOW),[])
        self.assertEqual(parse_feed(rss(date='Tue, 17 Nov 2026 12:00:00 GMT'),SOURCE,NOW),[])
        self.assertEqual(parse_feed(rss(date=''),SOURCE,NOW),[])
    def test_unsafe_url_and_foreign_domain_rejected(self):
        for value in ['javascript:alert(1)','http://example.org/a','https://evil.org/story','https://user:pass@example.org/story']:
            self.assertIsNone(safe_url(value,SOURCE))
    def test_markup_is_text_and_duplicates_collapse(self):
        item=parse_feed(rss('&lt;b&gt;New tights&lt;/b&gt;'),SOURCE,NOW)[0]
        self.assertEqual(item['title'],'New tights')
        self.assertEqual(len(merge_items([item,item],NOW)),1)
    def test_partial_failure_preserves_old_source(self):
        old=collect([SOURCE],{},lambda s:rss(),NOW)
        bad={**SOURCE,'id':'bad','url':'https://example.org/bad'}
        def fetch(s):
            if s['id']=='test': raise OSError('offline')
            return rss('Red tights','https://example.org/red')
        result=collect([SOURCE,bad],old,fetch,NOW)
        self.assertEqual(len(result['items']),2)
        self.assertEqual(result['sources'][0]['status'],'error')
    def test_total_failure_keeps_success_time_and_items(self):
        old=collect([SOURCE],{},lambda s:rss(),NOW)
        def fail(s): raise OSError('offline')
        result=collect([SOURCE],old,fail,NOW)
        self.assertEqual(result['lastSuccessfulAt'],old['lastSuccessfulAt'])
        self.assertEqual(result['items'],old['items'])
    def test_empty_valid_feed_counts_as_success(self):
        result=collect([SOURCE],{},lambda s:b'<rss><channel/></rss>',NOW)
        self.assertEqual(result['sources'][0]['status'],'ok')
        self.assertEqual(result['items'],[])
    def test_html_error_is_not_a_feed(self):
        with self.assertRaises(ValueError):parse_feed(b'<html><body>Error</body></html>',SOURCE,NOW)
    def test_aggregator_requires_allowed_publisher(self):
        source={**SOURCE,'site':'https://news.google.com','publishers':['example.org']}
        raw=rss('New tights - Test','https://news.google.com/rss/articles/abc').replace(b'</item>',b'<source url="https://example.org">Test</source></item>')
        item=parse_feed(raw,source,NOW)[0]
        self.assertEqual(item['title'],'New tights')
        self.assertEqual(item['via'],'Google News')
        self.assertEqual(parse_feed(raw.replace(b'https://example.org',b'https://evil.org'),source,NOW),[])
    def test_snapshot_failure_blocks_publish_except_initial_404(self):
        seed={'version':1,'items':[],'sources':[]}
        def offline(url):raise OSError('offline')
        with self.assertRaises(OSError):updater.restore_previous(seed,offline)
        with self.assertRaises(ValueError):updater.restore_previous(seed,lambda url:b'<html>error</html>')
        def missing(url):raise updater.FetchError(404)
        self.assertEqual(updater.restore_previous(seed,missing),seed)

if __name__=='__main__':unittest.main()
