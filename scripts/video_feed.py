"""Conservative, keyless discovery from an explicit publisher allowlist.

Use YouTube Atom, selected public channel listings and official oEmbed.
Confirmation of an available embed cannot establish every viewer's access.
Never follow arbitrary feed links, inspect streams or bypass authentication.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zlib import crc32
from html import unescape
from html.parser import HTMLParser
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")

# Running tights are sold with sportswear. Keep hosiery, cycling and
# layering distinct, and never infer an item from a channel footer.
CYCLE = r"\b(?:(?:bik(?:e|er|ing)|cycl(?:e|ing)|compression)[ -]shorts?|(?:short|half)[ -]tights?)\b|велосипедк|велошорт"
LEGS = r"\b(?:[ml]eggings?|legg?ins(?:y|ów)?|jeggings?|(?:running|trail|sports?|training|workout|gym|power|fitness|compression|yoga)[ -]tights?)\b|легг?инс|тайтс|меггинс|\bлосин(?:ы|а|ам|ах|ами)?\b|" + CYCLE
HOSE = r"\b(?:tights?|hosiery|pantyhose|stockings?|rajstop\w*|collants?|strumpfhose\w*|medias[ -]de[ -]nylon|pantys)\b|колгот|чулк"
SUBJECT = re.compile(HOSE + "|" + LEGS, re.I)
REVIEW_SUBJECT = re.compile(SUBJECT.pattern + r"|\b(?:nylons?|fishnets?)\b", re.I)
MEN = re.compile(r"\b(?:mens?|male|guys?|gentlemen|meggings?)\b|мужск|мужчин|для парн", re.I)
SHEEN = re.compile(r"\b(?:gloss\w*|shine|shiny|glowing|sparkle\w*|shimmer\w*|metallic|glitter\w*|lurex|wet[ -]?look|vinyl)\b|блеск|глянц|блест|люрекс|сатинов", re.I)
KIDS = re.compile(r"\b(?:kids?|toddlers?|child(?:ren)?|teens?|junior|baby|schoolgirl)\b|детск|для детей|ребён|подрост|школьниц", re.I)


def shelves(item):
    if item.get("addedBy") != "feed" and item.get("shelves"):
        return item["shelves"]
    title = item["title"] + " " + item.get("originalTitle", "")
    sport = re.search(LEGS, title, re.I)
    result = []
    if re.search(HOSE + r"|\b(?:nylons?|fishnets?)\b", re.sub(LEGS, "", title, flags=re.I), re.I):
        result.append("tights")
    if sport:
        result.append("leggings")
    if re.search(CYCLE, title, re.I):
        result.append("cycling")
    if MEN.search(title) or item.get("sourceId") == "kapow-youtube":
        result.append("men")
    if SHEEN.search(title):
        result.append("shine")
    return result


REVIEW_CUE = re.compile(r"\b(?:reviews?|try[ -]?on|styl(?:e|ing)|layer(?:ing)?|how to|tips?|tricks?|haul|compar(?:e|ing|ison)|versus|vs|guide|unboxing)\b|обзор|примерк|стилиз|сочетан|наслоен|лайфхак|как (?:выбрать|носить)", re.I)
NUDE_COLOUR = re.compile(r"\bnude(?:[ -](?:tone|colou?red))?[ -]+(?=tights?\b|pantyhose\b|stockings?\b|nylons?\b)", re.I)
EXCLUDED = re.compile(r"\b(?:nude|naked|fetish|onlyfans|porn|nsfw|lingerie|bikini|swimwear)\b|обнаж|эрот|еротич|фетиш|нижнее бель|купальник", re.I)
ADULT_CONTEXT = re.compile(r"\b(?:onlyfans|fansly|fetish|porn|nsfw|erotic|sexy|sensual|seduc\w*|siren)\b|эрот|еротич|фетиш|соблазн", re.I)
ASMR = re.compile(r"\basmr\b|асмр", re.I)
TEXTILE = re.compile(r"\b(?:tights?|hosiery|pantyhose|stockings?|nylons?|fabrics?|textiles?|velvet|silk|satin|knitwear|sewing)\b|колгот|чулк|ткан|текстил|шелк|шёлк|бархат|шить", re.I)
TEXTILE_SOUND = re.compile(r"\b(?:fabrics?|textiles?|sounds?|scratch\w*|rub\w*|rustl\w*|crinkl\w*|fold\w*|unbox\w*|mic|microphone|sewing)\b|ткан|текстил|звук|шорох|шелест|скретч|распаков|шить", re.I)
TOPICS = (
    ("making", r"\b(?:manufactur\w*|production|factory|craftsmanship|recycl\w*|thread|knitting)\b|производств|фабрик|вязани"),
    ("choice", r"\b(?:how to|size|fit|choose|choosing|coverage|denier|thermal|shaping|sheer|opaque|invisible)\b|как (?:выбрать|носить)|размер|плотност"),
    ("reviews", r"\breviews?\b|обзор|сравнен"),
    ("tryon", r"\btry[ -]?on\b|примерк"),
    ("asmr", r"\basmr\b|асмр"),
    ("styling", r"\b(?:styl\w*|outfit\w*|fashion|look\w*|collection)\b|образ|сочетан|стил|коллекц"),
)


class FetchError(OSError):
    def __init__(self, status=0, retry_at=None):
        super().__init__(f"HTTP {status}" if status else "network unavailable")
        self.status = status
        self.retry_at = retry_at


def retry_delay(source_id, failures, code):
    if code == 503:
        # Intermittent feed outages can clear in minutes. Spread retries across
        # scheduled builds, without sleeping or retrying during the same build.
        minutes = min(30 * 2 ** (failures - 1), 240)
        return timedelta(minutes=minutes + crc32(source_id.encode("ascii")) % 30)
    return timedelta(hours=min(2 ** failures, 48))


def pending_retry(old, now):
    retry = date(old.get("nextRetryAt"), now + timedelta(days=8))
    if not retry or old.get("error") != "HTTP 503" or old.get("serverRetryAt"):
        return retry
    # Shorten only the exact old 2–48 h timer in already deployed snapshots.
    started = date(old.get("lastAttemptAt"), now)
    failures = old.get("failures")
    if (started and type(failures) is int and 1 <= failures <= 8
            and retry == started + retry_delay(old["id"], failures, None)):
        return min(retry, started + retry_delay(old["id"], failures, 503))
    return retry


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.embeds, self.suppressed = [], [], 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style"}:
            self.suppressed += 1
        if tag == "iframe" and attrs.get("src"):
            self.embeds.append(attrs["src"])

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.suppressed:
            self.suppressed -= 1

    def handle_data(self, value):
        if not self.suppressed:
            self.parts.append(value)


def plain(value, limit=1000):
    parser = TextParser()
    parser.feed(str(value or ""))
    text = re.sub(r"\s+", " ", unescape(" ".join(parser.parts))).strip()
    if len(text) <= limit:
        return text
    return text[:limit-1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def date(value, now, max_age=None):
    """Require a real, unambiguous timestamp; never substitute the fetch date."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError, AttributeError):
        return None
    if parsed.tzinfo is None or parsed > now + timedelta(minutes=5):
        return None
    if max_age is not None and parsed < now - timedelta(days=max_age):
        return None
    return parsed.astimezone(timezone.utc)


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def https_url(value, hosts):
    try:
        url = urlsplit(value)
        return (url.scheme == "https" and url.hostname in hosts and
                url.port in (None, 443) and not url.username and not url.password)
    except (ValueError, TypeError):
        return False


