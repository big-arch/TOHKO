"""Finish the shared magazine shell after the page and navigation builders."""
from html import escape, unescape
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'tights-guide'


PUBLIC = "https://big-arch.github.io/TOHKO/"
# The catalogue, static guides and features must not inherit homepage social previews.
COVERS = {
    "men": "style-better-tailoring", "style": "ss-argyle",
    "history": "show", "business": "falke-first", "brands": "falke-second",
    "journal": "omsa-studio", "news": "golden-lady-studio", "guide": "pm-sheer",
    "lookbook": "campaign-red", "leggings": "wolford-leggings-detail", "catalog": "noq-cocoa",
    "nylon": "swedish-factory", "atlas": "ss-lace", "packaging": "ss-pack", "compare": "dots",
    "brand": "falke-third", "sources": "pack-gabriella-mat", "textures": "cdr-gloss",
}
UTILITY = {"404", "search", "wardrobe", "brand", "suggest", "fetish", "privacy", "terms"}


def sharing_meta(text, page, images):
    title = re.search(r'<title>(.*?)</title>', text, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', text)
    if not title or not desc:
        return text
    old_image = re.search(r'<meta property="og:image" content="([^"]*)"', text)
    selected = images.get(COVERS.get(page.stem))
    if page.stem == "index":
        cover = re.search(r'<a class="cover-read" [^>]*><img src="(assets/[^"]+)" alt="([^"]*)"', text)
        if cover:
            selected = {"image": cover[1], "alt": unescape(cover[2])}
    image = (PUBLIC + selected["image"] if selected else old_image[1] if old_image
             else PUBLIC + "assets/editorial/swedish-rib.jpg")
    if image.startswith("assets/"):
        image = PUBLIC + image
    url = PUBLIC + ("" if page.stem == "index" else page.name)
    feature = page.stem.startswith(("read-", "inspire-", "archive-"))
    attrs = {"type": "article" if feature else "website", "site_name": "ТОНКО", "locale": "ru_RU",
             "title": unescape(title[1]), "description": unescape(desc[1]), "image": unescape(image)}
    if selected and selected.get("alt"):
        attrs["image:alt"] = selected["alt"]
    if page.stem not in UTILITY:
        attrs["url"] = url
    text = re.sub(r'<meta (?:property="og:[^"]+"|name="twitter:card") [^>]*>|<link rel="canonical" [^>]*>', '', text)
    meta = ''.join(f'<meta property="og:{key}" content="{escape(value, quote=True)}">' for key, value in attrs.items())
    if "url" in attrs:
        meta += f'<link rel="canonical" href="{url}">'
    meta += '<meta name="twitter:card" content="summary_large_image">'
    return text.replace('</title>', '</title>' + meta, 1)


def sitemap(site):
    pages = [p for p in sorted(site.glob("*.html")) if p.stem not in UTILITY and not p.stem.startswith("brand-")]
    entries = [f'  <url><loc>{PUBLIC}{"" if p.stem == "index" else p.name}</loc></url>' for p in pages]
    result = '\n'.join(['<?xml version="1.0" encoding="UTF-8"?>',
                        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">', *entries, '</urlset>', ''])
    path = site / 'sitemap.xml'
    if not path.exists() or path.read_text("utf-8") != result:
        path.write_text(result, "utf-8")


def local_type(text):
    text = re.sub(r'<link[^>]+href="https://(?:fonts\.(?:googleapis|gstatic)\.com[^"]*|unpkg\.com/@phosphor-icons/[^"]+)"[^>]*>', '', text)
    return re.sub(r'(?m)^[ \t]+$', '', text)


def mount(site=SITE, *, only_page=None):
    import runway
    guide = runway.load(site)
    media_path = site / "data/editorial-media.json"
    images = {m["id"]: m for m in json.loads(media_path.read_text("utf-8"))} if media_path.exists() else {}
    images.update(json.loads((ROOT / "scripts/series/inspiration-media.json").read_text("utf-8")))
    if guide:
        for name, key in {"style":"satin", "men":"theatre", "leggings":"pair"}.items():
            images[COVERS[name]] = {"image":"assets/runway/"+key+".webp", "alt":runway.ART[key]}
    masthead = (ROOT / 'scripts/series/masthead.html').read_text('utf-8').strip()
    versions = {name: hashlib.sha256((site / name).read_bytes()).hexdigest()[:12]
                for name in ['edition.css', 'edition.js', 'chapters.css', 'portal.js', 'fitting.js', 'fitting.css']}
    if guide:
        for name in ('runway.css', 'runway.js'):
            versions[name] = hashlib.sha256((site / name).read_bytes()).hexdigest()[:12]
    for name in ('tools.js', 'pairs.js'):
        if (site / name).exists():
            versions[name] = hashlib.sha256((site / name).read_bytes()).hexdigest()[:12]
    for page in site.glob('*.html'):
        if only_page is not None and page.name != only_page:
            continue
        old = page.read_text('utf-8')
        if page.stem in {"404", "terms", "privacy"}:
            text = local_type(old)
            text = re.sub(r'<link rel="stylesheet" href="edition\.css[^"]*">', '', text)
            text = text.replace('</head>', f'<link rel="stylesheet" href="edition.css?v={versions["edition.css"]}"></head>', 1)
            if page.stem == "404" and "<base " not in text:
                base = '<script>if(location.pathname.startsWith("/TOHKO/")){const base=document.createElement("base");base.href="/TOHKO/";document.head.append(base)}</script>'
                if base not in text:
                    text = text.replace("<head>", "<head>" + base, 1)
            if old != text:
                page.write_text(text, "utf-8")
            continue
        if page.name == 'fetish.html' or 'class="portal-nav-shell' not in old:
            continue
        header = re.search(r'<header class="portal-header">.*?</header>', old, re.S)
        nav = re.search(r'<nav\b[^>]*class="portal-nav"[^>]*>.*?</nav>', header[0], re.S)
        menu = nav[0]
        if 'href="style.html"' not in menu:
            menu = menu.replace('<a href="catalog.html"', '<a href="style.html">Образы</a><a href="history.html">История</a><a href="catalog.html"', 1)
        bar = masthead.replace('{{nav}}', menu.replace('>Индустрия</a>', '>Бизнес</a>'))
        # Put the assistant in the header when the page has no inline launch point.
        has_help = 'id="tonko-help-slot"' in old[:header.start()] + old[header.end():]
        bar = (bar.replace('    {{assistant}}\n', '') if has_help else
               bar.replace('{{assistant}}', '<span id="tonko-help-slot" title="Спросить ТОНКО"></span>'))
        active = f'href="{page.name}"'
        # Builders can start from the homepage. Mark the current chapter afresh.
        bar = re.sub(r' (?:class="active"|aria-current="(?:page|location)")', '', bar)
        bar = bar.replace(active, active + ' aria-current="page"')
        text = old[:header.start()] + bar + old[header.end():]
        home = page.name == 'index.html'
        text = re.sub(r'<body(?: class="tonko-home")?>', '<body class="tonko-home">' if home else '<body>', text, count=1)
        text = re.sub(r'<!-- edition -->.*?<!-- /edition -->', '', text, flags=re.S)
        styles = ['edition.css'] if home else ['edition.css', 'chapters.css']
        if guide and page.stem in runway.CHAPTERS:
            styles.append('runway.css')
            text = runway.mount(text, page.stem, guide)
        bundle = ''.join(f'<link rel="stylesheet" href="{name}?v={versions[name]}">' for name in styles)
        if home or page.name == 'style.html':
            bundle += f'<script defer src="edition.js?v={versions["edition.js"]}"></script>'
        if guide and page.stem in runway.CHAPTERS and not home:
            bundle += f'<script defer src="runway.js?v={versions["runway.js"]}"></script>'
        text = text.replace('</head>', '<!-- edition -->' + bundle + '<!-- /edition --></head>', 1)
        text = re.sub(r'src="(portal\.js|fitting\.js|tools\.js|pairs\.js)(?:\?v=[^"]+)?"',
                      lambda m: f'src="{m[1]}?v={versions[m[1]]}"', text)
        text = re.sub(r'href="fitting\.css(?:\?v=[^"]+)?"',
                      f'href="fitting.css?v={versions["fitting.css"]}"', text)
        text = local_type(sharing_meta(text, page, images))
        if old != text:
            page.write_text(text, 'utf-8')
    if only_page is None:
        sitemap(site)


if __name__ == '__main__':
    mount()
