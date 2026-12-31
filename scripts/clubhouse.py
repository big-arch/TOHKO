"""Build reader features from the same verified edition as the catalogue, films and news."""
from base64 import b64encode
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import re

from club_board import board
from club_catalog import HERE, read
from collections_index import combined
import underwear

SITE = Path(__file__).resolve().parents[1] / 'tights-guide'
MSK = timezone(timedelta(hours=3))
PUBLIC = 'https://big-arch.github.io/TOHKO/'

# A review can cover several models. A mention alone is never enough to bind a seller SKU.
MATCHES = {
    'archive-pkg-wolford': ['REwCM0ebW44', 'RFA_CCprHag', '7mK8iJpvusA', 'ouBPSuafSlE', 'ekl5pTtsro4',
                            'klDYMnu2QV0', 'K_NZc9IP1Qg', 'P7dGRVO50Ps', 'hl3wGhxh2m0'],
    'loretta-164975': ['n-hXnIRF8wk', '2hZMvW19lHk'],
    'loretta-246573': ['m_iCRKFT7eU'],
    'loretta-53989': ['hl3wGhxh2m0'],
    'label-falke-43120': ['hl3wGhxh2m0'],
    'label-wolford-14978': ['Z80s7bPNvx4','j7QTyma73-g','klDYMnu2QV0','K_NZc9IP1Qg','zx3k8vRfSMs'],
    'label-wolford-18076': ['DE76_M8_hfc'],
    'archive-pkg-fce2950a9d': ['YjXKI1JOZxg'],
    'archive-pkg-6d1b0bb995': ['LQlYq7LCcFs'],
    'archive-pkg-bf18170b4f': ['NjosGV09rbM'],
    'loretta-16265': ['N4gBqi18clk'],
    'loretta-47365': ['P7dGRVO50Ps'],
}
NAV = [('club','Клуб'),('passport','Паспорта'),('gloss','Атлас блеска'),('album','Фото и DEN'),('underwear','Бельё'),
       ('collection','Коллекция'),('lab','Лаборатория'),('museum','Музей'),('men-stories','Мужской опыт'),('inside','Фабрики')]
PAGES = {
    'club': ('Клуб ТОНКО', 'Пара дня, голосование, личная лента, обзоры читателей и события чулочной моды.', 'swedish-rib'),
    'passport': ('Паспорта моделей', 'Посмотрите колготки с разных сторон, сравните плотность и подберите похожую пару.', 'noq-cocoa'),
    'gloss': ('Атлас блеска', 'Сравните матовые, сатиновые и глянцевые колготки 20 DEN на 3D-модели и в примерках.', 'cdr-gloss'),
    'album': ('Мир глянца и фактур', 'Большие каталожные фотографии, второй ракурс, звуки ткани и игра «Угадай DEN».', 'ss-argyle'),
    'underwear': ('Бельё и колготки. Мужское кружево, женские модели и унисекс', 'Соберите комплект с колготками или чулками. Сравнивайте фасоны, рассматривайте кружево вблизи и сверяйте размер по таблице марки.', None),
    'collection': ('Моя коллекция', 'Любимые модели, список желаний, расходы и хронология покупок. Данные остаются в вашем браузере.', 'ss-pack'),
    'lab': ('Лаборатория ТОНКО', 'Пять и десять носок, сравнение посадки, затяжек и швов. Запишите результаты своей пары.', 'wolford-3'),
    'museum': ('Музей колготок', 'История трикотажа, архивные экспонаты, календарь и поиск по фотографии упаковки.', 'falke-first'),
    'men-stories': ('Мужчины в колготках', 'Истории покупателей и авторов, опыт первой покупки, особенности конструкции и примеры в видео.', 'style-better-tailoring'),
    'inside': ('Как устроена чулочная фабрика', 'Истории марок, этапы производства колготок, цены и расчёт экономики одной партии.', 'swedish-factory'),
}