def identity(url):
    """Canonical provider identity, with exact hosts (never suffix matching)."""
    if not https_url(url, {"www.youtube.com", "youtube.com", "www.youtube-nocookie.com", "youtu.be"}):
        return None
    p = urlsplit(url)
    ident = None
    if p.hostname in {"www.youtube.com", "youtube.com", "www.youtube-nocookie.com", "youtu.be"}:
        if p.hostname == "youtu.be":
            ident = p.path.removeprefix("/")
        elif p.path == "/watch":
            ident = parse_qs(p.query).get("v", [""])[0]
        elif p.path.startswith(("/embed/", "/shorts/")):
            ident = p.path.split("/")[-1]
        if ident and YT_ID.fullmatch(ident):
            return "youtube", ident, "https://www.youtube.com/watch?v=" + ident
    return None


def classify(title, description="", publisher=False, profile="fashion"):
    # Channel descriptions often mention tights on unrelated videos: require the
    # subject in the title. A publisher Atom entry has a specific article body.
    text = title + " " + description
    evidence = text if publisher else title
    # New mixed-format channels opt into a narrower title rule: an identified
    # hosiery item plus an explicit review, try-on or styling/tutorial cue.
    # A channel footer or hashtag-only short is not evidence of a review.
    review_profile = profile == "fashion-review"
    review_title = re.sub(r"(?<!\w)#[\w-]+", " ", title) if review_profile else title
    if review_profile:
        # A series name alone (Nylon Sofa Talk) is not evidence of the topic.
        subject, *talk = re.split(r"\|\s*Nylon Sofa Talk\b", review_title, maxsplit=1, flags=re.I)
        if not (REVIEW_SUBJECT.search(subject) and (talk or REVIEW_CUE.search(subject))):
            return []
    # "Nude stockings" names a colour. Permit only that exact garment context
    # in the reviewed fashion profile; naked/nude people remain excluded.
    exclusion_title = NUDE_COLOUR.sub("beige ", title) if review_profile else title
    if re.search(r"\b(?:black friday|coupon code|cyber monday|flash sale)\b|\d+\s*%\s*(?:off|скидк)|промокод", title, re.I):
        return []
    if KIDS.search(title) or EXCLUDED.search(exclusion_title) or ADULT_CONTEXT.search(text):
        return []
    # Textile ASMR is a separate, opt-in source profile. The subject and the
    # sound/handling cue must be in the video title, never a channel footer.
    # Fashion channels also cannot admit unrelated ASMR on a generic keyword.
    if profile == "textile-asmr" or ASMR.search(title):
        if not (ASMR.search(title) and (TEXTILE.search(title) or re.search(LEGS, title, re.I)) and TEXTILE_SOUND.search(title)):
            return []
        return ["asmr"]
    if not (REVIEW_SUBJECT if review_profile else SUBJECT).search(evidence):
        return []
    topics = [name for name, pattern in TOPICS if re.search(pattern, text, re.I)]
    return topics[:3] or ["choice"]


