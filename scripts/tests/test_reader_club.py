"""Public reader edition, verification of inputs and client behaviour. No network."""
import base64
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'tights-guide'
sys.path.insert(0, str(ROOT/'scripts'))
import club_board
import club_catalog
import clubhouse


def text(p):
    return p.read_text(encoding='utf-8')


def client(name):
    return json.loads(text(SITE/'data'/name).partition('=')[2].strip().rstrip(';'))


class BoardTest(unittest.TestCase):
    def post(self, n=1, uid=1, vote='battle', key='2026-12-28', value=1, body=''):
        return dict(state='open', number=n, user={'type':'User', 'id':uid}, body=body,
                    title=f'[TONKO {vote}] {key} {value}', labels=[])

    def test_only_latest_open_vote_by_person_and_poll(self):
        rows = [self.post(), self.post(4,value=2), self.post(7,uid=2),
                self.post(8,uid=2,value=3), self.post(9,uid=2,vote='question',value=3),
                {**self.post(10,uid=3),'pull_request':{}}, {**self.post(30),'state':'closed'},
                {**self.post(11),'user':{'type':'Bot','id':3}}]
        data = club_board.aggregate(rows[::-1],set(),'now')
        self.assertEqual(data['votes'], {'battle:2026-12-28':[1,1],'question:2026-12-28':[0,0,1]})
        self.assertNotIn('user', json.dumps(data))

    def test_only_moderated_exact_version_is_published(self):
        review = self.post(vote='review', key='id', body='В поясе ровная резинка', value=4)
        def summarize(r):
            return club_board.aggregate([r],{'id'},'now')
        self.assertFalse(summarize(review)['letters'])
        self.assertEqual(summarize(review)['ratings']['id'],{'count':1, 'sum':4})
        self.assertFalse(club_board.aggregate([review],set(),'now')['ratings'])
        review['labels']=[dict(name=club_board.review_label(review['title'],review['body']))]
        self.assertEqual(summarize(review)['letters'][0]['stars'],4)
        self.assertFalse(summarize({**review,'body':'Новая версия того же сообщения'})['letters'])
        for body in ['Контакт 1 2 3 4 5 6 7 8', 'Ссылка https://example.org','Чужой адрес me@example.org','<script>test</script>']:
            review['labels']=[dict(name=club_board.review_label(review['title'],body))]
            self.assertFalse(summarize({**review,'body':body})['letters'])

    def test_last_complete_totals_on_outage(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root/'data').mkdir()
            with patch('club_board.request_json',return_value=[self.post()]):
                before=club_board.board(root,set(),True)
            with patch('club_board.request_json',side_effect=OSError('offline')):
                self.assertEqual(club_board.board(root,set(),True),before)

    def test_no_http_during_local_build(self):
        with tempfile.TemporaryDirectory() as name, patch('club_board.request_json') as request:
            root=Path(name)
            (root/'data').mkdir()
            self.assertEqual(club_board.board(root,set()),club_board.EMPTY)
            request.assert_not_called()


class ReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=client('catalog.js')['items']
        cls.by_id={x['id']:x for x in cls.catalog}
        cls.edition=client('club-feed.js')

    def test_generated_routes_and_rebuild(self):
        for page in clubhouse.PAGES:
            html=text(SITE/(page+'.html'))
            self.assertEqual(html.count('data-reader="'+page+'"'),1)
            self.assertEqual(html.count('id="tk-lightbox"'),1)
            self.assertIn('href="club.html"',html)
            self.assertNotIn('{{',html)
            self.assertEqual(html.count('<main'),1)
            self.assertEqual(html.count('id="issue-menu"'),1)
            mobile=re.search('<details class="tk-toc">(.*?)</details>',html,re.S)[1]
            self.assertEqual(mobile.count('aria-current="page"'),1)
            self.assertEqual(mobile.count('<a href='),len(clubhouse.NAV))
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            files=[SITE/(name+'.html') for name in [*clubhouse.ROUTES,'index','privacy']]+[SITE/'wear-link.js']
            for f in files:
                shutil.copyfile(f,folder/f.name)
            selected=clubhouse.daily(self.catalog)
            clubhouse.promote(folder,selected)
            once=[text(folder/f.name) for f in files]
            clubhouse.promote(folder,selected)
            self.assertEqual(once,[text(folder/f.name) for f in files])
            for html in once[:-1]:
                self.assertEqual(html.count('<!-- reader-links -->'),1)

    def test_daily_and_photographs(self):
        self.assertEqual(len(self.catalog),len(self.by_id))
        day=self.by_id[self.edition['pick']]
        self.assertTrue(day['photos'])
        self.assertEqual(day['productKind'],'колготки')
        self.assertIn('passport.html?id='+day['id'],text(SITE/'index.html'))
        cover=text(SITE/'club.html')
        self.assertIn('id="today-image" href="passport.html?id='+day['id']+'"',cover)
        self.assertIn('datetime="'+self.edition['day']+'"',cover)
        self.assertIn('src="'+day['photos'][0]['image']+'"',cover)
        for row in self.catalog:
            seen={row.get('image')}
            for shot in row.get('photos',[]):
                self.assertNotIn(shot['image'], seen)
                seen.add(shot['image'])
                self.assertTrue((shot.get('source') or row['source']).startswith('https://'))
                for key in ('image','thumbnail'):
                    path=shot[key]
                    self.assertTrue(path.startswith('assets/') and '..' not in path)
                    self.assertTrue((SITE/path).is_file(),path)

    def test_official_catalogue_joins(self):
        for v in club_catalog.read(club_catalog.HERE/'views.json'):
            row=self.by_id.get(v['id'])
            if row and row['source']==v['source']:
                self.assertIn(v['url'],[s.get('imageSource') for s in row.get('photos',[])])
        for ref in club_catalog.series_items(SITE):
            row=self.by_id.get(ref['id'])
            if row and row['source']==ref['source']:
                self.assertEqual(row['den'],ref['den'])
                self.assertEqual(row['brand'],ref['brand'])
        self.assertEqual(club_catalog.identify({'model':'Matteo'}),{})
        self.assertNotIn('tone',club_catalog.identify({'model':'Black and red'}))

    def test_real_destinations_for_articles_films_and_quizzes(self):
        news=text(SITE/'news.html')
        for row in self.edition['news']:
            self.assertIn(row['url'].partition('#')[2],news)
        ids={v['id'] for v in self.edition['films']}
        for v in self.edition['films']:
            self.assertTrue((SITE/v['thumbnail']).is_file())
        for product, videos in self.edition['links'].items():
            self.assertIn(product,self.by_id)
            self.assertFalse(set(videos)-ids)
        # A video can leave the public feed. Keep the mapping only while both endpoints exist.
        if 'archive-pkg-wolford' in self.by_id:
            self.assertEqual('REwCM0ebW44' in ids,
                             'REwCM0ebW44' in self.edition['links']['archive-pkg-wolford'])
        script=text(SITE/'album.js')
        games=re.findall(r"\['(label-[\w-]+)',(\d+),\[([0-9,]+)\],'",script)
        self.assertGreaterEqual(len(games),5)
        for pid,index,options in games:
            r=self.by_id.get(pid)
            if r:
                self.assertIn(str(r['den']),options.split(','))
                self.assertGreater(len(r['photos'])+1,int(index))

    def test_pack_bytes_and_history(self):
        rows=client('pack-signatures.js')
        self.assertEqual(len(rows),len(json.loads(text(SITE/'data/packaging.json'))))
        for pid,brand,title,den,src,match,fingerprint in rows:
            self.assertEqual(len(base64.b64decode(fingerprint,validate=True)),240)
            self.assertTrue((SITE/src).exists())
            if match:
                self.assertEqual(self.by_id[match]['packageId'],pid)
        for row in rows[::200]:
            self.assertEqual(clubhouse.fingerprint(SITE/row[4]),row[6])
        days=client('price-series.js')
        self.assertEqual(sorted(set(d['day'] for d in days)),[d['day'] for d in days])
        for day in days:
            for v in day['groups'].values():
                self.assertLessEqual(v['min'],v['median'])
                self.assertLessEqual(v['median'],v['max'])

    @unittest.skipUnless(shutil.which('node'),'Node.js required for the browser logic')
    def test_javascript(self):
        result=subprocess.run(['node','--test','qa/test_club.cjs'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode,0,result.stdout.decode('utf-8','replace'))


if __name__=='__main__':
    unittest.main()
