"""Join only source-identified material to an existing item. No fuzzy photo attribution."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).with_name('club')
SHINE = [
    ('sparkle', r'\b(?:shimmer\w*|metallic|paillettes?|glitter\w*|lurex|strass|rhinestone\w*|люрекс\w*|мерца\w*|бл[её]стк\w*)\b'),
    ('satin', r'\b(?:satin\w*|сатин\w*|атласн\w*)\b'),
    ('gloss', r'\b(?:gloss\w*|shine|shiny|lucido|vinyl|wetlook|глянц\w*|блеск\w*|блестящ\w*)\b'),
    ('matte', r'\b(?:matte?|mat|mattissimo|матов\w*)\b'),
]
PATTERN = [
    ('fishnet', r'\b(?:fishnets?|nets?|сетка|сетку|сеточка)\b'),
    ('dots', r'\b(?:polka|dots?|горош\w*)\b'),
    ('lace', r'\b(?:lace|floral|кружев\w*)\b'),
    ('rib', r'\b(?:ribbed|rib|рубчик)\b'),
    ('stripe', r'\b(?:stripe\w*|полоск\w*)\b'),
    ('seam', r'\b(?:seam|seamed|шов|швом)\b'),
]
TINT = {
    'black': r'black|noir|nero|ч[её]рн\w*', 'cocoa': r'cacao|brown|chocolate|шоколад\w*|coffee|cocoa|коричнев\w*',
    'skin': r'nude|beige|телесн\w*|бежев\w*', 'red': r'red|rouge|wine|красн\w*|бордов\w*',
    'white': r'white|ivory|белы\w*', 'blue': r'navy|blue|сини\w*', 'grey': r'grey|gray|серы\w*',
}


def read(path):
    return json.loads(path.read_text('utf-8'))


def series_items(site):
    path = site / 'data/studio-collection.json'
    return read(path) if path.is_file() else []


def identify(row):
    title = row.get('model') or row.get('title', '')
    result = {}
    for field, rules in (('finish', SHINE), ('pattern', PATTERN)):
        if value := next((name for name, pat in rules if re.search(pat, title, re.I)), None):
            result[field] = value
    colors = [name for name, word in TINT.items() if re.search(r'\b(?:'+word+r')\b', title, re.I)]
    if len(colors) == 1:
        result['tone'] = colors[0]
    return result


def enrich(site, rows):
    """Side angles retain their own credits. Never change the seller snapshot or prices."""
    if not (site / 'data/label-collection.json').is_file():
        return rows
    specs = read(HERE / 'fabric-facts.json')
    additional = read(HERE / 'views.json')
    choice = read(HERE.parent / 'series/choice-photos.json')
    by_id = {row['id']: row for row in rows}
    pack = site / 'data/package-looks.json'
    groups = {pid: group for group in (read(pack)['items'] if pack.exists() else [])
              for pid in group['packageIds'] if group.get('exactMatch')}

    def append(row, picture):
        angles = row.setdefault('photos', [])
        src = urlsplit(picture['imageSource']).path
        if any(picture['image'] == p.get('image') or src and src == urlsplit(p.get('imageSource') or '').path
               for p in [row, *angles] if isinstance(p, dict)):
            return
        if (site / picture['image']).is_file() and (site / picture['thumbnail']).is_file():
            angles.append(picture)

    for row in rows:
        row['photos'] = list(row.get('photos') or [])
        row.update(identify(row))
        spec = specs.get(row['id'])
        if spec and spec['source'] == row['source']:
            row.update({k: spec[k] for k in ('composition', 'details') if k in spec})
        if group := groups.get(row.get('packageId')):
            if row['den'] == group['den'] and group['brand'].casefold() == row['brand'].casefold():
                for shot in group['photos']:
                    if shot.get('matchType') == 'exact':
                        append(row, dict(image=shot['src'], thumbnail=shot['thumb'], alt=shot['alt'],
                                         source=shot['source'], imageSource=shot['imageSource']))
    for entry in series_items(site):
        if entry.get('origin') == 'label':
            continue
        row = by_id.get(entry['id'])
        if (not row or row.get('source') != entry['source'] or row['brand'] != entry['brand']
                or row['den'] != entry['den']):
            continue
        row.update({k:entry[k] for k in ('composition','details','seriesSource','seriesChecked','finish') if k in entry})
        for photo in entry['photos']:
            append(row, photo)
    for key, record in choice.items():
        if row := by_id.get(record['product']):
            append(row, dict(image=f"assets/choice/{key}-{record['width']}.webp",
                             thumbnail=f'assets/choice/{key}-480.webp', alt=record['alt'],
                             source=row['source'], imageSource=record['original']))
    for record in additional:
        row = by_id.get(record['id'])
        if not row or row['source'] != record['source']:
            continue
        root = 'assets/angles/' + record['key']
        append(row, dict(image=root+'.'+record['imageExt'], thumbnail=root+'-360.'+record['thumbExt'], source=record['source'],
                         imageSource=record['url'], alt=row['title']+' · ракурс из каталога марки'))
    return rows