def validate_config(config):
    if config.get("version") != 1 or not isinstance(config.get("sources"), list):
        raise ValueError("Invalid video source configuration")
    from youtube_listing import validate_listing
    if sum(bool(source.get("uploadsPage")) for source in config["sources"]) > 8:
        raise ValueError("Public channel fallback exceeds its request budget")
    ids, channels = set(), set()
    if not 1 <= len(config["sources"]) <= 60:
        raise ValueError("Invalid number of video sources")
    for source in config["sources"]:
        validate_listing(source)
        if source["id"] in ids or not re.fullmatch(r"[a-z0-9-]+", source["id"]):
            raise ValueError("Duplicate/invalid source ID")
        ids.add(source["id"])
        if source.get("profile", "fashion") not in {"fashion", "fashion-review", "textile-asmr"}:
            raise ValueError("Unsupported source topic profile")
        if source.get("language", "original") not in {"ru", "en", "none", "original"}:
            raise ValueError("Unsupported source language")
        if source["kind"] == "youtube-atom":
            channel = source.get("channelId", "")
            expected = "https://www.youtube.com/feeds/videos.xml?channel_id=" + channel
            if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", channel) or source["url"] != expected:
                raise ValueError("YouTube source must be its verified channel feed")
            if channel in channels:
                raise ValueError("Duplicate YouTube channel")
            channels.add(channel)
        else:
            raise ValueError("Unsupported video source")
        if not source.get("authorUrls") or any(not https_url(u, {"www.youtube.com"}) for u in source["authorUrls"]):
            raise ValueError("Each publisher needs verified platform author URLs")
    for name, low, high in (("maxAutoVideos", 1, 400), ("maxNewPerRun", 1, 20),
                            ("maxCandidatesPerSource", 1, 30), ("maxAgeDays", 1, 730)):
        if type(config.get(name)) is not int or not low <= config[name] <= high:
            raise ValueError("Invalid bound: " + name)
    if type(config.get("maxNewPerSource", 3)) is not int or not 1 <= config.get("maxNewPerSource", 3) <= 12:
        raise ValueError("Invalid bound: maxNewPerSource")


