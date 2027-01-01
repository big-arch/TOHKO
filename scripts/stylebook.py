"""Editorial homepage, wardrobe stories and links back to the current catalogue."""
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlencode

import home_covers
import periodicals
import underwear

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "scripts/series"
ARROW = '<svg viewBox="0 0 28 16" width="26" height="16" aria-hidden="true"><path d="M1 8h25m-7-7 7 7-7 7" fill="none" stroke="currentColor" stroke-width="1.45"/></svg>'
GROUPS = {"women": "Женские", "men": "Мужские", "duo": "Вдвоём"}
DENSITIES = {
    10: ("Очень тонкие", "Для лёгкого оттенка и открытой обуви. Уточните, где проходит шов мыска и виден ли он за краем туфли.", ("148812", "152391")),
    20: ("Прозрачные", "Для заметного, но лёгкого тона. Смотрите на блеск при боковом свете. У моделей одной плотности он бывает разным.", ("143593", "2437")),
    40: ("Полупрозрачные", "Для более ровного цвета с небольшим просветом. Согните колено и сравните его с голенью, чтобы оценить растяжение.", ("93101", "116884")),
    80: ("Плотные", "Для выразительной линии от подола до обуви. Если ищете тёплую пару, проверьте состав и вязку. По числу DEN тепло не определить.", ("116901", "309188")),
}
# Each feature points to a complete, permanent article or an interactive tool.
SHELVES = [
    ("featured", "Главное", [
        ("calzedonia-glitter", "Стиль", "Как носить колготки с рисунком", "read-patterns.html"),
        ("style-better-sneakers", "Мужчинам", "Шорты, кроссовки и тонкая пара", "style.html?look=sneakers"),
        ("mary", "История моды", "Мэри Куант и оранжевые колготки в сетку", "inspire-quant.html"),
        ("swedish-factory", "Бизнес", "Как рождается пара на фабрике", "business.html#factory-floor"),
    ]),
    ("wardrobe", "Стиль", [
        ("noq-lace", "Женский гардероб", "Белая рубашка и чёрное кружево", "style.html?look=lace"),
        ("adrian-city", "Мужской гардероб", "Ромбы и синий пиджак", "style.html?look=argyle"),
        ("adrian-weekend", "Вдвоём", "Один цвет на двоих", "style.html?look=duet"),
        ("wolford-leggings", "Легинсы", "Посадка в движении", "leggings.html"),
    ]),
    ("archive", "История", [
        ("falke-second", "Семейная фабрика", "Как кровельщик основал FALKE", "inspire-falke.html"),
        ("ad", "Изобретения", "Ночной поезд и пара без подвязок", "inspire-gant.html"),
        ("show", "Архив моды", "Зачем мини-юбке цветные колготки", "inspire-quant.html"),
        ("falke-third", "Хронология", "Девять глав из истории марок", "history.html#brand-archive"),
    ]),
    ("business", "Бизнес", [
        ("sara-blakely", "SPANX", "Белые брюки и десять минут в Далласе", "inspire-spanx.html"),
        ("snag-portrait", "Snag", "Пять дней, которые спасли Snag", "inspire-snag.html"),
        ("falke-people", "FALKE", "Фабрика в четвёртом поколении", "inspire-falke.html"),
        ("pack-nilina", "Производство", "Чьё имя стоит на упаковке", "business.html#private-label"),
    ]),
    ("practice", "Практика", [
        ("wolford-3", "Дневник", "Что осталось после пяти носок", "five-wears.html"),
        ("swedish-lace", "Под лупой", "Как сравнить две фактуры", "guide.html#photo-lab"),
        ("conte-waist", "Посадка", "Как устроены пояс и верх", "read-construction.html"),
        ("cdr-gloss", "Уход", "Как сохранить тонкую пару", "guide.html#care"),
    ]),
]


def read(path):
    return json.loads(path.read_text("utf-8"))


def save(path, text):
    if not path.exists() or path.read_text("utf-8") != text:
        path.write_text(text, "utf-8")


def one(text, pattern, value):
    if len(re.findall(pattern, text, flags=re.S)) != 1:
        raise ValueError(f"Expected one anchor for {pattern}")
    return re.sub(pattern, lambda _: value, text, flags=re.S)


def template(name, **values):
    html = (TEMPLATES / f"{name}.html").read_text("utf-8").strip()
    return re.sub(r"{{([a-z_]+)}}", lambda m: str(values[m[1]]), html)


