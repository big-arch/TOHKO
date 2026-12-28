"""Build the illustrated wardrobe and thematic video links from verified local records."""
from datetime import datetime, timezone
from html import escape as h
from pathlib import Path
from urllib.parse import urlencode
import json
import re

from video_feed import shelves
from collections_index import label_items

SERIES = Path(__file__).resolve().parent / 'series'
CHAPTERS = {'index', 'style', 'men', 'leggings'}
ART = {
    'city': 'Графитовые колготки, костюмные бермуды и лоферы на ступенях',
    'layer': 'Красный жакет, чёрные велосипедки поверх колготок в горошек и туфли',
    'loft': 'Светлый джемпер и синие трикотажные легинсы в домашнем комплекте',
    'night': 'Синяя рубашка и чёрные глянцевые легинсы в вечернем городе',
    'velodrome': 'Оранжевая ветровка и чёрные беговые шорты поверх длинных тайтсов',
    'theatre': 'Тёмная водолазка и бордовые шорты с блестящими колготками и челси',
    'denim': 'Белая рубашка, джинсовые шорты и колготки в сетку с белыми кедами',
    'satin': 'Два вечерних образа с красными и чёрными блестящими колготками',
    'pair': 'Винные легинсы с кремовым джемпером и мужские велосипедки с зелёной олимпийкой',
    'pearls': 'Чёрное полотно на красном фоне и нить жемчуга в боковом свете'
}
SCENES = {'city':'Улица', 'gym':'Зал', 'home':'Дом', 'night':'Вечер', 'layer':'Слои'}
PIECES = {'tights':'Колготки', 'leggings':'Легинсы', 'cycling':'Велосипедки'}
FIT = {
    'layer': 'cut=shorts&top=jacket&cloth=garnet&print=dot&den=20&tone=black&shoe=pumps',
    'city': 'model=man&cut=bermuda&top=vest&cloth=coal&tone=graphite&den=20&shoe=loafers&finish=satin&print=plain',
    'theatre': 'model=man&cut=short&top=roll&cloth=coal&hem=garnet&tone=black&den=30&shoe=chelsea&finish=satin&print=plain',
    'denim': 'model=man&cut=jeans&top=tee&cloth=milk&tone=black&den=20&print=net&shoe=sneakers',
}


def read(file):
    return json.loads(file.read_text('utf-8'))


def block(inner):
    return '<!-- runway -->' + inner + '<!-- /runway -->'


def art(name, sizes='(max-width:760px) 100vw, 56vw', eager=False):
    width, height = (1536,1024) if name in {'satin','pair','pearls'} else (1122,1402)
    path = 'assets/runway/' + name
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{path}.webp" alt="{h(ART[name])}" width="{width}" height="{height}" '
            f'srcset="{path}-480.webp 480w, {path}.webp {width}w" sizes="{sizes}" {load} decoding="async">')


def label_photo(row, sizes='(max-width:660px) 45vw, 24vw'):
    width, height = int(row['width']), int(row['height'])
    path, thumb = h(row['image']), h(row['thumbnail'])
    return (f'<img src="{thumb}" alt="{h(row["title"])}" width="{width}" height="{height}" '
            f'srcset="{thumb} {min(320,width)}w, {path} {width}w" sizes="{sizes}" loading="lazy" decoding="async">')


def date_label(day):
    return '.'.join(reversed(day[:10].split('-')))


def movie_link(ident, section=''):
    params = {'video':ident}
    if section:
        params['section'] = section
    return 'videos.html?' + h(urlencode(params)) + '#video-player'


def clip_order(v):
    value = v.get('publishedAt')
    if not value:
        return float('-inf')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).timestamp()


