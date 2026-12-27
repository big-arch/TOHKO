"""Idempotent home enhancement; run after editorial/experience/videos builders."""
import html
import json
import re
from pathlib import Path
from datetime import datetime
from hashlib import sha256
from news_editorial import apply_editorial, connect_films
from news_render import reader_template,story,newest_publications,publication_markup,refresh_publication_badges
from news_publication import is_ready,sync_publication

ROOT=Path(__file__).resolve().parents[1]/'tights-guide'
esc=lambda value:html.escape(str(value),quote=True)
news_path=ROOT/'data/news.json'
news=json.loads(news_path.read_text(encoding='utf-8')) if news_path.exists() else {'items':[],'sources':[]}
apply_editorial(news)
videos_path=ROOT/'data/videos.json'
connect_films(news, json.loads(videos_path.read_text(encoding='utf-8')) if videos_path.is_file() else [])
sync_publication(news)
news_path.write_text(json.dumps(news,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
published=newest_publications(i for i in news.get('items',[]) if is_ready(i))
media={m['id']:m for m in json.loads((ROOT/'data/editorial-media.json').read_text(encoding='utf-8'))}

def card(item):
    via=' · через Google News' if item.get('via') else ''
    return f'''<article class="news-item" data-published-at="{esc(item.get('publishedAt') or '')}"><div class="news-meta"><span>{esc(item['source'])}{via}</span>{publication_markup(item.get('publishedAt'))}<span>{esc(item['language'].upper())}</span></div><h3><a href="news.html#story-{esc(item['id'])}" data-news-id="{esc(item['id'])}" lang="{'ru' if item.get('displayTitle') else esc(item['language'])}">{esc(item.get('displayTitle') or item['title'])}</a></h3><span class="news-read">Читать на ТОНКО →</span></article>'''

stamp=news.get('lastSuccessfulAt')
checked='Проверка источников ещё не завершена.'
if stamp:
    checked='Последняя успешная проверка: '+datetime.fromisoformat(stamp.replace('Z','+00:00')).strftime('%d.%m.%Y %H:%M UTC')+'.'
sources=''.join(f'<li><a href="{esc(s["site"])}" target="_blank" rel="noopener noreferrer">{esc(s["name"])}</a><span>{"Доступен" if s["status"]=="ok" else "Временно недоступен"}</span></li>' for s in news.get('sources',[]))
section=f'''<!-- tonko-news --><section class="portal-container news-section" id="fashion-news" aria-labelledby="news-title">
<div class="news-heading"><div><p class="portal-eyebrow">Из журналов и блогов марок</p><h2 id="news-title">Обзоры и новости</h2></div><a class="issue-all" href="journal.html#live-journal">К статьям →</a></div>
<details class="news-index"><summary>Лента по дате и языку источника</summary>
<p class="news-status" id="news-status" role="status">{esc(checked)}</p>
<div class="news-toolbar"><div class="news-filters" role="group" aria-label="Язык источника"><button type="button" data-news-language="all" aria-pressed="true">Все источники</button><button type="button" data-news-language="ru" aria-pressed="false">Русскоязычные</button><button type="button" data-news-language="en" aria-pressed="false">Англоязычные</button></div><button type="button" id="news-refresh">Проверить ленту ↻</button></div>
<button type="button" id="news-new" hidden>Показать новые публикации</button>
<p class="publication-order">Сначала новые · «Новое» — публикации за последние 7 дней</p>
<div id="news-list" class="news-list">{''.join(card(i) for i in published[:6]) or '<p>Готовых публикаций пока нет. Найденные материалы проходят подготовку.</p>'}</div>
<button type="button" id="news-more" hidden>Ещё публикации ↓</button>
<details class="news-about"><summary>Как обновляется лента и откуда новости</summary><p>Источники проверяются по расписанию каждые 15 минут. Возможны задержки сервиса и самих изданий. Русский обзор открывается на ТОНКО. Под текстом указан источник и, если подобрана иллюстрация, авторство снимка.</p><p>Обновление работает без платных AI-запросов. Русские обзоры готовятся бесплатной локальной моделью. Дата рядом с материалом принадлежит источнику. Время проверки указано отдельно. При сбое доступен предыдущий выпуск.</p><div id="news-queue"><p>Полных статей: {news['queue']['ready']}. Ожидают подготовки: {news['queue']['pending'] + news['queue']['failed']}.</p></div><ul id="news-sources">{sources}</ul></details></details>
<noscript><p>Показан сохранённый выпуск. Для проверки обновлений перезагрузите страницу.</p></noscript></section><!-- /tonko-news -->'''

p=ROOT/'index.html';text=p.read_text(encoding='utf-8')
for marker in ('tonko-news','tonko-looks','tonko-packaging'):
    text=re.sub(r'<!-- '+marker+r' -->.*?<!-- /'+marker+r' -->','',text,flags=re.S)
anchor='<!-- experience-home -->'
if anchor not in text: anchor='<section class="portal-section">'
if anchor not in text: raise SystemExit('Home insertion anchor missing')
text=text.replace(anchor,section+anchor,1)
if 'href="news.css' not in text:text=text.replace('</head>','<link rel="stylesheet" href="news.css?v=20261116-1"></head>')
if 'href="news-reader.css' not in text:text=text.replace('</head>','<link rel="stylesheet" href="news-reader.css?v=20261116-12"></head>')
if 'src="news.js' not in text:text=text.replace('</body>','<script src="news.js?v=20261116-1" defer></script></body>')
text=re.sub(r'<script id="news-seed".*?</script>','',text,flags=re.S)
text=re.sub(r'<script src="news-reader.js[^\"]*"[^>]*></script>','',text)
seed=json.dumps(news,ensure_ascii=False).replace('<','\\u003c')
text=text.replace('<script src="news.js',f'<script id="news-seed" type="application/json">{seed}</script><script src="news-reader.js?v=20261116-12" defer></script><script src="news.js')
text=re.sub(r'(news-reader\.(?:css|js))\?v=[^"\s]+',r'\1?v=20261117-17',text)
text=re.sub(r'(news\.(?:css|js))\?v=[^"\s]+',r'\1?v=20261117-17',text)
news_version=sha256((ROOT/'news.js').read_bytes()).hexdigest()[:12]
text=re.sub(r'news\.js\?v=[^"\s]+','news.js?v='+news_version,text)
text=re.sub(r'<script src="publication-dates\.js[^\"]*"[^>]*></script>','',text)
text=text.replace('</head>','<script src="publication-dates.js?v=20261117-17" defer></script></head>')
p.write_text(reader_template(text),encoding='utf-8')
# A compact index leads to the permanent story fragments. Older browsers still
# receive the complete articles with ordinary HTML links, without client-side data.
seen_images = set()
def indexed_story(item):
    key = esc(item["id"])
    label = esc(item.get("displayTitle") or item["title"])
    source = "bracatuS" if item["source"].casefold() == "bracatus" else item["source"]
    photo = (item.get("illustration") or {}).get("src", "")
    thumb = ""
    if photo.startswith("assets/") and photo not in seen_images:
        seen_images.add(photo)
        thumb = f'<img src="{esc(photo)}" loading="lazy" decoding="async" alt="" width="82" height="86">'
    entry = (f'<a class="reading-entry" href="#story-{key}" id="entry-{key}">'
             f'<span class="entry-label">{publication_markup(item.get("publishedAt"))}<span class="entry-source">{esc(source)}</span></span>'
             f'<span class="entry-title">{label}</span>{thumb}<span class="entry-arrow" aria-hidden="true">↗</span></a>')
    article = story(item).replace('<div class="reader-article">', entry + '<div class="reader-article">', 1)
    return article.replace('href="index.html#fashion-news">← Вернуться к ленте',
                           f'href="#entry-{key}">← Вернуться к списку', 1)

stories = [indexed_story(i) for i in published]
tools = """<div class="reading-tools" role="search" aria-label="Поиск в публикациях" hidden>
<label>Поиск по статьям<input type="search" id="reading-query" placeholder="Например, меринос" autocomplete="off"></label>
<label>Источник<select id="reading-source"><option value="">Все издания</option></select></label>
<div class="reading-match"><output role="status" id="reading-total"></output><button type="button" id="reading-clear">Сбросить</button></div>
</div>"""
intro = ('<main id="content" class="portal-container news-archive">'
         '<nav class="reading-return" aria-label="Навигация по публикациям"><a href="#content">← Все статьи</a><a href="journal.html">Журнал ТОНКО →</a></nav>'
         '<p class="portal-eyebrow">Журнал ТОНКО</p><h1>Архив статей</h1>'
         '<p class="publication-order">Сначала новые публикации. Дата указана по первоисточнику.</p>')
fallback = re.sub(r'<main\b[^>]*>.*?</main>', lambda m: intro + tools + "".join(stories) + "</main>", text, flags=re.S)
fallback = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="Ищите в архиве ТОНКО обзоры колготок и чулок, советы по выбору и истории из мира моды. Все статьи доступны на русском языке.">', fallback, count=1)
fallback=re.sub(r'<script[^>]*(?:news-seed|news-reader\.js|news\.js)[^>]*>.*?</script>','',fallback,flags=re.S)
fallback=re.sub(r'<script[^>]*(?:live-seed|live-sections\.js)[^>]*>.*?</script>|<link[^>]+href="live-sections\.css[^"]*"[^>]*>','',fallback,flags=re.S)
fallback=reader_template(fallback)
fallback=re.sub(r'<title>.*?</title>','<title>Архив статей о колготках и чулках — ТОНКО</title>',fallback)
(ROOT/'news.html').write_text(fallback,encoding='utf-8')
for page in [ROOT/'journal.html',*ROOT.glob('read-*.html')]:
    if page.exists():
        existing=page.read_text(encoding='utf-8')
        updated=refresh_publication_badges(existing)
        if updated!=existing:page.write_text(updated,encoding='utf-8')
print('Home news and outfit sections generated')
