"""Attach reviewed original TONKO articles without altering publication dates."""
import json
from pathlib import Path

FIELDS=('displayTitle','summary','sections','illustration','references','checked','publisherUrl')
DATA=Path(__file__).resolve().parents[1]/'tights-guide/data'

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