def hero(page):
    leggings = page == 'leggings'
    title = 'Легинсы <br><em>и велосипедки</em>' if leggings else 'Образы'
    desc = ('Лосины для дома, тайтсы для тренировки и глянец на выход. Посмотрите, как меняются длина и посадка в женских и мужских комплектах.'
            if leggings else 'Выберите, куда собираетесь. Откройте фотографию, чтобы рассмотреть ткань, подобрать верх и обувь или заменить одну деталь.')
    kicker = 'Движение и посадка' if leggings else 'Гардероб ТОНКО'
    dest = 'new-models' if leggings else 'gleam'
    link = 'Новинки марок' if leggings else 'Блеск и фактура'
    image = 'pair' if leggings else 'satin'
    extra = ('<a href="#cinema">Видео</a><a href="#types">Виды и уход</a>' if leggings
             else '<a href="#touch">Притяжение ткани</a><a href="#outfits">12 разборов с примеркой</a><a href="#studio">За кадром</a>')
    return f'''<section class="rw-hero rw-{page} portal-container">
    <div><p class="issue-kicker">{kicker}</p><h1>{title}</h1><p>{desc}</p>
    <a class="issue-cta" href="#wardrobe">Выбрать образ</a>
    <nav aria-label="На странице"><a href="#{dest}">{link}</a>{extra}</nav></div>
    <figure><a href="assets/runway/{image}.webp" data-full-frame aria-label="Увеличить обложку">{art(image,eager=True)}<span aria-hidden="true">＋</span></a>
    <figcaption>Иллюстрация ТОНКО · ИИ</figcaption></figure></section>'''


def homepage(videos):
    return f'''<section class="rw-front portal-container" aria-label="Видео и легинсы">
    <a href="videos.html"><div>{art("satin", "(max-width:650px) 100vw, 44vw")}<span class="rw-play" aria-hidden="true">▶</span></div>
    <section><small>Видеотека · {len(videos)} видео</small><h2>Видео</h2><p>Обзоры, примерки, ASMR и новые выпуски</p><b aria-hidden="true">↗</b></section></a>
    <a href="leggings.html"><div>{art("pair", "(max-width:650px) 100vw, 44vw")}</div>
    <section><small>Для неё и для него</small><h2>Легинсы</h2><p>Лосины и велосипедки для зала, дома и улицы</p><b aria-hidden="true">↗</b></section></a>
    </section>'''


def movies(videos, section):
    eligible = [v for v in videos if v.get('provider')=='youtube' and section in shelves(v)]
    chosen, seen = [], set()
    for video in sorted(eligible, key=clip_order, reverse=True):
        if video['author'] in seen or not video.get('publishedAt'):
            continue
        chosen.append(video)
        seen.add(video['author'])
        if len(chosen) == 4:
            break
    cards = []
    for v in chosen:
        label = h(v['author'])
        title = re.sub(r'\s*#\S+','',v['title']).strip() or v['title']
        cards.append(f'''<a href="{movie_link(v['id'],section)}"><div>
        <img width="{v.get("thumbnailWidth",480)}" height="{v.get("thumbnailHeight",360)}" src="{h(v['thumbnail'])}" alt="" loading="lazy" decoding="async">
        <span class="rw-play" aria-hidden="true">▶</span></div>
        <small>{label} · {date_label(v['publishedAt'])}</small><h3>{h(title)}</h3></a>''')
    name = {'men':'Мужской гардероб', 'leggings':'Легинсы и велосипедки','tights':'Колготки'}[section]
    collection = ''
    if section == 'men':
        films = [v for v in eligible if v.get('menNylons')]
        if films:
            items = ''.join(
                f'<a href="videos.html?section=nylons&amp;language={code}">{name_lang} · {sum(v["language"] == code for v in films)}</a>'
                for code, name_lang in [('ru', 'На русском'), ('en', 'На английском')])
            collection = f'''<nav class="nylons-index" aria-label="Видеоподборка">
              <a href="videos.html?section=nylons">Стоит ли мужчинам носить колготки? →</a>{items}</nav>'''
    return f'''<section class="rw-block portal-container" id="cinema">
    <div class="rw-cap"><div><p class="issue-kicker">{name}</p><h2>Смотреть на ТОНКО</h2></div>
    <a class="rw-text" href="videos.html?section={section}">Все видео по теме · {len(eligible)} →</a></div>
    {collection}<div class="rw-grid rw-reels">{''.join(cards)}</div></section>'''


