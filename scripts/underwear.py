"""Build the illustrated first-layer guide from reviewed garments and the hosiery catalogue."""
import json
import re
from html import escape
from itertools import chain

from club_catalog import HERE, read

ROOT = 'assets/underwear/'
LINES = {'men': 'Мужские', 'women': 'Женские', 'unisex': 'Унисекс'}
CUTS = {'shorts': 'Боксеры и шортики', 'briefs': 'Брифы и слипы', 'thong': 'Стринги',
        'brazil': 'Бразилиана', 'trunks': 'Свободные трусы', 'long': 'Удлинённые боксеры',
        'shape': 'Корректирующее бельё', 'bra': 'Бюстгальтеры', 'top': 'Топы и футболки',
        'body': 'Боди', 'slip': 'Сорочки и комбинации', 'belt': 'Пояса для чулок', 'garter': 'Подвязки'}
FABRICS = {'lace': 'Кружево', 'smooth': 'Гладкие', 'mesh': 'Сетка и тюль'}
BOTTOMS = {'shorts', 'briefs', 'thong', 'brazil', 'trunks', 'long', 'shape'}
VIDEO_TOPICS = [
    ('Мужская посадка', r'мужск\w+ колгот|tights for men|men[’\x27]s (?:nylon |sheer )?(?:tights|pantyhose)'),
    ('Бесшовные', r'бесшов|seamless|no lines'),
    ('Чулки', r'чул[ок]|stockings|garters'),
    ('В движении', r'посадк\w+ .{0,10}легинс|легинс\w+ собирают|legging[s]? fit'),
]


def search_records():
    for model in read(HERE / 'underwear.json')['models']:
        first = model['photos'][0]
        line = LINES[model['line']]
        keywords = [CUTS[model['cut']], FABRICS[model['fabric']], model['material']]
        if model['cut'] in BOTTOMS:
            keywords.append('трусы трусики под колготки')
        if model['fabric'] == 'lace':
            keywords.append('кружевные с кружевом')
        if model['line'] == 'unisex':
            keywords.append('мужские женские')
        yield [f'{model["title"]} · {model["brand"]} {model["code"]}',
               line + ' · ' + model['fit'] + '. ' + model['description'],
               'underwear.html#' + model['code'], 'Бельё',
               ' '.join(keywords), ROOT + first.get('preview', first['file'])]


def image(p, eager=False):
    src = ROOT + p.get('preview', p['file'])
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img src="{escape(src)}" alt="{escape(p["alt"])}" '
            f'width="{p["width"]}" height="{p["height"]}" {loading}>')


def external(url, text):
    return f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(text)} ↗</a>'


def photo(p, label, eager=False, attrs=''):
    return (f'<a class="uw-photo" href="{ROOT}{escape(p["file"])}" '
            f'aria-label="Увеличить фото. {escape(label)}" {attrs}>{image(p, eager)}</a>')


def card(m):
    code = escape(m['code'])
    brand = escape(m['brand'])
    label = brand + ' · ' + code
    sources = [external(m['source'], m['brand'] + ' ' + m['code'])]
    shots = []
    for i, p in enumerate(m['photos']):
        if p.get('source') and p['source'] != m['source']:
            sources.append(external(p['source'], p['view'] + ' · ' + p['credit']))
        current = ' aria-current="true"' if i == 0 else ''
        shots.append(f'<a href="{ROOT}{escape(p["file"])}" data-alt="{escape(p["alt"])}" '
                     f'data-thumb="{ROOT}{escape(p.get("preview", p["file"]))}" '
                     f'data-source="{escape(p.get("source", m["source"]))}"{current}>{escape(p["view"])}</a>')
    size = (f'    <a class="tk-line" data-size-for="{code}" href="underwear.html?size={code}#size">Сверить размер ↓</a>'
            if m.get('chart') else '')
    fabric = FABRICS[m['fabric']]
    cut = CUTS[m['cut']]
    keys = ('трусы трусики ' if m['cut'] in BOTTOMS else '') + cut + ' ' + fabric
    if m['fabric'] == 'lace':
        keys += ' кружевные кружевное ажурные'
    return f'''<article id="{code}" class="uw-card" data-line="{m['line']}" data-cut="{m['cut']}" data-fabric="{m['fabric']}" data-brand="{brand}" data-terms="{keys}" tabindex="-1">
  <div class="uw-picture">
    {photo(m['photos'][0], m['brand'] + ' ' + code)}
    <button class="uw-heart" type="button" data-star aria-label="В подборку · {code}" aria-pressed="false" hidden>
      <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 21 3.8 12.6C-2.6 5.9 6.8-.1 12 6.3 17.2-.1 26.6 5.9 20.2 12.6Z"/></svg>
    </button>
  </div>
  <nav class="uw-angles" aria-label="Ракурсы {code}">{''.join(shots)}</nav>
  <div class="uw-mark"><span>{LINES[m['line']]}</span><a href="#{code}" aria-label="Ссылка на модель {label}">{label}</a></div>
  <h3>{escape(m['title'])}</h3>
  <p class="uw-note">{escape(m['description'])}</p>
  <details>
    <summary>Посадка и состав</summary>
    <p><strong class="uw-fit">{escape(m['fit'])}</strong> · <span class="uw-fabric">{fabric}</span></p>
    <p class="uw-material">{escape(m['material'])}</p>
    <p class="uw-tip">{escape(m['tip'])}</p>
{size}
    <div class="uw-source">Фото и данные · {' · '.join(sources)}</div>
  </details>
  <div class="uw-card-actions" hidden>
    <button type="button" data-pick aria-pressed="false" aria-label="Сравнить · {code}">Сравнить</button>
    <button type="button" data-wear aria-label="Собрать комплект · {code}">В комплект ↗</button>
  </div>
</article>'''


