"""Build after build-experience.py, before optimize-images.py. No network at build time."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
from urllib.parse import unquote, urlsplit
import argparse,hashlib,html,json,re

PUBLICATION_PATTERN = re.compile(r'\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2}))?')


def publication_time(value):
 """Use only explicit source dates; date-only values sort at midnight UTC."""
 if not isinstance(value, str) or not PUBLICATION_PATTERN.fullmatch(value):return None
 if len(value)>10 and (int(value[11:13])>23 or int(value[14:16])>59 or int(value[17:19])>59):return None
 if len(value)>10 and value[-1]!='Z' and (int(value[-5:-3])>23 or int(value[-2:])>59):return None
 try:
  parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
  parsed=parsed.replace(microsecond=parsed.microsecond//1000*1000)
  return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
 except ValueError:return None


def sorted_videos(videos, order='newest'):
 """Stable order by publication instant, with unknown dates last in both directions."""
 def key(video):
  instant=publication_time(video.get('publishedAt'))
  return (instant is None, (1 if order=='oldest' else -1)*instant.timestamp() if instant else 0)
 return sorted(videos,key=key)


def channel_identity(value):
 """URLs identify channels; names never do. YouTube handles are case insensitive."""
 parsed=urlsplit(value)
 host=(parsed.hostname or '').lower().removeprefix('www.')
 if host=='m.youtube.com':host='youtube.com'
 path=unquote(parsed.path).rstrip('/')
 if host=='youtube.com' and path.startswith('/@'):path=path.casefold()
 return host+path


def build_channels(videos, sources):
 """Union of configured channels and manual authors, including empty sources."""
 channels={}
 aliases={}
 publishers={}
 for source in sources:
  addresses=source.get('authorUrls',[])
  address=source.get('verificationUrl') if source.get('publisherHost') else None
  address=address or (addresses[0] if addresses else source['url'])
  channels[source['id']]={'id':source['id'],'name':source['name'],'url':address,'videoIds':[]}
  for alias in addresses:aliases[channel_identity(alias)]=source['id']
  if source.get('publisherHost'):publishers[source['publisherHost'].lower().removeprefix('www.')]=source['id']
 for video in videos:
  identity=channel_identity(video['authorUrl'])
  host=(urlsplit(video['authorUrl']).hostname or '').lower().removeprefix('www.')
  channel_id=aliases.get(identity) or publishers.get(host)
  if not channel_id and video.get('sourceId') in channels:channel_id=video['sourceId']
  if not channel_id:
   channel_id='author-'+hashlib.sha256(identity.encode('utf-8')).hexdigest()[:16]
   channels.setdefault(channel_id,{'id':channel_id,'name':video['author'],'url':video['authorUrl'],'videoIds':[]})
  channels[channel_id]['videoIds'].append(video['id'])
 names=Counter(channel['name'].casefold() for channel in channels.values())
 for channel in channels.values():
  channel['count']=len(channel['videoIds'])
  channel['label']=channel['name']
  if names[channel['name'].casefold()]>1:channel['label']+=' · '+channel_identity(channel['url'])
 return sorted(channels.values(),key=lambda channel:(channel['name'].casefold(),channel['id']))

def collection_markup(videos, featured_id=None):
 """Build a durable selection without adding a second copy of any video."""
 selected = [v for v in videos if v.get("menNylons")]
 chapters = {"all":"Все темы", "voices":"Мнения", "everyday":"Личный опыт",
             "fit":"Выбор пары", "history":"История"}
 languages = {"all":"Оба языка", "ru":"На русском", "en":"На английском"}
 positions = set()
 for video in selected:
  entry = video["menNylons"]
  if (entry["chapter"] not in chapters or entry["chapter"] == "all"
      or type(entry["order"]) is not int or entry["order"] < 1 or entry["order"] in positions
      or video["language"] not in ("ru", "en") or video.get("addedBy") != "curated"
      or video.get("embedStatus") != "oembed" or "men" not in video.get("shelves", [])):
   raise ValueError("Invalid selection entry: " + video["id"])
  positions.add(entry["order"])
 if not selected:
  return "", ""
 # When the opener is also the newest upload, avoid two copies of its poster.
 cover = min(selected, key=lambda v: (v["id"] == featured_id, v["menNylons"]["order"]))
 title = "Стоит ли мужчинам носить колготки?"
 teaser = f'''<a class="nylons-teaser" href="videos.html?section=nylons">
   <img src="{html.escape(cover['thumbnail'])}" width="112" height="63" alt="">
   <span><small>Подборка · {len(selected)} видео</small>{title} <span aria-hidden="true">→</span></span></a>'''
 def choices(kind, labels):
  return "".join(f'<button type="button" data-nylons-{kind}="{key}" aria-pressed="{str(key=="all").lower()}">{label} <span></span></button>'
                 for key, label in labels.items())
 controls = f'''<div id="nylons-filters" hidden data-title="{title}">
   <div class="nylons-languages" role="group" aria-label="Язык выпуска">{choices('language',languages)}</div>
   <div class="nylons-chapters" role="group" aria-label="Темы подборки">{choices('chapter',chapters)}</div>
 </div>'''
 return teaser, controls


def link_directory(template, videos):
 """Readable, shareable index of the same releases, including without JS."""
 selected = sorted((v for v in videos if v.get('menNylons')), key=lambda v: v['menNylons']['order'])
 if not selected:
  return None
 title = "Стоит ли мужчинам носить колготки?"
 parts = []
 for code, language in (('ru', 'На русском'), ('en', 'На английском')):
  group = [v for v in selected if v['language'] == code]
  url = 'videos.html?section=nylons&amp;language=' + code
  rows = []
  for v in group:
   href = f'{url}&amp;video={v["id"]}#video-player'
   label = html.escape(v['title'])
   rows.append(f'''<li><div><a href="{href}">{label}</a>
     <small>{html.escape(v['author'])} · {html.escape(v['duration'])}</small></div>
     <a class="nylons-source" href="{html.escape(v['url'])}" aria-label="YouTube · {label}" target="_blank" rel="noopener">YouTube ↗</a></li>''')
  parts.append(f'''<section id="{code}"><header><h2>{language} · {len(group)}</h2>
    <a href="{url}">Открыть в плеере →</a></header><ol>{"".join(rows)}</ol></section>''')
 body = f'''<main id="content"><div class="portal-container nylons-directory">
    <a href="videos.html?section=nylons">← К подборке</a>
    <h1>{title}</h1><p>Нажмите на название, чтобы посмотреть выпуск на ТОНКО. По ссылке YouTube откроется оригинал.</p>
    <nav aria-label="Язык оригинала"><a href="#ru">На русском ↓</a><a href="#en">На английском ↓</a></nav>
    {"".join(parts)}<a href="#content">К началу ↑</a></div></main>'''
 page = re.sub(r'<main\b[^>]*>.*?</main>',lambda _: body,template,flags=re.S)
 page = re.sub(r'<title>.*?</title>',f'<title>{title} Все выпуски — ТОНКО</title>',page)
 page = re.sub(r'<meta name="description" content="[^"]*">',
               f'<meta name="description" content="{len(selected)} видео о мужских колготках на русском и английском. Авторы, длительность, встроенный плеер ТОНКО и оригиналы YouTube.">',page)
 return re.sub(r'<meta property="og:image" content="[^"]*">',
               f'<meta property="og:image" content="https://big-arch.github.io/TOHKO/{selected[0]["thumbnail"]}">',page)


def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--videos-only',action='store_true',help='Build videos.html and videos.js without touching other pages')
 args=parser.parse_args(argv)
 R=Path(__file__).resolve().parents[1];S=R/'tights-guide';H=html.escape
 from video_feed import shelves
 from film_notes import authors, note_markup, notes_by_id
 videos=json.loads((S/'data/videos.json').read_text(encoding='utf-8'))
 sources=json.loads((S/'data/video-sources.json').read_text(encoding='utf-8'))['sources']
 by_id = {v["id"]:v for v in videos}
 notes = notes_by_id(by_id)
 notes_html = ''.join(note_markup(row, by_id) for row in notes.values())
 channels=build_channels(videos,sources)
 channel_by_video={video_id:channel['id'] for channel in channels for video_id in channel['videoIds']}
 topics={'all':'Все видео','reviews':'Обзоры','tryon':'Примерки','styling':'Образы','choice':'Как выбрать','making':'Производство','asmr':'ASMR · звуки ткани'}
 languages={'ru':'На русском','en':'На английском','none':'Без речи','original':'Язык оригинала'}
 def provider(v):return 'YouTube'
 assert len({v['id'] for v in videos})==len(videos)
 for v in videos:
  v["shelves"]=shelves(v)
  if (v.get('provider','youtube')!='youtube' or not re.fullmatch(r'[a-zA-Z0-9_-]{11}',v['id'])
      or v['url']!='https://www.youtube.com/watch?v='+v['id'] or 'streamUrl' in v):
   raise ValueError('Only official YouTube videos may be published')
  assert set(v['topics'])<=set(topics) and v['language'] in languages
  assert (S/v['thumbnail']).is_file()
 (S/'data/videos.js').write_text('window.TONKO_VIDEOS = '+json.dumps(videos,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')

 def image(v,eager=False):
  return f'<img src="{v["thumbnail"]}" alt="{H(v["originalTitle"],quote=True)}" width="{v.get('thumbnailWidth',480)}" height="{v.get('thumbnailHeight',360)}" loading="{"eager" if eager else "lazy"}" decoding="async">'

 def published(v):
  value=v.get('publishedAt','')
  parsed=publication_time(value)
  if parsed:
   label='Архив · опубликовано' if v.get('archive') else 'Опубликовано'
   date_markup=f'<time class="video-published" datetime="{H(value)}">{label} {parsed.strftime("%d.%m.%Y")}</time>'
  else:
   label='Архив · дата публикации не подтверждена' if v.get('archive') else 'Дата публикации не подтверждена'
   date_markup=f'<span class="video-published">{label}</span>'
  # Recency is evaluated on opening the page, so a cached HTML badge cannot become stale.
  return date_markup+f'<span class="video-new" data-video-new="{v["id"]}" title="Опубликовано за последние 7 дней" hidden>Новое</span>'

 def card(v,i):
  note_link = (f'<a href="videos.html?video={v["id"]}#video-player" data-read-film="{v["id"]}">Читать разбор ТОНКО ↓</a>'
               if v['id'] in notes else '')
  length = f'<span class="video-length">{H(v["duration"])}</span>' if v.get('duration') else ''
  return f'''<article class="video-card" data-video-card="{v['id']}" data-video-channel="{channel_by_video[v['id']]}"><div class="video-card-image">{image(v)}<button type="button" data-video-play="{v['id']}" aria-label="Смотреть со звуком · {H(v['title'])}" hidden><span aria-hidden="true">▶</span></button><span class="video-number" aria-hidden="true">{i:02}</span>{length}</div><div class="video-card-meta"><span>{H(v['kind'])}</span><span>{languages[v['language']]}</span><span class="video-provider">{provider(v)}</span></div><h3>{H(v['title'])}</h3><p>{H(v['description'])}</p><div class="video-byline"><a class="video-author-name" href="videos.html?channel={channel_by_video[v['id']]}">{H(v['author'])}</a>{note_link}</div><div class="video-publication">{published(v)}</div><div class="video-card-actions"><button class="video-watch-button" type="button" data-video-play="{v['id']}" aria-label="Смотреть со звуком · {H(v['title'])}" hidden>Смотреть со звуком <span aria-hidden="true">▶</span></button><button type="button" data-video-save="{v['id']}" aria-pressed="false" aria-label="Смотреть позже: {H(v['title'])}" hidden>Смотреть позже</button></div><details class="video-source"><summary>Источник</summary><a href="{H(v['authorUrl'])}" target="_blank" rel="noopener">Канал {H(v['author'])} ↗</a><a href="{v['url']}" target="_blank" rel="noopener">Оригинал на {provider(v)} ↗</a></details></article>'''

 # Keep the cover and catalogue on the same chronological order.
 first=sorted_videos(videos)[0]
 sections={'all':'Все','notes':'Разборы','tights':'Колготки','leggings':'Легинсы','cycling':'Велосипедки','men':'Мужчинам','shine':'Блеск'}
 def count(key):
  if key=='notes':return len(notes)
  return sum(key=='all' or key in v['shelves'] for v in videos)
 rails=''.join(f'<button type="button" data-video-section="{key}" aria-pressed="{str(key=="all").lower()}">{label} <span>{count(key)}</span></button>' for key,label in sections.items())
 teaser, controls = collection_markup(videos, first['id'])
 body=f'''<section class="portal-container video-intro"><p class="portal-eyebrow" id="library-kicker">Видеотека ТОНКО · {len(videos)} видео</p><nav class="nylons-nav" aria-label="Видеотека" hidden><a class="nylons-back" href="videos.html">← Вся видеотека</a><a class="nylons-back" href="men-videos.html">Список ссылок →</a></nav><div class="video-heading-row"><h1 id="video-heading" tabindex="-1">В движении</h1><button id="video-all-authors" hidden type="button">Все авторы ×</button>{teaser}</div>{controls}<div class="video-rails" role="group" aria-label="Подборка видео" hidden>{rails}<button id="video-fresh" type="button" aria-pressed="false">За 7 дней <span></span></button></div>{authors(channels)}<div class="video-links"><a href="#video-library" id="video-browse">К списку видео ↓</a><a id="video-guide" href="guide.html#motion-room">Как выбрать по видео →</a></div></section>
 <section class="portal-container video-feature" id="video-player" aria-labelledby="video-current-title" tabindex="-1"><div class="video-media"><div class="video-screen" id="video-screen">{image(first,True)}<button class="video-start" type="button" data-video-play="{first['id']}" hidden><span aria-hidden="true">▶</span><span>Смотреть со звуком</span></button></div></div><div class="video-feature-copy"><p class="portal-eyebrow" id="video-current-kind">{H(first['kind'])} · {languages[first['language']]}</p><h2 id="video-current-title">{H(first['title'])}</h2><p id="video-current-description">{H(first['description'])}</p><div class="video-publication" id="video-current-publication">{published(first)}</div><p class="video-viewing-note" id="video-viewing-note">YouTube · Просмотр на ТОНКО</p>
 <div class="video-reading"><a href="#video-breakdown" id="video-note-link" hidden>Читать разбор ТОНКО ↓</a>
 <a id="video-companion" hidden></a>
 <a id="video-by-author" href="videos.html?channel={channel_by_video[first['id']]}">{H(first['author'])} →</a></div><p id="video-playback-status" class="video-playback-status" role="status" hidden></p><div class="video-player-actions" hidden><button id="video-alternative" type="button" hidden>К другим видео</button><button id="video-retry" type="button" hidden>Повторить запуск</button><button id="video-stop" type="button" hidden>Закрыть плеер</button><button id="video-copy" type="button">Ссылка на видео</button><button id="video-next" type="button">Следующее →</button></div><input id="video-share-link" class="video-share-link" aria-label="Ссылка на выбранное видео" readonly hidden><p id="video-status" role="status"></p><details class="video-source"><summary>Об источнике</summary><p id="video-original-title" dir="auto" hidden></p><a id="video-current-author" class="video-author" href="{H(first['authorUrl'])}" target="_blank" rel="noopener">{H(first['author'])} ↗</a><a id="video-original" href="{H(first['url'])}" target="_blank" rel="noopener">Оригинал на {provider(first)} ↗</a><p class="video-connection-note" id="video-connection-note">Плеер YouTube загружается по нажатию.</p></details></div></section>
 <section class="portal-container" id="video-breakdown" aria-label="Разбор видео на русском" tabindex="-1" hidden>{notes_html}</section>
 <section class="portal-container video-library" id="video-library" aria-labelledby="video-library-title"><div class="video-section-heading"><div><p class="portal-eyebrow">Найдите свой ракурс</p><h2 id="video-library-title">Что посмотрим?</h2></div><p>Сохраните интересное, чтобы вернуться позже.<br>Ваша подборка останется в этом браузере.</p></div>
 <div class="video-tools" hidden><div class="video-filters" role="group" aria-label="Темы видео">'''
 body+=''.join(f'<button type="button" data-video-topic="{key}" aria-pressed="{str(key=="all").lower()}">{label}</button>' for key,label in topics.items())
 body+='''</div><div class="video-search-row"><label for="video-search">Поиск по названию, автору или бренду<input type="search" id="video-search" placeholder="Например, Wolford или микрофибра" autocomplete="off"></label><button type="button" id="video-saved" aria-pressed="false">Смотреть позже <span id="video-saved-count">0</span></button></div>'''
 channel_options=''.join(f'<option value="{H(c["id"])}" data-channel-name="{H(c["name"])}" data-channel-url="{H(c["url"])}" data-channel-count="{c["count"]}">{H(c["label"])} · {c["count"]}</option>' for c in channels)
 body+=f'''<details class="video-advanced" id="video-advanced">
 <summary>Канал, язык и порядок <span id="video-applied"></span></summary>
 <div class="video-channel-row">
   <div><label for="video-channel">Канал или автор</label><select id="video-channel" aria-describedby="video-channel-description"><option value="all">Все каналы · {len(channels)}</option>{channel_options}</select></div>
   <div><label for="video-language">Язык</label><select id="video-language"><option value="all">Любой язык</option><option value="ru">На русском</option><option value="en">На английском</option><option value="none">Без речи</option><option value="original">Язык оригинала</option></select></div>
   <div><label for="video-sort">Порядок</label><select id="video-sort"><option value="newest">Сначала новые</option><option value="oldest">Сначала старые</option></select></div>
 </div>
 <p class="video-channel-context"><span id="video-channel-description">Число рядом с каналом показывает, сколько его роликов есть в библиотеке.</span> <a id="video-channel-source" target="_blank" rel="noopener" hidden>Открыть канал ↗</a></p>
 <p class="video-publication-note">«Новое» означает, что выпуск вышел за последние 7 дней. Видео без подтверждённой даты идут в конце.</p></details></div>'''
 body+=f'<div class="video-results-bar"><p id="video-count" class="video-count" role="status">В подборке · {len(videos)} видео</p><button type="button" id="video-clear" hidden>Сбросить выбор</button></div><p id="video-save-status" class="video-save-status" role="status"></p><div id="video-grid" class="video-grid">'
 body+=''.join(card(v,i) for i,v in enumerate(sorted_videos(videos),1))
 body+='''</div><div class="video-empty" id="video-empty" hidden><h3>Пока ничего не найдено.</h3><p id="video-empty-text">Попробуйте другую тему или сократите запрос.</p><button type="button" id="video-reset">Показать все видео</button></div><noscript><p>Для просмотра на сайте, поиска и личной подборки включите JavaScript. Прямые ссылки на ролики доступны в пункте «Источник» под каждым видео.</p></noscript></section>
 <section class="portal-container video-about"><div><h2>Продолжить просмотр</h2><p>Нажмите «Смотреть на сайте» у выбранного ролика. Место просмотра сохраняется в этом браузере. При возвращении вы сможете продолжить с того же момента. YouTube иногда запрашивает вход или ограничивает доступ к ролику.</p><a href="https://www.youtube.com/results?search_query=%D0%BA%D0%BE%D0%BB%D0%B3%D0%BE%D1%82%D0%BA%D0%B8+%D0%BE%D0%B1%D0%B7%D0%BE%D1%80" target="_blank" rel="noopener">Найти ещё на YouTube ↗</a></div><div><h3>Об источниках</h3><p>Новые публикации добавляются автоматически из выбранных каналов YouTube. Сборщик отбирает видео о колготках, легинсах и велосипедках, проверяет сведения автора и наличие официальной вставки. Архивные выпуски помечены отдельно. День публикации берётся из источника. Если он не подтверждён, это указано на карточке. Доступность просмотра зависит от автора, платформы и сети посетителя.</p><p>Обзоры отражают опыт авторов, а брендовые ролики показывают ассортимент производителя. Для выбора размера и ухода сверяйтесь с карточкой изделия.</p><a href="guide.html">Перейти к мастерской выбора →</a></div></section>'''

 base=(S/'index.html').read_text(encoding='utf-8')
 base=re.sub(r'<script[^>]*(?:news-seed|news-reader\.js|news\.js|live-seed|live-sections\.js)[^>]*>.*?</script>','',base,flags=re.S)
 t=re.sub(r'<main\b[^>]*>.*?</main>',lambda _: '<main id="content">'+body+'</main>',base,flags=re.S)
 t=re.sub(r'<title>.*?</title>','<title>Колготки, легинсы и велосипедки в видеообзорах — ТОНКО</title>',t)
 t=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="Видеотека ТОНКО. Колготки, легинсы, лосины и велосипедки. Новинки, примерки, сочетания, производство и ASMR. Поиск, фильтры и личная подборка видео YouTube.">',t)
 t=re.sub(r'<meta property="og:title" content="[^"]*">','<meta property="og:title" content="Видеотека ТОНКО">',t)
 t=re.sub(r'<meta property="og:image" content="[^"]*">',f'<meta property="og:image" content="https://big-arch.github.io/TOHKO/{first["thumbnail"]}">',t)
 if not args.videos_only:
  directory = link_directory(base, videos)
  if directory:
   (S/'men-videos.html').write_text(directory, encoding='utf-8')
 audio_version=hashlib.sha256((S/'video-sound.js').read_bytes()+(S/'video-sound.css').read_bytes()).hexdigest()[:12]
 t=t.replace('</head>',f'<link rel="stylesheet" href="video-sound.css?v={audio_version}"></head>')
 t=t.replace('</body>',f'<script src="data/videos.js"></script><script src="video-memory.js?v=20261116-8"></script><script src="video-sound.js?v={audio_version}"></script><script src="videos.js"></script></body>')
 (S/'videos.html').write_text(t,encoding='utf-8')

 def strip(t,marker):return re.sub('<!-- '+marker+' -->.*?<!-- /'+marker+' -->','',t,flags=re.S)

 nav=[('journal.html','Журнал'),('brands.html','Бренды'),('lookbook.html','Галерея'),('packaging.html','Упаковки'),('videos.html','Видео'),('men.html','Мужчинам'),('leggings.html','Легинсы'),('business.html','Индустрия'),('guide.html','Как выбрать'),('search.html','Поиск')]
 version=hashlib.sha256((S/'data/videos.js').read_bytes()+(S/'videos.js').read_bytes()+(S/'videos.css').read_bytes()).hexdigest()[:12]
 for path in ([S/'videos.html'] if args.videos_only else S.glob('*.html')):
  t=path.read_text(encoding='utf-8');current='journal.html' if path.name.startswith('read-') else path.name
  t=re.sub(r'(videos\.(?:js|css)|data/videos\.js)\?v=[^"\s]+',r'\1',t)
  n=''.join(f'<a href="{u}"'+(' class="active" aria-current="page"' if u==current else '')+f'>{label}</a>' for u,label in nav)
  t=re.sub(r'(<nav\b[^>]*class="portal-nav"[^>]*>).*?</nav>',lambda m:m[1]+n+'</nav>',t,count=1,flags=re.S)
  if 'href="videos.css"' not in t:t=t.replace('</head>','<link rel="stylesheet" href="videos.css"></head>')
  if path.name=='search.html':
   t=t.replace('<script src="data/videos.js"></script>','').replace('<script src="tools.js','<script src="data/videos.js"></script><script src="tools.js')
   if '<option value="Видео">' not in t:t=t.replace('<option>Фото</option>','<option value="Видео">Видео</option><option>Фото</option>')
  if path.name=='index.html':
   t=strip(t,'video-home');teaser=f'''<section class="portal-container home-video" data-reveal><a href="videos.html?video={first["id"]}#video-player" class="home-video-preview">{image(first)}<span>Смотреть на сайте ▶</span></a><div><p class="portal-eyebrow">Видеотека</p><h2>Колготки<br><em>в движении</em></h2><p>Посмотрите, как тянется полотно и как меняется цвет на сгибе колена. Смотрите обзоры и примерки в плеере YouTube на сайте.</p><a class="experience-text-link" href="videos.html">Все видео →</a> <a class="experience-text-link" href="videos.html?section=notes">Разборы ТОНКО →</a></div></section>'''
   t=t.replace('</main>','<!-- video-home -->'+teaser+'<!-- /video-home --></main>')
  if path.name=='wardrobe.html':
   t=strip(t,'video-shelf');t=t.replace('</main>','<!-- video-shelf --><section class="portal-container experience-related"><h2>Ваша видеоподборка</h2><p>Ролики, к которым хочется вернуться, собраны в видеотеке.</p><a href="videos.html?saved=1">Смотреть позже →</a></section><!-- /video-shelf --></main>')
  if path.name=='privacy.html':
   t=strip(t,'video-privacy');t=t.replace('</main>','<!-- video-privacy --><section class="portal-container experience-related"><h2>Видеоплееры</h2><p>Превью размещены на сервере ТОНКО. Плеер YouTube загружается только после нажатия на кнопку просмотра. При этом браузер обращается к серверам YouTube и передаёт технические данные, в том числе IP-адрес. Ссылки на оригинал и каналы в пункте «Источник» открывают внешний сервис.</p><p>«Смотреть позже» и позиция просмотра сохраняются только в localStorage этого браузера. Браузер и видеосервис управляют cookies и доступом к существующему сеансу аккаунта. Подборка не отправляется в базу ТОНКО и не синхронизируется между устройствами. Очистка данных сайта удаляет её.</p></section><!-- /video-privacy --></main>')
  if path.name=='sources.html':
   t=strip(t,'video-sources');t=t.replace('</main>','<!-- video-sources --><section class="portal-container experience-related"><h2>Видеотека и фотографии</h2><p>Галерея объединяет фотографии брендов, уличные образы и парные съёмки. Источник, известная модель и подтверждённая плотность указаны отдельно для каждого кадра.</p><p>Видеотека содержит только ролики YouTube. Сборщик проверяет выбранные каналы, тему, дату, имя автора и возможность вставки через oEmbed. Имя канала и ссылка на оригинал есть у каждого выпуска. Авторы могут изменить название и доступность ролика.</p><p>Все выпуски открываются через официальный плеер YouTube. Превью принадлежат авторам видео. Фото предоставлены на страницах марок и продавцов. Иллюстрации, созданные с помощью ИИ для раздела образов, отмечены отдельно.</p><a href="videos.html">Каналы и оригиналы видео →</a></section><!-- /video-sources --></main>')
  for asset in ('videos.css','videos.js','data/videos.js'):
   t=t.replace('="'+asset+'"','="'+asset+'?v='+version+'"')
  path.write_text(t,encoding='utf-8')
 if args.videos_only:
  # This entry point starts from the homepage too. Restore the inner page
  # header and its inline assistant without rebuilding any other document.
  import edition
  edition.mount(S, only_page='videos.html')
 print(f'Built video library: {len(videos)} videos; '+('video page only.' if args.videos_only else 'navigation, search, shelf and privacy linked.'))


if __name__=='__main__':
 main()
