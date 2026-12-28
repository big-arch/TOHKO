"""Video feed boundaries, source outage recovery, and catalog preservation."""
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from video_feed import FetchError, candidates, classify, collect, identity, verify

spec = importlib.util.spec_from_file_location("update_videos", ROOT / "scripts/update-videos.py")
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)
NOW = datetime(2026, 11, 16, 12, tzinfo=timezone.utc)
CONFIG = json.loads((ROOT / "tights-guide/data/video-sources.json").read_text("utf-8"))
SOURCE = CONFIG["sources"][0]
ID = "abcdefghijk"


def feed(title="How to choose opaque tights", published="2026-11-15T10:00:00Z", link=None, channel=None):
    channel = channel or SOURCE["channelId"]
    return f'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">
      <yt:channelId>{channel}</yt:channelId><entry><yt:channelId>{channel}</yt:channelId>
      <yt:videoId>{ID}</yt:videoId><title>{title}</title><published>{published}</published>
      <link rel="alternate" href="{link or 'https://www.youtube.com/watch?v='+ID}"/>
      <media:group><media:description>How to find the right tights for your wardrobe.</media:description></media:group></entry></feed>'''.encode()


def embed(**changes):
    data = dict(type="video", title="How to choose opaque tights", author_name="CalzedoniaOfficial",
                author_url=SOURCE["authorUrls"][0], thumbnail_url="https://i.ytimg.com/vi/"+ID+"/hqdefault.jpg",
                thumbnail_width=480, thumbnail_height=360,
                html='<iframe src="https://www.youtube.com/embed/'+ID+'"></iframe>')
    data.update(changes)
    return json.dumps(data).encode()


def config():
    value = copy.deepcopy(CONFIG)
    value["sources"] = [copy.deepcopy(SOURCE)]
    return value


def store(video):
    return "assets/videos-new/" + video["id"] + ".jpg"


class FeedTests(unittest.TestCase):
    def test_date_from_feed_not_fetch_time(self):
        found = candidates(feed(), SOURCE, NOW, 540)
        self.assertEqual(found[0]["publishedAt"], "2026-11-15T10:00:00Z")
        self.assertEqual(found[0]["topics"], ["choice"])

    def test_missing_ambiguous_future_invalid_and_old_dates_are_rejected(self):
        for value in ("", "2026-11-15", "not-a-date", "2026-11-15T12:00:00", "2030-01-01T00:00:00Z", "2020-01-01T00:00:00Z"):
            with self.subTest(value=value):
                self.assertEqual(candidates(feed(published=value), SOURCE, NOW, 540), [])

    def test_timezone_normalized(self):
        self.assertEqual(candidates(feed(published="2026-11-15T13:00:00+03:00"), SOURCE, NOW, 540)[0]["publishedAt"], "2026-11-15T10:00:00Z")

    def test_unrelated_title_is_not_saved_due_to_channel_footer(self):
        self.assertEqual(candidates(feed(title="Winter jackets and shoes"), SOURCE, NOW, 540), [])
        self.assertEqual(classify("New bikini collection"), [])
        self.assertEqual(classify("Nude tights fetish compilation"), [])

    def test_identity_enforces_exact_official_domains(self):
        for url in ("https://www.youtube.com.evil.test/watch?v="+ID,
                    "https://www.youtube.com@evil.test/watch?v="+ID,
                    "http://www.youtube.com/watch?v="+ID,
                    "https://evil.test/embed/"+ID,
                    "https://player.vimeo.com/video/1224898418?h=private"):
            self.assertIsNone(identity(url), url)
        self.assertEqual(identity("https://youtu.be/"+ID)[1], ID)
        self.assertEqual(candidates(feed(link="https://evil.test/watch?v="+ID), SOURCE, NOW, 540), [])

    def test_channel_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            candidates(feed(channel="UC"+"x"*22), SOURCE, NOW, 540)

    def test_real_youtube_feed_omits_uc_at_root_but_not_in_entry(self):
        channel = SOURCE["channelId"].encode()
        raw = feed().replace(b'<yt:channelId>'+channel, b'<yt:channelId>'+channel[2:], 1)
        self.assertEqual(len(candidates(raw, SOURCE, NOW, 540)), 1)

    def test_entity_and_wrong_feed_rejected(self):
        for raw in (b'<feed/>', b'<!DOCTYPE feed><feed/>'):
            with self.assertRaises(ValueError):
                candidates(raw, SOURCE, NOW, 540)

    def test_oembed_rejects_foreign_author_host_or_wrong_video(self):
        candidate = candidates(feed(), SOURCE, NOW, 540)[0]
        for changes in ({"author_url": "https://www.youtube.com/@someone-else"},
                        {"html": '<iframe src="https://evil.test/embed/'+ID+'"></iframe>'},
                        {"html": '<iframe src="https://www.youtube.com/embed/xxxxxxxxxxx"></iframe>'},
                        {"html": '<iframe src="https://www.youtube.com/watch?v='+ID+'"></iframe>'},
                        {"thumbnail_url": "https://evil.test/preview.jpg"},
                        {"type": "link"}, {"title": "Beachwear summer campaign"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                verify(candidate, SOURCE, embed(**changes), NOW, 540)

    def test_html_is_stripped_from_display_metadata(self):
        candidate = candidates(feed(), SOURCE, NOW, 540)[0]
        video = verify(candidate, SOURCE, embed(title='<script>alert(1)</script>Opaque tights'), NOW, 540)
        self.assertEqual(video["title"], "Opaque tights")
        self.assertNotIn("html", video)
        self.assertEqual(video["language"], "original")
    def test_only_youtube_sources_and_restored_clips(self):
        settings = config()
        settings["sources"][0]["kind"] = "publisher-atom"
        with self.assertRaises(ValueError):
            collect(settings, [], {}, self.fail, store, NOW)
        legacy = [{"id": "snag-motion", "provider": "native"}, {"id": "vimeo-1100274499", "provider": "vimeo"}]
        valid = dict(id=ID, provider="youtube", title="Tights", url="https://www.youtube.com/watch?v=" + ID)
        def fetch(url):
            if url.endswith("video-feed-state.json"):
                return b'{"version":1,"sources":[]}'
            return json.dumps(legacy + [valid]).encode()
        restored, _ = updater.restore_previous([], fetch)
        self.assertEqual(restored, [valid])
        self.assertIsNone(identity("https://vimeo.com/1100274499"))
        final, _ = collect(config(), legacy + [valid], {}, lambda u: feed(), store, NOW)
        self.assertEqual(final, [valid])

    def test_outage_preserves_catalog_and_backoff_then_recovers(self):
        original = [{"id": "defghijklmn", "provider": "youtube", "title": "Existing", "originalTitle": "Existing", "author": "Author"}]
        def fail(url):
            raise FetchError(429)
        first, state = collect(config(), original, {}, fail, store, NOW)
        self.assertEqual(first, original)
        self.assertEqual(state["sources"][0]["status"], "error")
        calls = []
        def unexpected(url):
            calls.append(url)
            raise AssertionError("backoff source must not be fetched")
        second, later = collect(config(), first, state, unexpected, store, NOW + timedelta(minutes=30))
        self.assertEqual(second, original)
        self.assertEqual(calls, [])
        def success(url):
            return feed() if "feeds/" in url else embed()
        third, recovered = collect(config(), second, later, success, store, NOW + timedelta(hours=3))
        self.assertIn(original[0], third)
        self.assertIn(ID, [r["id"] for r in third])
        self.assertEqual(recovered["sources"][0]["failures"], 0)
        self.assertEqual(recovered["sources"][0]["status"], "ok")

    def test_503_spreads_retries_and_preserves_the_latest_snapshot(self):
        existing = [{"id": "approved", "originalTitle": "Look", "author": "TONKO"}]
        def down(url):
            raise FetchError(503)
        now, state = NOW, {}
        for minutes in (30, 60, 120, 240, 240):
            held, state = collect(config(), existing, state, down, store, now)
            self.assertEqual(existing, held)
            retry = datetime.fromisoformat(state["sources"][0]["nextRetryAt"].replace("Z", "+00:00"))
            self.assertGreaterEqual(retry, now + timedelta(minutes=minutes))
            self.assertLess(retry, now + timedelta(minutes=minutes + 30))
            now = retry
        _, states = collect(CONFIG, existing, {}, down, store, NOW)
        self.assertGreater(len({row["nextRetryAt"] for row in states["sources"]}), 2)

    def test_old_503_timer_migrates_without_shortening_server_pause(self):
        timer = dict(id=SOURCE["id"], error="HTTP 503", failures=2,
                     lastAttemptAt="2026-11-16T12:00:00Z", nextRetryAt="2026-11-16T16:00:00Z")
        def fetch(url):
            return feed() if "feeds/" in url else embed()
        archive, state = collect(config(), [], {"sources": [timer]}, fetch, store, NOW + timedelta(minutes=25))
        self.assertFalse(archive)
        self.assertLess(state["sources"][0]["nextRetryAt"], "2026-11-16T13:30:00Z")
        updated, ok = collect(config(), [], state, fetch, store, NOW + timedelta(minutes=90))
        self.assertEqual([v["id"] for v in updated], [ID])
        self.assertEqual(ok["sources"][0]["failures"], 0)
        def unavailable(url):
            raise FetchError(503, NOW + timedelta(hours=4))
        _, advised = collect(config(), [], {"sources": [dict(timer, nextRetryAt=None, failures=1)]},
                             unavailable, store, NOW)
        deferred, report = collect(config(), [], advised, self.fail, store, NOW + timedelta(hours=3))
        self.assertFalse(deferred)
        self.assertEqual(report["sources"][0]["nextRetryAt"], timer["nextRetryAt"])
        _, ok = collect(config(), [], report, fetch, store, NOW + timedelta(hours=4))
        self.assertNotIn("serverRetryAt", ok["sources"][0])

    def test_retry_after_header_parsing(self):
        parse = updater.retry_after
        self.assertEqual(parse(" 3600 ", NOW), NOW + timedelta(hours=1))
        self.assertEqual(parse("Mon, 16 Nov 2026 14:00:00 GMT", NOW), NOW + timedelta(hours=2))
        self.assertEqual(parse("999999999999999", NOW), NOW + timedelta(days=7))
        for bad in ["", "-60", "an error", "Sun, 15 Nov 2026 10:00:00 GMT", "0", "1"*160]:
            self.assertIsNone(parse(bad, NOW))

    def test_curl_reads_retry_after_without_altering_preview_bytes(self):
        from unittest.mock import patch
        get = updater.Fetcher(config())
        with patch.object(updater.subprocess, "run") as request:
            request.return_value.returncode = 0
            request.return_value.stdout = b"\x89PNG\n\nabc\n200\n\n"
            self.assertEqual(get(SOURCE["url"]), b"\x89PNG\n\nabc")
            request.return_value.stdout = b"unavailable\n503\n\n14400"
            with self.assertRaises(FetchError) as failed:
                get(SOURCE["url"])
            self.assertEqual(failed.exception.status, 503)
            self.assertGreater(failed.exception.retry_at, datetime.now(timezone.utc) + timedelta(hours=3))

    def test_oembed_unavailable_does_not_replace_originals(self):
        original = [{"id": "curated", "originalTitle": "Existing", "author": "Author"}]
        def fetch(url):
            if "feeds/" in url:
                return feed()
            raise FetchError(403)
        catalog, state = collect(config(), original, {}, fetch, store, NOW)
        self.assertEqual(catalog, original)
        self.assertEqual(state["added"], 0)
        self.assertEqual(state["sources"][0]["rejected"], 1)

    def test_dedup_prevents_repeat_network_verification(self):
        def fetch(url):
            return feed() if "feeds/" in url else embed()
        first, state = collect(config(), [], {}, fetch, store, NOW)
        calls = []
        def counted(url):
            calls.append(url)
            return feed()
        second, _ = collect(config(), first, state, counted, store, NOW + timedelta(hours=6))
        self.assertEqual(second, first)
        self.assertEqual(len(calls), 1)

    def test_deployed_restore_does_not_erase_local_curated_changes(self):
        seed = [{"id": "curated", "title": "Current edit"}]
        def fetch(url):
            if url.endswith("video-feed-state.json"):
                raise FetchError(404)
            return json.dumps([{"id": "curated", "title": "Old live title"}, {"id": "other", "title": "Live history"}]).encode()
        result, state = updater.restore_previous(seed, fetch)
        self.assertEqual(result[0]["title"], "Current edit")
        self.assertEqual(len(result), 2)
        self.assertEqual(state, {})
        with self.assertRaises(FetchError):
            updater.restore_previous(seed, lambda url: (_ for _ in ()).throw(FetchError(503)))

    def test_catalog_cap_keeps_newest_auto_entries_and_all_curated(self):
        fixed = {'id':'curated','title':'Original','author':'Author'}
        old = [dict(id=str(n),title=str(n),author='Author',addedBy='feed',publishedAt=f'2026-11-{n:02}') for n in range(1,5)]
        settings = config();settings['maxAutoVideos']=2
        catalog, _ = collect(settings,[fixed]+old,{},lambda url: feed(title='Unrelated jacket'),store,NOW)
        self.assertIn(fixed,catalog)
        self.assertEqual([x['id'] for x in catalog if x.get('addedBy')=='feed'],['4','3'])

    def test_full_catalog_ignores_an_older_entry_before_oembed(self):
        settings = config()
        settings['maxAutoVideos'] = 1
        newest = dict(id="stored", title="A new pair", author="Brand", addedBy="feed",
                      publishedAt="2026-11-16T09:00:00Z")
        def fetch(url):
            self.assertEqual(url, SOURCE['url'])
            return feed(published="2026-11-14T01:00:00Z")
        items, state = collect(settings, [newest], {}, fetch, store, NOW)
        self.assertEqual(items, [newest])
        self.assertEqual(state['added'], 0)

    def test_newest_source_wins_even_at_end_of_config(self):
        settings = config()
        settings['maxNewPerRun'] = 1
        channel = 'UC' + '7' * 22
        url = 'https://www.youtube.com/feeds/videos.xml?channel_id=' + channel
        settings['sources'].append({**SOURCE, 'id':'another-source', 'channelId':channel, 'url':url})
        def fetch(address):
            if address == SOURCE['url']:
                return feed(published='2026-11-11T00:00:00Z').replace(ID.encode(), b'olderclip01')
            if address == url:
                return feed(channel=channel)
            return embed()
        items, state = collect(settings, [], {}, fetch, store, NOW)
        self.assertEqual([x['id'] for x in items], [ID])
        self.assertEqual(state['sources'][1]['added'], 1)

    def test_max_new_limits_oembed_and_thumbnail_requests(self):
        settings=config();settings['maxNewPerRun']=1
        # Three distinct feed videos with no extra discovery pages.
        raw=feed();entry=raw[raw.index(b'<entry>'):raw.index(b'</entry>')+8]
        raw=raw.replace(b'</feed>',entry.replace(ID.encode(),b'xxxxxxxxxxx')+entry.replace(ID.encode(),b'yyyyyyyyyyy')+b'</feed>')
        calls=[];stored=[]
        def fetch(url):
            calls.append(url)
            return raw if 'feeds/' in url else embed()
        def thumbnail(video):
            stored.append(video['id']);return store(video)
        catalog,state=collect(settings,[],{},fetch,thumbnail,NOW)
        self.assertEqual(len(catalog),1)
        self.assertEqual(len(calls),2)
        self.assertEqual(stored,[ID])
        self.assertEqual(state['sources'][0]['candidates'],3)


class PublicListingTests(unittest.TestCase):
    """No connection to YouTube. Only known upload and Schema.org fields."""
    def setUp(self):
        self.channel = copy.deepcopy(next(s for s in CONFIG['sources'] if s['id'] == 'sirusly-nylons-youtube'))
        self.setting = {**CONFIG, 'sources':[self.channel]}
        self.video = 'https://www.youtube.com/watch?v=' + ID
        self.author = self.channel['authorUrls'][0]
        self.calls = []
        self.outage = FetchError(503)
        self.public = f'''<link rel="canonical" href="{self.video}">
          <link itemprop="embedUrl" href="https://www.youtube.com/embed/{ID}">
          <link itemprop="url" href="{self.author}">
          <meta itemprop="datePublished" content="2026-11-15T10:00:00+02:00">
          <meta itemprop="name" content="Sofsy tights review">
          <meta itemprop="description" content="How the back seam looks.">'''.encode()
        self.oembed = embed(title='Sofsy tights review', author_url=self.author, author_name='Emma S')

    def listing(self):
        view = dict(videoId=ID, title=dict(runs=[dict(text='Sofsy tights review')]))
        item = dict(richItemRenderer=dict(content=dict(videoRenderer=view)))
        grid = dict(richGridRenderer=dict(contents=[item, item]))
        url = '/@SiruslyNylons/videos'
        endpoint = dict(commandMetadata=dict(webCommandMetadata=dict(url=url)))
        tab = dict(tabRenderer=dict(selected=True, content=grid, endpoint=endpoint))
        root = dict(metadata=dict(channelMetadataRenderer=dict(externalId=self.channel['channelId'])),
                    contents=dict(twoColumnBrowseResultsRenderer=dict(tabs=[tab])))
        return ('<script>var ytInitialData = '+json.dumps(root)+';</script>').encode()

    def fetch(self, url):
        self.calls.append(url)
        if url == self.channel['url']:
            raise self.outage
        if url == self.channel['uploadsPage']:
            return self.listing()
        if url == self.video:
            return self.public
        if url.startswith('https://www.youtube.com/oembed?'):
            return self.oembed
        self.fail('Unexpected network destination')

    def test_listing_preserves_real_publish_date_and_prevents_duplicate(self):
        out, state = collect(self.setting, [], {}, self.fetch, store, NOW)
        self.assertEqual([v['id'] for v in out], [ID])
        self.assertEqual(out[0]['publishedAt'], '2026-11-15T08:00:00Z')
        self.assertEqual(out[0]['dateSource'], 'youtube:datePublished')
        self.assertEqual(state['sources'][0]['checkedVia'], 'uploadsPage')
        self.assertEqual(len(self.calls), 4)
        self.calls.clear()
        kept, _ = collect(self.setting, out, state, self.fetch, store, NOW + timedelta(minutes=15))
        self.assertEqual(kept, out)
        self.assertEqual(self.calls, [self.channel['url']])

    def test_missing_sibling_does_not_hide_a_valid_upload(self):
        other = 'missing1234'
        entries = [(other, 'First tights review'), (ID, 'Sofsy tights review')]
        for unavailable in (b'<html></html>', FetchError(404), FetchError(410)):
            def get(url):
                if url.endswith(other):
                    if isinstance(unavailable, FetchError):
                        raise unavailable
                    return unavailable
                return self.fetch(url)
            with patch('youtube_listing.public_uploads', return_value=entries):
                out, state = collect(self.setting, [], {}, get, store, NOW)
            result = state['sources'][0]
            self.assertEqual([v['id'] for v in out], [ID])
            self.assertEqual(result['incompleteUploads'], 1)
            self.assertNotIn(other, json.dumps(result))
            self.assertEqual(result['status'], 'ok')

    def test_listing_rotates_without_skipping_unseen_uploads(self):
        entries = [('missing1234', 'First tights review'), ('missing5678', 'Other tights review'),
                   (ID, 'Sofsy tights review')]
        def get(url):
            if 'watch?v=missing' in url:
                self.calls.append(url)
                return b'<html></html>'
            return self.fetch(url)
        with patch('youtube_listing.public_uploads', return_value=entries):
            out, state = collect(self.setting, [], {}, get, store, NOW)
            self.assertFalse(out)
            report = state['sources'][0]
            self.assertEqual(report['incompleteUploads'], 2)
            self.assertEqual(report['status'], 'error')
            self.assertNotIn('lastSuccessfulAt',report)
            self.assertNotIn(self.video, self.calls)
            self.assertEqual(sum('watch?v=' in link for link in self.calls), 2)
            self.calls.clear()
            out, state = collect(self.setting, out, state, get, store, NOW + timedelta(hours=3))
            self.assertEqual([v['id'] for v in out], [ID])
            self.assertEqual([u for u in self.calls if 'watch?v=' in u][0], self.video)
            self.assertEqual(state['sources'][0]['incompleteUploads'], 1)
            self.assertEqual(len(state['sources'][0]['listingVisited']), 3)

    def test_watch_denial_prevents_second_request_and_respects_retry_after(self):
        entries = [('missing1234', 'First tights review'), (ID, 'Sofsy tights review')]
        for code in (403, 404, 429, 503):
            def get(url):
                if url.endswith('missing1234'):
                    raise FetchError(code, NOW + timedelta(hours=6))
                return self.fetch(url)
            self.calls.clear()
            with patch('youtube_listing.public_uploads', return_value=entries):
                out, state = collect(self.setting, [], {}, get, store, NOW)
            self.assertFalse(out)
            self.assertNotIn(self.video, self.calls)
            self.assertEqual(state['sources'][0]['nextRetryAt'], '2026-11-16T18:00:00Z')

    def test_fallback_never_on_denial_or_requested_pause(self):
        for issue in [FetchError(403), FetchError(429), FetchError(503, NOW + timedelta(hours=1))]:
            self.calls.clear()
            self.outage = issue
            out, state = collect(self.setting, [], {}, self.fetch, store, NOW)
            self.assertFalse(out)
            self.assertEqual(state['sources'][0]['status'], 'error')
            self.assertEqual(self.calls, [self.channel['url']])

    def test_do_not_replace_unknown_date_or_foreign_author(self):
        original = self.public
        for bad in [original.replace(b'datePublished', b'uploadDate'),
                    original.replace(b'SiruslyNylons', b'unrelated'),
                    original.replace(b'embed/', b'playlist/'),
                    original.replace(b'watch?v=', b'results?q='),
                    original.replace(b'Sofsy tights review', b'A different topic')]:
            self.public = bad
            out, _ = collect(self.setting, [], {}, self.fetch, store, NOW)
            self.assertFalse(out)
        self.public = original
        self.oembed = embed(title='Sofsy tights review', author_url='https://www.youtube.com/@someone')
        out, _ = collect(self.setting, [], {}, self.fetch, store, NOW)
        self.assertFalse(out)

    def test_official_thumbnail_prefers_hd_and_handles_missing_large_files(self):
        from PIL import Image
        from io import BytesIO
        hd = 'https://i.ytimg.com/vi/'+ID+'/maxresdefault.jpg'
        sd = hd.replace('maxresdefault','hqdefault')
        def poster(w,h):
            out=BytesIO()
            Image.new('RGB',(w,h)).save(out,'JPEG')
            return out.getvalue()
        for source in [poster(1280,720), poster(120,90), FetchError(404)]:
            data={'id':ID,'thumbnailSource':sd}
            def get(url,limit):
                if url==sd:
                    return poster(480,360)
                if isinstance(source,FetchError):
                    raise source
                return source
            updater.official_poster(data,get)
            self.assertEqual(data['thumbnailSource'],hd if data['thumbnailWidth']==1280 else sd)
        with self.assertRaises(FetchError):
            source = FetchError(429)
            updater.official_poster({'id':ID,'thumbnailSource':sd},get)

    def test_sofa_talk_needs_a_concrete_topic_outside_the_series_name(self):
        profile = "fashion-review"
        self.assertTrue(classify("Are Thermal Tights Worn All Year? | Nylon Sofa Talk w/ Emma Sirus", profile=profile))
        self.assertFalse(classify("Do I need another jacket? | Nylon Sofa Talk w/ Emma Sirus", profile=profile))
        self.assertFalse(classify("Jacket review | Nylon Sofa Talk w/ Emma Sirus", profile=profile))

    def test_review_copy_is_based_on_the_specific_title(self):
        from video_feed import review_copy
        title, intro = review_copy("Sofsy Back Seam Tights | Review and Try On | Emma Sirus", "Emma S")
        self.assertEqual(title, "Sofsy Back Seam · обзор и примерка")
        self.assertIn("пяткой", intro)
        self.assertIn("Emma S", intro)
        self.assertIn("пояс", review_copy("Seamless Wolford Fatal 15 Tights Review", "Emma S")[1])
        self.assertNotIn("пяткой", review_copy("Thermal pantyhose review", "Emma S")[1])

    def test_channel_tab_and_identity_are_pinned(self):
        from youtube_listing import public_uploads, validate_listing
        for bad in ['https://www.youtube.com/@another/videos', 'https://example.org/', self.author+'/videos?q=a']:
            with self.assertRaises(ValueError):
                validate_listing({**self.channel,'uploadsPage':bad})
        for body in [b'', self.listing().replace(self.channel['channelId'].encode(), b'x'),
                     self.listing().replace(b'/videos', b'/shorts')]:
            with self.assertRaises(ValueError):
                public_uploads(body, self.channel)


if __name__ == "__main__":
    unittest.main()
