"""Short Russian viewing notes, bound to manually verified YouTube IDs."""
from html import escape
from pathlib import Path
import json

SERIES = Path(__file__).parent / "series"
SIRUS = "sirusly-nylons-youtube"
FEATURED = [SIRUS, "nylon-bea-youtube", "blossom-mayy-youtube",
            "nubia-sweet-youtube", "funhose-studios-youtube", "cute-kr-youtube",
            "pantyhose-studios-youtube", "chic-feminine-youtube"]
BRANDS = {
    "DE76_M8_hfc": ("Wolford Fatal 15", "https://us.wolford.com/en-us/fatal-15-tights-18076.7005.html"),
    "klDYMnu2QV0": ("Wolford Neon 40", "https://us.wolford.com/en-us/neon-40-tights-14978.7005.html"),
    "YjXKI1JOZxg": ("FALKE Seidenglatt 15", "https://www.falke.com/uk_en/p/seidenglatt-15-den-women-tights/40490_5080/"),
    "m_iCRKFT7eU": ("Eterno Super Lucido 10", "https://www.ceciliaderafael.com/en/tights/eterno-super-lucido-10/"),
}


def read(filename):
    return json.loads((SERIES / filename).read_text("utf-8"))


def notes_by_id(videos):
    rows = read("film-notes.json")
    groups = {row["slug"] for row in read("choice-stories.json")}
    notes = {}
    for row in rows:
        key = row["id"]
        if key in notes or key == row["link"] or row["group"] not in groups:
            raise ValueError(f"Invalid video note: {key}")
        for entry in (videos[key], videos[row["link"]]):
            if (entry.get("provider") != "youtube" or entry.get("addedBy") != "curated"
                    or entry["url"] != "https://www.youtube.com/watch?v=" + entry["id"]
                    or entry.get("embedStatus") != "oembed"):
                raise ValueError(f"Expected a verified permanent YouTube video: {key}")
        notes[key] = row
    return notes


def note_markup(note, videos, compact=False):
    key = note["id"]
    other = videos[note["link"]]
    author = escape(videos[key]["author"])
    link = f'''<a href="videos.html?video={other['id']}#video-player">Сравнить · {escape(other["title"])} →</a>'''
    extra = [link, f'''<a href="guide.html?photos={note['group']}#examples">Фотопримеры →</a>''']
    if note.get("catalog"):
        extra.append(f'''<a href="catalog.html?product={note['catalog']}">Пара в каталоге →</a>''')
    if key in BRANDS:
        name, url = BRANDS[key]
        extra.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{escape(name)} у марки ↗</a>')
    title = escape(note["headline"])
    text = f'''<p class="film-nameplate">{escape(note["label"])}</p>
      <div class="film-notes-body"><div><h4>На что смотреть</h4><p>{escape(note["observation"])}</p></div>
      <div><h4>Попробуйте при примерке</h4><p>{escape(note["tryon"])}</p></div></div>
      <p class="film-provenance">Модель и цвет указаны по материалам {author}. Разбор и советы подготовлены ТОНКО.</p>
      <div class="film-compare">{''.join(extra)}</div>'''
    if compact:
        return f'''<details class="film-notes compact" data-film-note="{key}" hidden>
          <summary>Разбор ТОНКО · {title}</summary>{text}</details>'''
    return f'''<article class="film-notes" data-film-note="{key}" hidden>
      <p class="portal-eyebrow">Разбор ТОНКО · {author}</p>
      <h3>{title}</h3>{text}</article>'''


def authors(channels):
    by_id = {c["id"]: c for c in channels}
    links = []
    for key in FEATURED:
        if key in by_id and by_id[key]["count"]:
            name = "Emma S · @SiruslyNylons" if key == SIRUS else by_id[key]["name"]
            links.append(f'''<a href="videos.html?channel={key}" data-featured-channel="{key}">{escape(name)}</a>''')
    if not links:
        return ""
    return ('<nav class="video-authors" aria-label="Каналы с обзорами"><span>Авторы</span>'
            + ''.join(links) + '</nav>')
