"""Bounded fallback for channels with an unavailable YouTube Atom feed.

Read the public uploads list and the Schema.org tags on public video pages.
Never execute scripts or fetch a media stream. Every candidate must still
pass the same channel allowlist, topic filter and official oEmbed checks.
"""
from html.parser import HTMLParser
import json
import re

BASE = "https://www.youtube.com/"
HANDLE = re.compile(r"https://www\.youtube\.com/@[a-zA-Z0-9._-]{1,60}/videos")
VIDEO = re.compile(r"[a-zA-Z0-9_-]{11}")


def validate_listing(source):
    listing = source.get("uploadsPage")
    if not listing:
        return
    if (source.get("kind") != "youtube-atom" or not isinstance(listing, str)
            or not HANDLE.fullmatch(listing)
            or listing.removesuffix("/videos").casefold() not in {
                a.casefold() for a in source.get("authorUrls", [])}):
        raise ValueError("Expected the verified author's public videos page")


class PublicVideo(HTMLParser):
    """No player state, application logic, cookies or private data."""
    def __init__(self, raw):
        super().__init__()
        if len(raw) > 4_000_000:
            raise ValueError("Oversize video page")
        self.values = {}
        self.links = set()
        self.feed(raw.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        prop = fields.get("itemprop")
        if tag == "meta" and prop in ("name", "description", "datePublished"):
            self.values.setdefault(prop, fields.get("content", ""))
        if tag == "link":
            href = fields.get("href", "")
            if fields.get("rel") == "canonical":
                self.values["canonical"] = href
            if prop == "embedUrl":
                self.values["embed"] = href
            if prop == "url":
                self.links.add(href.replace("http://www.youtube.com/", BASE, 1).rstrip("/").casefold())

    def matches(self, code, source):
        return (self.values.get("canonical") == BASE + "watch?v=" + code
                and self.values.get("embed") == BASE + "embed/" + code
                and any(key.casefold() in self.links for key in source["authorUrls"]))


def public_uploads(raw, source):
    """Read only the visible channel's selected Videos tab. No related results."""
    validate_listing(source)
    if len(raw) > 4_000_000:
        raise ValueError("Oversize channel listing")
    page = raw.decode("utf-8")
    marker = re.search(r"\bvar ytInitialData\s*=\s*", page)
    if not marker:
        raise ValueError("Channel uploads unavailable")
    try:
        listing = json.JSONDecoder().raw_decode(page, marker.end())[0]
        if listing["metadata"]["channelMetadataRenderer"]["externalId"] != source["channelId"]:
            raise ValueError("Unrecognized channel")
        tabs = listing["contents"]["twoColumnBrowseResultsRenderer"]["tabs"]
        tab = next(r["tabRenderer"] for r in tabs if r.get("tabRenderer", {}).get("selected"))
        path = tab["endpoint"]["commandMetadata"]["webCommandMetadata"]["url"]
        if (BASE.rstrip("/") + path).casefold() != source["uploadsPage"].casefold():
            raise ValueError("Wrong channel tab")
        items = tab["content"]["richGridRenderer"]["contents"]
        result = {}
        for entry in items[:15]:
            item = entry.get("richItemRenderer", {}).get("content", {})
            card = item.get("lockupViewModel", {})
            if card.get("contentType") == "LOCKUP_CONTENT_TYPE_VIDEO":
                code = card["contentId"]
                title = card["metadata"]["lockupMetadataViewModel"]["title"]["content"]
            elif "videoRenderer" in item:
                video = item["videoRenderer"]
                code = video["videoId"]
                title = "".join(p["text"] for p in video["title"]["runs"])
            else:
                continue
            if VIDEO.fullmatch(code) and title:
                result.setdefault(code, title)
        if not result:
            raise ValueError("No visible uploads")
        return list(result.items())
    except (KeyError, TypeError, AttributeError, StopIteration, RecursionError) as exc:
        raise ValueError("Channel listing unavailable") from exc