def js_object(site, name, key, value):
    data = json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    text = data.replace('<', '\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    (site / name).write_text('window.' + key + '=' + text + ';\n', 'utf-8')


def fingerprint(path):
    """Mean colour of 8x10 cells. Same area normalization as the private browser comparison."""
    from PIL import Image
    with Image.open(path) as source:
        src = source.convert('RGB')
        w, h = src.size
        # Sample centres of six subcells along each axis to mirror our compact client.
        pixels = src.load()
        buf = bytearray()
        for j in range(10):
            for i in range(8):
                points = [pixels[int((i*6+x+.5)*w/48), int((j*6+y+.5)*h/60)] for x in range(6) for y in range(6)]
                buf.extend(round(sum(ch)/len(ch)) for ch in zip(*points))
    return b64encode(buf).decode('ascii')


def package_index(site, packs, rows):
    match = {row['packageId']:row['id'] for row in rows if row.get('packageId')}
    index = []
    for p in packs:
        path = p.get('thumbnail') or p['image']
        index.append([p['id'],p['brand'],p['title'],p.get('den'),path,match.get(p['id']),fingerprint(site/path)])
    js_object(site, 'data/pack-signatures.js', 'TONKO_PRINTS', index)


def daily(rows):
    # Restrict to the curated multiview collection. Incoming news and inventory must not change a day.
    opening = ['label-swedish-10201835897161','label-swedish-10171534278985','label-threads-7816410595417',
               'label-nylo-15355738259828','label-snag-8011430461482','label-swedish-9387360780617']
    permanent = {r['id'] for r in read(HERE / 'views.json')} | set(opening)
    pool = sorted([row for row in rows if row['id'] in permanent and row.get('origin') == 'label' and row['productKind']=='колготки'
                   and row.get('image') and row.get('den') and row.get('photos')],
                  key=lambda row: sha256(row['id'].encode()).hexdigest())
    if not pool:
        pool = [row for row in rows if row['productKind']=='колготки' and row.get('image')]
    day = datetime.now(MSK).date()
    pool.sort(key=lambda row: opening.index(row['id']) if row['id'] in opening else len(opening))
    return day.isoformat(), pool[(day - day.fromisoformat('2026-12-29')).days % len(pool)]


def metadata(site, rows, refresh, selected):
    media = read(site / 'data/videos.json')
    feed = read(site / 'data/live-feed.json')
    packs = read(site / 'data/packaging.json')
    films = []
    for video in media:
        if video.get('provider') != 'youtube' or not re.fullmatch(r'[\w-]{11}',video['id']):
            continue
        films.append({key:video.get(key) for key in ('id','title','author','thumbnail','publishedAt','language','topics')})
    published = {film['id'] for film in films}
    products = {row['id'] for row in rows}
    matches = {k:[i for i in ids if i in published] for k, ids in MATCHES.items() if k in products}
    day, pick = selected
    news = []
    for row in feed['items']:
        if not re.fullmatch(r'news\.html#story-[\w-]+', row['url']) or not row.get('ready'):
            continue
        news.append(dict(title=row['title'], url=row['url'], publishedAt=row.get('publishedAt'),
                         author=row.get('source'), topics=row.get('topics',[]), men=row.get('men',False),
                         thumbnail=(row.get('image') or {}).get('src')))
    package_index(site, packs, rows)
    active = board(site, {x['id'] for x in rows}, refresh)
    js_object(site, 'data/club-feed.js','TONKO_CLUB',
              dict(films=films, news=news, links=matches, board=active, packages=len(packs),
                   day=day, pick=pick['id'],
                   checkedAt=feed.get('checkedAt')))
    history = read(site / 'data/market-history.json')['days']
    js_object(site, 'data/price-series.js','TONKO_MARKET',
              [dict(day=record['date'],groups=record['groups']) for record in history])
    print('Reader edition:',len(rows),'products,',len(films),'films,',len(news),'articles,',len(packs),'package prints')


def stamp(site, filename):
    return sha256((site / filename).read_bytes()).hexdigest()[:12]


def resource(site, filename):
    src = filename + '?v=' + stamp(site, filename)
    if filename.endswith('.css'):
        return f'<link rel="stylesheet" href="{src}">'
    return f'<script src="{src}" defer></script>'


def image(photos, key):
    item = photos[key]
    alt = escape(item.get('alt') or item.get('title') or '',quote=True)
    credit = escape(item.get('author') or 'Источник',quote=True)
    href = escape(item.get('source') or 'sources.html',quote=True)
    src = item['image']
    return f'<figure class="tk-print"><a href="{src}" data-open-photo><img loading="lazy" src="{src}" alt="{alt}"></a><figcaption><a href="{href}">{credit} ↗</a></figcaption></figure>'


def exhibition(site):
    works = read(site / 'data/museum.json')['items']
    output = []
    for obj in works:
        if not obj.get('publicDomain') or not (site / obj['image']).is_file():
            continue
        image = obj.get('full') or obj['image']
        if not (site / image).is_file():
            image = obj['image']
        desc = escape(', '.join(filter(None,[obj.get('culture'), obj.get('material')])))
        output.append(f'''<article><a class="tk-art" href="{image}" data-open-photo><img loading="lazy" src="{obj['image']}" alt="{desc} · {escape(obj['period'])}"></a>
          <h3>{escape(obj['period'])}</h3><p>{desc}</p>
          <a class="tk-line" href="{escape(obj['source'])}">The Met · {escape(obj['number'])} ↗</a></article>''')
    return ''.join(output)


def daily_cover(body, selected):
    """Render the real photograph and link before the interactive catalogue is downloaded."""
    day, row = selected
    name = escape(row['title'])
    path = (row.get('photos') or [row])[0]['image']
    if not re.fullmatch(r'assets/[\w./-]+',path) or '..' in path:
        raise ValueError('Expected a local photograph')
    href = 'passport.html?id=' + escape(row['id'], quote=True)
    if row.get('pattern'):
        prompt = 'Присмотритесь к рисунку на сгибе колена и у щиколотки. Как меняется его масштаб?'
    elif row.get('finish'):
        prompt = 'Сравните блик в разных ракурсах. В каком из них свет ложится на ткань ровнее?'
    elif row.get('den') and row['den'] <= 25:
        prompt = 'Посмотрите, как тонкое полотно пропускает свет на колене. В паспорте можно сопоставить эту пару с другими той же плотности.'
    else:
        prompt = 'Сравните, как ткань выглядит на голени и при сгибе колена. Посмотрите, где заметнее меняется оттенок.'
    values = {
        'today': href, 'today_title': name, 'today_image': path,
        'today_date': '.'.join(reversed(day.split('-'))), 'day_iso': day,
        'prompt': (str(row['den']) + ' DEN. ' if row.get('den') else '') + prompt,
    }
    for key, value in values.items():
        body = body.replace('{{'+key+'}}',value)
    return body


def render(site, key, shell, photos, rows, selected):
    title, summary, cover = PAGES[key]
    header = re.search(r'<header class="portal-header">.*?</header>', shell, re.S)[0]
    footer = re.search(r'<footer\b[^>]*>.*?</footer>', shell, re.S)[0]
    nav = ''.join(f'<a href="{name}.html"'+(' aria-current="page"' if name == key else '')+'>'+label+'</a>' for name,label in NAV)
    body = (HERE/(key+'.html')).read_text('utf-8')
    body = re.sub(r'{{photo:([\w-]+)}}',lambda m:image(photos,m[1]),body)
    if key == 'club':
        body = daily_cover(body, selected)
    if key == 'underwear':
        body, share_image = underwear.render(body, site, rows)
        body = body.replace('data-catalog-version=""', f'data-catalog-version="{stamp(site, "data/catalog.js")}"')
    else:
        share_image = photos[cover]['image']
    if key == 'men-stories':
        videos = {v['id']:v for v in read(site/'data/videos.json') if v.get('provider')=='youtube'}
        cards = []
        for key_video in ('USRcxRcnfWY','F3wGbRa1WzM','HZEX-IYQyU8','qw4eh4mYSOU'):
            if not (v := videos.get(key_video)):
                continue
            language = 'На русском' if v['language']=='ru' else 'На английском'
            cards.append(f'''<article class="tk-card tk-story"><a href="videos.html?video={key_video}#video-player">
              <div class="tk-frame"><img src="{escape(v['thumbnail'])}" alt="" loading="lazy"></div>
              <div class="tk-cap">{language}</div><h3>{escape(v['title'])}</h3><p>{escape(v['author'])}</p></a></article>''')
        body = body.replace('{{mens_videos}}',''.join(cards))
    if key == 'museum':
        body = body.replace('{{objects}}',exhibition(site)).replace('{{packs}}',str(len(read(site/'data/packaging.json'))))
    if key == 'gloss':
        body = body.replace('{{figure}}',stamp(site,'guide-figure.mjs')).replace('{{engine}}',stamp(site,'guide-renderer.mjs'))
    if key == 'passport':
        body = body.replace('{{count}}',str(sum(r.get('productKind')=='колготки' for r in rows)))
    if '{{' in body:
        raise ValueError('Unchecked placeholder '+key)
    styles = ['portal.css','tonko.css','editorial.css','experience.css']
    scripts = ['portal.js']
    if key in ('club','passport','album','collection'):
        scripts += ['data/catalog.js']
    if key in ('club','passport','album'):
        scripts += ['data/club-feed.js']
    if key in ('passport','collection','lab'):
        scripts += ['pairs.js']
        styles.append('pairs.css')
    if key == 'museum':
        scripts += ['data/pack-signatures.js']
    if key == 'inside':
        scripts += ['data/price-series.js']
    if key == 'gloss':
        styles += ['gloss.css']
    styles.append('club.css')
    if key == 'underwear':
        styles.append('underwear.css')
    scripts += ['club-core.js', 'club-ui.js']
    if key in ('underwear', 'passport'):
        scripts.append('first-layer.js')
    if key in ('club','passport','collection','album','museum','inside','lab','gloss','underwear'):
        scripts += [key+'.js']
    code = ''.join(resource(site,n) for n in scripts)
    css = ''.join(resource(site,n) for n in styles)
    content = f'''<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — ТОНКО</title><meta name="description" content="{escape(summary,quote=True)}">
<meta property="og:image" content="{PUBLIC}{share_image}"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml">{css}</head>
<body><a href="#content" class="portal-skip">Перейти к содержимому</a>{header}
<main class="tk" id="content" data-reader="{key}">
<nav aria-label="Разделы клуба" class="tk-sub">{nav}</nav>
<details class="tk-toc"><summary><span>{'Клуб ТОНКО' if key=='club' else dict(NAV)[key]}</span><b>Все разделы</b></summary>
<nav aria-label="Разделы клуба">{nav}</nav></details>
{body}
<div class="tk-wrap tk-section-nav"><a href="club.html">Клуб ТОНКО</a><a href="catalog.html?kind=колготки">Каталог колготок →</a></div>
<dialog class="tk-lightbox" id="tk-lightbox" aria-label="Просмотр фотографии">
<div class="tk-lens-tools"><button type="button" data-zoom-photo aria-pressed="false">Увеличить</button><button type="button" data-close-photo autofocus>Закрыть ×</button></div>
<div class="tk-zoom"><img alt=""></div>
<div class="tk-lens-caption"><button type="button" data-dir="-1" aria-label="Предыдущий снимок">←</button><span aria-live="polite"></span><button type="button" data-dir="1" aria-label="Следующий снимок">→</button></div>
</dialog>
<div id="tk-status" class="tk-notice" role="status" aria-live="polite"></div></main>
{footer}{code}</body></html>'''
    (site / (key+'.html')).write_text(content+'\n', 'utf-8')


ROUTES = {
    'leggings': [('underwear.html#fit','Бельё под легинсы'), ('guide.html','Как выбрать колготки'), ('style.html','Образы')],
    'guide': [('underwear.html#compare','Бельё под колготки'), ('gloss.html','Атлас блеска'), ('album.html#guess','Угадать DEN'), ('lab.html','Проверить пару после носки')],
    'men': [('men-stories.html','Истории мужчин'), ('underwear.html?line=men&fabric=lace#models','Мужское кружевное бельё'), ('album.html?view=men','Фото мужских моделей'), ('club.html#readers','Написать отзыв')],
    'history': [('museum.html','Музей колготок'), ('museum.html#calendar','Календарь'), ('museum.html#scan','Узнать упаковку')],
    'business': [('inside.html','Фабрики и владельцы'), ('inside.html#cost','Рассчитать партию'), ('inside.html#market','История цен')],
    'wardrobe': [('collection.html','Моя коллекция'), ('collection.html#wishlist','Список желаний'), ('club.html#feed','Моя лента'), ('lab.html','До десяти носок')],
    'journal': [('club.html#week','За неделю'), ('club.html#battle','Битва брендов'), ('club.html#readers','Обзоры читателей')],
    'style': [('album.html','Галерея фактур'), ('gloss.html','Атлас блеска'), ('album.html#sound','Шорох ткани')],
    'catalog': [('passport.html','Паспорта моделей'), ('passport.html#match','Найти похожие'), ('museum.html#scan','Поиск по упаковке')],
    'packaging': [('museum.html#scan','Узнать по фото'), ('museum.html','Музей'), ('collection.html','Моя коллекция')],
    'lookbook': [('album.html','Все ракурсы'), ('album.html?finish=gloss','Мир глянца'), ('gloss.html','Атлас блеска')],
    'videos': [('club.html#feed','Мои авторы'), ('gloss.html#explain','Девять примерок'), ('album.html#sound','ASMR')],
    'five-wears': [('lab.html','Наблюдать до 10 носок'), ('collection.html','Мои покупки'), ('club.html#readers','Рассказать о паре')],
}


def promote(site, selected):
    day, pick = selected
    for stem in ['index','privacy',*ROUTES]:
        file = site / (stem+'.html')
        src = re.sub(r'<!-- reader-links -->.*?<!-- /reader-links -->','',file.read_text('utf-8'),flags=re.S)
        main = re.search(r'<main\b[^>]*>',src)
        if stem=='index':
            html = f'''<aside class="tk-home portal-container" aria-label="Клуб ТОНКО">
<a class="tk-daily" href="passport.html?id={pick['id']}"><img src="{pick.get('thumbnail') or pick['image']}" width="78" height="92" loading="lazy" alt=""><span><small>Пара дня · {day[8:10]}.{day[5:7]}</small><strong>{escape(pick['title'])}</strong></span></a>
<nav class="tk-routes" aria-label="Интерактивы ТОНКО"><a href="gloss.html">Атлас блеска</a><a href="album.html#guess">Угадать DEN</a><a href="museum.html#scan">Узнать упаковку</a><a href="club.html">Клуб ТОНКО ↗</a></nav></aside>'''
            pos = src.index('</section>',src.index('<section class="issue-cover"')) + len('</section>')
        elif stem=='privacy':
            html = '''<h2>Коллекция, дневник и клуб</h2><p>Покупки, подписки, оценки и заметки хранятся в этом браузере. В разделе «Бельё» сохраняются только артикулы и комплекты, которые вы сами добавили в подборку. Их можно убрать по одному или очистить всю подборку. Мерки не сохраняются и не попадают в ссылки. Для поиска по упаковке фотография обрабатывается в памяти устройства. Файл не отправляется в сеть. Вы можете скачать личную копию записей и удалить данные через настройки сайта в браузере.</p><p>Публикация в клубе добровольна. Кнопка с подписью GitHub открывает внешний редактор с выбранной оценкой или вариантом ответа. Текст отзыва вы вводите там самостоятельно. Отправленный вами пост и имя аккаунта публичны. Для подсчёта учитывается один последний открытый голос аккаунта в каждом опросе. На ТОНКО возвращаются общие итоги, а после проверки могут появиться текст и ссылка на отзыв. Отозвать запись можно, закрыв её на GitHub. Изменения отразятся после успешного обновления.</p>'''
            pos=src.index('</main>')
        else:
            links=''.join(f'<a href="{escape(href)}">{name} →</a>' for href,name in ROUTES[stem])
            html=f'<nav class="portal-container tk-routes tk-entry" aria-label="Связанные разделы клуба">{links}</nav>'
            pos=main.end()
            if stem in {'men','leggings','style','guide','business','history','lookbook','catalog','videos','packaging'}:
                pos=src.index('</section>',pos)+len('</section>')
            if stem=='five-wears':
                html=html.replace('href="lab.html"','href="lab.html" data-lab-next')
                html+=resource(site, 'wear-link.js')
            if stem=='wardrobe':
                src=src.replace('У каждой будет свой дневник с фотографиями до и после пяти носок.',
                                'Ведите дневник на десять носок с фотографиями до и после первых пяти.')
                pos=src.index('</nav>',pos)+len('</nav>')
        block='<!-- reader-links -->'+html+'<!-- /reader-links -->'
        file.write_text(src[:pos]+block+src[pos:],'utf-8')


def build(site=SITE, refresh=False):
    shell = (site/'index.html').read_text('utf-8')
    photos = {v['id']:v for v in read(site/'data/editorial-media.json')}
    rows = combined(site,read(site/'data/catalog.json'))['items']
    selected = daily(rows)
    metadata(site, rows, refresh, selected)
    for key in PAGES:
        render(site, key, shell, photos, rows, selected)
    return selected


if __name__ == '__main__':
    import edition
    selected = build(refresh=os.environ.get('GITHUB_ACTIONS')=='true')
    edition.mount()
    promote(SITE, selected)