def options(pairs):
    return ''.join(f'<option value="{escape(key)}">{escape(value)}</option>' for key, value in pairs)


def buttons(values, first):
    return ''.join(f'<button type="button" value="{escape(k)}" aria-pressed="{str(k == first).lower()}">{escape(v)}</button>'
                   for k, v in values)


def related_films(site):
    """Use the same on-site player and current approved YouTube edition, without third-party embeds at rest."""
    items = sorted((v for v in read(site / 'data/videos.json') if v.get('provider') == 'youtube'
                    and v.get('kind') not in {'Подкаст', 'Разговор'}
                    and re.fullmatch(r'[A-Za-z0-9_-]{11}', v['id']) and v.get('thumbnail')
                    and (site / v['thumbnail']).is_file()), key=lambda v: v.get('publishedAt') or '', reverse=True)
    used = set()
    cards = []
    for name, pattern in VIDEO_TOPICS:
        for v in items:
            if v['id'] in used or not re.search(pattern, v['title'] + ' ' + (v.get('originalTitle') or ''), re.I):
                continue
            used.add(v['id'])
            href = f'videos.html?video={v["id"]}#video-player'
            language = 'на русском' if v.get('language') == 'ru' else 'на английском' if v.get('language') == 'en' else 'YouTube'
            cards.append(f'''<a class="uw-film" href="{href}">
  <div><img src="{escape(v['thumbnail'])}" alt="" loading="lazy" decoding="async"><span aria-hidden="true">▶</span></div>
  <p class="tk-cap">{name} · {language}</p><h3>{escape(v['title'])}</h3><p>{escape(v['author'])}</p></a>''')
            break
    return '\n'.join(cards)


def prepare_looks(guide, models, catalog, site):
    """Never match models by text. A retired product must not acquire someone else's photos."""
    looks, legs = [], {}
    inventory = {r['id']: r for r in catalog}
    for outfit in guide['looks']:
        item = models[outfit['code']]
        for code in outfit.get('extras', []):
            if code not in models:
                raise ValueError('Unknown additional garment ' + code)
        leg = inventory.get(outfit['leg'])
        if not leg or not leg.get('image') or leg.get('imageNeedsReview') or not (site / leg['image']).is_file():
            continue
        if leg.get('gender') == 'kids':
            raise ValueError('Unexpected hosiery category')
        # A suspender belt needs a confirmed stocking intended for clips.
        if item['cut'] == 'belt' and (leg['productKind'] != 'чулки' or '/chulki-pod-poyas/' not in leg['source']):
            continue
        looks.append(outfit)
        legs[leg['id']] = {
            'id': leg['id'], 'kind': leg['productKind'], 'title': leg['title'],
            'den': leg.get('den'), 'image': leg['image'], 'thumbnail': leg.get('thumbnail') or leg['image'],
            'width': leg['width'], 'height': leg['height'],
        }
    if not looks:
        raise ValueError('No valid garments to pair with hosiery')
    return looks, legs


def leg_photo(leg, eager=False):
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    title = escape(leg['title'])
    src = escape(leg['image'] if eager else leg['thumbnail'])
    return (f'<a class="uw-photo" data-leg-photo href="{escape(leg["image"])}" aria-label="Увеличить фото. {title}">'
            f'<img src="{src}" width="{leg["width"]}" height="{leg["height"]}" alt="{title}" {loading}></a>')


def size_charts(models, tables):
    """Only include sizes listed for the actual article, not a brand's whole table."""
    charts = {}
    for code, m in models.items():
        if 'chart' not in m:
            continue
        table = tables[m['chart']]
        values = {part: [[size, *span] for size, span in table[part].items()
                         if size in m['sizes'] and not (part == 'hips' and code == 'WT8822' and size == 'LL')]
                  for part in ('hips', 'waist') if part in table}
        if not all(values.values()) or set(m['sizes']) != {row[0] for lines in values.values() for row in lines}:
            raise ValueError('Review the size chart for ' + code)
        charts[code] = {**values, 'link': table['link'], 'label': table['label'], 'note': table.get('note', '')}
    return charts