def candidates(raw, source, now, max_age):
    if len(raw) > 4_000_000 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Unsafe or oversized feed")
    root = ET.fromstring(raw)
    if root.tag != "{" + NS["a"] + "}feed":
        raise ValueError("Expected an Atom feed")
    if source["kind"] == "youtube-atom":
        # Public channel feeds currently omit UC in the root, while entry-level
        # IDs keep it. Accept only these two exact forms of the allowed channel.
        root_channel = root.findtext("yt:channelId", "", NS)
        if root_channel not in {source["channelId"], source["channelId"][2:]}:
            raise ValueError("Feed channel does not match the allowlist")
    result, seen = [], set()
    for entry in root.findall("a:entry", NS)[:100]:
        published = date(entry.findtext("a:published", "", NS), now, max_age)
        title = plain(entry.findtext("a:title", "", NS), 200)
        if not published or not title:
            continue
        alternate = next((el.attrib.get("href", "") for el in entry.findall("a:link", NS)
                          if el.attrib.get("rel", "alternate") == "alternate"), "")
        if entry.findtext("yt:channelId", "", NS) != source["channelId"]:
            continue
        description = plain(entry.findtext("m:group/m:description", "", NS), 4000)
        topics = classify(title, description, profile=source.get("profile", "fashion"))
        parsed = identity(alternate)
        if not topics or not parsed or parsed[:2] in seen:
            continue
        provider, video_id, canonical = parsed
        if provider != "youtube" or video_id != entry.findtext("yt:videoId", "", NS):
            continue
        seen.add(parsed[:2])
        result.append(dict(provider=provider, providerId=video_id, url=canonical,
                           title=title, description=description, topics=topics,
                           publishedAt=stamp(published), sourceUrl=alternate))
    return sorted(result, key=lambda c: c["publishedAt"], reverse=True)


class IncompleteListing(ValueError):
    """A valid uploads list contained no usable public metadata for this batch."""


def listing_candidates(fetch, source, now, max_age, existing, status):
    """Check at most two new public videos, independently of unavailable entries."""
    from youtube_listing import public_uploads, PublicVideo
    rows = public_uploads(fetch(source["uploadsPage"]), source)
    profile = source.get("profile", "fashion")
    # A missing description or withdrawn upload should not stall the whole
    # channel. Keep a short rotation of public list positions, with new entries
    # first. Store only numeric scheduling hints, never unverified watch links.
    eligible = [(code, crc32(code.encode("ascii"))) for code, headline in rows
                if code not in existing and classify(plain(headline, 200), profile=profile)]
    seen = status.get("listingVisited", [])
    live = {tag for _, tag in eligible}
    seen = [n for n in seen if type(n) is int and n in live][:15] if isinstance(seen, list) else []
    eligible.sort(key=lambda pair: seen.index(pair[1]) if pair[1] in seen else -1)
    found = []
    missing = 0
    status["listingVisited"] = seen
    for ident, tag in eligible[:2]:
        # Build the canonical URL from a validated ID. Never follow links
        # supplied by an index, a video description or an untrusted page.
        url = "https://www.youtube.com/watch?v=" + ident
        try:
            raw = fetch(url)
        except FetchError as exc:
            # Only the individual upload is gone. Always propagate server
            # pauses, access denials, rate limits and network failures.
            if exc.status not in (404, 410) or exc.retry_at:
                raise
            raw = b""
        if tag in seen:
            seen.remove(tag)
        seen.append(tag)
        page = PublicVideo(raw)
        publication = date(page.values.get("datePublished"), now)
        title = plain(page.values.get("name"), 200)
        if not page.matches(ident, source) or not publication or not title:
            missing += 1
            continue
        intro = plain(page.values.get("description"), 1500)
        topics = classify(title, intro, profile=profile)
        if publication >= now - timedelta(days=max_age) and topics:
            found.append(dict(provider="youtube", providerId=ident, url=url,
                              title=title, description=intro, topics=topics,
                              publishedAt=stamp(publication), sourceUrl=url,
                              dateSource="youtube:datePublished"))
    if missing:
        status["incompleteUploads"] = missing
        if missing == min(len(eligible), 2):
            raise IncompleteListing()
    return sorted(found, key=lambda x: x["publishedAt"], reverse=True)


