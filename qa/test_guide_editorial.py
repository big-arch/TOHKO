"""Publication and relevance invariants for the visual guide and living editorials."""
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
import copy
import importlib.util
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('editorial_updates', ROOT/'scripts/build-editorial-updates.py')
updates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updates)


def item(key='one', title='Матовые колготки: как меняется блеск', date='2026-11-20T12:00:00Z'):
    return {'id': key, 'publisherUrl': 'https://example.org/'+key, 'displayTitle': title,
            'publishedAt': date, 'summary': 'В этом материале разобраны особенности изделия и даны примеры из источника. '*3,
            'sections': [{'heading': 'Наблюдение', 'paragraphs': ['Описание проверенных деталей материала помогает сопоставить свойства разных изделий. '*8]}],
            'illustration': {'src': 'assets/example.webp'}}


class EditorialSelection(unittest.TestCase):
    def test_only_complete_russian_illustrated_articles_are_selected(self):
        good = item()
        no_body = item('no-body'); no_body['sections'] = []
        no_photo = item('no-photo'); no_photo.pop('illustration')
        external_photo = item('external'); external_photo['illustration']['src'] = 'https://example.org/p.jpg'
        english = item('english', 'Matte and shiny tights')
        self.assertEqual([i['id'] for i in updates.select('light', [no_body, no_photo, external_photo, english, good])], ['one'])

    def test_each_article_matches_its_editorial_topic(self):
        titles = {'light': 'Матовые колготки и блеск', 'patterns': 'Кружево и геометрия рисунка',
                  'construction': 'Посадка и пояс', 'product-card': 'Размер и состав модели',
                  'making': 'Переработка сырья на производстве', 'archive': 'История и основатель компании'}
        for topic, title in titles.items():
            with self.subTest(topic=topic):
                self.assertEqual(len(updates.select(topic, [item(title=title)])), 1)
                self.assertEqual(updates.select(topic, [item(title='Новая публикация')]), [])

    def test_decorative_crystals_are_not_manufacturing_news(self):
        self.assertEqual(updates.select('making', [item(title='Колготки и кристаллы для праздничного образа')]), [])

    def test_newest_three_and_duplicate_source(self):
        data = [item(str(n), date=f'2026-11-{n:02}T00:00:00Z') for n in range(10, 16)]
        data.append(copy.deepcopy(data[-1]))
        self.assertEqual([i['id'] for i in updates.select('light', data)], ['15', '14', '13'])

    def test_recent_review_of_older_story_is_visible_in_related_material(self):
        older=item('archive',date='2025-07-10')
        older['localSummary']={'generatedAt':'2026-12-27T23:26:59Z','reviewPass':True}
        current=item('recent',date='2026-12-20')
        current['checked']='2026-12-28'
        self.assertEqual(updates.select('light',[current,older],limit=1),[older])
        self.assertEqual(older['publishedAt'],'2025-07-10')

    def test_selection_never_edits_source_articles(self):
        data = [item()]; before = copy.deepcopy(data)
        updates.select('light', data)
        self.assertEqual(data, before)

    def test_addition_date_uses_actual_edit_instead_of_build_time(self):
        review = item(); review['localSummary'] = {'generatedAt': '2026-11-27T10:00:00Z'}
        with patch.object(updates, 'datetime') as clock:
            clock.fromisoformat.side_effect = datetime.fromisoformat
            clock.now.return_value = datetime(2026, 12, 20, tzinfo=timezone.utc)
            self.assertEqual(updates.addition_date([review]), '2026-11-27')
            self.assertEqual(updates.addition_date([]), updates.BASE_ADDITION)

    def test_review_date_respects_timezone_and_rejects_future(self):
        review = item(); review['localSummary'] = {'editorialReviewAt': '2026-11-28T01:30:00+03:00'}
        future = item('future'); future['localSummary'] = {'generatedAt': '2099-01-01T00:00:00Z'}
        with patch.object(updates, 'datetime') as clock:
            clock.fromisoformat.side_effect = datetime.fromisoformat
            clock.now.return_value = datetime(2026, 12, 20, tzinfo=timezone.utc)
            self.assertEqual(updates.addition_date([review, future]), '2026-11-27')

    def test_authored_text_remains_when_no_matching_update_exists(self):
        self.assertEqual(updates.select('making', []), [])
        self.assertEqual(len(updates.TOPICS['making'][2]), 3)