def render(template, site, catalog):
    data = read(HERE / 'underwear.json')
    guide = read(HERE / 'underwear-guide.json')
    models = {m['code']: m for m in data['models']}
    if len(models) != len(data['models']) or any(not re.fullmatch(r'[A-Z0-9]+', code) for code in models):
        raise ValueError('Duplicate or invalid underwear reference')
    images = {p['file']: p for p in chain([data['cover'], data['loom']], *(m['photos'] for m in models.values()))}
    for item in images.values():
        for name in {item['file'], item.get('preview', item['file'])}:
            if not re.fullmatch(r'[a-z0-9-]+\.(?:png|jpg|webp)', name) or not (site / ROOT / name).is_file():
                raise ValueError('Missing underwear photo ' + name)

    looks, legs = prepare_looks(guide, models, catalog, site)
    by_name = {look['id']: look for look in looks}
    charts = size_charts(models, guide['tables'])
    groups = guide['compare']

    def pair(code):
        m = models[code]
        title = escape(m['title'])
        return (f'<figure data-model="{code}">{photo(m["photos"][0], m["brand"] + " " + code)}'
                f'<figcaption><a href="#{code}">{title} <span>{code} →</span></a></figcaption></figure>')

    def comparison(g):
        return (f'<article class="uw-duo" data-duo="{g["id"]}"><div>{"".join(pair(c) for c in g["codes"])}</div>'
                f'<div class="uw-observation"><h3>{escape(g["title"])}</h3><p>{escape(g["text"])}</p></div></article>')

    def atlas(code, path, title, text):
        p = images[path]
        return (f'<article>{photo(p, p["alt"], attrs="data-open-photo")}<div><h3>{escape(title)}</h3>'
                f'<p>{escape(text)}</p><a class="tk-line" href="#{code}">{escape(models[code]["brand"])} · {code} ↑</a></div></article>')

    covers = []
    for cover in guide['covers']:
        if look := by_name.get(cover['id']):
            p = data['cover'] if cover['left'] == 'cover' else images[cover['left']]
            covers.append({**cover, 'leg': look['leg'], 'file': ROOT + p['file'], 'alt': p['alt']})
    first = looks[0]
    leg = legs[first['leg']]
    if not covers:
        covers.append({'id': first['id'], 'leg': first['leg'], 'file': ROOT + data['cover']['file'],
                       'alt': data['cover']['alt'], 'credit': 'Wacoal Men × Isetan', 'right': leg['title']})
    cover = covers[0]
    first_photo = images[cover['file'].removeprefix(ROOT)]
    size_rows = ''.join(f'<tr data-from="{lo}" data-to="{hi}"><th scope="row">{size}</th>'
                        f'<td>{lo}–{hi} см</td></tr>' for size, lo, hi in charts['WF1827']['hips'])
    payload = json.dumps({'charts': charts, 'looks': looks, 'legs': legs, 'covers': covers, 'groups': groups},
                         ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    brands = sorted({m['brand'] for m in models.values()}, key=str.casefold)
    substitutions = {
        'cover': photo(first_photo, first_photo['alt'], True, 'data-open-photo'),
        'cover_right': leg_photo(legs[cover['leg']], True),
        'cover_caption': escape(cover['credit'] + ' + ' + cover['right']),
        'cover_link': 'underwear.html?set=' + cover['id'] + '#looks',
        'loom': photo(data['loom'], data['loom']['alt'], attrs='data-open-photo'),
        'isetan': escape(data['cover']['source']), 'unisex': escape(models['WF1827']['source']),
        'size_rows': size_rows, 'sizes': str(len(charts)), 'size_link': escape(charts['WF1827']['link']),
        'models': '\n'.join(card(m) for m in models.values()),
        'count': str(len(models)), 'rights': escape(data['rights']),
        'photo_count': str(sum(len(m['photos']) for m in models.values())),
        'cuts': options(CUTS.items()), 'brands': options((b, b) for b in brands),
        'fabric_buttons': buttons([('', 'Все ткани'), *FABRICS.items()], ''),
        'look_left': pair(first['code']), 'look_right': leg_photo(leg), 'look_count': str(len(looks)),
        'leg_name': escape(leg['title']), 'leg_id': escape(leg['id']),
        'look_name': escape(first['title']), 'look_text': escape(first['text']), 'look_tip': escape(first['tip']),
        'compare_buttons': buttons(((g['id'], g['name']) for g in groups), groups[0]['id']),
        'comparisons': '\n'.join(comparison(g) for g in groups),
        'atlas': '\n'.join(atlas(*a) for a in guide['atlas']),
        'films': related_films(site), 'payload': payload,
    }
    body = re.sub(r'{{(\w+)}}', lambda match: substitutions[match[1]], template)
    return body, ROOT + data['cover']['file']