def photo(media, key, sizes="(max-width:740px) 46vw, 23vw", eager=False):
    img = media[key]
    parts = img.get("srcset", "")
    if "sizes" in img:
        parts = ", ".join(f'assets/inspiration/{key}-{w}.webp {w}w' for w in img["sizes"])
    if not parts and img.get("responsive"):
        parts = ", ".join(f'{i["src"]} {i["width"]}w' for i in img["responsive"])
    responsive = f' srcset="{escape(parts)}" sizes="{sizes}"' if parts else ""
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{escape(img["image"])}" alt="{escape(img["alt"])}" width="{img["width"]}" '
            f'height="{img["height"]}"{responsive} {loading} decoding="async">')


def product_url(item):
    return "catalog.html?" + urlencode({"product": item["id"]})


def catalogue_rows(items, den):
    return [i for i in items if i.get("den") == den and i.get("productKind") == "колготки" and i.get("gender") != "kids"]


def examples(items, den, preferred):
    rows = [i for i in catalogue_rows(items, den) if i.get("thumbnail") and not i.get("imageNeedsReview")
            and i.get("availability") != "out_of_stock" and (i.get("gender") != "men" or i["sku"] in preferred)]
    # Keep curated products while the feed has them. Never attach a stale image to a different model.
    by_sku = {i["sku"]: i for i in rows}
    selected = [by_sku[sku] for sku in preferred if sku in by_sku]
    for item in rows:
        if len(selected) == 2:
            break
        if item not in selected and item["brand"] not in [a["brand"] for a in selected]:
            selected.append(item)
    links = []
    for item in selected:
        title = escape(item["title"])
        links.append(f'<a href="{product_url(item)}"><figure><img src="{escape(item["thumbnail"])}" '
                     f'loading="lazy" decoding="async" alt="" width="{item["width"]}" height="{item["height"]}"></figure>'
                     f'<span>{title} <i aria-hidden="true">↗</i></span></a>')
    return "".join(links) or '<p>Для этой плотности пока нет фотографий.</p>'


def tiles(media, entries):
    return "".join(f'<a href="{escape(url)}" data-image="{src}"><div>{photo(media, src)}</div>'
                   f'<span>{escape(category)}</span><h3>{escape(name)}</h3></a>'
                   for src, category, name, url in entries)


def featured(media, covers, picks):
    used = {c["href"] for c in covers + picks}
    fresh = [("cover-" + p["key"], p["category"], p["title"], p["href"]) for p in picks]
    fallback = next(entries for key, _, entries in SHELVES if key == "featured")
    entries = (fresh + [e for e in reversed(fallback) if e[3] not in used])[:4]
    return tiles({**media, **{"cover-" + p["key"]: p for p in picks}}, entries)


def spreads(covers):
    return "\n".join(home_covers.spread(card, i, photo) for i, card in enumerate(covers))


