"""The underwear feature is a small, reviewed photo essay, separate from the hosiery inventory."""
from html import escape
import re

from club_catalog import HERE, read

ROOT = 'assets/underwear/'
LINES = {'men': 'Мужские', 'women': 'Женские', 'unisex': 'Унисекс'}
# The hip equivalents are specific to WF1827. Offsets are inclusive and can overlap.
HIPS = (('S', 87, 95), ('M', 92, 100), ('L', 97, 105))


def search_records():
    for model in read(HERE / 'underwear.json')['models']:
        first = model['photos'][0]
        line = LINES[model['line']]
        keywords = 'кружевные кружево с кружевом' if model['fabric'] == 'lace' else 'гладкие'
        if model['line'] == 'unisex':
            keywords += ' мужские женские'
        yield [f'{model["title"]} · {model["brand"]} {model["code"]}',
               line + ' · ' + model['fit'] + '. ' + model['description'],
               'underwear.html#' + model['code'], 'Бельё',
               'трусы трусики ' + keywords + ' ' + model['material'], ROOT + first.get('preview', first['file'])]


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
    label = escape(m['brand']) + ' · ' + code
    sources = [external(m['source'], m['brand'] + ' ' + m['code'])]
    shots = []
    for i, p in enumerate(m['photos']):
        if p.get('source') and p['source'] != m['source']:
            sources.append(external(p['source'], p['view'] + ' · ' + p['credit']))
        current = ' aria-current="true"' if i == 0 else ''
        shots.append(f'<a href="{ROOT}{escape(p["file"])}" data-alt="{escape(p["alt"])}" '
                     f'data-thumb="{ROOT}{escape(p.get("preview", p["file"]))}" '
                     f'data-source="{escape(p.get("source", m["source"]))}"{current}>{escape(p["view"])}</a>')
    size = ' <a class="tk-line" href="#size">Сверить размер ↓</a>' if code == 'WF1827' else ''
    return f'''<article id="{code}" class="uw-card" data-line="{m['line']}" data-cut="{m['cut']}" data-fabric="{m['fabric']}" tabindex="-1">
  {photo(m['photos'][0], m['brand'] + ' ' + code)}
  <nav class="uw-angles" aria-label="Ракурсы {code}">{''.join(shots)}</nav>
  <div class="uw-mark"><span>{LINES[m['line']]}</span><a href="#{code}" aria-label="Ссылка на модель {label}">{label}</a></div>
  <h3>{escape(m['title'])}</h3>
  <p>{escape(m['description'])}</p>
  <details>
    <summary>Посадка и состав</summary>
    <p><strong>{escape(m['fit'])}.</strong> {escape(m['material'])}</p>
    <p>{escape(m['tip'])}{size}</p>
    <div class="uw-source">Фото и данные · {' · '.join(sources)}</div>
  </details>
</article>'''


def render(template, site):
    data = read(HERE / 'underwear.json')
    models = {m['code']: m for m in data['models']}
    if len(models) != len(data['models']):
        raise ValueError('Duplicate underwear reference')
    for item in [data['cover'], data['loom'], *(p for m in models.values() for p in m['photos'])]:
        for name in {item['file'], item.get('preview', item['file'])}:
            if not re.fullmatch(r'[a-z0-9-]+\.(?:png|jpg|webp)', name) or not (site / ROOT / name).is_file():
                raise ValueError('Missing underwear photo ' + name)

    def pair(match):
        code = match[1]
        m = models[code]
        title = escape(m['title'])
        return (f'<figure data-model="{code}">{photo(m["photos"][0], m["brand"] + " " + code)}'
                f'<figcaption><a href="#{code}">{title} <span>{code} →</span></a></figcaption></figure>')

    def feature(key):
        p = data[key]
        return photo(p, p['alt'], key == 'cover', 'data-open-photo')

    rows = ''.join(f'<tr data-from="{lo}" data-to="{hi}"><th scope="row">{size}</th>'
                   f'<td>{lo}–{hi} см</td></tr>' for size, lo, hi in HIPS)
    detail = models['SID91V']['photos'][1]
    substitutions = {
        'cover': feature('cover'), 'loom': feature('loom'),
        'detail': photo(detail, detail['alt'], True, 'data-open-photo'),
        'isetan': escape(data['cover']['source']), 'cotton': escape(models['SID91V']['source']),
        'unisex': escape(models['WF1827']['source']), 'size_rows': rows,
        'models': '\n'.join(card(m) for m in models.values()),
        'count': str(len(models)), 'rights': escape(data['rights']),
    }
    body = re.sub(r'{{pair:([A-Z0-9]+)}}', pair, template)
    for key, value in substitutions.items():
        body = body.replace('{{' + key + '}}', value)
    return body, ROOT + data['cover']['file']
