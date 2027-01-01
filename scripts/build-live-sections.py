"""Free, dated source updates beside the existing complete TONKO articles."""
from hashlib import sha256
from html import escape as H
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import home_covers
from news_publication import is_ready
from editorial_topics import TOPICS, topics, eligible, profile_story
from news_render import reader_template, newest_publications, publication_markup, on_tonko, reviewed_at, review_label, companion_photo, companion_markup

SITE = Path(__file__).resolve().parents[1] / 'tights-guide'
MEN = re.compile(r'мужск|мужчин|\bmen\b|\bmens\b|\bmale\b|męsk', re.I)
EXCLUDE = re.compile(r'фетиш|эроти|порно|fetish|erotic|porn|intimacy|crotchless|black (?:week|friday)|cyber monday|скидк|rabat|zniżk', re.I)
LOCAL_IMAGE = re.compile(r'assets/[a-zA-Z0-9/_.-]+')


def prepare(news, publisher, media):
    photos = {p['id']: p for p in media if p.get('origin') == 'feed'}
    extras = [{'id': p['id'], 'title': p['title'], 'url': p['url'], 'source': p['sourceName'],
               'sourceId': p['sourceId'], 'language': p['language'], 'excerpt': p['excerpt'],
               'publishedAt': p['publishedAt'], 'mediaId': p.get('mediaId')} for p in publisher.get('items', [])]
    items, seen, seen_titles = [], set(), set()
    # Keep a full on-site article when its URL also occurs in a fresh feed.
    candidates = sorted(news.get('items', []) + extras, key=lambda p: is_ready(p), reverse=True)
    photo_for_url = {p['source']: p for p in photos.values()}
    for p in candidates:
        # A visible article always has its complete Russian edition on TONKO.
        if not is_ready(p):
            continue
        url = p.get('publisherUrl') or p.get('url', '')
        u = urlsplit(url)
        title = p.get('displayTitle') or p.get('title', '')
        if u.scheme != 'https' or not u.hostname or u.username or u.password or not title or EXCLUDE.search(title):
            continue
        title_key = re.sub(r'\W+', ' ', p.get('title', '').casefold()).strip()
        if url in seen or title_key in seen_titles:
            continue
        seen.add(url)
        seen_titles.add(title_key)
        ready = is_ready(p)
        text = p.get('summary') if ready else p.get('excerpt', '')
        text = ' '.join((text or '').split()[:35 if ready else 18])
        if text:
            text = text.rstrip('.…') + '…'
        image = photo_for_url.get(url)
        if p.get('illustration'):
            photo=p['illustration']
            image={'image':photo['src'],'alt':photo.get('alt',''),'width':photo.get('width',1000),
                   'height':photo.get('height',750),'srcset':''}
        if image and not LOCAL_IMAGE.fullmatch(image['image']):
            image = None
        items.append({'id': p['id'], 'title': title, 'excerpt': text, 'source': p['source'],
                      'via': 'Google News' if u.hostname == 'news.google.com' else None,
                      'publishedAt': p.get('publishedAt'), 'language': p.get('language', 'en'),
                      'ready': ready, 'url': 'news.html#story-' + p['id'] if ready else url,
                      'article': p, 'topics': topics(p), 'reviewedAt': reviewed_at(p),
                      'men': p.get('sourceId') == 'nylo' or bool(MEN.search(title + ' ' + (text or ''))),
                      'image': {'src': image['image'], 'alt': image['alt'], 'width': image['width'], 'height': image['height'], 'srcset': image.get('srcset', '')} if image else None})
        if profile_story(p):
            items[-1]['profile'] = True
        second = companion_photo(p.get('illustration') or {})
        if image and second:
            items[-1]['image']['companion'] = second
    return {'version': 1, 'checkedAt': news.get('lastSuccessfulAt'), 'photoCheckedAt': publisher.get('checkedAt'),
            'sourcesFailed': sum(p.get('status') != 'ok' for p in news.get('sources', [])),
            'items': newest_publications(on_tonko(items)[:180]),
            'photos': sorted(photos.values(), key=lambda p: p.get('publishedAt') or '', reverse=True)}


