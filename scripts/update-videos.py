"""Refresh public videos; preserve the last published catalog on source failures.

No API key or manual editorial queue is required. Run before build-videos.py.
For CI use --deployed so consecutive scheduled deployments retain added videos
and source backoff state. A failure restoring the live snapshot fails the job.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.parse import urlsplit

from video_feed import FetchError, collect, date, https_url, identity, validate_config

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "tights-guide"
DATA = SITE / "data"
PUBLIC = "https://big-arch.github.io/TOHKO/"


def retry_after(value, now):
    """Honor Retry-After seconds and HTTP dates without retaining raw headers."""
    value = value.strip()
    if not value or len(value) > 80:
        return None
    try:
        if re.fullmatch(r"[0-9]+", value):
            target = now + timedelta(seconds=min(int(value), 604800))
        else:
            target = parsedate_to_datetime(value)
            if target.tzinfo is None:
                return None
            target = target.astimezone(timezone.utc)
    except (ValueError, OverflowError, TypeError):
        return None
    return min(target, now + timedelta(days=7)) if target > now else None


class Fetcher:
    """Bounded requests, verified TLS, and redirects restricted to known hosts."""
    def __init__(self, config):
        self.calls = 0
        self.restore_budget = config["maxAutoVideos"]
        self.deadline = time.monotonic() + 8 * 60
        self.hosts = {"www.youtube.com", "i.ytimg.com", "big-arch.github.io"}
        self.curl = shutil.which("curl.exe") or shutil.which("curl")
        if not self.curl:
            raise RuntimeError("curl is required (bundled with Windows / available on the CI runner)")

    def __call__(self, url, limit=4_000_000):
        for _ in range(3):
            if time.monotonic() >= self.deadline:
                raise FetchError()  # Keep the last catalog; retry on a later run.
            if not https_url(url, self.hosts):
                raise ValueError("Fetch URL is outside the HTTPS allowlist")
            self.calls += 1
            # Budget for a retained preview per automatic video, plus the bounded
            # list of channels, metadata lookups and new thumbnails.
            if self.calls > 160 + self.restore_budget:
                raise FetchError()
            try:
                result = subprocess.run([
                    self.curl, "--silent", "--show-error", "--compressed", "--proto", "=https",
                    "--connect-timeout", "8", "--max-time", "22", "--max-filesize", str(limit),
                    "--user-agent", "TONKO-Videos/1.0 (+https://big-arch.github.io/TOHKO/)",
                    "--write-out", "\n%{http_code}\n%{redirect_url}\n%header{retry-after}", url,
                ], capture_output=True, timeout=27)
            except (subprocess.TimeoutExpired, OSError) as error:
                raise FetchError() from error
            parts = result.stdout.rsplit(b"\n", 3)
            if len(parts) != 4:
                raise FetchError()
            body, raw_code, redirect, delay = parts
            code = int(raw_code) if raw_code.isdigit() else 0
            if result.returncode or len(body) > limit:
                raise FetchError(code)
            if code in {301, 302, 303, 307, 308}:
                # Do not follow a redirect until its destination has been checked.
                url = redirect.decode("utf-8", "strict")
                continue
            if not 200 <= code < 300:
                raise FetchError(code, retry_after(delay.decode("ascii", "replace"), datetime.now(timezone.utc)))
            return body
        raise FetchError()


def validate_catalog(videos):
    if not isinstance(videos, list) or len(videos) > 600:
        raise ValueError("Invalid video snapshot")
    seen = set()
    for video in videos:
        if not isinstance(video, dict) or video.get("id") in seen:
            raise ValueError("Invalid or duplicate video in snapshot")
        if video.get("provider", "youtube") != "youtube" or "streamUrl" in video:
            raise ValueError("Unsupported video provider")
        seen.add(video["id"])
        if video.get("addedBy") == "feed":
            parsed = identity(video.get("url", ""))
            if not parsed or parsed[:2] != ("youtube", video["id"]):
                raise ValueError("Invalid automatic video identity")
            if not re.fullmatch(r"assets/videos-new/" + re.escape(video["id"]) + r"\.(?:jpg|png|webp)", video.get("thumbnail", "")):
                raise ValueError("Invalid automatic thumbnail path")
            if not https_url(video.get("thumbnailSource", ""), {"i.ytimg.com"}):
                raise ValueError("Invalid thumbnail CDN")
    return videos


def restore_previous(seed, fetch):
    try:
        deployed = json.loads(fetch(PUBLIC + "data/videos.json"))
        # Migrate older Pages snapshots before restoring thumbnails. No other
        # providers or their direct media files should come back on a rebuild.
        if isinstance(deployed, list):
            deployed = [v for v in deployed if not isinstance(v, dict)
                        or v.get("provider") not in {"native", "vimeo"}]
        validate_catalog(deployed)
    except FetchError as error:
        if error.status == 404:
            return seed, {}
        raise  # Never deploy the repository seed over an unreachable live history.
    try:
        state = json.loads(fetch(PUBLIC + "data/video-feed-state.json"))
        if state.get("version") != 1 or not isinstance(state.get("sources"), list):
            raise ValueError("Invalid deployed video source state")
    except FetchError as error:
        if error.status != 404:
            raise
        state = {}  # First deployment of the updater on an existing video library.
    # Repository-curated records win; retain every deployed automatic record.
    local = {video["id"] for video in seed}
    return seed + [video for video in deployed if video["id"] not in local], state


def image_extension(raw):
    if raw.startswith(b"\xff\xd8\xff") and raw.endswith(b"\xff\xd9"):
        return ".jpg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return ".webp"
    raise ValueError("Expected an image from the official thumbnail CDN")


def official_poster(video, fetch):
    """Prefer the exact HD cover. Keep YouTube's oEmbed poster as fallback."""
    from io import BytesIO
    from PIL import Image
    key = video["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", key):
        raise ValueError("Expected an official video ID")
    url = "https://i.ytimg.com/vi/" + key + "/maxresdefault.jpg"
    default = video["thumbnailSource"]
    if not https_url(default, {"i.ytimg.com"}):
        raise ValueError("Unexpected thumbnail origin")
    for src in dict.fromkeys([url, default]):
        try:
            raw = fetch(src, limit=2_000_000)
        except FetchError as error:
            if src != default and error.status in {404, 410} and not error.retry_at:
                continue
            raise
        try:
            with Image.open(BytesIO(raw)) as picture:
                w, h = picture.size
                if w*h > 12_000_000 or w < (480 if src == default else 1200) or h < 270:
                    continue
                picture.verify()
        except (OSError, Image.DecompressionBombError, SyntaxError, ValueError):
            continue
        video.update(thumbnailSource=src, thumbnailWidth=w, thumbnailHeight=h)
        return raw
    raise ValueError("No usable official preview")


def atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(raw)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deployed", action="store_true", help="Restore live catalog and source backoff before collection")
    parser.add_argument("--force", action="store_true", help="Retry sources immediately; normally honor exponential backoff")
    args = parser.parse_args()
    config = json.loads((DATA / "video-sources.json").read_text("utf-8"))
    validate_config(config)
    previous = validate_catalog(json.loads((DATA / "videos.json").read_text("utf-8")))
    state_path = DATA / "video-feed-state.json"
    state = json.loads(state_path.read_text("utf-8")) if state_path.exists() else {}
    fetch = Fetcher(config)
    if args.deployed:
        previous, state = restore_previous(previous, fetch)
        # Previous CI runs deploy their own preview files. Restore those local
        # assets before building, even when the upstream video source is down.
        for video in previous:
            if video.get("addedBy") != "feed" or (SITE / video["thumbnail"]).is_file():
                continue
            raw = fetch(PUBLIC + video["thumbnail"], limit=8_000_000)
            if image_extension(raw) != Path(video["thumbnail"]).suffix:
                raise ValueError("Deployed preview type mismatch")
            atomic_write(SITE / video["thumbnail"], raw)

    def thumbnail(video):
        raw = official_poster(video, fetch)
        relative = "assets/videos-new/" + video["id"] + image_extension(raw)
        atomic_write(SITE / relative, raw)
        return relative

    now = datetime.now(timezone.utc)
    catalog, result = collect(config, previous, state, fetch, thumbnail, now, args.force)
    validate_catalog(catalog)
    for video in catalog:
        if not (SITE / video["thumbnail"]).is_file():
            raise ValueError("Missing preview; refusing an incomplete catalog")
    if not catalog:
        raise RuntimeError("No usable video snapshot available")
    # Write only after all validation and preview restoration succeed.
    atomic_write(DATA / "videos.json", (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    atomic_write(state_path, (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    recent = 0
    since = now - timedelta(hours=24)
    for source in result["sources"]:
        last_ok = source.get("lastSuccessfulAt")
        if (last_check := date(last_ok, now)) and last_check >= since:
            recent += 1
        reason = (f"; {source.get('error')}; retry={source.get('nextRetryAt')}"
                  if source.get("nextRetryAt") else "")
        print(f"{source['name']}: {source['status']}; candidates={source.get('candidates', 0)}; "
              f"added={source['added']}; rejected={source.get('rejected', 0)}; last_ok={last_ok or 'never'}{reason}")
    print(f"Video feeds: {recent}/{len(result['sources'])} verified in the last 24 hours; "
          f"waiting: {sum(bool(s.get('nextRetryAt')) for s in result['sources'])}")
    print(f"Videos: {len(catalog)}; added: {result['added']}; network requests: {fetch.calls}")


if __name__ == "__main__":
    main()
