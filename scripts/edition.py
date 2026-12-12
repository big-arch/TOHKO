"""Finish the shared magazine shell after the page and navigation builders."""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'tights-guide'


def mount(site=SITE):
    masthead = (ROOT / 'scripts/series/masthead.html').read_text('utf-8').strip()
    versions = {name: hashlib.sha256((site / name).read_bytes()).hexdigest()[:12]
                for name in ['edition.css', 'edition.js', 'chapters.css', 'portal.js', 'fitting.js', 'fitting.css']}
    for page in site.glob('*.html'):
        old = page.read_text('utf-8')
        if page.name == 'fetish.html' or 'class="portal-nav-shell' not in old:
            continue
        header = re.search(r'<header class="portal-header">.*?</header>', old, re.S)
        nav = re.search(r'<nav\b[^>]*class="portal-nav"[^>]*>.*?</nav>', header[0], re.S)
        bar = masthead.replace('{{nav}}', nav[0])
        active = f'href="{page.name}"'
        # Builders can start from the homepage. Mark the current chapter afresh.
        bar = re.sub(r' (?:class="active"|aria-current="page")', '', bar)
        bar = bar.replace(active, active + ' aria-current="page"')
        text = old[:header.start()] + bar + old[header.end():]
        home = page.name == 'index.html'
        text = re.sub(r'<body(?: class="tonko-home")?>', '<body class="tonko-home">' if home else '<body>', text, count=1)
        text = re.sub(r'<!-- edition -->.*?<!-- /edition -->', '', text, flags=re.S)
        styles = ['edition.css'] if home else ['edition.css', 'chapters.css']
        bundle = ''.join(f'<link rel="stylesheet" href="{name}?v={versions[name]}">' for name in styles)
        if home:
            bundle += f'<script defer src="edition.js?v={versions["edition.js"]}"></script>'
        text = text.replace('</head>', '<!-- edition -->' + bundle + '<!-- /edition --></head>', 1)
        text = re.sub(r'src="(portal\.js|fitting\.js)(?:\?v=[^"]+)?"',
                      lambda m: f'src="{m[1]}?v={versions[m[1]]}"', text)
        text = re.sub(r'href="fitting\.css(?:\?v=[^"]+)?"',
                      f'href="fitting.css?v={versions["fitting.css"]}"', text)
        if old != text:
            page.write_text(text, 'utf-8')


if __name__ == '__main__':
    mount()