def newest(labels, page='leggings'):
    """Use a real dated listing in every slot. Within a category give other labels a turn."""
    men = page == 'men'
    kinds = {'tights': 'колготки', 'leggings': 'легинсы', 'cycling': 'велосипедки'}
    if page == 'leggings':
        del kinds['tights']
    panels, controls = [], []
    for key, kind in kinds.items():
        rows = [v for v in labels.values() if v['productKind'] == kind and v.get('listedAt')
                and (not men or v['gender'] == 'men')]
        if not rows:
            continue
        rows.sort(key=lambda item: item['listedAt'], reverse=True)
        first, rest, seen = [], [], set()
        for row in rows:
            (rest if row['brand'] in seen else first).append(row)
            seen.add(row['brand'])
        chosen = sorted((first + rest)[:4], key=lambda item: item['listedAt'], reverse=True)
        cards = ''.join(f'''<a href="catalog.html?product={r["id"]}"><div>{label_photo(r)}</div>
        <small>{h(r['brand'])} · <time datetime="{h(r['listedAt'])}">{date_label(r['listedAt'])}</time></small>
        <h3>{h(r['model'])}</h3></a>''' for r in chosen)
        link = 'catalog.html?' + h(urlencode({'kind': kind, 'sort': 'listed', **({'gender':'men'} if men else {})}))
        panels.append(f'''<div data-sample="{key}">
            <div class="rw-grid rw-new">{cards}</div>
            <a class="rw-text" href="{link}">Все {kind} в каталоге →</a></div>''')
        controls.append(f'<button type="button" data-light="{key}" aria-pressed="{str(len(controls)==0).lower()}">{kind.capitalize()}</button>')
    if not panels:
        return ''
    return f'''<section id="new-models" class="rw-block portal-container">
    <div class="rw-cap"><div><p class="issue-kicker">По дате публикации карточки</p>
    <h2>{'Мужские коллекции' if men else 'Новое на витринах'}</h2></div>
    <div class="rw-switch" role="group" aria-label="Вид изделия в новых коллекциях" hidden>{''.join(controls)}</div></div>
    {''.join(panels)}</section>'''


def switch(field, title, values):
    buttons = ''.join(f'<button type="button" data-choice="{key}" aria-pressed="{str(key=="all").lower()}">{value}</button>'
                      for key,value in values.items())
    return f'<div class="rw-switch" data-field="{field}" role="group" aria-label="{title}">{buttons}</div>'


def gallery(page, looks, labels, videos):
    is_men, is_legs = page=='men', page=='leggings'
    options = {'all':'Все вещи', **PIECES}
    situations = {'all':'Везде', **SCENES}
    if is_legs:
        del options['tights']
        options['leggings']='Легинсы и лосины'
        situations['layer']='С колготками'
    controls = '' if is_men else switch('for','Для кого',{'all':'Все','women':'Женщинам','men':'Мужчинам'})
    controls += switch('scene','Ситуация',situations)
    controls += switch('piece','Одежда',options)
    cards, seen = [], set()
    if is_men:
        looks = [r for r in looks if r['sex']=='men']
        order = ['denim','label-nylo-15355738259828','night','label-kapow-9667834544353','loft']
        looks.sort(key=lambda x: order.index(x['image']) if x['image'] in order
                   else 100 if x['image'] in {'city','theatre'} else len(order))
    elif is_legs:
        looks = [r for r in looks if {'cycling','leggings'} & set(r['tags'])]
    for row in looks:
        key, title, sex = row['image'], h(row['title']), row['sex']
        video = row['video']
        if key in seen or video not in videos or (key not in labels and key not in ART):
            raise ValueError('Unknown or duplicate outfit image or video: ' + key)
        seen.add(key)
        product = labels.get(key)
        if product:
            pic, full = label_photo(product), product['image']
            credit = h(product['brand'])
            name = h(product['model'])
            link = f'<a href="catalog.html?product={key}">Модель в каталоге →</a>'
            sources = f'<a href="{h(product["source"])}" rel="noopener noreferrer" target="_blank">Фото · {credit} ↗</a>'
            shots = product.get('photos', [])
            # Only curated fully styled angles are used in these editorial features.
            if product['brand'] == 'NYLO':
                shots = []
        else:
            full = 'assets/runway/'+key+'.webp'
            pic = art(key,'(max-width:660px) 45vw,24vw')
            credit = 'ТОНКО · ИИ'
            name = 'Редакционный образ'
            query = {'kind':'велосипедки' if 'cycling' in row['tags'] else 'легинсы' if 'leggings' in row['tags'] else 'колготки'}
            if sex == 'men' and key!='denim':
                query['gender']='men'
            link = '<a href="catalog.html?' + h(urlencode(query)) + '">Похожие вещи →</a>'
            sources = '<span>Образ создан с помощью ИИ</span>'
            shots = []
        links = [link, f'<a href="{movie_link(video)}">Видео по теме ▶</a>']
        if key in FIT:
            links.insert(0,f'<a href="fitting.html?{h(FIT[key])}">Вариант в примерочной →</a>')
        if shots:
            sources += '<span class="rw-angles">' + ''.join(
                f'<a href="{h(other["image"])}" data-angle>Ракурс {i+2}</a>' for i,other in enumerate(shots)) + '</span>'
        tags = ' '.join(row['tags'])
        # Only flag explicit hosiery combinations on the leggings page.
        scenes = ' '.join(s for s in row['scenes'] if s!='layer' or not is_legs or 'tights' in row['tags'])
        tone = SCENES[row['scenes'][0]]
        if page == 'men' and 'tights' in row['tags'] and row['tags'][0]=='tights':
            tone = 'Колготки'
        info = f'''<div class="rw-detail"><small>{credit} · {h(name)}</small>
          <h3>{title}</h3><p>{h(row['wear'])}</p><h4>На примерке</h4><p>{h(row['fit'])}</p>
          <div class="rw-relations">{''.join(links)}</div><div class="rw-credits">{sources}</div></div>'''
        cards.append(f'''<article class="rw-card" data-set="{key}" data-for="{sex}" data-scene="{scenes}" data-piece="{tags}">
          <a class="rw-picture" href="{h(full)}" aria-label="Открыть образ «{title}»">{pic}<span aria-hidden="true">↗</span></a>
          <small>{tone} · {credit}</small><h3>{title}</h3>
          <details><summary>Разобрать образ</summary>{info}</details></article>''')
    heading = 'С чем носить' if is_legs else 'Готовые сочетания' if is_men else 'Выберите свой образ'
    return f'''<section class="rw-block portal-container" id="wardrobe" aria-labelledby="rw-heading">
    <div class="rw-cap"><div><p class="issue-kicker">Идеи для гардероба</p><h2 id="rw-heading">{heading}</h2></div>
      <div class="rw-extra" hidden><button class="rw-text" type="button" data-random>Случайный образ ↗</button>
      <button class="rw-text" type="button" data-collection aria-pressed="false">Мои образы <span>0</span></button></div></div>
    <div class="rw-filters" hidden>{controls}
      <button class="rw-sheen" type="button" aria-pressed="false" data-glow>С блеском</button>
    </div><div class="rw-total" hidden><span role="status"></span>
      <button type="button" class="rw-text" data-clear>Сбросить</button></div>
    <div class="rw-grid rw-picks">{''.join(cards)}</div>
    <p class="rw-empty" hidden></p><button class="rw-more" type="button" hidden>Ещё образы</button></section>'''


