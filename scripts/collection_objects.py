"""Public-domain stockings for the existing publisher photo refresh. Offline builds just read the catalogue."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
import re
import time
from urllib.error import URLError

from auto_content import SITE, date, fetch, iso, write_json

API = 'https://collectionapi.metmuseum.org/public/collection/'
SEARCH = API + 'v1.1/search?title=true&hasImages=true&departmentId=8&q=Stockings&limit=100&offset='
OBJECT = API + 'v1/objects/'
PHOTOS = ('https://images.metmuseum.org/CRDImages/ci/', 'https://images2.metmuseum.org/CRDImages/ci/')
WEB = 'https://www.metmuseum.org/art/collection/search/'
SEEDS = (156429, 121499, 121565)
# Already in the illustrated series "Золото на синем шёлке".
FEATURED = {121563}
CULTURES = {'American': 'США', 'British': 'Великобритания', 'English': 'Англия', 'French': 'Франция',
            'German': 'Германия', 'Italian': 'Италия', 'Spanish': 'Испания', 'European': 'Европа',
            'Dutch': 'Нидерланды', 'Swiss': 'Швейцария', 'Austrian': 'Австрия', 'Russian': 'Россия',
            'Belgian': 'Бельгия', 'Scottish': 'Шотландия', 'Irish': 'Ирландия', 'Japanese': 'Япония'}
FIBRES = {'silk': 'шёлк', 'cotton': 'хлопок', 'wool': 'шерсть', 'linen': 'лён',
          'metal': 'металл', 'metal thread': 'металлическая нить', 'metallic thread': 'металлизированная нить',
          'glass': 'стекло', 'rayon': 'искусственное волокно', 'nylon': 'нейлон', 'leather': 'кожа',
          'gold': 'золото', 'silver': 'серебро', 'steel': 'сталь', 'elastic': 'эластичная нить'}
PERIOD = {'early': 'Начало', 'mid': 'Середина', 'late': 'Конец', 'first half': 'Первая половина',
          'second half': 'Вторая половина', 'first quarter': 'Первая четверть',
          'second quarter': 'Вторая четверть', 'third quarter': 'Третья четверть',
          'fourth quarter': 'Последняя четверть'}
CENTURY = {'16': 'XVI', '17': 'XVII', '18': 'XVIII', '19': 'XIX', '20': 'XX'}


def translate_date(text):
    if not isinstance(text, str):
        return None
    raw = text.lower().strip().replace('–', '-').replace('mid-', 'mid ')
    match = re.fullmatch(r'(?:(.*?) )?(1[6-9]|20)th century', raw)
    if match:
        word, number = match.groups()
        century = CENTURY[number]
        if not word:
            return century + ' век'
        if word in PERIOD:
            return f'{PERIOD[word]} {century} века'
    match = re.fullmatch(r'(ca\. )?([12]\d{3})(s|-\d{2,4})?', raw)
    if match:
        circa, start, end = match.groups()
        span = '-е годы' if end == 's' else (end or '').replace('-', '–')
        return ('Около ' if circa else '') + start + span
    return None  # Never silently replace an uncertain period with a specific year.


def record(obj, ident):
    keys = ('culture', 'medium', 'accessionNumber', 'primaryImage')
    if not isinstance(obj, dict) or any(not isinstance(obj.get(k) or '', str) for k in keys):
        return None
    if (obj.get('objectID') != ident or obj.get('isPublicDomain') is not True
            or obj.get('department') not in ('The Costume Institute', 'Costume Institute')
            or obj.get('title') not in ('Stockings', 'Pair of stockings', 'Pair of Stockings')
            or obj.get('objectURL') != WEB + str(ident)):
        return None
    attribution = (obj.get('culture') or '').strip()
    culture = CULTURES.get(attribution.removeprefix('probably '))
    when = translate_date(obj.get('objectDate', ''))
    number = (obj.get('accessionNumber') or '').strip()
    fibres = [FIBRES.get(part.strip()) for part in re.split(r',|;| and ', (obj.get('medium') or '').lower())]
    image = obj.get('primaryImageSmall')
    full = obj.get('primaryImage') or ''
    if (not culture or not when or not number or not all(fibres) or len(number) > 72
            or not isinstance(image, str) or not image.startswith(PHOTOS) or not image.lower().endswith(('.jpg', '.jpeg'))):
        return None
    return dict(id=ident, number=number, period=when, culture=('Вероятно, ' if attribution.startswith('probably ') else '') + culture,
                material=', '.join(dict.fromkeys(fibres)), source=WEB + str(ident), original=image,
                highResolution=full if full.startswith(PHOTOS) and full.lower().endswith(('.jpg','.jpeg')) else '',
                publicDomain=True)


def zoom_image(entry, site, download=fetch):
    """Keep the preview if a larger public-domain original is temporarily unavailable."""
    from PIL import Image
    url = entry.get('highResolution')
    if not url or not url.startswith(PHOTOS) or not entry.get('publicDomain'):
        return
    try:
        raw = download(url, PHOTOS, 7_000_000)
        with Image.open(BytesIO(raw)) as image:
            w, h = image.size
            if image.format != 'JPEG' or max(w, h) > 6400 or w*h > 23_000_000 or h <= entry['height']:
                return
            image.load()
        relative = f'assets/museum/met-{entry["id"]}-full.jpg'
        target = site / relative
        part = target.with_suffix('.tmp')
        part.write_bytes(raw)
        part.replace(target)
        entry['full'] = relative
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        print('Museum enlargement skipped:', type(exc).__name__)


def acquire(entry, site, existing, download):
    from PIL import Image
    raw = download(entry['original'], PHOTOS, 5_000_000)
    fingerprint = sha256(raw).hexdigest()
    if any(i['hash'] == fingerprint for i in existing):
        return False
    with Image.open(BytesIO(raw)) as image:
        w, h = image.size
        if image.format != 'JPEG' or min(w, h) < 192 or max(w, h) > 4500 or max(w, h) < 480:
            return False
        image.load()
    relative = f'assets/museum/met-{entry["id"]}.jpg'
    target = site / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix('.tmp')
    part.write_bytes(raw)
    part.replace(target)
    entry.update(width=w, height=h, image=relative, hash=fingerprint)
    zoom_image(entry, site, download)
    return True


def refresh(site=SITE, now=None, download=fetch):
    """Store one discovery per seven days, without changing the curated archive or backdating an entry."""
    now = now or datetime.now(timezone.utc)
    started = time.monotonic()
    destination = site / 'data/museum.json'
    data = json.loads(destination.read_text('utf8')) if destination.exists() else {'version': 1, 'items': []}
    previous = date(data.get('lastAddedAt'))
    if previous and now - previous < timedelta(days=7):
        return 0
    from PIL import Image
    rows = list(data['items'])
    initial = not rows
    seen = {i['id'] for i in rows} | FEATURED
    blocked = set(data.get('skipped', []))
    count = 0
    if not rows:
        ids = SEEDS
    else:
        offset = data.get('offset', 0)
        page = json.loads(download(SEARCH + str(offset), [API], 120_000))
        found = page.get('objectIDs') if isinstance(page, dict) else None
        if not found or not isinstance(found, list):
            return 0
        ids = [n for n in found if type(n) is int and 0 < n < 10_000_000 and n not in seen | blocked][:10]
        if not ids:
            end = offset + len(found)
            data['offset'] = end if end < page.get('total', 0) else 0
            if not data['offset']:
                blocked.clear()
    for ident in ids:
        if time.monotonic() - started > 110:
            break
        try:
            obj = json.loads(download(OBJECT + str(ident), [OBJECT], 200_000))
            candidate = record(obj, ident)
            if not candidate or any(i['number'] == candidate['number'] for i in rows):
                blocked.add(ident)
                continue
            if not acquire(candidate, site, rows, download):
                blocked.add(ident)
                continue
        except (OSError, ValueError, KeyError, TypeError, URLError, Image.DecompressionBombError) as exc:
            # Do not discard already published plates on a source outage.
            print(f'Museum record {ident} unavailable ({type(exc).__name__})')
            continue
        candidate['addedAt'] = iso(now)
        rows.append(candidate)
        count += 1
        if not initial or len(rows) >= len(SEEDS):
            break
    if count:
        data.update(lastAddedAt=iso(now), items=rows)
    if rows:
        data['skipped'] = sorted(blocked)
        write_json(destination, data)
    return count


if __name__ == '__main__':
    try:
        print('Museum plates added:', refresh())
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('Museum unavailable, preserving the latest complete edition:', type(exc).__name__)