class PublishedGuide(unittest.TestCase):
    def test_every_comparison_uses_a_real_local_photo(self):
        text = (ROOT/'tights-guide/guide.html').read_text(encoding='utf-8')
        import re
        data = json.loads(re.search(r'id="guide-studio-data">(.*?)</script>', text).group(1))
        self.assertTrue({'wolford-1','sw54_2','l34_2','t48_3','t49_6','t11_4'} <= data['photos'].keys())
        media = {p['id']:p for p in json.loads((ROOT/'tights-guide/data/editorial-media.json').read_text('utf-8'))}
        from guide_photos import albums
        photos, stories = albums(ROOT / 'tights-guide')
        self.assertGreaterEqual(len(photos), 120)
        self.assertGreaterEqual(len(stories), 11)
        for story in stories:
            self.assertGreaterEqual(len(story['items']), 4)
            for choice in story['items']:
                left, right = [photos[k] for k in choice['shots']]
                self.assertEqual(left['product'], right['product'])
                self.assertNotEqual(left['image'], right['image'])
        media.update(photos)
        for key, photo in data['photos'].items():
            with self.subTest(photo=key):
                self.assertTrue((ROOT/'tights-guide'/photo['image']).is_file())
                self.assertEqual(photo['image'],media[key]['image'])
                self.assertGreaterEqual(photo['width'], 1200)
                self.assertTrue(photo['alt'].strip())
                if key in photos:
                    self.assertGreaterEqual(photo['height'], 1440)
                    self.assertEqual(len(photo['srcset'].split(', ')), 3)
                if photo['source']=='sources.html#photography':
                    self.assertEqual(media[key].get('origin'),'user')
                else:
                    self.assertTrue(photo['source'].startswith('https://'))

    def test_new_guide_photos_are_unique_and_responsive(self):
        from PIL import Image
        from hashlib import sha256
        from guide_photos import albums, COVERS
        site = ROOT/'tights-guide'
        photos, stories = albums(site)
        seen = set()
        for name, meta in photos.items():
            files = meta['srcset'].split(', ')
            for link, size in (piece.split() for piece in files):
                file = site/link
                with Image.open(file) as img:
                    self.assertEqual(img.format,'WEBP')
                    self.assertEqual(img.width,int(size[:-1]))
                    self.assertLessEqual(abs(img.height-img.width*meta['height']/meta['width']), 2)
                    if link == meta['image']:
                        self.assertEqual(img.size,(meta['width'],meta['height']))
                        img.verify()
                        seen.add(sha256(file.read_bytes()).digest())
        self.assertEqual(len(seen),len(photos))
        for left, right, _ in COVERS:
            self.assertEqual(photos[left]['product'],photos[right]['product'])
        angles = [key for row in stories for pair in row['items'] for key in pair['shots']]
        self.assertEqual(len(angles),len(set(angles)))
        self.assertGreaterEqual(len(angles),88)

    def test_every_answer_can_open_its_photos(self):
        import re, subprocess
        site = ROOT/'tights-guide'
        js = (site/'guide-studio.js').read_text('utf-8')
        seed = re.search(r'id="guide-studio-data">(.*?)</script>', (site/'guide.html').read_text('utf-8')).group(1)
        photos = json.loads(seed)['photos']
        references = set(re.findall(r"'((?:[a-z-]+\d+_\d+|wolford-\d+))'", js))
        self.assertFalse(references - set(photos))
        code = """
        const {options:o,recommend:r}=require('./tights-guide/guide-studio.js');
        const rows=[];
        for (const occasion of o.occasion) for (const look of o.look)
          for (const weather of o.weather) for (const priority of o.priority)
            rows.push(r({occasion,look,weather,priority}));
        console.log(JSON.stringify(rows));
        """
        runs = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,encoding='utf8'))
        self.assertEqual(len(runs),108)
        for result in runs:
            self.assertIn(result['photo'],photos)
            self.assertIn(result['detailPhoto'],photos)
            self.assertNotEqual(result['photo'],result['detailPhoto'])

    def test_notes_and_featured_channel_reach_the_matching_video(self):
        import re
        from film_notes import notes_by_id, SIRUS
        site = ROOT/'tights-guide'
        videos = {v['id']:v for v in json.loads((site/'data/videos.json').read_text('utf-8'))}
        products = {v['id'] for v in json.loads((site/'data/catalog.json').read_text('utf-8'))['items']}
        notes = notes_by_id(videos)
        page = (site/'videos.html').read_text('utf-8')
        guide = (site/'guide.html').read_text('utf-8')
        self.assertEqual(set(re.findall(r'data-film-note="([^"]+)"',page)),set(notes))
        self.assertEqual(set(re.findall(r'data-read-film="([^"]+)"',page)),set(notes))
        self.assertGreaterEqual(len(notes),32)
        films = set(re.findall(r'data-film="([^"]+)"',guide))
        self.assertEqual(set(re.findall(r'data-film-note="([^"]+)"',guide)),films.intersection(notes))
        self.assertIn('videos.html?channel='+SIRUS,guide)
        self.assertIn('data-video-section="notes"',page)
        author = [k for k,v in videos.items() if v.get('sourceId')==SIRUS]
        self.assertGreaterEqual(len(set(author).intersection(notes)),15)
        for key in author:
            self.assertIn('data-video-card="'+key+'" data-video-channel="'+SIRUS+'"',page)
            self.assertEqual(videos[key]['authorUrl'].casefold(),'https://www.youtube.com/@siruslynylons')
        for entry in notes.values():
            if entry.get('catalog'):
                self.assertIn(entry['catalog'],products)
            self.assertGreater(len(entry['observation'])+len(entry['tryon']),240)

    def test_guide_talks_have_a_matching_review_and_their_own_author(self):
        from film_notes import notes_by_id, SIRUS
        site = ROOT/'tights-guide'
        entries = json.loads((site/'data/videos.json').read_text('utf-8'))
        videos = {v['id']: v for v in entries}
        notes = notes_by_id(videos)
        page = (site/'videos.html').read_text('utf-8')
        paired = {key: n['talk'] for key,n in notes.items() if 'talk' in n}
        self.assertGreaterEqual(len(paired), 8)
        self.assertEqual(len(paired), len(set(paired.values())))
        for review,talk in paired.items():
            self.assertIn(f'data-film-note="{review}" data-film-talk="{talk}"',page)
            self.assertEqual(videos[talk]['sourceId'], SIRUS)
            self.assertNotIn(talk, notes)
        self.assertEqual(paired['P7dGRVO50Ps'], 'vuSkdd-NzhQ')
        videos['vuSkdd-NzhQ']['sourceId'] = 'other'
        with self.assertRaises(ValueError):
            notes_by_id(videos)

    def test_verified_chapters_are_in_range_and_match_author_description(self):
        from film_notes import notes_by_id, check_chapters
        site = ROOT/'tights-guide'
        videos = {v['id']:v for v in json.loads((site/'data/videos.json').read_text('utf-8'))}
        notes = notes_by_id(videos)
        page = (site/'videos.html').read_text('utf-8')
        expected = {'REwCM0ebW44':[180,257,357], 'hl3wGhxh2m0':[30,64,97,123],
                    '7b5w75QHcxY':[48,140,210,300,390]}
        for key,positions in expected.items():
            self.assertEqual([pos for pos,title in notes[key]['chapters']], positions)
            section = page.split(f'data-film-note="{key}"')[1].split('</article>')[0]
            for pos in positions:
                self.assertIn(f'data-film-seek="{pos}"', section)
        for rows in ([], [[-1,'X']], [[16,'X'],[8,'Y']], [[5,'X'],[5,'Y']], [[60,'End']], [[1,'']], [[True,'X']]):
            with self.assertRaises(ValueError):
                check_chapters(rows, '1:00')

    def test_video_page_uses_inline_help_in_the_masthead(self):
        page = (ROOT/'tights-guide/videos.html').read_text('utf-8')
        self.assertEqual(page.count('id="tonko-help-slot"'), 1)
        header = page.split('</header>')[0]
        self.assertIn('id="tonko-help-slot"',header)
        self.assertIn('href="videos.html" aria-current="page"',header)
        self.assertNotIn('class="tonko-home"',header)

    def test_authored_chapters_have_navigation_sources_and_no_duplicates(self):
        self.assertEqual(set(updates.CHAPTERS), set(updates.TOPICS))
        for topic, additions in updates.CHAPTERS.items():
            with self.subTest(topic=topic):
                text = (ROOT/'tights-guide'/f'read-{topic}.html').read_text('utf-8')
                self.assertGreaterEqual(len(additions['sections']), 3)
                for key, title, paragraphs in additions['sections']:
                    self.assertEqual(text.count(f'id="section-{key}"'), 1)
                    self.assertIn(f'href="#section-{key}"', text)
                    self.assertIn(updates.H(title), text)
                    for paragraph in paragraphs:
                        self.assertIn(updates.H(paragraph), text)
                self.assertTrue(additions['sources'])
                for label, url in additions['sources']:
                    self.assertTrue(url.startswith('https://'))
                    self.assertIn(updates.H(url), text)

    def test_guide_uses_youtube_with_local_high_resolution_posters(self):
        import re
        page = (ROOT / 'tights-guide/guide.html').read_text('utf-8')
        videos = {v['id']: v for v in json.loads((ROOT/'tights-guide/data/videos.json').read_text('utf-8'))}
        self.assertNotRegex(page, r'<(?:iframe|video)\b')
        slots = re.findall(r'data-film="([\w-]{11})"', page)
        self.assertGreaterEqual(len(slots), 14)
        for key in slots:
            v = videos[key]
            self.assertEqual(v['provider'], 'youtube')
            self.assertEqual(v['url'], 'https://www.youtube.com/watch?v=' + key)
            self.assertTrue((ROOT / 'tights-guide' / v['thumbnail']).is_file())
            self.assertGreaterEqual(v['thumbnailWidth'], 1200)
        self.assertIn('https://www.youtube.com/embed/', (ROOT/'tights-guide/choice.js').read_text('utf-8'))
        htmlids = re.findall(r'\sid="([^"]+)"', page)
        self.assertEqual(len(htmlids), len(set(htmlids)))


if __name__ == '__main__': unittest.main()
