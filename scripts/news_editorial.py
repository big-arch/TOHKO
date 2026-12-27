"""Attach reviewed original TONKO articles without altering publication dates."""
import json
import re
from pathlib import Path

FIELDS=('displayTitle','summary','sections','illustration','references','checked','publisherUrl')
DATA=Path(__file__).resolve().parents[1]/'tights-guide/data'


def connect_films(news, videos):
    """Link verified films to their exact publisher article, never to a whole channel."""
    by_article={}
    sequence={}
    for film in videos:
        if not isinstance(film,dict):continue
        ident=film.get('id','')
        title=film.get('title','')
        thumbnail=film.get('thumbnail','')
        if not (isinstance(ident,str) and re.fullmatch(r'[\w-]{1,96}',ident,re.ASCII)
                and isinstance(title,str) and title.strip()
                and isinstance(thumbnail,str) and re.fullmatch(r'assets/[\w/-]+\.(?:jpg|jpeg|webp|png)',thumbnail,re.ASCII)):
            continue
        match=re.search(r'\b(?:episode|серия|эпизод)\s*(\d{1,3})\b',str(film.get('originalTitle') or title),re.I)
        if match:sequence[ident]=int(match[1])
        duration=film.get('duration')
        record={'id':ident,'title':title,'thumbnail':thumbnail}
        if type(duration) is int and 0<duration<86400:
            record['duration']=f'{duration//60}:{duration%60:02}'
        for key in ('authorUrl','sourceUrl'):
            origin=film.get(key)
            if not isinstance(origin,str) or not origin.startswith('https://'):
                continue
            address=origin.rstrip('/')
            if not re.fullmatch(r'https://[^/?#]+/[^?#]+',address):
                continue
            by_article.setdefault(address,{})[ident]=record
    for article in news.get('items',[]):
        article.pop('relatedFilms',None)
        address=(article.get('publisherUrl') or article.get('url') or '').rstrip('/')
        if address in by_article:
            links=list(by_article[address].values())
            if all(row['id'] in sequence for row in links):
                links.sort(key=lambda row:sequence[row['id']])
            article['relatedFilms']=links[:6]
    return news

def apply_editorial(news, path=None):
    path=path or DATA/'news-digests.json'
    digests=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for item in news.get('items',[]):
        if item['id'] in digests:
            item.pop('ai',None)
            item.pop('localSummary',None)
            digest=digests[item['id']]
            for key in FIELDS:
                item.pop(key,None)
                if key in digest:item[key]=digest[key]
    return apply_illustrations(news, path.with_name('news-illustrations.json'))


def apply_illustrations(news, path=None):
    """A null entry keeps an article text-only during each refresh."""
    path=path or DATA/'news-illustrations.json'
    images=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for item in news.get('items',[]):
        if item['id'] not in images:
            continue
        photo=images[item['id']]
        if photo is None:
            item.pop('illustration',None)
        else:
            item['illustration']=dict(photo)
    return news