def render_item(item, show_image=True, show_second=True):
    external = '' if item['ready'] else ' target="_blank" rel="noopener noreferrer"'
    image = item.get('image')
    photo = ''
    if image and show_image:
        responsive = f' srcset="{H(image["srcset"])}" sizes="(max-width:700px) 90vw, 40vw"' if image.get('srcset') else ''
        photo = f'<img src="{H(image["src"])}" alt="{H(image["alt"])}" width="{image["width"]}" height="{image["height"]}" loading="lazy" decoding="async"{responsive}>'
        if show_second and (second := companion_markup(image)):
            photo = f'<div class="live-pair">{photo}{second}</div>'
    return (f'<article class="live-item" data-live-item="{H(item["id"])}">{photo}<div class="live-meta">{review_label(item.get("reviewedAt"))}<span>{H(item["source"])}</span>{publication_markup(item["publishedAt"])}</div>'
            f'<h3><a href="{H(item["url"])}"{external}>{H(item["title"])}</a></h3>'
            + (f'<p lang="ru">{H(item["excerpt"])}</p>' if item['excerpt'] else '')
            + f'<a class="live-link" href="{H(item["url"])}"{external}>{"Читать на ТОНКО →" if item["ready"] else "Открыть через Google News ↗" if item.get("via") else "Полный текст у источника ↗"}</a></article>')


def highlights(items, audience, reserved=()):
    """Prefer distinct subjects and pictures within recent editions. Never delete an article."""
    count = 3 if audience == "home" else 4
    candidates = on_tonko(p for p in items if eligible(p, audience))[:24]
    picks, covers, sources = [], set(reserved), set()
    # Place a fresh review even if the homepage already uses its photograph.
    # block() and the browser omit the duplicate image, never the full story.
    if candidates and candidates[0].get('reviewedAt'):
        lead = candidates[0]
        picks.append(lead["id"])
        covers.add((lead.get('image') or {}).get('src'))
        sources.add(lead["source"].casefold())
    for diverse, require_picture in ((True, True), (False, True), (False, False)):
        for item in candidates:
            if item["id"] in picks or (diverse and item["source"].casefold() in sources):
                continue
            src = (item.get("image") or {}).get("src")
            if require_picture and (not src or src in covers):
                continue
            picks.append(item["id"])
            covers.add(src)
            sources.add(item["source"].casefold())
            if len(picks) == count:
                return picks
    return picks


def block(data, audience, title, reserved=()):
    items = [p for p in data['items'] if eligible(p, audience)]
    covers = set(reserved)
    cards = []
    selected = data.get('highlights', {}).get(audience) or highlights(items, audience, reserved)
    by_id = {p['id']: p for p in items}
    for key in selected:
        item = by_id[key]
        image = item['image']
        show_image = bool(image and image['src'] not in covers)
        if show_image:
            covers.add(image['src'])
        companion = (image or {}).get('companion', {}).get('src')
        show_second = bool(show_image and companion and companion not in covers)
        if show_second:
            covers.add(companion)
        cards.append(render_item(item, show_image, show_second))
    intros = {
        'history': 'Как менялись материалы, одежда и привычки. Публикации собраны по теме и доступны целиком на русском.',
        'business': 'Решения марок, производство, упаковка и торговля. Цифры и сроки в каждом материале относятся к его источнику.'
    }
    intro = intros.get(audience, 'Статьи на русском с фотографиями, разбором деталей и ссылками на источники.')
    subjects = ('<button type="button" data-live-filter="history" aria-pressed="false">История</button>'
                '<button type="button" data-live-filter="business" aria-pressed="false">Бизнес</button>') if audience in ('home','journal') else ''
    if audience == 'journal':
        subjects += '<button type="button" data-live-filter="profiles" aria-pressed="false">Герои</button>'
    return (f'<section class="portal-container live-section" data-live-feed="{audience}" id="live-{audience}">'
            f'<p class="portal-eyebrow">Из журналов и блогов марок</p><h2>{H(title)}</h2>'
            f'<p class="live-intro">{intro}</p>'
            '<p class="live-status" role="status"></p><button type="button" class="live-refresh" hidden>Появились обновления. Показать</button>'
            '<div class="live-filters" role="group" aria-label="Подборка публикаций" hidden><button type="button" data-live-filter="picks" aria-pressed="true">Подборка</button><button type="button" data-live-filter="all" aria-pressed="false">По дате источника</button>'
            f'{subjects}<button type="button" data-live-filter="ru" aria-pressed="false">Русские источники</button><button type="button" data-live-filter="translated" aria-pressed="false">Переводы</button></div>'
            '<div class="live-list">' + ''.join(cards) + '</div><button type="button" class="live-more" hidden>Ещё публикации</button>'
            '<noscript><p><a href="news.html">Полные статьи ТОНКО →</a>. Перезагрузите страницу для обновления подборки.</p></noscript></section>')


