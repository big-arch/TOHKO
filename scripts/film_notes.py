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


def check_chapters(chapters, duration):
    """Only accept ordered seconds inside a known length, supplied by the author."""
    minutes, seconds = map(int, duration.split(":"))
    limit = minutes * 60 + seconds
    prior = 0
    if not chapters or not 0 <= seconds < 60:
        raise ValueError("Invalid chapter list or duration")
    for pos, title in chapters:
        if type(pos) is not int or not prior < pos < limit or not isinstance(title, str) or not title.strip():
            raise ValueError("Invalid author chapter")
        prior = pos


def notes_by_id(videos):
    rows = read("film-notes.json")
    groups = {row["slug"] for row in read("choice-stories.json")}
    notes = {}
    linked = set()
    for row in rows:
        key = row["id"]
        if key in notes or key == row["link"] or row["group"] not in groups:
            raise ValueError(f"Invalid video note: {key}")
        for entry in (videos[key], videos[row["link"]]):
            if (entry.get("provider") != "youtube" or entry.get("addedBy") != "curated"
                    or entry["url"] != "https://www.youtube.com/watch?v=" + entry["id"]
                    or entry.get("embedStatus") != "oembed"):
                raise ValueError(f"Expected a verified permanent YouTube video: {key}")
        if "chapters" in row:
            check_chapters(row["chapters"], videos[key]["duration"])
        if "talk" in row:
            talk = videos[row["talk"]]
            if (talk["id"] in linked or videos[key].get("sourceId") != SIRUS
                    or talk.get("sourceId") != SIRUS or talk["kind"] != "Разговор"
                    or videos[key]["kind"] != "Обзор" or talk["addedBy"] != "curated"
                    or talk.get("embedStatus") != "oembed" or talk.get("provider") != "youtube"):
                raise ValueError(f"Invalid companion for {key}")
            linked.add(talk["id"])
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
    discussion = note.get("discussion", False)
    first = "О чём говорят" if discussion else "На что смотреть"
    second = "Вопрос к себе" if discussion else "Попробуйте при примерке"
    chapters = " и главы" if note.get("chapters") else ""
    provenance = (f"Тема разговора{chapters} — из публикации {author}. Вопросы подготовлены ТОНКО."
                  if discussion else f"Сведения о модели{chapters} взяты из публикации {author}. Разбор и советы подготовлены ТОНКО.")
    # A guide note sits next to its own player. The library also has a
    # direct route back to the player after opening a review from the grid.
    transport = '<div class="film-transport"><a href="#video-player" data-film-back>↑ К плееру</a>'
    if note.get("chapters"):
        marks = ''.join(
            f'<button type="button" data-film-seek="{secs}"><span>{secs//60}:{secs%60:02d}</span> {escape(name)}</button>'
            for secs, name in note["chapters"])
        transport += f'<div class="film-chapters" role="group" aria-label="Главы по описанию автора">{marks}</div>'
    transport += '</div>'
    text = f'''<p class="film-nameplate">{escape(note["label"])}</p>
      {"" if compact else transport}<div class="film-notes-body"><div><h4>{first}</h4><p>{escape(note["observation"])}</p></div>
      <div><h4>{second}</h4><p>{escape(note["tryon"])}</p></div></div>
      <p class="film-provenance">{provenance}</p>
      <div class="film-compare">{''.join(extra)}</div>'''
    if compact:
        return f'''<details class="film-notes compact" data-film-note="{key}" hidden>
          <summary>Разбор ТОНКО · {title}</summary>{text}</details>'''
    pair = f' data-film-talk="{note["talk"]}"' if note.get("talk") else ''
    return f'''<article class="film-notes" data-film-note="{key}"{pair} hidden>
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
