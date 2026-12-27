"""Build the journal's hands-on series and the industry dossier for each Pages edition."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "tights-guide"
TEMPLATES = ROOT / "scripts" / "series"
ARCHIVE = json.loads((TEMPLATES / "archive-objects.json").read_text("utf-8"))
MEDIA = {row["id"]: row for row in json.loads((SITE / "data/editorial-media.json").read_text("utf-8"))}
MEDIA.update({row["key"]: row for row in ARCHIVE})


def versioned(filename):
    return filename + "?v=" + sha256((SITE / filename).read_bytes()).hexdigest()[:12]


def photo(key, eager=False):
    item = MEDIA[key]
    path, width, height, alt = (item[name] for name in ("image", "width", "height", "alt"))
    srcset = ", ".join(f'{size["src"]} {size["width"]}w' for size in item["responsive"])
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{path}" srcset="{srcset}" sizes="(max-width: 720px) 100vw, (max-width: 1400px) 50vw, 720px" '
            f'width="{width}" height="{height}" alt="{escape(alt, quote=True)}" {loading} decoding="async">')


def template(name, values):
    source = (TEMPLATES / (name + ".html")).read_text("utf-8")
    return re.sub(r"\{\{([a-z_]+)\}\}", lambda match: values[match[1]], source)


def wear_days():
    days = []
    for number in range(1, 6):
        days.append(f'''<details class="diary-day"{' open' if number == 1 else ''}>
  <summary><span>Носка {number}</span><span class="day-state" id="day-state-{number}">Без записи</span></summary>
  <div class="day-fields">
    <label>Дата носки<input type="date" name="date-{number}" aria-label="Дата носки {number}"></label>
    <label>Обувь<input type="text" name="shoes-{number}" maxlength="100" placeholder="Например, лоферы"></label>
    <label>Стирка после носки<select name="wash-{number}"><option value="">Не отмечено</option><option>Без стирки</option><option>Вручную</option><option>В машине</option></select></label>
    <label class="day-note">Что заметили?<textarea name="note-{number}" maxlength="1000" rows="2" placeholder="Мысок, пятка, пояс, зацепки или посадка"></textarea></label>
  </div></details>''')
    return "\n".join(days)


def wear_uploads():
    cards = []
    for key, label in (("before", "До первой носки"), ("after", "После пятой носки")):
        cards.append(f'''<div class="diary-upload">
  <label for="wear-{key}">{label}</label>
  <img data-preview="{key}" alt="Фото пары — {label.lower()}" hidden>
  <input type="file" id="wear-{key}" data-wear-photo="{key}" accept="image/jpeg,image/png,image/webp">
  <button class="series-quiet" type="button" data-remove-photo="{key}" hidden>Убрать фото</button></div>''')
    return "\n".join(cards)


def clear_block(text, name):
    return re.sub(r"<!-- " + name + r" -->.*?<!-- /" + name + r" -->", "", text, flags=re.S)


def before(text, marker, content):
    if marker not in text:
        raise ValueError("Missing series insertion point: " + marker)
    return text.replace(marker, content + marker, 1)


def block(name, html):
    return f"<!-- {name} -->{html}<!-- /{name} -->"


def assets(text, include_script):
    style = f'<link rel="stylesheet" href="{versioned("journal-series.css")}">'
    text = clear_block(clear_block(text, "journal-series:style"), "journal-series:script")
    style_at = "<!-- tonko-assistant:style -->" if "<!-- tonko-assistant:style -->" in text else "</head>"
    text = before(text, style_at, block("journal-series:style", style))
    if include_script:
        script_at = "<!-- tonko-assistant:script -->" if "<!-- tonko-assistant:script -->" in text else "</body>"
        script = f'<script src="{versioned("journal-series.js")}" defer></script>'
        text = before(text, script_at, block("journal-series:script", script))
    return text


def save(path, text):
    if not path.exists() or path.read_text("utf-8") != text:
        path.write_text(text, encoding="utf-8")


def article(journal, title, description, cover_image, body):
    def element(name):
        return re.search(fr"<{name}\b[^>]*>.*?</{name}>", journal, re.S)[0]

    # Use the published navigation and type system; feed payloads belong only to their own pages.
    shared_links = "".join(link for link in re.findall(r"<link\b[^>]*>", element("head"))
                           if re.search(r'assets/favicon|fonts\.(googleapis|gstatic)|href="(portal|tonko|editorial|experience)\.css', link))
    assistant = {kind: re.search(rf"<!-- tonko-assistant:{kind} -->.*?<!-- /tonko-assistant -->", journal, re.S)
                 for kind in ("style", "script")}
    page_title = escape(title + " — ТОНКО", quote=True)
    header = element("header").replace('aria-current="page"', 'aria-current="location"')
    html = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{page_title}</title><meta name="description" content="{escape(description, quote=True)}">
<meta property="og:title" content="{page_title}"><meta property="og:image" content="https://big-arch.github.io/TOHKO/{cover_image}">
{shared_links}{assistant["style"][0] if assistant["style"] else ""}</head>
<body><a class="portal-skip" href="#content">Перейти к содержимому</a>{header}
<main id="content">{body}</main>{element("footer")}
<script src="portal.js" defer></script>{assistant["script"][0] if assistant["script"] else ""}</body></html>'''
    return assets(html, True)


def archive_article(journal, item):
    values = {key: escape(item[key]) for key in ("key", "title", "lead", "article_title", "credit")}
    values.update({
        "archive_original": item["image"],
        "archive_photo": photo(item["key"], True),
        "facts": "".join(f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in item["facts"]),
        "paragraphs": "\n".join(f"<p>{escape(p)}</p>" for p in item["paragraphs"]),
        "whole_caption": escape(item["views"][0][2]),
        "buttons": "\n".join(f'<button type="button" data-archive-view="{key}" data-caption="{escape(caption, quote=True)}" '
                             f'aria-pressed="{str(key == "whole").lower()}">{escape(label)}</button>'
                             for key, label, caption in item["views"]),
        "sources": " ".join(f'<a href="{escape(url, quote=True)}">{escape(label)} ↗</a>' for label, url in item["sources"]),
        "other_objects": " ".join(f'<a href="{other["slug"]}.html">Из архива. {escape(other["title"])} →</a>'
                                  for other in ARCHIVE if other["key"] != item["key"])
    })
    title = "Одна вещь из архива. " + item["title"]
    return article(journal, title, item["lead"], item["image"], template("one-from-the-archive", values))


def inspiration_data():
    stories = json.loads((TEMPLATES / "inspiration.json").read_text("utf-8"))
    for key, story in stories.items():
        story.update(json.loads((TEMPLATES / f"inspire-{key}.json").read_text("utf-8")))
        words = len(story["lead"].split()) + sum(len(p.split()) for _, ps in story["chapters"] for p in ps)
        story.update(url=f"inspire-{key}.html", minutes=str((words + 159) // 160))
    return stories


STORIES = inspiration_data()
for key, meta in json.loads((TEMPLATES / "inspiration-media.json").read_text("utf-8")).items():
    if "sizes" in meta:
        meta["responsive"] = [{"src": f"assets/inspiration/{key}-{w}.webp", "width": w} for w in meta["sizes"]]
    else:
        meta["responsive"] = [{"src": meta["image"], "width": meta["width"]}]
    MEDIA[key] = meta


def photo_credit(key):
    meta = MEDIA[key]
    link = f'<a href="{escape(meta["source"])}" target="_blank" rel="noopener">{escape(meta["author"])} ↗</a>'
    if isinstance(meta.get("license"), list):
        label, url = meta["license"]
        link += f' · <a href="{escape(url)}" target="_blank" rel="license noopener">{escape(label)}</a>'
    return link


def story_photo(key, caption, eager):
    label = escape(MEDIA[key]["alt"])
    return f'''<figure class="inspire-photo" data-image="{key}">
      <a href="{MEDIA[key]['image']}" aria-label="Открыть оригинал. {label}" target="_blank" rel="noopener">
        {photo(key, eager)}<span>Оригинал ↗</span>
      </a>
      <figcaption>{escape(caption)} {photo_credit(key)}</figcaption>
    </figure>'''


def inspiration_shelf():
    feed_path = SITE / 'data/live-feed.json'
    data = json.loads(feed_path.read_text('utf8')) if feed_path.is_file() else {}
    ids = data.get('highlights', {}).get('profiles', [])
    lead = next((i for i in data.get('items', []) if ids and i['id'] == ids[0] and i.get('profile')), None)
    address = 'news.html#story-' + lead['id'] if lead else 'news.html'
    latest = escape(lead['title']) if lead else ''
    feature = f'''<div class="inspire-news" data-profile-shelf{"" if lead else " hidden"}>
      <a data-profile-lead href="{escape(address)}"><span>История из журнала</span><strong>{latest}</strong></a>
      <a data-profile-more href="#live-journal" hidden>Все герои журнала ↓</a></div>'''
    links = []
    for story in STORIES.values():
        links.append(f'''<a id="{story['url'].removesuffix('.html')}" href="{story['url']}"><div>{photo(story["portrait"])}</div>
          <p>{escape(story["era"])}</p><h3>{escape(story["title"])}</h3>
          <span>{escape(story["name"])} · {story["minutes"]} мин →</span></a>''')
    return f'''<section class="portal-container inspire-shelf" id="inspiration" aria-labelledby="inspire-title">
      <h2 id="inspire-title">Истории <em>вдохновения</em></h2>
      {feature}<div class="inspire-list">{"".join(links)}</div></section>'''


def inspiration_cover(keys, category, jump, jump_title):
    buttons, pages, alternatives = [], [], []
    for n, key in enumerate(keys):
        story = STORIES[key]
        src, url, name = story["cover"], story["url"], escape(story["name"])
        title, teaser = escape(story["title"]), escape(story["teaser"])
        label = f'<span>{escape(story["coverLabel"])}</span>' if story.get("coverLabel") else ""
        mobile_portrait = ""
        if key == "quant":
            # Two upright archive frames fit the horizontal phone cover without cropping the skirt.
            portrait = photo(story["portrait"]).replace('loading="lazy"', 'loading="lazy" class="inspire-diptych"')
            mobile_portrait = portrait + '<span class="inspire-diptych">Мэри Куант, 1966</span>'
        buttons.append(f'<button type="button" aria-pressed="{str(n == 0).lower()}" aria-controls="feature-{key}">{name}</button>')
        pages.append(f'''<article id="feature-{key}" class="inspire-panel" {'hidden' if n else ''}>
          <div class="inspire-blurb"><p class="inspire-era">{escape(story['era'])}</p>
            <h2>{title}</h2><p>{teaser}</p>
            <a class="inspire-read" href="{url}">Читать историю <span>· {story["minutes"]} мин</span> →</a>
          </div>
          <figure class="inspire-visual" data-image="{src}">
            <a href="{url}" tabindex="-1" aria-hidden="true">{mobile_portrait}{photo(src, n == 0)}{label}</a>
            <figcaption>{photo_credit(src)}</figcaption>
          </figure>
        </article>''')
        alternatives.append(f'<a href="{url}">{title} →</a>')
    return f'''<section class="portal-container inspire-cover" id="inspiration">
      <div class="inspire-heading"><p class="portal-eyebrow">{category} · ТОНКО</p>
        <h1>Истории <em>вдохновения</em></h1>
        <div class="inspire-pick" role="group" aria-label="Выбрать историю" hidden>{"".join(buttons)}</div>
      </div>
      <div class="inspire-pages" aria-live="polite">{"".join(pages)}</div>
      <div class="inspire-jump"><a href="#{jump}">{jump_title} ↓</a><a href="journal.html#inspiration">Все истории →</a></div>
      <noscript>{" ".join(alternatives[1:])}</noscript>
    </section>'''


def cover_page(page, *args):
    # Both legacy page builders can recreate the old intro before this step.
    intro = r'<section class="(?:editorial-intro portal-container(?: history-intro)?|portal-container inspire-cover)"[^>]*>.*?</section>'
    if len(re.findall(intro, page, re.S)) != 1:
        raise ValueError("Expected one introductory spread")
    return re.sub(intro, lambda _: inspiration_cover(*args), page, count=1, flags=re.S)


def inspiration_article(journal, key, following):
    story, other = STORIES[key], STORIES[following]
    contents, chapters = [], []
    for index, (title, paragraphs) in enumerate(story["chapters"]):
        anchor = "section-" + ("one", "two", "three", "four")[index]
        contents.append(f'<a href="#{anchor}">{escape(title)}</a>')
        body = "".join(f'<p>{escape(p)}</p>' for p in paragraphs)
        chapters.append(f'<section class="story-section" id="{anchor}" data-reading-section>'
                        f'<p class="section-number">{index+1:02}</p><h2>{escape(title)}</h2>{body}</section>')
        if index == 1 and story.get("inset"):
            chapters.append(story_photo(story["inset"], story["insetCaption"], False))
    sources = "".join(f'<li><a href="{escape(url)}" target="_blank" rel="noopener">{escape(title)} ↗</a></li>'
                      for title, url in story["sources"])
    values = {k: escape(story[k]) for k in ("title", "minutes", "lead", "era", "question", "reveal")}
    parent = "history" if story["topic"] == "История" else "business"
    values.update(published=story.get("published", "2026-12-12"),
                  date_label=escape(story.get("dateLabel", "12 декабря 2026")),
                  key=key, contents="".join(contents), chapters="".join(chapters), sources=sources,
                  cover=story_photo(story["image"], story["caption"], True),
                  back=parent+".html#feature-"+key, back_label=story["topic"]+" · Истории вдохновения",
                  try_label=escape(story["link"][0]), try_link=escape(story["link"][1]),
                  next_link=other["url"], next_title=escape(other["title"]))
    page = article(journal, story["title"], story["teaser"], MEDIA[story["image"]]["image"],
                   template("inspiration", values))
    scripts = (f'<script src="{versioned("data/inspiration.js")}"></script>'
               f'<script src="{versioned("experience.js")}" defer></script>')
    return before(page, '</body>', scripts)


def inspiration_index():
    entries = [{"id": "inspire-"+key, "title": s["title"], "short": s["name"], "theme": s["topic"],
                "description": s["teaser"], "keywords": "Истории вдохновения "+s["tags"], "url": s["url"],
                "thumbnail": MEDIA[s["portrait"]]["responsive"][0]["src"]} for key, s in STORIES.items()]
    # Keep the six rolling editorials and the permanent features in separate source collections.
    save(SITE / "data/inspiration.js", "window.TONKO_JOURNAL = (window.TONKO_JOURNAL || []).concat(" +
         json.dumps(entries, ensure_ascii=False, indent=2) + ");\n")


def index_before(page, script):
    page = clear_block(page, "inspiration-index")
    ref = f'<script src="{versioned("data/inspiration.js")}"></script>'
    return before(page, '<script src="' + script, block("inspiration-index", ref))


def build():
    inspiration_index()
    journal_path = SITE / "journal.html"
    journal = clear_block(journal_path.read_text("utf-8"), "journal-series")
    covers = f'''<section class="portal-container journal-series" id="journal-series" aria-labelledby="series-title">
  <h2 id="series-title">Рубрики журнала</h2>
  <div class="series-cards">
    <a href="five-wears.html"><div class="series-thumb wear-thumb">{photo("wolford-3")}</div><div><h3>После пяти носок</h3><p>Одна пара, пять записей и ваши фотографии до и после.</p><span>Открыть дневник →</span></div></a>
    <div class="archive-card"><a href="one-from-the-archive.html"><div class="series-thumb museum-thumb">{photo("museum")}</div><div><h3>Одна вещь из архива</h3><p>Опытные чулки 1937 года. Разглядываем нейлон, шёлк и шов.</p><span>Рассмотреть пару →</span></div></a><a class="other-issue" href="archive-blue-silk.html">Ещё выпуск · Золото на синем шёлке →</a></div>
  </div></section>'''
    end = journal.index("</section>", journal.index('<section class="journal-cover')) + len("</section>")
    journal = assets(journal[:end] + block("journal-series", covers) + journal[end:], False)
    journal = index_before(journal, "experience.js")
    journal = re.sub(r'(<nav class="experience-nav[^>]*>)<a href="journal\.html">Журнал</a>',
                     r'\1<a href="#inspiration">Истории вдохновения</a>', journal, count=1)
    journal = clear_block(journal, "inspiration-shelf")
    journal = before(journal, "<!-- /journal-series -->", block("inspiration-shelf", inspiration_shelf()))
    save(journal_path, journal)

    search_path = SITE / "search.html"
    search = index_before(search_path.read_text("utf-8"), "tools.js")
    if "<option>Журнал</option>" not in search:
        search = search.replace("<option>Бренд</option>", "<option>Журнал</option><option>Бренд</option>", 1)
    save(search_path, search)
    history_path = SITE / "history.html"
    history = cover_page(history_path.read_text("utf-8"), ("quant", "gant", "donmez"), "История колготок",
                         "brand-archive", "Хронология марок")
    # Align the section navigation on both landing pages below the story.
    history = re.sub(r'<div class="portal-topline">Историческая хроника[^<]*</div>', '', history, count=1)
    history = re.sub(r'(<nav class="experience-nav[^>]*>.*?</nav>)(<section class="portal-container inspire-cover".*?</section>)',
                     r'\2\1', history, count=1, flags=re.S)
    save(history_path, assets(history, True))
    keys = list(STORIES)
    for key, following in zip(keys, keys[1:] + keys[:1]):
        save(SITE / STORIES[key]["url"], inspiration_article(journal, key, following))

    wear = template("five-wears", {"wear_photo": photo("wolford-3", True), "wear_credit": MEDIA["wolford-3"]["source"],
                                   "wear_days": wear_days(), "wear_uploads": wear_uploads()})
    save(SITE / "five-wears.html", article(journal, "После пяти носок", "Дневник одной пары с наблюдениями и фотографиями.",
                                           MEDIA["wolford-3"]["image"], wear))
    for item in ARCHIVE:
        save(SITE / (item["slug"] + ".html"), archive_article(journal, item))

    path = SITE / "business.html"
    business = clear_block(clear_block(path.read_text("utf-8"), "industry-dossier"), "industry-contents")
    links = '<a href="#factory-floor">На фабрике</a><a href="#private-label">Чья марка</a><a href="#batch-plan">План партии</a>'
    business = before(business, '<a href="#business-cases">', block("industry-contents", links))
    dossier = template("industry", {"factory_photo": photo("swedish-factory"), "factory_credit": MEDIA["swedish-factory"]["source"]})
    business = before(business, '<section class="portal-container business-cases"', block("industry-dossier", dossier))
    business = cover_page(business, ("falke", "snag", "spanx"), "Индустрия и бизнес",
                          "business-chain", "Как устроен бизнес")
    save(path, assets(business, True))
    print("Journal series and industry dossier built.")


if __name__ == "__main__":
    build()
