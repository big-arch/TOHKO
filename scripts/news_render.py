"""Accessible static equivalent of the on-site reader, including full editorials."""
from html import escape
from pathlib import Path
from hashlib import sha256
from math import ceil
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urlsplit
from news_publication import is_ready
H=lambda v:escape(str(v),quote=True)
PUBLICATION_WINDOW = timedelta(days=7)
MONTHS = ('января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря')

def publication_time(value):
    """Only an explicit publication date is usable; never borrow a check/import time."""
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2}))?',value):
        return None
    if len(value)>10:
        # Keep the same clock bounds as the browser, even if Python normalizes 24:00.
        clock=re.match(r'(\d{2}):(\d{2})(?::(\d{2}))?',value[11:])
        if any(int(part or 0)>limit for part,limit in zip(clock.groups(),(23,59,59))):
            return None
        if value[-1]!='Z' and (int(value[-5:-3])>23 or int(value[-2:])>59):
            return None
    try:
        stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
        return stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp.astimezone(timezone.utc)
    except (ValueError,OverflowError):
        return None

def reviewed_at(article):
    """The date of a completed Russian review, never the feed check or import date."""
    local = article.get('localSummary')
    if not isinstance(local, dict) or not (local.get('reviewPass') or local.get('editorialReviewAt')):
        return None
    value = local.get('editorialReviewAt') or local.get('generatedAt')
    return value if publication_time(value) else None


def review_label(value):
    stamp = publication_time(value)
    if not stamp:
        return ''
    day = stamp.astimezone(timezone(timedelta(hours=3)))
    label = f'{day.day} {MONTHS[day.month-1]} {day.year}'
    return f'<span class="live-edition">Обзор ТОНКО от <time datetime="{H(value)}">{label}</time></span>'


def on_tonko(items):
    """A review of an older source can still be today's lead. Keep both dates."""
    def order(row):
        source = publication_time(row.get('publishedAt'))
        return publication_time(row.get('reviewedAt') or reviewed_at(row)) or source or datetime.min.replace(tzinfo=timezone.utc)
    return sorted(items, key=order, reverse=True)


def newest_publications(items):
    """Stable chronological order, with undated materials at the end."""
    return sorted(items,key=lambda item:publication_time(item.get('publishedAt')) or datetime.min.replace(tzinfo=timezone.utc),reverse=True)

def is_new_publication(value,now=None):
    stamp=publication_time(value)
    now=now or datetime.now(timezone.utc)
    return stamp is not None and timedelta(0)<=now-stamp<PUBLICATION_WINDOW

def publication_markup(value,now=None):
    stamp=publication_time(value)
    if stamp is None:
        return '<span class="publication-meta" data-publication-date=""><span class="publication-undated">Дата публикации не указана</span></span>'
    label=f'{stamp.day} {MONTHS[stamp.month-1]} {stamp.year}'
    hidden='' if is_new_publication(value,now) else ' hidden'
    return f'<span class="publication-meta" data-publication-date="{H(value)}"><span>Опубликовано <time datetime="{H(value)}" aria-label="Дата публикации: {label}">{label}</time></span><span class="publication-new" data-publication-new title="Опубликовано за последние 7 дней"{hidden}>Новое</span></span>'

def refresh_publication_badges(text,now=None):
    """Refresh already-rendered journal/readers during the normal offline page build."""
    pattern=r'(<span class="publication-meta" data-publication-date="([^"]+)">.*?<span class="publication-new" data-publication-new title="Опубликовано за последние 7 дней")(?: hidden)?(>Новое</span></span>)'
    return re.sub(pattern,lambda m:m[1]+('' if is_new_publication(m[2],now) else ' hidden')+m[3],text,flags=re.S)

def link(label,url,cls='reader-source'):
    parsed=urlsplit(url or '')
    if parsed.scheme=='https' and not parsed.username:
        return f'<a class="{cls}" href="{H(url)}" target="_blank" rel="noopener noreferrer">{H(label)} ↗</a>'
    if not parsed.scheme and not parsed.netloc and parsed.path=='packaging.html':
        return f'<a class="{cls}" href="{H(url)}">{H(label)} →</a>'
    return ''