def oembed_url(candidate):
    if candidate.get("provider") != "youtube":
        raise ValueError("Only YouTube embeds are accepted")
    endpoint = "https://www.youtube.com/oembed"
    return endpoint + "?" + urlencode({"url": candidate["url"], "format": "json", "maxwidth": 960})


def review_copy(title, author):
    """Localize a known title pattern; the advice is not a claimed verdict."""
    display = title
    paired = re.fullmatch(r"([^|]{2,90}?)\s*\|\s*(?:review\s*(?:&|and)\s*try[ -]?on|try[ -]?on\s*(?:&|and)\s*review)(?:\s*\|.*)?", title, re.I)
    if paired:
        model = re.sub(r"\s+(?:tights|pantyhose|stockings)\s*$", "", paired[1].strip(), flags=re.I)
        if model:
            display = model + " · обзор и примерка"
    advice = [
        (r"seamless|бесшов", "Проверьте, заметен ли пояс под гладкой тканью и где он оказывается, когда вы садитесь."),
        (r"back\s*seam|задн\w* шов", "Смотрите на линию над пяткой и в сгибе колена. Оцените её положение до и после нескольких шагов."),
        (r"layer|сло[яй]", "Сравните цвет каждого слоя и их сочетание. Проверьте, не собираются ли два мыска в складки."),
        (r"thermal|winter|fleece|утепл|зимн", "Осмотрите изнанку и проверьте толщину у стопы с той обувью, которую будете носить зимой."),
        (SHEEN, "Сравните цвет рядом с бликом и в тени. Рассмотрите, как меняется ширина светлой полосы при повороте."),
        (r"dots|fishnet|lace|pattern|print|net tights|горош|ажур|сетк|узор", "Оцените, сколько раз повторяется мотив между подолом и обувью и как он растягивается на колене."),
        (r"opaque|матов|плотн", "Сравните просвет на прямой ноге и согнутом колене. Для ровного цвета важны и вязка, и посадка."),
        (r"sheer|transparent|прозрач", "Сверьте оттенок у щиколотки и переход к обуви. При дневном свете тонкую пару легче сравнить с цветом кожи."),
    ]
    tip = next((tip for cue, tip in advice if re.search(cue, title.casefold())),
               "Сопоставьте цвет с обувью, затем оцените посадку на колене и высоту пояса.")
    return display, f"Видео {author}. {tip}"