def viewer():
    return '''<dialog id="rw-viewer" aria-labelledby="rw-caption">
    <div class="rw-view-bar"><span id="rw-caption">Фотография</span>
    <button type="button" data-magnify aria-pressed="false" aria-label="Увеличить фотографию">＋</button>
    <button type="button" data-dismiss autofocus>Закрыть ×</button></div>
    <div class="rw-scroll"><div class="rw-view-image"><div class="rw-zoom" tabindex="0" role="region" aria-label="Область фотографии"><img alt=""></div>
    <div class="rw-view-arrows"><button type="button" data-hop="-1" aria-label="Предыдущий образ">←</button>
    <span role="status"></span><button type="button" data-hop="1" aria-label="Следующий образ">→</button></div></div>
    <section class="rw-notes"><div class="rw-view-copy"></div>
    <div class="rw-commands"><button type="button" data-keep aria-pressed="false">Сохранить образ</button>
    <button type="button" data-url>Скопировать ссылку</button></div><p role="status" class="rw-action-note"></p></section></div></dialog>'''


def glow(labels):
    collection = [('label-les-', 'SEMI · GLOSS', 'Сатин', 'На изгибе тон собирается в широкую мягкую полосу. Если верх тоже блестит, разделите две поверхности матовой юбкой.'),
                  ('label-swedish-', 'Sanna Glossy Tights', 'Шоколад', 'Тёмные колготки и платье рядом с ними почти одного цвета. Блик отделяет полотно от подола и показывает, как ложится ткань.'),
                  ('label-les-', 'SHEER SHIMMER · SILVER', 'Серебро', 'Вместо одной световой полосы на поверхности видны отдельные искры. Посмотрите, насколько светлее кажется нога на сгибе.'),
                  ('label-les-', 'DOTS LUREX', 'Люрекс', 'Металлизированная нить отражает свет только внутри точек. На расстоянии они складываются в рисунок, вблизи видна структура каждой точки.'),
                  ('label-commando-', 'Faux Patent Leather Stirrup Legging', 'Лак', 'Посмотрите на край отражения. На гладкой поверхности этих легинсов он почти графичный. Рядом с ним особенно заметна матовая белая футболка.')]
    controls, pictures = [], []
    for i,(prefix,model,label,description) in enumerate(collection):
        item = next(r for r in labels.values() if r['id'].startswith(prefix) and r['model']==model)
        controls.append(f'<button type="button" data-light="{i}" aria-pressed="{str(i==0).lower()}">{label}</button>')
        img = item
        if item.get('photos') and i in {0,2}:
            img = dict(item, **item['photos'][0])
        pictures.append(f'''<figure data-sample="{i}"><a href="{h(img["image"])}" data-full-frame>{label_photo(img, '(max-width:720px) 95vw, 39vw')}<span aria-hidden="true">＋</span></a>
        <figcaption><strong>{h(item['brand'])} · {h(model)}</strong><p>{description}</p>
        <a class="rw-text" href="catalog.html?product={item['id']}">Рассмотреть модель →</a></figcaption></figure>''')
    return f'''<section class="rw-glow" id="gleam"><div class="portal-container">
    <p class="issue-kicker">Крупный план</p><h2>Как ложится <em>свет</em></h2>
    <div class="rw-switch" role="group" aria-label="Фактура на снимке" hidden>{''.join(controls)}</div>
    <div class="rw-swatches" aria-live="polite">{''.join(pictures)}</div>
    <nav><a class="rw-text" href="catalog.html?shine=yes">Все модели с блеском →</a>
    <a class="rw-text" href="videos.html?section=shine">Блеск в движении ▶</a></nav>
    </div></section>'''