def reader_seed(data, audience):
    """Keep filters, local URLs and cover stories usable before any network request."""
    feature_ids = set(data["highlights"].get(audience, ()))
    items = []
    if audience != "gallery":
        for row in data["items"]:
            if not eligible(row, audience):
                continue
            items.append(row if row["id"] in feature_ids else
                         {key: value for key, value in row.items() if key != "article"})
    return dict(data, items=items, photos=[], preview=True)


def reserved_photos(main, audience):
    if audience == "home":
        # Regenerated after this feed. Yesterday's selection must not affect today's ordering.
        main = re.sub(r'<section class="issue-cover".*?</section>|<div class="issue-tiles" id="issue-featured".*?(?=<div class="issue-tiles" id="issue-wardrobe")', '', main, flags=re.S)
    return re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', main)


def build():
    news = json.loads((SITE / 'data/news.json').read_text(encoding='utf-8'))
    publisher = json.loads((SITE / 'data/publisher-feed.json').read_text(encoding='utf-8'))
    media = json.loads((SITE / 'data/editorial-media.json').read_text(encoding='utf-8'))
    data = prepare(news, publisher, media)
    data["highlights"] = {"profiles": [i["id"] for i in on_tonko(data["items"]) if i.get("profile")]}
    audiences = {"index.html":"home", "men.html":"men", "journal.html":"journal",
                 "history.html":"history", "business.html":"business"}
    for filename, audience in audiences.items():
        source = (SITE / filename).read_text(encoding="utf-8")
        source = re.sub(r'<!-- live-sections -->.*?<!-- /live-sections -->', '', source, flags=re.S)
        main = source.split('<main', 1)[1].split('</main>', 1)[0]
        reserved = reserved_photos(main, audience)
        pool = data["items"]
        if audience == "home":
            lead_id, photo = home_covers.reserve_lead(SITE, data, {m["id"]: m for m in media})
            if lead_id:
                reserved.append(photo)
                pool = [p for p in pool if p["id"] != lead_id]
        data["highlights"][audience] = highlights(pool, audience, reserved)
    # Refresh dates separately, not hundreds of kilobytes of unchanged editorial text.
    content = json.dumps([data[k] for k in ("items", "photos", "highlights")], ensure_ascii=False)
    data["revision"] = sha256(content.encode()).hexdigest()[:16]
    stamp = {k: data[k] for k in ("revision", "checkedAt", "photoCheckedAt", "sourcesFailed")}
    data["topicRevisions"] = {
        t: sha256(json.dumps([[i for i in data["items"] if eligible(i, t)], data["highlights"][t]],
                             ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
        for t in TOPICS
    }
    stamp["topicRevisions"] = data["topicRevisions"]
    for name, payload in [("live-feed.json", data), ("feed-status.json", stamp)]:
        (SITE / "data" / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gallery = ('<section class="portal-container live-section" id="live-gallery"><p class="portal-eyebrow">Поступления из публикаций брендов</p><h2>Новые фотографии</h2>'
               '<p class="live-intro">Галерея пополняется из выбранных официальных журналов. Дата относится к публикации бренда; источник каждого кадра доступен в просмотрщике.</p>'
               '<p class="live-photo-status"></p><div class="live-photos">' + ''.join(
                   f'<figure><a href="lookbook.html?filter=updates#photo-{p["id"]}"><img src="{H(p["image"])}" alt="{H(p["alt"])}" width="{p["width"]}" height="{p["height"]}" loading="lazy" srcset="{H(p.get("srcset", ""))}" sizes="(max-width:700px) 45vw, 30vw"></a><figcaption>{H(p["author"])} · {publication_markup(p.get("publishedAt"))}</figcaption></figure>' for p in data['photos'][:3])
               + '</div><a class="live-link" href="lookbook.html?filter=updates#photo-collection">Все поступления →</a></section>')
    sections = {'index.html': None,
                'journal.html': block(data, 'journal', 'Новые публикации'),
                'history.html': block(data, 'history', 'История в журнале'),
                'business.html': block(data, 'business', 'Деловая хроника'),
                'men.html': block(data, 'men', 'Новое о мужском гардеробе'), 'lookbook.html': gallery}
    for filename, content in sections.items():
        audience = audiences.get(filename, "gallery")
        seed = json.dumps(reader_seed(data, audience), ensure_ascii=False, separators=(",", ":")).replace('<', '\\u003c')
        path = SITE / filename
        text = path.read_text(encoding='utf-8')
        text = re.sub(r'<!-- live-sections -->.*?<!-- /live-sections -->', '', text, flags=re.S)
        text = re.sub(r'<!-- live-photo-filter -->.*?<!-- /live-photo-filter -->', '', text, flags=re.S)
        text = re.sub(r'<script id="live-seed".*?</script>', '', text, flags=re.S)
        text = re.sub(r'<script src="live-sections\.js[^"]*"[^>]*></script>|<link rel="stylesheet" href="live-sections\.css[^"]*">', '', text)
        if filename == 'index.html':
            anchor = '<details class="news-index">' if '<details class="news-index">' in text else '<div class="news-toolbar">'
            # The chronological view uses the same entries as the illustrated selection.
            slim = {k: news.get(k) for k in ("version", "sources", "lastSuccessfulAt")}
            slim.update(fromLive=True, waiting=max(0, len(news["items"]) - len(data["items"])))
            summary = json.dumps(slim, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            text = re.sub(r'(<script id="news-seed"[^>]*>).*?(</script>)',
                          lambda m: m[1] + summary + m[2], text, flags=re.S)
            # Reserve the homepage's own photography before placing the news feed.
            main = text.split('<main', 1)[1].split('</main>', 1)[0]
            reserved = reserved_photos(main, audience)
            content = block(data, 'home', 'Читайте на ТОНКО', reserved)
            content = content.replace('class="portal-container live-section"', 'class="live-section live-home"')
            if anchor not in text:
                raise ValueError('Fashion feed insertion point missing')
            text = text.replace(anchor, '<!-- live-sections -->' + content + '<!-- /live-sections -->' + anchor, 1)
        else:
            point = text.index('</section>', text.index('<main')) + len('</section>')
            text = text[:point] + '<!-- live-sections -->' + content + '<!-- /live-sections -->' + text[point:]
        if filename == 'journal.html':
            text = text.replace('Журнал ТОНКО · Выпуск 01', 'Журнал ТОНКО').replace('Материалы выпуска', 'Авторские разборы ТОНКО')
        if filename == 'lookbook.html':
            text = re.sub(r'(<button[^>]+data-gallery-filter="all"[^>]*>.*?</button>)',
                          r'\1<!-- live-photo-filter --><button type="button" data-gallery-filter="updates" aria-pressed="false">Новые из публикаций</button><!-- /live-photo-filter -->', text, count=1)
        css = sha256((SITE / 'live-sections.css').read_bytes()).hexdigest()[:12]
        js = sha256((SITE / 'live-sections.js').read_bytes()).hexdigest()[:12]
        text = text.replace('</head>', f'<link rel="stylesheet" href="live-sections.css?v={css}"></head>')
        text = text.replace('</body>', f'<script id="live-seed" type="application/json">{seed}</script><script src="live-sections.js?v={js}" defer></script></body>')
        if filename!='lookbook.html':
            if 'src="publication-dates.js' not in text:
                text=text.replace('</head>','<script src="publication-dates.js?v=20261117-17" defer></script></head>')
            if 'href="news-reader.css' not in text:
                text=text.replace('</head>','<link rel="stylesheet" href="news-reader.css?v=20261117-17"></head>')
            if 'src="news-reader.js' not in text:
                text=text.replace('<script id="live-seed"','<script src="news-reader.js" defer></script><script id="live-seed"')
            text=reader_template(text)
            version=sha256((SITE/'news-reader.js').read_bytes()).hexdigest()[:12]
            text=re.sub(r'news-reader\.js(?:\?v=[^"\s]+)?','news-reader.js?v='+version,text)
        path.write_text(text, encoding='utf-8')
    version = sha256((SITE / 'editorial.js').read_bytes()).hexdigest()[:12]
    for path in SITE.glob('*.html'):
        text = path.read_text(encoding='utf-8')
        text = re.sub(r'(["\'])editorial\.js(?:\?v=[^"\']*)?(["\'])', lambda m: m[1] + 'editorial.js?v=' + version + m[2], text)
        path.write_text(text, encoding='utf-8')
    print(f'Live sections: {len(data["items"])} source records, {sum(p["men"] for p in data["items"])} men, {len(data["photos"])} new photos')


if __name__ == '__main__':
    build()
