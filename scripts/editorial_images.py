"""Manual Nano Banana 3 editorial drafts. Never called by Pages or catalog jobs."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from PIL import Image, ImageOps

MODEL = "gemini-nano-banana-3"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
PNG = b"\x89PNG\r\n\x1a\n"
MAX_FILE = 20 * 1024**2
MAX_RESPONSE = 32 * 1024**2
MAX_PIXELS = 20_000_000
ROOT = Path(__file__).resolve().parents[1]


def args(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("cover", "background"))
    p.add_argument("--slug", required=True)
    p.add_argument("--out", required=True, type=Path, help="Private folder outside every git checkout.")
    p.add_argument("--brief", default="")
    p.add_argument("--source", type=Path, help="Own or authorized photo, kept on this machine.")
    p.add_argument("--protect-mask", type=Path, help="PNG grayscale mask; white pixels protected.")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--provider-file", type=Path, help="Import Nano Banana 3 output, e.g. from Runway.")
    modes.add_argument("--allow-paid", action="store_true", help="Consent to one API request on this run.")
    return p.parse_args(argv)


def output_root(path):
    p = path.expanduser().resolve()
    if (ROOT / "tights-guide").is_dir() and (ROOT == p or ROOT in p.parents):
        raise ValueError("Черновики должны быть вне репозитория и публичной папки.")
    if any(((parent / ".git").is_file() or (parent / ".git" / "HEAD").is_file()) for parent in (p, *p.parents)):
        raise ValueError("Укажи папку вне репозитория Git.")
    return p


def checked_image(raw):
    if not (0 < len(raw) <= MAX_FILE):
        raise ValueError("Размер изображения должен быть не больше 20 МиБ.")
    with Image.open(io.BytesIO(raw)) as im:
        if im.width * im.height > MAX_PIXELS or im.format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError("Нужен PNG, JPEG или WebP до 20 мегапикселей.")
        if getattr(im, "is_animated", False):
            raise ValueError("Нужен один кадр, не анимация.")
        return ImageOps.exif_transpose(im).copy()


def read(path):
    with path.open("rb") as f:
        return checked_image(f.read(MAX_FILE + 1))


def inputs(photo, mask):
    original = read(photo).convert("RGB")
    protection = read(mask)
    if mask.suffix.lower() != ".png" or protection.mode != "L" or protection.size != original.size:
        raise ValueError("Маска должна быть 8-битным серым PNG в размере исходника.")
    histogram = protection.histogram()
    if not (histogram[0] and histogram[255]) or sum(histogram[1:255]):
        raise ValueError("Нужна проверенная бинарная маска: белым товар, чёрным фон.")
    return original, protection


def composite(photo, mask, background):
    original, protection = inputs(photo, mask)
    backdrop = ImageOps.fit(background.convert("RGB"), original.size)
    return Image.composite(original, backdrop, protection)


def request_body(prompt):
    return {"model": MODEL, "store": False, "input": [{"type": "text", "text": prompt}],
            "response_format": {"type": "image", "mime_type": "image/png",
                                "aspect_ratio": "1:1", "image_size": "2K"}}


def response_image(result):
    if result.get("status") not in (None, "completed"):
        raise ValueError("Провайдер не вернул завершённую генерацию.")
    parts = [part["data"] for step in result.get("steps", []) if step.get("type") == "model_output"
             for part in step.get("content", []) if part.get("type") == "image"
             and part.get("mime_type") == "image/png" and isinstance(part.get("data"), str)]
    if len(parts) != 1:
        raise ValueError("Провайдер должен вернуть ровно один PNG.")
    raw = base64.b64decode(parts[0], validate=True)
    if not raw.startswith(PNG):
        raise ValueError("Ответ не является PNG.")
    return checked_image(raw)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def provider(prompt):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError("Укажи GEMINI_API_KEY в окружении, не в коде и не в чате.")
    req = Request(ENDPOINT, data=json.dumps(request_body(prompt)).encode(), method="POST",
                  headers={"Content-Type": "application/json", "x-goog-api-key": key,
                           "Api-Revision": "2026-05-20"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=180) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except HTTPError as exc:
        raise ValueError(f"Gemini API: HTTP {exc.code}; повтор автоматически не отправлен.") from None
    except (URLError, TimeoutError):
        raise ValueError("Нет подтверждённого ответа Gemini API; автоматического повтора нет.") from None
    if len(raw) > MAX_RESPONSE:
        raise ValueError("Ответ провайдера слишком большой.")
    return response_image(json.loads(raw))


def run(opts):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", opts.slug):
        raise ValueError("Slug: 1–60 латинских букв, цифр и дефисов.")
    target = output_root(opts.out) / (opts.slug + ".draft")
    if target.exists() or target.is_symlink():
        raise FileExistsError("Такой черновик уже есть; выбери новый slug.")
    if opts.mode == "background":
        if not opts.source or not opts.protect_mask:
            raise ValueError("Для фона нужны исходник и проверенная маска товара.")
        inputs(opts.source, opts.protect_mask)
        prompt = ("An empty seamless matte pale grey-blue studio background, flat soft light, "
                  "no person, garment, props, text, branding, or packaging. Editorial backdrop only.")
    else:
        if opts.source or opts.protect_mask:
            raise ValueError("Для редакционной обложки не передавай фотографии товара.")
        if not 3 <= len(opts.brief.strip()) <= 700:
            raise ValueError("Нужен краткий редакционный бриф: 3–700 символов.")
        prompt = ("An illustrative fashion editorial cover, not a photograph of a real product, person, "
                  "or event. No logos, text, factual product claims, or packaging. Brief: " + opts.brief.strip())
    if not opts.provider_file and not opts.allow_paid:
        return json.dumps({"status": "dry_run", "model": MODEL, "mode": opts.mode,
                           "network": False, "publish": False}, ensure_ascii=False)
    image = read(opts.provider_file) if opts.provider_file else provider(prompt)
    if opts.mode == "background":
        image = composite(opts.source, opts.protect_mask, image)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir()  # No overwrite, also prevents races with another writer.
    preview = target / "draft.png"
    image.save(preview, "PNG")
    metadata = {"state": "draft", "publish": False, "model": MODEL, "mode": opts.mode,
                "origin": "imported_output" if opts.provider_file else "gemini_api",
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "review_required": "Check fabric, silhouette, rights, and label as AI illustration.",
                "sha256": hashlib.sha256(preview.read_bytes()).hexdigest()}
    (target / "manifest.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    return str(target)


def main():
    try:
        print(run(args()))
    except (ValueError, OSError) as exc:
        print(f"Черновик не готов: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