def panel_file(key):
    raw = (SERIES / f'{key}.html').read_text('utf-8').strip()
    return re.sub(r'{{art:(\w+)}}', lambda match: art(match[1], '(max-width:710px) 94vw, 42vw'), raw)


def load(site):
    model_path = site / 'data/label-collection.json'
    if not model_path.exists():
        return None
    labels = {item['id']:item for item in label_items(site)}
    videos = read(site / 'data/videos.json')
    looks = read(SERIES / 'outfit-guide.json')
    return labels, videos, looks


def mount(text, page, data):
    if not data or page not in CHAPTERS:
        return text
    labels, videos, looks = data
    text = re.sub(r'<!-- runway -->.*?<!-- /runway -->','',text,flags=re.S)
    if page == 'index':
        text = text.replace('<section class="issue-shelf ', block(homepage(videos))+'<section class="issue-shelf ', 1)
        # Preserve the source marker for subsequent builds, with one real selection from the updated feed.
        text = re.sub(r'<!-- video-home -->.*?<!-- /video-home -->',
                      lambda _: '<!-- video-home -->'+movies(videos,'tights')+'<!-- /video-home -->', text, flags=re.S)
        return text
    grid = gallery(page, looks, labels, {v['id'] for v in videos})
    cinema = movies(videos, 'tights' if page=='style' else page)
    if page == 'leggings':
        title = 'Легинсы, лосины и велосипедки для женщин и мужчин · ТОНКО'
        description = 'Образы для дома, тренировок и улицы. Примерки, велосипедки поверх колготок, новинки марок и видео о легинсах.'
        text = re.sub(r'<title>.*?</title>', '<title>'+title+'</title>', text, count=1)
        text = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="'+description+'">', text, count=1)
        body = hero(page) + grid + panel_file('active-wear') + newest(labels) + cinema
        text, n = re.subn(r'(<main\b[^>]*>).*?(?=<nav class="chapter-nav")', lambda m:m[1]+block(body), text, count=1, flags=re.S)
    elif page == 'style':
        body = hero(page) + grid + glow(labels) + panel_file('textures-and-attraction') + newest(labels, 'style')
        text, n = re.subn(r'(<main\b[^>]*>)',lambda m:m[1]+block(body),text,count=1)
        text = text.replace('<section class="shoot" ', block(cinema)+'<section class="shoot" ',1)
    else:
        body = grid + panel_file('mens-edit') + newest(labels, 'men') + cinema
        text, n = re.subn(r'(<section class="men-feature portal-container"[^>]*>.*?</section>)',lambda m:m[1]+block(body),text,count=1,flags=re.S)
    if n != 1:
        raise ValueError(f'Missing {page} wardrobe insertion point')
    return text.replace('</main>', block(viewer())+'</main>', 1)
