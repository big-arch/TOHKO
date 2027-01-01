"""Build the rotating front of the journal. No fetches, timers or synthetic article dates."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html import escape
from itertools import zip_longest
import json
from pathlib import Path
import re

from PIL import Image

from news_publication import is_ready
from news_render import on_tonko, publication_time

BOOK = Path(__file__).with_name("series") / "home-covers.json"
MOSCOW = timezone(timedelta(hours=3))
START = datetime(2027, 1, 1, 12, tzinfo=MOSCOW)
PERIOD = timedelta(hours=12)
# Only photographs from the local editorial pipeline, never a fallback from another brand.
NEWS_PHOTO = re.compile(r"assets/(?:news|updates)/[a-zA-Z0-9_-]+\.(?:webp|jpg|jpeg)")
NYLO_10D = re.compile(r"(?<!\d)10\s*(?:d|den|denier|ден)\b", re.I)


def published(site, feed, now):
    """A fragment must actually exist on the local full-text page, including without JS."""
    anchors = set(re.findall(r'\bid="story-([\w-]+)"', (site / "news.html").read_text("utf-8")))
    rows = []
    for row in feed["items"]:
        if not row.get("ready") or row.get("id") not in anchors or not is_ready(row.get("article") or {}):
            continue
        if row.get("url") != "news.html#story-" + row["id"] or not row.get("title"):
            continue
        date = publication_time(row.get("publishedAt"))
        review = publication_time(row.get("reviewedAt"))
        if ((row.get("publishedAt") and not date) or (row.get("reviewedAt") and not review)):
            continue
        if (date or review) and all(stamp is None or stamp <= now for stamp in (date, review)):
            rows.append(row)
    return on_tonko(rows)


def art_direction(site, book, published_urls):
    result = []
    for entry in book:
        page, _, anchor = entry["href"].partition("#")
        if page == "news.html":
            if entry["href"] not in published_urls:
                continue
        elif not (site / page).is_file() or (anchor and f'id="{anchor}"' not in (site / page).read_text("utf-8")):
            continue
        base = "assets/covers/" + entry["key"]
        image, small = base + ".jpg", base + "-sm.jpg"
        if not (site / image).is_file():
            continue
        srcset = (f'{small} {entry["smallWidth"]}w, {image} {entry["width"]}w'
                  if (site / small).is_file() else "")
        result.append(dict(entry, image=image, srcset=srcset))
    return result


def opening(summary, title):
    """Use whole sentences only. A short opening often needs its second sentence."""
    lead = ""
    for sentence in re.split(r"(?<=[.!?])\s+(?=[А-ЯЁA-Z«0-9])", " ".join(summary.split())):
        if sentence.strip(".") == title.strip("."):
            continue
        longer = (lead + " " + sentence).strip()
        if len(longer) > 155:
            break
        lead = longer
        if len(lead) >= 68:
            break
    return lead if len(lead) >= 36 else ""


def from_article(site, row, media):
    """The live feed may contain small crops, placeholders or just an external source."""
    title = " ".join(row["title"].split())
    if not re.search("[А-Яа-яЁё]", title) or len(title) > 96 or len(max(title.split(), key=len)) > 22:
        return None
    photo = row.get("image") or {}
    src = photo.get("src") or ""
    lead = opening(row["article"]["summary"], title)
    if (row["article"].get("sourceId") == "nylo" and NYLO_10D.search(title)
            and "колгот" in title.lower() and src == "assets/style/style-nylo-white-shirt.webp"):
        # Use the separately credited outfit only when it is also in the full review.
        shot = media.get("style-nylo-white-shirt")
        if not shot:
            return None
        src, alt = shot["image"], shot["alt"]
        credit, author = shot["source"], shot["author"]
        srcset = shot.get("srcset", "")
        lead = "Как выглядит тонкая пара на ноге, чем отличается посадка и на что обратить внимание перед выбором размера?"
    elif NEWS_PHOTO.fullmatch(src) and photo.get("alt"):
        alt, srcset = photo["alt"], ""
        author, credit = "", ""
    else:
        return None
    try:
        with Image.open(site / src) as picture:
            w, h = picture.size
            if w < 1150 or h < 650 or not .5 <= w / h <= 1.85:
                return None
            picture.verify()
    except (OSError, ValueError, SyntaxError):
        return None
    category = ("Мужчинам" if row.get("men") else "Индустрия" if "business" in row.get("topics", ())
                else "История" if "history" in row.get("topics", ()) else "Журнал")
    return dict(key="article-" + row["id"], href=row["url"], title=title, category=category,
                description=lead, image=src, srcset=srcset, width=w, height=h, alt=alt,
                author=author, credit=credit, focus=50, format="wide" if w >= h else "full",
                stamp=publication_time(row.get("reviewedAt"))
                or publication_time(row.get("publishedAt")))


def reserve_lead(site, feed, media, when=None):
    """Let the latest illustrated review lead the issue instead of repeating it in the news strip."""
    now = when or datetime.now(MOSCOW)
    start = START + ((now - START) // PERIOD) * PERIOD
    for row in published(site, feed, now):
        if (publication_time(row.get("reviewedAt")) or publication_time(row.get("publishedAt"))) < start:
            break
        card = from_article(site, row, media)
        if card:
            return row["id"], card["image"]
    return None, None


def select(site, media, news_html, when=None):
    return next(editions(site, media, news_html, when))[1:]


def editions(site, media, news_html, when=None):
    """Four extra half-days survive delayed builds. All links must be readable right now."""
    now = when or datetime.now(MOSCOW)
    slot = (now - START) // PERIOD
    feed = json.loads((site / "data/live-feed.json").read_text("utf-8"))
    rows = published(site, feed, now)
    book = json.loads(BOOK.read_text("utf-8"))
    features = art_direction(site, book, {r["url"] for r in rows})
    occupied = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', news_html))
    highlighted = set(feed["highlights"]["home"])
    seen = {"news.html#story-" + key for key in highlighted}
    # Keep one story per photograph. Round-robin publishers instead of running
    # through several similar posts from the same studio in consecutive editions.
    by_source = {}
    photos = set(occupied)
    for row in rows:
        if row["id"] in highlighted:
            continue
        story = from_article(site, row, media)
        if story and story["image"] not in photos:
            photos.add(story["image"])
            by_source.setdefault(row["source"], []).append(story)
    recent = [story for group in zip_longest(*by_source.values()) for story in group if story]
    for number in range(slot, slot + 5):
        start = START + PERIOD * number
        yield int(start.timestamp()) * 1000, *lineup(number, features, recent, occupied.copy(), seen.copy())


def lineup(slot, features, recent, occupied, seen):
    newest = sorted(recent, key=lambda x: x["stamp"], reverse=True)

    def take(candidates):
        for card in candidates:
            if card["href"] not in seen and card["image"] not in occupied:
                seen.add(card["href"])
                occupied.add(card["image"])
                return card
        return None

    def rotated(cards, offset=0):
        return (cards[(slot + offset + n) % len(cards)] for n in range(len(cards)))

    # New articles have priority in the half-day they appear. A quiet feed still
    # produces a different lead at the next build, without changing review dates.
    first = take(c for c in newest if c["stamp"] >= START + PERIOD * slot)
    lead = first or take(rotated(features))
    second = take(rotated(features)) if first else take(rotated(recent))
    covers = [lead, second or take(rotated(features, 4)),
              take(rotated(features, 2)), take(rotated(features, 10))]
    covers = [c for c in covers if c]
    if not covers:
        raise ValueError("No readable cover with local photography")
    picks = [take(rotated(features, 6)), take(rotated(recent, 4)),
             take(rotated(features, 12)), take(rotated(recent, 9))]
    return covers, [c for c in picks if c]


def spread(card, index, photo):
    """Only the lead is eager. Non-interactive clients still get the full first article link."""
    tag = "h2" if index else "h1"
    attrs = " hidden" if index else ""
    title = escape(card["title"])
    mode = ""
    if "headline" in card:
        first, last = map(escape, card["headline"])
        title = f"{first} <br><em>{last}</em>"
    else:
        mode = " cover-headline" + (" cover-long" if len(card["title"]) > 54 else "")
    credit = ""
    if card["author"]:
        credit = (f'<figcaption><a href="{escape(card["credit"])}" target="_blank" rel="noopener noreferrer">'
                  f'Фото · {escape(card["author"])} ↗</a></figcaption>')
    intro = f'<p>{escape(card["description"])}</p>' if card["description"] else ""
    href = escape(card["href"])
    name = escape(card["title"])
    image = photo({card["key"]: card}, card["key"], "(max-width:740px) 100vw, 60vw", index == 0)
    return f'''  <div class="issue-spread cover-{card["format"]}{mode}" data-cover="{card["key"]}"{attrs}>
    <figure class="issue-photo" style="--focus:{card["focus"]}%">
      <a class="cover-read" href="{href}" aria-label="Читать статью «{name}»">{image}</a>
      <button class="cover-zoom" type="button" aria-label="Увеличить фотографию" hidden>
        <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="10" cy="10" r="6.8"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>
        </svg>
      </button>{credit}
    </figure>
    <div class="issue-story">
      <p class="issue-kicker">ТОНКО · {escape(card["category"])}</p>
      <{tag}>{title}</{tag}>
      {intro}
      <a class="issue-cta" href="{href}" aria-label="Читать статью «{name}»">Читать статью</a>
    </div>
  </div>'''


def fingerprint(covers, picks):
    return sha256(json.dumps([{k: v for k, v in row.items() if k != "stamp"}
                              for row in covers + picks], sort_keys=True).encode()).hexdigest()[:16]


def revision(site, covers, picks):
    """Use the existing small status poll even if news.json itself has not changed."""
    key = fingerprint(covers, picks)
    status = site / "data/feed-status.json"
    stamp = json.loads(status.read_text("utf-8"))
    stamp["coverRevision"] = key
    status.write_text(json.dumps(stamp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return key