def verify(candidate, source, raw, now, max_age):
    """Validate embed/author; copy metadata, never execute provider HTML."""
    data = json.loads(raw)
    if data.get("type") != "video" or data.get("author_url", "").rstrip("/").casefold() not in {
        value.rstrip("/").casefold() for value in source["authorUrls"]
    }:
        raise ValueError("oEmbed author is not an allowed publisher")
    parser = TextParser()
    parser.feed(data.get("html", ""))
    expected = (candidate["provider"], candidate["providerId"])
    def official_embed(url):
        parsed = urlsplit(url)
        return (candidate["provider"] == "youtube"
                and parsed.hostname in {"www.youtube.com", "www.youtube-nocookie.com"}
                and parsed.path == "/embed/" + candidate["providerId"])
    if not any(identity(url) and identity(url)[:2] == expected and official_embed(url) for url in parser.embeds):
        raise ValueError("oEmbed has no matching official iframe")
    thumb = data.get("thumbnail_url", "")
    if not https_url(thumb, {"i.ytimg.com"}):
        raise ValueError("Thumbnail is outside the official CDN allowlist")
    title = plain(data.get("title"), 200)
    exclusion_title = NUDE_COLOUR.sub("beige ", title) if source.get("profile") == "fashion-review" else title
    if not title or EXCLUDED.search(exclusion_title):
        raise ValueError("Invalid or excluded video title")
    published = candidate["publishedAt"]
    date_source = candidate.get("dateSource", "youtube:atom.published")
    if not classify(title, candidate["description"], profile=source.get("profile", "fashion")):
        raise ValueError("oEmbed title no longer matches the topic")
    display_title = title
    description = plain(data.get("description") or candidate["description"], 300)
    if candidate["topics"] == ["asmr"]:
        description = f"Звуки и фактура ткани в видео {plain(data.get('author_name'), 100)}. Начните с комфортной громкости."
    elif re.search(LEGS, display_title, re.I):
        focus = "Велосипедки" if re.search(CYCLE, display_title, re.I) else "Легинсы"
        detail = ("Обратите внимание на длину верха и линию обуви." if "styling" in candidate["topics"]
                  else "Сравните высоту пояса, длину и поведение ткани в движении.")
        description = f"{focus} в видео {plain(data.get('author_name'), 100)}. {detail}"
    elif source.get("profile") == "fashion-review":
        # Do not copy channel promotion, shopping URLs or discount codes into
        # the public catalogue. Keep the original title and author's link.
        display_title, description = review_copy(title, plain(data.get('author_name'), 100))
    elif candidate["provider"] == "youtube":
        description = ("Посмотрите, как меняется рисунок на сгибе колена и при другом свете." if "tryon" in candidate["topics"]
                       else "Сравните оттенок колготок с цветом обуви и подола." if "styling" in candidate["topics"]
                       else "Оригинальный выпуск канала " + plain(data.get("author_name"), 100) + ".")
    if not description:
        description = f"Видео {plain(data.get('author_name'), 100)}: {display_title}."
    provider, video_id = expected
    ident = video_id
    result = dict(id=ident, provider=provider, title=display_title, originalTitle=title,
                  description=description, topics=candidate["topics"], language=source.get("language", "original"),
                  kind="Видео канала",
                  author=plain(data.get("author_name"), 100), authorUrl=data["author_url"],
                  url=candidate["url"], thumbnailSource=thumb,
                  thumbnailWidth=int(data.get("thumbnail_width", 480)),
                  thumbnailHeight=int(data.get("thumbnail_height", 360)),
                  publishedAt=published, dateSource=date_source, sourceId=source["id"],
                  sourceUrl=candidate["sourceUrl"], addedBy="feed", discoveredAt=stamp(now),
                  checked=now.date().isoformat(), embedCheckedAt=stamp(now), embedStatus="oembed")
    return result


def dedup_key(item):
    return (re.sub(r"\W+", "", item.get("originalTitle", item.get("title", "")).casefold()),
            re.sub(r"\W+", "", item.get("author", "").casefold()))


