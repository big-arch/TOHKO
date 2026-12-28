"""Daily additions from selected official storefronts. No dependency on the retail price sample."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import re
import unicodedata
from urllib.parse import urlsplit

# Deliberately limited to the verified single-label stores and their own image folders.
# key, shop host, CDN directory, default fit. Display names/slugs come from the saved credit.
SHOPS = (
    ('kapow', 'kapowmeggings.com', '1461/5790', 'men'),
    ('matador', 'matadormeggings.com', '0039/7079/3521', 'men'),
    ('snag', 'snagtights.com', '2784/3408', 'unknown'),
    ('swedish', 'swedishstockings.com', '0078/3128/9969', 'unknown'),
    ('les', 'lesbelles.co', '0439/1560/8216', 'unknown'),
    ('sweet', 'www.sweetlegs.com', '2445/2869', 'women'),
    ('better', 'www.bettertights.com', '0340/1390/5029', 'unknown'),
    ('sheer', 'sheertex.com', '0114/4120/9408', 'unknown'),
    ('threads', 'www.yourthreads.co', '0002/6060/3968', 'unknown'),
    ('hose', 'www.heist-studios.com', '0574/8273/9872', 'women'),
    ('commando', 'www.wearcommando.com', '0073/9812', 'women'),
    ('wearetala', 'www.wearetala.com', '0081/8711/7664', 'women'),
    ('fleecy', 'www.fromrachel.com', '2592/7300', 'women'),
)
EXCLUDE = re.compile(
    r"\b(?:child\w*|kid\w*|junior\w*|teen\w*|toddler\w*|girls?|boys?|baby|babies|youth|school\w*|"
    r"lingerie|erotic\w*|sex\w*|fetish\w*|bondage|bdsm|crotchless|open\s+(?:crotch|gusset)|"
    r"intimates?|panties|thongs?|underwear|mystery|surprise|gift|bundles?|samples?|test|wholesale|"
    r"clearance|sale|preloved|discontinued|outlet)\b", re.I)
KINDS = (
    (re.compile(r'\b(?:cycl(?:ing|e)|bik(?:er?|ing)|compression)\s+shorts?\b', re.I), 'велосипедки'),
    (re.compile(r'\b(?:leggings?|meggings?|running tights|training tights|workout tights)\b', re.I), 'легинсы'),
    (re.compile(r'\b(?:tights|pantyhose)\b', re.I), 'колготки'),
)
LIMIT = 12


def timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Missing publication timezone')
    return dt.astimezone(timezone.utc)


def cdn_prefix(shop):
    return f'https://cdn.shopify.com/s/files/1/{shop[2]}/'


def eligible(product, shop, credit, since, now):
    key, host, _, gender = shop
    published = timestamp(product['published_at'])
    if not since < published <= now:
        return
    ident, handle = str(product['id']), product['handle']
    if not re.fullmatch(r'\d{5,20}', ident) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,170}', handle):
        return
    name = ' '.join(product['title'].split())
    if not 4 <= len(name) <= 145 or any(c in name for c in '<>\\{}'):
        return
    meta = ' '.join([name, handle, str(product.get('product_type', '')), str(product.get('tags', ''))]).replace('-', ' ')
    if EXCLUDE.search(meta):
        return
    label = name.replace('-', ' ')
    kind = next((value for key_re, value in KINDS if key_re.search(label)), None)
    if not kind:
        return
    src = product['images'][0]['src']
    prefix = cdn_prefix(shop)
    if not src.startswith(prefix) or '..' in src or not re.fullmatch(
            r'(?:files|products)/[\w.-]{2,220}\.(?:jpg|jpeg|webp|png)(?:\?v=\d+)?', src[len(prefix):], re.I):
        return
    if re.search(r"\b(?:men(?:'s|s)?|meggings)\b", label, re.I):
        gender = 'men'
    elif re.search(r"\bwomen(?:'s|s)?\b", label, re.I):
        gender = 'women'
    weights = re.findall(r'(?<![\w,/.-])([1-9]\d{0,2})\s*den(?:ier)?\b', name, re.I)
    density = int(weights[0]) if len(weights) == 1 and not re.search(r'\d\s*[-/–]\s*\d', name) else None
    tags = ['Лосины'] if kind == 'легинсы' else []
    if re.search(r'\b(?:gloss\w*|shine|shiny|shimmer\w*|metallic|satin|vinyl|lurex|glitter\w*)\b', label, re.I):
        tags.append('Блеск')
    brand, slug = credit
    return {
        'id': f'label-{key}-{ident}', 'origin': 'label', 'brand': brand, 'brandSlug': slug, 'model': name,
        'title': name if name.casefold().startswith(brand.casefold()+' ') else brand + ' ' + name,
        'source': f'https://{host}/products/{handle}', 'sourceName': brand, 'imageSource': src,
        'productKind': kind, 'gender': gender, 'priceRub': None, 'availability': 'unknown',
        'den': density, 'categories': [{'name': tag} for tag in tags], 'photos': [],
        'checkedAt': now.isoformat(timespec='seconds').replace('+00:00', 'Z'),
        'listedAt': published.date().isoformat(),
        'description': 'Дата относится к карточке на сайте марки. Состав и доступные размеры уточняйте у производителя.',
    }


def cover(site, shop, row, fetcher, hashes):
    from PIL import Image, ImageOps
    src = row['imageSource']
    raw = fetcher(src + ('&' if '?' in src else '?') + 'width=980', [cdn_prefix(shop)], 8_000_000)
    with Image.open(BytesIO(raw)) as original:
        if (original.format not in ('JPEG', 'PNG', 'WEBP') or getattr(original, 'is_animated', False)
                or original.width * original.height > 24_000_000
                or min(original.size) < 400 or max(original.size) > min(original.size) * 2.8):
            raise ValueError('Unsuitable product photo')
        img = ImageOps.exif_transpose(original).convert('RGB')
        img.thumbnail((980, 1960), Image.Resampling.LANCZOS)
    digest = sha256(img.tobytes()).hexdigest()
    if digest in hashes:
        return False
    row.update(width=img.width, height=img.height, contentHash=digest)
    for field, suffix, quality in [('image', '', 88), ('thumbnail', '-320', 81)]:
        if suffix:
            img.thumbnail((320, 900), Image.Resampling.LANCZOS)
        path = site / 'assets/updates' / (row['id'] + suffix + '.webp')
        path.parent.mkdir(exist_ok=True, parents=True)
        temporary = path.with_suffix('.tmp')
        img.save(temporary, 'WEBP', quality=quality, method=5)
        temporary.replace(path)
        row[field] = path.relative_to(site).as_posix()
    hashes.add(digest)
    return True


def identity(row):
    name = unicodedata.normalize('NFKC', row['model']).casefold()
    return (row['id'], row['source'], urlsplit(row['imageSource']).path,
            row['brandSlug'] + ':' + re.sub(r'[\W_]+', ' ', name).strip())


def refresh_labels(site, previous, now, fetcher, shops=SHOPS):
    """Keep the offline selection, including deliberate omissions. Never expire a good listing on outage."""
    seed = json.loads((site / 'data/label-collection.json').read_text(encoding='utf-8'))
    since = timestamp(seed['checkedAt'])
    saved = list(previous.get('items', []))
    credits = {row['id'].split('-')[1]: (row['brand'], row['brandSlug']) for row in seed['items']}
    keys = {token for row in seed['items'] + saved for token in identity(row)}
    hashes = {row['contentHash'] for row in saved if row.get('contentHash')}

    def listing(shop):
        key = shop[0]
        prefix = 'https://' + shop[1] + '/products.json'
        health = {'id': key, 'status': 'ok', 'added': 0, 'photoErrors': 0}
        candidates = []
        try:
            products = json.loads(fetcher(prefix + '?limit=100', [prefix], 8_000_000))['products']
            if not isinstance(products, list) or not products:
                raise ValueError('Empty listing')
            for product in products[:100]:
                try:
                    row = eligible(product, shop, credits[key], since, now)
                    if row and keys.isdisjoint(identity(row)):
                        candidates.append(row)
                except (KeyError, IndexError, TypeError, ValueError, AttributeError, OverflowError):
                    continue
        except Exception as exc:
            health['status'] = 'error'
            health['error'] = type(exc).__name__
        candidates.sort(key=lambda r: (r['listedAt'], r['id']), reverse=True)
        return shop, health, candidates

    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(listing, shops))
    attempts = 0
    # Give small brands their turn even if another label published a full collection.
    for pos in range(3):
        for shop, health, batch in sorted(batches, key=lambda x: x[2][pos]['listedAt'] if len(x[2]) > pos else '', reverse=True):
            if pos >= len(batch) or attempts >= LIMIT:
                continue
            row = batch[pos]
            if not keys.isdisjoint(identity(row)):
                continue
            attempts += 1
            try:
                if not cover(site, shop, row, fetcher, hashes):
                    continue
            except Exception:
                health['photoErrors'] += 1
                continue
            saved.append(row)
            keys.update(identity(row))
            health['added'] += 1
    saved.sort(key=lambda r: (r['listedAt'], r['id']), reverse=True)
    return {'checkedAt': now.isoformat(timespec='seconds').replace('+00:00', 'Z'),
            'sources': [state for _, state, _ in batches], 'items': saved}