def front(media, looks, items, covers, picks, revision, queue=()):
    # These fragments are built by the exact same escaping renderers as the static front.
    # Keep the queue inert so neither crawlers nor the preload scanner see five active pages.
    upcoming = [dict(start=start, revision=home_covers.fingerprint(slides, cards),
                     spreads=spreads(slides), tiles=featured(media, slides, cards))
                for start, slides, cards in queue]
    tabs, shelves, densities, results, samples = [], [], [], [], []
    for index, (key, title, entries) in enumerate(SHELVES):
        hidden = " hidden" if index else ""
        tabs.append(f'<button type="button" aria-controls="issue-{key}" aria-pressed="{str(index == 0).lower()}">{title}</button>')
        if key in ('archive', 'business') and 'latest-' + key in media:
            new = media['latest-' + key]
            entries = [('latest-' + key, new['category'], new['title'], new['url']), *entries[:3]]
        content = featured(media, covers, picks) if key == 'featured' else tiles(media, entries)
        shelves.append(f'<div class="issue-tiles" id="issue-{key}"{hidden}>{content}</div>')
    for den, (name, text, preferred) in DENSITIES.items():
        hidden = "" if den == 20 else " hidden"
        densities.append(f'<button type="button" data-den-pick="{den}" aria-controls="choice-{den} pair-{den}" '
                         f'aria-pressed="{str(den == 20).lower()}">{den} DEN</button>')
        href = "catalog.html?" + urlencode({"kind": "колготки", "den": den})
        results.append(f'<div id="choice-{den}"{hidden}><h3>{name} · {den} DEN</h3><p>{text}</p>'
                       f'<a class="issue-cta" href="{escape(href)}">Все модели {den} DEN</a></div>')
        samples.append(f'<div id="pair-{den}"{hidden}>{examples(items, den, preferred)}</div>')
    return template("front", covers=spreads(covers), cover_count=f"{len(covers)+1:02d}",
                    upcoming=json.dumps(upcoming, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
                    cover_revision=revision, look_count=len(looks),
                    patterns=photo(media, "campaign-red", "(max-width:740px) 100vw, 58vw"),
                    arrow=ARROW, tabs="".join(tabs), shelves="".join(shelves), dens="".join(densities),
                    results="".join(results), samples="".join(samples))


def fit_url(look, second=False):
    state = dict(zip(("cut", "shoe", "tone", "print", "den"), look["second" if second else "fit"].split(","), strict=True))
    if second or look["group"] == "men":
        state["model"] = "man"
    return escape("fitting.html?" + urlencode(state))


def look_panel(media, look, items, pos):
    key, slug, group = look["image"], look["slug"], look["group"]
    src = media[key]
    den = int(look["fit"].split(",")[-1])
    rows = catalogue_rows(items, den)
    options = [row for row in rows if row.get("availability") == "in_stock"
               and not row.get("imageNeedsReview") and (row.get("gender") == "men") == (group == "men")]
    preferred = (look["sku"], *DENSITIES[den][2])
    ref = next((row for sku in preferred for row in options if row.get("sku") == sku), None)
    if not ref and group == "men":
        ref = next(iter(options), None)
    params = {"kind": "колготки", "den": den}
    if group == "men" and any(r.get("gender") == "men" for r in rows):
        params["gender"] = "men"
    link = f'<a href="{escape("catalog.html?" + urlencode(params))}">Все {den} DEN {ARROW}</a>'
    if ref:
        link = f'<a href="{product_url(ref)}">{escape(ref["title"])} ↗</a>' + link
    second = f'<a class="issue-cta" href="{fit_url(look, True)}">С шортами</a>' if "second" in look else ""
    swatches = "".join(f'<i style="background:{color}"></i>' for color in look["palette"])
    return template("outfit", slug=slug, key=key, group=group, hidden="hidden" if pos else "",
                    photo=photo(media, key, "(max-width:780px) 100vw, 48vw", not pos),
                    source=escape(src["source"]), credit=escape(src["author"]), swatches=swatches,
                    try_link=fit_url(look), try_label="С юбкой" if second else "В примерочную",
                    second=second, products=link, den=den, **{k: escape(look[k]) for k in ["title","lead","try","change"]})


def lookbook(media, looks, items):
    filters, thumbs, panels = [], [], []
    for group, label in [("all", "Все"), *GROUPS.items()]:
        filters.append(f'<button type="button" data-collection="{group}" aria-pressed="{str(group=="all").lower()}">{label}</button>')
    for pos, look in enumerate(looks):
        slug, group, short = look["slug"], look["group"], escape(look["short"])
        thumbs.append(f'<a href="style.html?look={slug}" data-look="{slug}" data-group="{group}" '
                      f'aria-controls="look-{slug}"{" aria-current=true" if not pos else ""}>'
                      f'<figure>{photo(media,look["image"],"(max-width:740px) 35vw, 15vw")}</figure><span>{short}</span></a>')
        panels.append(look_panel(media, look, items, pos))
    return template("style", filters="".join(filters), thumbs="".join(thumbs),
                    panels="".join(panels), arrow=ARROW, total=f"{len(looks):02}")


def studio(site, media):
    digests = read(site / "data/news-digests.json")
    news = (site / "news.html").read_text("utf-8")
    person, box = "bfd2f03ae301d568", "d4e8e16255104b16"
    for key in (person, box):
        image = digests[key]["illustration"]
        media[key] = dict(image, image=image["src"])

    def notes(key, section):
        return "".join(f'<p>{escape(p)}</p>' for p in digests[key]["sections"][section]["paragraphs"])

    def story(key, title, alternative, href):
        if f'id="story-{key}"' in news:
            return f'<a class="issue-all" href="news.html#story-{key}">{title} {ARROW}</a>'
        return f'<a class="issue-all" href="{href}">{alternative} {ARROW}</a>'

    return template("studio", backstage=photo(media, person), box=photo(media, box),
                    crystals=photo(media, "donmez", "(max-width:780px) 100vw, 54vw"),
                    crystal_source=escape(media["donmez"]["source"]),
                    styling=photo(media, "ss-argyle", "(max-width:780px) 100vw, 54vw"),
                    person_notes=notes(person, 2), box_notes=notes(box, 2),
                    source=escape(media[person]["source"]), pack_source=escape(media[box]["source"]),
                    backstage_url=escape(media[person]["image"]), box_url=escape(media[box]["image"]),
                    person_link=story(person, "Команда и модели съёмки", "Посмотреть галерею", "lookbook.html"),
                    box_link=story(box, "Как менялась упаковка", "Архив упаковок", "packaging.html"), arrow=ARROW)


def make_style_page(journal, content):
    header = re.search(r'<header class="portal-header">.*?</header>', journal, re.S)[0]
    footer = re.search(r'<footer class="portal-footer">.*?</footer>', journal, re.S)[0]
    # Include the same assistant slots as the live page so either build order is stable.
    assistant = {kind: re.search(rf"<!-- tonko-assistant:{kind} -->.*?<!-- /tonko-assistant -->", journal, re.S)
                 for kind in ("style", "script")}
    return f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>С чем носить колготки. Женские и мужские образы — ТОНКО</title>
<meta name="description" content="Сочетания с юбками и шортами, лоферами и кедами. Разборы фотографий, варианты плотности и эскизы для примерки.">
<meta property="og:type" content="website"><meta property="og:title" content="С чем носить колготки — ТОНКО">
<meta property="og:image" content="https://big-arch.github.io/TOHKO/assets/editorial/swedish-rib.jpg">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
<link rel="stylesheet" href="portal.css"><link rel="stylesheet" href="tonko.css"><link rel="stylesheet" href="editorial.css">
{assistant["style"][0] if assistant["style"] else ""}</head>
<body><a class="portal-skip" href="#content">Перейти к содержимому</a>{header}
<main id="content">{content}</main>{footer}
<script src="portal.js" defer></script>{assistant["script"][0] if assistant["script"] else ""}</body></html>'''


def home_edition(text, media, looks, items, site):
    """Use the current feed and video pick. Do not duplicate lists of articles or introductions."""
    def region(key):
        return re.search(fr"<!-- {key} -->.*?<!-- /{key} -->", text, re.S)[0]
    news = region("tonko-news")
    video = region("video-home")
    queue = home_covers.editions(site, media, news)
    _, covers, picks = next(queue)
    intro = front(media, looks, items, covers, picks, home_covers.revision(site, covers, picks), queue)
    report = template("columns", family=photo(media, "falke-first", "(max-width:740px) 100vw, 44vw"), arrow=ARROW)
    destinations = [
        ("noq-cocoa", "Фотогалерея", "lookbook.html"),
        ("ss-pack", "Бренды", "brands.html"),
        ("pack-omsa-attiva", "Архив упаковок", "packaging.html"),
        ("wolford-leggings-detail", "Легинсы", "leggings.html"),
    ]
    links = "".join(f'<a href="{href}"><div>{photo(media,key)}</div><h3>{title} ↗</h3></a>'
                    for key, title, href in destinations)
    body = f'''<main id="content"><link rel="stylesheet" href="fitting.css"><script defer src="fitting.js"></script>
{intro}
{report}
{news}
<!-- experience-home --><section class="portal-section"><div class="portal-container issue-index">
  <div class="issue-shelf-head"><h2>Больше о колготках</h2><a class="issue-all" href="textures.html">Под лупой {ARROW}</a></div>
  <div class="issue-tiles">{links}</div>
</div></section><!-- /experience-home -->
{video}</main>'''
    text = one(text, r'<main\b[^>]*>.*?</main>', body)
    text = one(text, r'<title>.*?</title>', '<title>ТОНКО — журнал о колготках, стиле и моде</title>')
    text = one(text, r'<meta name="description"[^>]*>',
               '<meta name="description" content="С чем носить колготки, как выбрать плотность и найти модель. Женские и мужские образы, история моды, бизнес, каталоги брендов и примерочная ТОНКО.">')
    text = re.sub(r'<meta property="og:title"[^>]*>', '<meta property="og:title" content="ТОНКО — журнал о колготках, стиле и моде">', text)
    return text


def search_index(site, looks, items, media, objects=(), reports=()):
    """Search the same set of public entries after each refresh. No hidden drafts or prices."""
    page = site / "search.html"
    feed = read(site / "data/live-feed.json")
    def thumb(photo):
        sizes = photo.get("responsive") or []
        return photo.get("thumbnail") or (sizes[0]["src"] if sizes else photo["image"])

    data = list(underwear.search_records())
    for row in objects:
        title, _, first, second, *_ = periodicals.caption(row, objects)
        data.append([title, row['culture'] + ' · ' + row['period'] + ' · ' + row['material'],
                     'history.html#met-' + str(row['id']), 'История',
                     f"Музей чулок The Met {row['number']} {first} {second}", row['image']])
    if reports:
        data.append(['Сколько стоит пара', 'Медианная цена колготок по плотности · ' + periodicals.human_date(reports[-1]['date']),
                     'business.html#prices', 'Бизнес', 'Цены в рознице Лоретта стоимость наличие ассортимент модели DEN сравнить',
                     thumb(media['pack-nilina'])])
    for look in looks:
        tag = {"men": "мужские парни", "women": "женские девушки", "duo": "пара вдвоём"}[look["group"]]
        density = look["fit"].rsplit(",", 1)[1]
        data.append([look["title"], look["lead"], "style.html?look=" + look["slug"], "Образы",
                     f'{tag} образы {media[look["image"]]["author"]} {density} DEN {look["try"]} {look["change"]}', thumb(media[look["image"]])])
    if (site / 'data/label-collection.json').is_file():
        labels = {item["id"]:item for item in items}
        for look in read(TEMPLATES / "outfit-guide.json"):
            ident = look["image"]
            item = labels.get(ident)
            image = item["thumbnail"] if item else "assets/runway/"+ident+"-480.webp"
            garment = " ".join({"leggings":"легинсы лосины", "cycling":"велосипедки",
                                "shine":"блеск глянец","tights":"колготки"}[tag] for tag in look["tags"])
            gender = "мужские" if look["sex"]=="men" else "женские"
            data.append([look["title"],look["wear"],"style.html?set="+ident+"#wardrobe","Образы",
                         gender+" "+garment+" "+(item["title"] if item else "ТОНКО"),image])
        data.append(["Легинсы и велосипедки","Зал, дом, улица и сочетания с колготками","leggings.html","Образы",
                     "лосины леггинсы тайтсы шорты одежда для спорта","assets/runway/pair-480.webp"])
        data.append(["Притяжение ткани","О том, почему нас привлекают прикосновение, блеск и звук материала.",
                     "style.html#touch","Журнал","фетиш на колготки психология тактильность фактура шорох нейлон капрон ASMR","assets/runway/pearls-480.webp"])
        data.append(["Как ложится свет","Пять фактур крупным планом. Сравните сатин, люрекс и лак.",
                     "style.html#gleam","Журнал","блеск глянцевые колготки легинсы глянец перелив серебро","assets/runway/satin-480.webp"])
    for row in feed["items"]:
        article = row.get("article", {})
        if not row.get("ready") or not article.get("sections") or not re.fullmatch(r"[\w-]+", row["id"]):
            continue
        detail = " ".join(" ".join([section["heading"], *section["paragraphs"]]) for section in article["sections"])
        data.append([row["title"], row["source"] + " · " + article["summary"],
                     "news.html#story-" + row["id"], "Статьи", detail, (row.get("image") or {}).get("src", "")])
    for item in items:
        if not re.fullmatch(r"[\w-]+", item["id"]):
            continue
        details = [item.get("productKind"), {"men": "Мужские", "women": "Женские", "kids": "Детские",
                   "unisex": "Унисекс"}.get(item.get("gender"))]
        if item.get("den") is not None:
            details.append(str(item["den"]) + " DEN")
        if item.get("sku"):
            details.append("Артикул " + str(item["sku"]))
        if item.get("origin"):
            details.append("Упаковка" if item["origin"] == "archive" else "Коллекция бренда")
            details.extend(c["name"] for c in item.get("categories", []) if c.get("name") in {"Блеск", "Лосины"})
        data.append([item["title"], " · ".join(s for s in details if s), product_url(item),
                     "Каталог", item.get("brand", ""), "" if item.get("imageNeedsReview") else item.get("thumbnail", "")])
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    markup = f"""<main id="content" class="reader-search portal-container">
    <p class="issue-kicker">ТОНКО · Поиск</p><h1>Что вы ищете?</h1>
    <div class="search-box-large"><input id="global-search" type="search" maxlength="120" placeholder="Тема, имя, бренд или артикул" aria-label="Поиск по сайту">
    <select id="search-type" aria-label="Тип результата"><option value="all">Все материалы</option>
    <option>Каталог</option><option>Бельё</option><option>Образы</option><option>Статьи</option><option>Журнал</option>
    <option>Бренд</option><option>Гид</option><option>Бизнес</option><option>Видео</option><option>Фото</option>
    <option>История</option><option>Раздел</option></select></div>
    <div class="reading-suggestions" role="group" aria-label="Частые темы">
      <button type="button">20 DEN</button><button type="button">Мужские образы</button>
      <button type="button">Дарья Иванова</button><button type="button">Истории вдохновения</button>
      <button type="button">Кружевные трусы</button><button type="button">Кристаллы</button><button type="button">Музей чулок</button><button type="button">Бизнес</button>
    </div>
    <p class="search-count" id="search-count" role="status"></p><div class="search-results" id="search-results"></div>
    <button id="search-more" type="button" class="issue-cta" hidden>Показать ещё</button>
    <noscript>Для поиска включите JavaScript или откройте <a href="news.html">архив статей</a>.</noscript>
    <script type="application/json" id="reading-index">{encoded}</script></main>"""
    text = one(page.read_text("utf-8"), r"<main\b[^>]*>.*?</main>", markup)
    save(page, text)


def mount(site):
    media = {item["id"]: item for item in read(site / "data/editorial-media.json")}
    media.update(read(TEMPLATES / "inspiration-media.json"))
    looks = read(TEMPLATES / "looks.json")
    items = read(site / "data/catalog.json")["items"]
    objects, reports = periodicals.mount(site)
    if objects:
        first = objects[0]
        title, alt, *_ = periodicals.caption(first, objects)
        media['latest-archive'] = dict(first, title=title, alt=alt, category='Музей чулок · The Met',
                                       url='history.html#met-' + str(first['id']))
    if reports:
        media['latest-business'] = dict(media['pack-nilina'], title='Сколько стоит пара в рознице',
                                        category='Цены · ' + periodicals.human_date(reports[-1]['date']),
                                        url='business.html#prices')
    from collections_index import combined
    search_index(site, looks, combined(site, {"items": items})["items"], media, objects, reports)
    journal_path = site / "journal.html"
    journal = journal_path.read_text("utf-8")
    journal = re.sub(r'<section class="journal-cover portal-container"><div>.*?</div><figure', '''<section class="journal-cover portal-container"><div>
      <p class="issue-kicker">Журнал ТОНКО</p><h1>Люди, вещи<br><em>и истории</em></h1>
      <p class="editorial-lead">Как рождаются новые модели колготок, чем живут семейные фабрики и что видно под лупой.</p>
      <a class="issue-cta" href="#inspiration">Истории вдохновения</a>
      <a class="issue-all" href="#live-journal">Новые статьи →</a></div><figure''', journal, count=1, flags=re.S)
    journal = journal.replace('<a href="style.html#studio">За кадром</a><a href="textures.html">Под лупой</a>',
                              '<a href="textures.html">Под лупой</a>')
    journal = journal.replace('<a href="#inspiration">Истории вдохновения</a><a href="textures.html">Под лупой</a>',
                              '<a href="#inspiration">Истории вдохновения</a><a href="style.html#studio">За кадром</a>'
                              '<a href="textures.html">Под лупой</a>', 1)
    save(journal_path, journal)
    save(site / "style.html", make_style_page(journal, lookbook(media, looks, items) + studio(site, media)))
    index = site / "index.html"
    save(index, home_edition(index.read_text("utf-8"), media, looks, items, site))
    men = site / "men.html"
    from runway import art
    header = template("male-cover", jacket=art("city", "(max-width:780px) 44vw, 26vw", True),
                      evening=art("theatre", "(max-width:780px) 44vw, 26vw", True), arrow=ARROW)
    text = one(men.read_text("utf-8"), r'<section class="(?:editorial-intro|men-feature) portal-container"[^>]*>.*?</section>', header)
    save(men, text)