# Only explicit title cues qualify. The same ordered list and markup are used
# by the static archive and the reader, including items arriving after a refresh.
READING_TIPS = (
    ('истори архив хронолог основател', 'archive#section-date', 'Как проверить дату в истории бренда',
     'Выпишите событие рядом с годом. Изобретение волокна, запуск производства и выход первой пары в продажу могут приходиться на разные даты.'),
    ('фабрик производств переработ отрасл', 'making#section-economics', 'Как устроено производство колготок',
     'Уточните, о каком этапе говорит производитель. Изготовление нити, вязка, окрашивание и упаковка одной пары могут проходить на разных предприятиях.'),
    ('стирк стира сушить уход хранени', 'product-card#section-laundry', 'Где искать указания по уходу',
     'Сфотографируйте ярлык вместе с названием модели. При следующей стирке вы сможете сверить способ сушки и температуру именно для этой пары.'),
    ('блеск блест матов глян блик', 'light#section-look', 'Как свет меняет фактуру',
     'Повернитесь боком к окну, затем встаньте лицом к нему. Посмотрите, где на голени появляется светлая полоса и как меняется её ширина.'),
    ('кружев рисун узор ромб горош клетк сетк рубчик декоратив', 'patterns#section-scale', 'Как выбрать масштаб рисунка',
     'Оцените узор с двух расстояний. Вблизи видны отдельные петли, а с пары шагов мелкие детали могут сливаться в сплошной тон.'),
    ('бордо цвет серые контраст фактур', 'patterns#section-context', 'Как сочетать цвет и рисунок',
     'Оставьте обувь и одежду прежними. Сравните две пары, сначала в тон обуви, затем контрастную. Посмотрите, как изменится акцент у щиколотки.'),
    ('посадк сполза пояс сидеть', 'construction#section-waist', 'Как проверить посадку пояса',
     'Присядьте и снова встаньте. Если пояс сместился вместе со всей парой, проверьте запас длины в шаговой зоне, прежде чем искать более тугую резинку.'),
    ('обув мысок мыск ботфорт штрипк вшитым', 'construction#section-foot', 'Как выбрать нижний край под обувь',
     'Примеряйте пару с той обувью, с которой будете её носить. Пройдитесь и проверьте, где шов или край полотна соприкасается с ремешком и пальцами.'),
    ('зацепок надеть надева снять рвутся порвал чемодан', 'product-card#section-claims', 'Что проверить перед первой ноской',
     'Снимите кольца и проведите пальцами по внутренним швам обуви. Если зацепки появляются в одном месте, посмотрите, что касается полотна в этой точке.'),
    ('размер росту весу возврат', 'product-card#section-size', 'Как читать размерную таблицу',
     'Найдите свои параметры в таблице конкретной модели. На границе двух размеров проверьте подсказку марки и условия примерки до вскрытия упаковки.'),
    ('брюк джинс шорт', 'construction#section-wardrobe', 'Как проверить пару под одеждой',
     'Посмотрите на край одежды стоя и сидя. Когда подол или штанина поднимается, иногда становятся видны усиленная зона или резинка гольфов.'),
    ('шерст хлопок волокн спандекс микрофибр тёпл тепл ворс состав', 'product-card#section-material', 'Что можно узнать из состава',
     'Найдите на этикетке долю каждого волокна. Посмотрите и на изнанку. При похожем составе гладкая вязка и ворс по-разному ощущаются на коже.'),
    ('прозрач непрозрач den', 'light#section-thread', 'Почему DEN недостаточно для сравнения',
     'Рассмотрите ткань на двух участках с разным натяжением. Для колготок удобно сравнить сгиб колена и голень, для тонких носков — подъём и щиколотку.'),
    ('гольф терминолог', 'product-card#section-type', 'Как различать виды изделий',
     'Сверьте название с фотографией в полный рост. Посмотрите, где заканчивается верхний край и закрыта ли стопа. Так проще отличить гольфы, чулки и колготки.'),
    ('ассортимент линейке упаковк выбрать сравн различ отличают', 'product-card#section-type', 'Как сравнивать модели по карточкам',
     'Сверьте название линейки, артикул и тип изделия. Похожая фотография на двух упаковках ещё не означает, что совпадают посадка и конструкция стопы.'),
)


def tip_markup(tip, *, template=False):
    keywords, chapter, title, advice = tip
    page, section = chapter.split("#")
    cues = f' data-cues="{H(keywords)}"' if template else ''
    return (f'<aside class="reader-tip" aria-label="По теме"{cues}>'
            f'<h3>По теме · ТОНКО</h3><p>{H(advice)}<br>'
            f'<a class="experience-text-link" href="read-{H(page)}.html#{H(section)}">{H(title)} →</a></p></aside>')


def reading_tip(item):
    words = re.findall('[а-яёa-z0-9]+', (item.get('displayTitle') or item.get('title') or '').lower())
    for tip in READING_TIPS:
        prefixes = tuple(tip[0].split())
        if any(word.startswith(prefixes) for word in words):
            return tip_markup(tip)
    return ''


def reader_template(text):
    text = re.sub(r'<template id="reader-tips">.*?</template>', '', text, flags=re.S)
    css = Path(__file__).resolve().parents[1] / 'tights-guide/news-reader.css'
    version = sha256(css.read_bytes()).hexdigest()[:12]
    text = re.sub(r'news-reader\.css(?:\?v=[^"\s]+)?', 'news-reader.css?v='+version, text)
    anchor = '<script src="news-reader.js'
    if anchor not in text:
        return text
    entries = ''.join(tip_markup(tip, template=True) for tip in READING_TIPS)
    return text.replace(anchor, f'<template id="reader-tips">{entries}</template>'+anchor, 1)