def collect(config, previous, state, fetch, store_thumbnail, now, force=False):
    validate_config(config)
    old_states = {s["id"]: s for s in state.get("sources", [])}
    active_sources = {source["id"] for source in config["sources"]}
    # A source removed after editorial review must not return from an older
    # deployed snapshot. Legacy records without a source ID remain compatible.
    output = [video for video in previous if video.get("provider", "youtube") == "youtube"
              and (video.get("addedBy") != "feed" or not video.get("sourceId")
                   or video["sourceId"] in active_sources)]
    existing = {v["id"] for v in output}
    keys = {dedup_key(v) for v in output}
    # Old feed entries can still appear on quiet channels after they age out
    # of the bounded catalogue. Avoid repeatedly fetching the same discarded covers.
    retained = sorted(((v.get("publishedAt", ""), v["id"]) for v in output
                       if v.get("addedBy") == "feed"), reverse=True)[:config["maxAutoVideos"]]

    def fits(instant, ident):
        return len(retained) < config["maxAutoVideos"] or (instant, ident) > retained[-1]
    report, total_added, total_success = [], 0, 0
    queue = []
    active, errors = {}, {}

    def fail(status, error):
        failures = min(int(status.get("failures", 0)) + 1, 8)
        code = getattr(error, "status", None)
        # Missing video metadata must not postpone a fresh Atom check for days.
        partial = isinstance(error, IncompleteListing)
        retry = now + retry_delay(status["id"], failures, 503 if partial else code)
        server_retry = getattr(error, "retry_at", None)
        if server_retry and server_retry > retry:
            retry = server_retry
            status["serverRetryAt"] = stamp(retry)
        status.update(status="error", failures=failures,
                      error="missing public video details" if partial else (
                          "HTTP " + str(code) if code else "feed or metadata unavailable"),
                      nextRetryAt=stamp(retry))

    for source in config["sources"]:
        sid = source["id"]
        old = old_states.get(sid, {})
        status = {**old, "id": sid, "name": source["name"], "url": source["url"]}
        report.append(status)
        retry = pending_retry(old, now)
        if retry and retry > now and not force:
            status.update(status="backoff", nextRetryAt=stamp(retry), added=0, candidates=0, rejected=0)
            continue
        status.pop("serverRetryAt", None)
        status.update(lastAttemptAt=stamp(now), added=0, candidates=0, rejected=0)
        try:
            status.pop("atomError", None)
            status.pop("incompleteUploads", None)
            status.pop("checkedVia", None)
            try:
                found = candidates(fetch(source["url"]), source, now, config["maxAgeDays"])
                status["checkedVia"] = "atom"
                status.pop("listingVisited", None)
            except FetchError as outage:
                # A 429, access denial or explicit Retry-After always ends this
                # channel's attempt. Avoid checking a large uploads page often.
                last = date(old.get("uploadsCheckedAt"), now)
                if (outage.status != 503 or outage.retry_at or not source.get("uploadsPage")
                        or last and now - last < timedelta(minutes=90)):
                    raise
                status["uploadsCheckedAt"] = stamp(now)
                status["atomError"] = "HTTP 503"
                found = listing_candidates(fetch, source, now, config["maxAgeDays"], existing, status)
                status["checkedVia"] = "uploadsPage"
            status["candidates"] = len(found)
            active[sid] = status
            queue.extend((entry, source) for entry in found[:config["maxCandidatesPerSource"]])
        except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as error:
            fail(status, error)

    # Spend the limited verification budget on the newest publications across
    # all feeds. Config order only breaks ties, per-channel limits still apply.
    queue.sort(key=lambda row: row[0]["publishedAt"], reverse=True)
    for candidate, source in queue:
        if total_added >= config["maxNewPerRun"]:
            break
        sid = source["id"]
        status = active[sid]
        if sid in errors or status["added"] >= config.get("maxNewPerSource", 3):
            continue
        ident = candidate["providerId"]
        if ident in existing or not fits(candidate["publishedAt"], ident):
            continue
        try:
            video = verify(candidate, source, fetch(oembed_url(candidate)), now, config["maxAgeDays"])
            if dedup_key(video) in keys or not fits(video["publishedAt"], ident):
                continue
            video["thumbnail"] = store_thumbnail(video)
        except (OSError, ValueError, KeyError, TypeError) as error:
            status["rejected"] += 1
            code = getattr(error, "status", 0)
            if isinstance(error, OSError) and (code in {0, 429} or code >= 500):
                errors[sid] = error
            continue
        output.append(video)
        retained.append((video["publishedAt"], ident))
        retained.sort(reverse=True)
        del retained[config["maxAutoVideos"]:]
        existing.add(video["id"])
        keys.add(dedup_key(video))
        total_added += 1
        status["added"] += 1
    for sid, status in active.items():
        if sid in errors:
            fail(status, errors[sid])
        else:
            status.update(status="ok", failures=0, lastSuccessfulAt=stamp(now), nextRetryAt=None, error=None)
            total_success += 1
    fixed = [v for v in output if v.get("addedBy") != "feed"]
    automatic = sorted((v for v in output if v.get("addedBy") == "feed"),
                       key=lambda v: (v.get("publishedAt", ""), v["id"]), reverse=True)[:config["maxAutoVideos"]]
    catalog = automatic + fixed
    next_state = dict(version=1, checkedAt=stamp(now),
                      lastSuccessfulAt=stamp(now) if total_success else state.get("lastSuccessfulAt"),
                      added=total_added, autoVideos=len(automatic), totalVideos=len(catalog), sources=report)
    return catalog, next_state