def companion_photo(photo):
    second=photo.get('companion') or {}
    if not isinstance(second,dict) or not re.fullmatch(r'assets/news/[\w-]+\.(jpg|webp)',str(second.get('src') or ''),re.ASCII):
        return None
    if not all(type(second.get(k)) is int and second[k]>0 for k in ('width','height')):
        return None
    if second['src']==photo.get('src'):
        return None
    return {k:second.get(k,'') for k in ('src','alt','width','height')}


def companion_markup(photo):
    second=companion_photo(photo)
    if not second:
        return ''
    return (f'<img src="{H(second["src"])}" alt="{H(second.get("alt",""))}" '
            f'width="{second["width"]}" height="{second["height"]}" loading="lazy" decoding="async">')


def films_markup(item):
    links=[]
    for film in item.get('relatedFilms') or []:
        if (not re.fullmatch(r'[\w-]{1,96}',str(film.get('id') or ''),re.ASCII) or
                not re.fullmatch(r'assets/[\w/-]+\.(?:jpg|jpeg|webp|png)',str(film.get('thumbnail') or ''),re.ASCII)):
            continue
        duration=f'<small>{H(film["duration"])}</small>' if film.get('duration') else ''
        links.append(f'<a href="videos.html?video={H(film["id"])}#video-player">'
                     f'<img src="{H(film["thumbnail"])}" alt="" loading="lazy" decoding="async">'
                     f'<span>{H(film["title"])}</span>{duration}</a>')
    return ('<section class="reader-films"><h3>Смотреть на ТОНКО</h3>'+''.join(links)+'</section>') if links else ''


def story(item):
    if not is_ready(item):return ''
    sections=item.get('sections',[])
    brief=item.get('summary') or item.get('excerpt') or 'В ленте источника доступен только заголовок. Развёрнутый материал для чтения на ТОНКО пока не подготовлен.'
    words=len((brief+' '+' '.join(p for s in sections for p in s['paragraphs'])).split())
    length=f'{max(1,ceil(words/160))} мин чтения' if sections else 'Короткая новость'
    if item.get('ai'):length+=' · AI-пересказ'
    if item.get('localSummary'):length+=' · Обзор на русском'
    body=''.join('<section><h3>'+H(s['heading'])+'</h3>'+''.join('<p>'+H(p)+'</p>' for p in s['paragraphs'])+'</section>' for s in sections)
    photo=item.get('illustration',{});visual=''
    if photo.get('src','').startswith(('assets/','https://')):
        dimensions=''
        if all(type(photo.get(k)) is int and photo[k]>0 for k in ('width','height')):
            dimensions=f' width="{photo["width"]}" height="{photo["height"]}"'
        companion=companion_markup(photo)
        variant=' reader-pair' if companion else ''
        visual=f'<figure class="reader-visual{variant}"><img src="{H(photo["src"])}" alt="{H(photo.get("alt",""))}"{dimensions} loading="lazy" decoding="async">{companion}<figcaption>{H(photo.get("caption",""))}{link("Источник фотографии",photo.get("source"),"reader-image-source")}</figcaption></figure>'
    credit='Разбор ТОНКО по указанным источникам. Рекомендации редакции отделены от сообщений изданий.' if sections else 'Короткий анонс из ленты источника. Полный текст издания здесь не перепечатывается.'
    if item.get('ai'):credit='Автоматический пересказ ТОНКО с помощью AI по тексту источника. Может содержать неточности; подробности и актуальные условия — в оригинале.'
    if item.get('localSummary'):credit='Самостоятельный обзор ТОНКО по материалу указанного источника. Подготовлен на русском с помощью локальной модели; возможны неточности. Дата относится к оригинальной публикации.'
    if item.get('localSummary',{}).get('sourceExcerpt'):credit+=' Обзор подготовлен по фрагменту длинного материала и не охватывает весь оригинал.'
    refs=link('Первоисточник: '+item['source'],item.get('publisherUrl') or item['url'])+''.join(link(r['label'],r['url']) for r in item.get('references',[]))
    return f'''<article class="news-fallback" id="story-{H(item['id'])}"><div class="reader-article"><header class="reader-head"><p class="portal-eyebrow">{review_label(reviewed_at(item)) or ('ТОНКО / Разбор' if sections else 'ТОНКО / Лента')}</p><p class="news-meta"><span>{H(item['source'])}</span>{publication_markup(item.get('publishedAt'))}<span>{length}</span></p><h2>{H(item.get('displayTitle') or item['title'])}</h2><p class="reader-excerpt">{H(brief)}</p></header><div class="news-story-layout">{visual}<div class="reader-copy">{body}{films_markup(item)}{reading_tip(item)}<footer class="reader-credits"><p class="reader-credit">{H(credit)}</p>{refs}</footer></div></div><a class="news-return" href="index.html#fashion-news">← Вернуться к ленте</a></div></article>'''
