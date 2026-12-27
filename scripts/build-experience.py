"""Build the editorial experience after build-editorial.py. Idempotent, stdlib only."""
from pathlib import Path
import json,re,html,math
from story_content import STORIES,CHRONICLE
from news_render import newest_publications,publication_markup
R=Path(__file__).resolve().parents[1]; S=R/'tights-guide'
M={m['id']:m for m in json.loads((S/'data/editorial-media.json').read_text(encoding='utf-8'))}
H=html.escape
# The first edition already carried this date in its readers and journal heading.
# Evidence: commit a84eb33, scripts/build-experience.py (2026-11-15).
# New articles must supply their own publishedAt; never inherit the edition date.
FIRST_EDITION_IDS={'light','patterns','construction','product-card','making','archive'}
def image(id,eager=False):
 m=M[id];return f'<img src="{m["image"]}" alt="{H(m["alt"])}" width="{m["width"]}" height="{m["height"]}" loading="{"eager" if eager else "lazy"}">'
def photo(id,caption=None,eager=False):
 m=M[id];return f'<figure class="experience-photo">{image(id,eager)}<figcaption>{caption or H(m["title"])} <a href="{m["source"]}" target="_blank" rel="noopener">{H(m["author"])} ↗</a></figcaption></figure>'
def strip(text,name):return re.sub(r'<!-- '+name+r' -->.*?<!-- /'+name+r' -->','',text,flags=re.S)
base=(S/'index.html').read_text(encoding='utf-8')
base=re.sub(r'<script[^>]*(?:news-seed|news-reader\.js|news\.js)[^>]*>.*?</script>','',base,flags=re.S)
base=strip(base,'experience-home');base=strip(base,'experience-related')
def page(file,title,description,body,hero):
 text=re.sub(r'<main\b[^>]*>.*?</main>','<main id="content">'+body+'</main>',base,flags=re.S)
 text=re.sub(r'<title>.*?</title>',f'<title>{H(title)} — ТОНКО</title>',text)
 text=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{H(description)}">',text)
 text=re.sub(r'<meta property="og:title" content="[^"]*">',f'<meta property="og:title" content="{H(title)} — ТОНКО">',text)
 text=re.sub(r'<meta property="og:image" content="[^"]*">',f'<meta property="og:image" content="https://big-arch.github.io/TOHKO/{M[hero]["image"]}">',text)
 if file=='journal.html' or file.startswith('read-'):
  text=re.sub(r'<script src="publication-dates\.js[^\"]*"[^>]*></script>','',text)
  text=text.replace('</head>','<script src="publication-dates.js?v=20261117-17" defer></script></head>')
  if 'href="news.css' not in text:text=text.replace('</head>','<link rel="stylesheet" href="news.css?v=20261117-17"></head>')
  text=re.sub(r'(news\.css)\?v=[^"\s]+',r'\1?v=20261117-17',text)
 (S/file).write_text(text,encoding='utf-8')
meta=[]
for st in STORIES:
 words=sum(len(p.split()) for _,_,paras in st['sections'] for p in paras); st['minutes']=max(2,math.ceil(words/160));st['url']='read-'+st['id']+'.html'
 if 'publishedAt' not in st and st['id'] in FIRST_EDITION_IDS:
  st['publishedAt']='2026-11-15'
  st['publicationDateSource']='Дата выпуска и статьи в a84eb33:scripts/build-experience.py'
 meta.append({k:st.get(k) for k in ('id','title','short','theme','description','image','minutes','url','publishedAt','publicationDateSource')})
STORIES=newest_publications(STORIES)
meta=newest_publications(meta)
(S/'data/journal.js').write_text('window.TONKO_JOURNAL = '+json.dumps(meta,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
def row(st):
 return f'''<article class="journal-row" data-story="{st['id']}" data-theme="{st['theme']}" data-published-at="{H(st.get('publishedAt') or '',quote=True)}" data-reveal><a class="journal-thumb" href="{st['url']}" tabindex="-1" aria-hidden="true">{image(st['image'])}</a><div><p class="portal-eyebrow">{st['theme']} · {st['minutes']} мин</p><p class="journal-publication">{publication_markup(st.get('publishedAt'))}</p><h2><a href="{st['url']}">{st['title']}</a></h2><p>{st['description']}</p><div class="journal-row-actions"><a href="{st['url']}">Читать →</a><button type="button" data-save-story="{st['id']}" aria-pressed="false">Сохранить</button></div></div></article>'''
subnav='<nav class="experience-nav portal-container" aria-label="Исследовать ТОНКО"><a href="journal.html">Журнал</a><a href="textures.html">Под лупой</a><a href="history.html#brand-archive">Хронология</a><a href="lookbook.html?filter=saved">Мои фотографии</a></nav>'
journal=subnav+f'''<section class="journal-cover portal-container"><div><p class="portal-eyebrow">Журнал ТОНКО · Выпуск 01</p><h1>Смотреть.<br>Читать.<br><em>Замечать.</em></h1><p class="editorial-lead">Как свет становится блеском, нить — полотном, а маленькая мастерская — большой историей.</p><a class="experience-text-link" href="read-light.html">Начать со света и фактуры ↗</a></div>{photo('omsa-studio','Образ OMSA · прозрачность в студийном свете.',True)}</section><div class="portal-container" id="reading-resume" hidden></div>'''
journal+='''<section class="portal-container reading-routes" aria-labelledby="routes-title" data-reveal><p class="portal-eyebrow">Выберите маршрут</p><h2 id="routes-title">Что хочется понять?</h2><div class="route-options" role="group" aria-label="Маршрут чтения"><button data-route="eye" aria-pressed="true">Развить насмотренность</button><button data-route="choice" aria-pressed="false">Выбрать свою пару</button><button data-route="story" aria-pressed="false">Узнать историю</button></div><div id="route-result" aria-live="polite"><ol><li><a href="read-light.html">Свет и блеск</a></li><li><a href="read-patterns.html">Рисунок и масштаб</a></li><li><a href="textures.html">Рассмотреть под лупой</a></li></ol></div></section>'''
journal+='<section class="portal-container journal-list-section"><div class="experience-section-title"><h2>Материалы выпуска</h2><p>Авторские разборы ТОНКО · <time datetime="2026-11-15">15 ноября 2026</time></p></div><div class="journal-filters" role="group" aria-label="Фильтр материалов">'+''.join(f'<button type="button" data-journal-filter="{t}" aria-pressed="{str(t=="all").lower()}">{label}</button>' for t,label in [('all','Всё'),('Фактура','Фактура'),('Стиль','Стиль'),('Устройство','Устройство'),('Практика','Практика'),('Индустрия','Индустрия'),('История','История'),('saved','Сохранённое')])+'</div><p class="publication-order">Сначала новые · «Новое» — публикации за последние 7 дней</p><p id="journal-count" class="experience-small" role="status"></p><div id="journal-list">'+''.join(row(st) for st in STORIES)+'</div><p id="journal-empty" hidden>Пока ничего не сохранено. Нажмите «Сохранить» у интересующего материала.</p></section>'
journal+='<section class="portal-container further-reading"><h2>За пределами ТОНКО</h2><p>У <a href="https://bracatus.com/" target="_blank" rel="noopener">Bracatus ↗</a> интересны рубрики о коллекциях, истории и практических вопросах. Их журнальная структура стала одним из ориентиров этого раздела. Здесь опубликованы собственные разборы ТОНКО со ссылками на первоисточники.</p></section>'
page('journal.html','Журнал: смотреть, читать, замечать','Шесть разборов о колготках, маршруты чтения и сохранённые материалы.',journal,'omsa-studio')

for st in STORIES:
 body=f'''<div class="reader-progress" role="progressbar" aria-label="Прочитано статьи" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>{subnav}<article data-reader="{st['id']}"><header class="story-cover portal-container"><div><a href="journal.html" class="experience-back">← Все материалы</a><p class="portal-eyebrow">{st['theme']} · {st['minutes']} мин чтения</p><h1>{st['title']}</h1><p class="editorial-lead">{st['description']}</p><p class="story-byline">Материал ТОНКО · {publication_markup(st.get("publishedAt"))}</p><button class="experience-button" type="button" data-save-story="{st['id']}" aria-pressed="false">Сохранить</button><a class="reader-resume" href="#section-{st['sections'][0][0]}" hidden>Продолжить с сохранённого места ↓</a></div>{photo(st['image'],eager=True)}</header><div class="reader-layout portal-container"><aside class="reader-aside"><nav aria-label="Оглавление статьи">'''+''.join(f'<a href="#section-{id}">{title}</a>' for id,title,_ in st['sections'])+'''<a href="#article-sources">Источники</a></nav><div class="reader-size" role="group" aria-label="Размер текста"><button type="button" data-reading-size="normal" aria-pressed="true">А</button><button type="button" data-reading-size="large" aria-pressed="false">А+</button></div><p class="experience-small">Место чтения сохраняется в этом браузере.</p></aside><div class="story-prose">'''
 for i,(id,title,paras) in enumerate(st['sections']):
  body+=f'<section class="story-section" id="section-{id}" data-reading-section><p class="section-number">0{i+1}</p><h2>{title}</h2>'+''.join('<p>'+H(p)+'</p>' for p in paras)+'</section>'
  if i==1:body+='<a class="detail-invitation" href="textures.html">Пауза для деталей <span>Приблизить полотно и рассмотреть свет, рисунок и швы ↗</span></a>'
 body+=f'<section class="story-check" data-quick-check="{st["correct"]}" data-feedback="{H(st["feedback"],quote=True)}"><p class="portal-eyebrow">Проверить понимание</p><h2>{st["question"]}</h2><div>'+''.join(f'<button type="button" data-answer="{i}" aria-pressed="false">{H(a)}</button>' for i,a in enumerate(st['answers']))+'</div><p class="check-feedback" aria-live="polite"></p></section>'
 body+='<section class="story-sources" id="article-sources"><h2>На чём основан материал</h2><ol>'+''.join(f'<li><a href="{u}" target="_blank" rel="noopener">{H(t)} ↗</a></li>' for u,t in st['sources'])+'</ol><p>Источники просмотрены 15 ноября 2026. Советы по чтению фотографий и сравнению — редакционный разбор; характеристики конкретных изделий проверяйте в карточке производителя.</p></section>'
 body+=f'<a class="story-next-action" href="{st["next"][0]}"><span>От чтения к действию</span>{st["next"][1]} ↗</a></div></div></article>'
 related=[a for a in STORIES if a['id'] in st['related']]
 body+='<section class="portal-container story-related"><h2>Следующая глава</h2>'+''.join(row(a) for a in related)+'</section>'
 page(st['url'],st['title'],st['description'],body,st['image'])

details=[('wolford-3','Гладкое полотно','Посмотрите, как меняются прозрачность и линия блика в зоне натяжения.'),('noq-lace','Цветочный узор','Рассмотрите границу цветочного мотива и более открытого фона.'),('calzedonia-glitter','Блестящие линии','Найдите ритм вертикальных линий и участки отражённого света.'),('cdr-gloss','Сатиновый блик','Сравните освещённую сторону ноги с участком в тени.'),('gabriella-arctic','Образ целиком','Отойдите от детали к общему виду. Фотография не заменяет проверку состава и конструкции.')]
studio=subnav+'''<section class="editorial-intro portal-container"><p class="portal-eyebrow">Визуальная мастерская</p><h1>Под лупой.</h1><p class="editorial-lead">Подойдите ближе. Рассмотрите линию блика, рисунок и переходы полотна на настоящих фотографиях.</p></section><section class="detail-studio portal-container" aria-label="Просмотр деталей"><div class="detail-workspace"><div class="detail-canvas" id="detail-canvas" tabindex="0" role="group" aria-label="Фотография. При увеличении перемещайте изображение стрелками или перетаскиванием."><img id="detail-image" src="'''+M['wolford-3']['image']+'''" alt="'''+H(M['wolford-3']['alt'])+'''" draggable="false"><span class="detail-position" aria-hidden="true">↔ Перетаскивайте при увеличении</span></div><p class="detail-credit" id="detail-credit"><a href="'''+M['wolford-3']['source']+'''" target="_blank" rel="noopener">Wolford · источник фотографии ↗</a></p></div><div class="detail-controls"><p class="portal-eyebrow">01 / 05</p><h2 id="detail-title">Гладкое полотно</h2><p id="detail-description">Посмотрите, как меняются прозрачность и линия блика в зоне натяжения.</p><label for="detail-zoom">Увеличение <output id="detail-zoom-value">1×</output></label><input type="range" id="detail-zoom" min="1" max="3" step="0.05" value="1"><div class="detail-buttons"><button type="button" id="detail-closer">Ближе к ткани ↗</button><button type="button" id="detail-reset">Общий вид</button></div><p class="experience-small">Мышь или палец — перемещение. Клавиши ← ↑ ↓ → — сдвиг, + / − — масштаб, 0 — сброс. Увеличение ограничено разрешением исходника.</p><p id="detail-status" class="experience-small" role="status"></p><div class="detail-thumbs" role="group" aria-label="Выбор фотографии">'''
for i,(id,title,description) in enumerate(details):
 m=M[id];studio+=f'<button type="button" data-detail="{id}" data-detail-title="{title}" data-detail-description="{description}" aria-pressed="{str(i==0).lower()}" aria-label="{title}">{image(id)}<span>{title}</span></button>'
studio+='''</div><a class="experience-text-link" href="read-light.html">Как читать блеск на фотографии →</a></div></section><section class="portal-container fabric-comparison" data-reveal><div class="experience-section-title"><h2>Два характера<br>одного цвета.</h2><p>Гладкое полотно и кружевной рисунок. Сдвиньте границу, чтобы сопоставить композиции. Это разные изделия, позы и свет, а не испытание прозрачности.</p></div><div class="photo-comparison" id="photo-comparison">'''+image('wolford-3')+'<div class="comparison-upper">'+image('noq-lace')+'</div><span class="comparison-line" aria-hidden="true"></span><span class="comparison-label first">Wolford · гладкое полотно</span><span class="comparison-label second">NOQ · кружево</span></div><label class="comparison-control" for="compare-position">Граница сравнения <output id="compare-position-value">50%</output><input id="compare-position" type="range" min="0" max="100" value="50"></label><p class="experience-small">Фотографии: <a href="'+M['wolford-3']['source']+'" target="_blank" rel="noopener">Wolford ↗</a> и <a href="'+M['noq-lace']['source']+'" target="_blank" rel="noopener">NOQ ↗</a>. Масштаб фотографий выбран для сравнения общего рисунка.</p></section><section class="portal-container texture-reading"><h2>Заметить больше</h2><a href="read-patterns.html">Масштаб узора и целый образ →</a><a href="guide.html">Плотность, конструкция и выбор →</a><a href="lookbook.html">Сохранить понравившиеся фотографии →</a></section>'
page('textures.html','Под лупой: фактура, блеск и рисунок','Крупные планы настоящих колготок: увеличение, перемещение и сравнение фотографий.',studio,'wolford-3')

# Archive: all events are readable without JavaScript. Enhancement presents one at a time.
archive='<!-- experience-archive --><section class="portal-container brand-archive" id="brand-archive"><div class="experience-section-title"><div><p class="portal-eyebrow">1895 — 1996</p><h2>Архив брендов</h2></div><p>Девять остановок — от маленькой мастерской до нескольких поколений и новых марок. Выберите год и откройте его источник.</p></div><div class="archive-years" role="group" aria-label="Выбор исторического события">'
archive+=''.join(f'<button type="button" data-era="{e[0]}" aria-pressed="{str(i==0).lower()}"><span>{e[1]}</span>{e[2]}</button>' for i,e in enumerate(CHRONICLE))+'</div><div id="archive-scenes">'
for id,year,brand,title,copy,media,cap,url,slug in CHRONICLE:
 archive+=f'<article class="archive-scene" id="era-{id}">{photo(media,cap)}<div><p class="archive-date">{year}</p><p class="portal-eyebrow">{brand}</p><h3>{title}</h3><p>{copy}</p><a href="{url}" target="_blank" rel="noopener">Официальная история ↗</a><a href="brand.html?brand={slug}">Профиль бренда →</a><a class="archive-permalink" href="history.html#era-{id}">Ссылка на событие ↗</a></div></article>'
archive+='</div><div class="archive-controls" hidden><button type="button" data-era-prev>← Раньше</button><p id="era-status" role="status"></p><button type="button" data-era-next>Дальше →</button></div><a class="experience-text-link" href="read-archive.html">Как отличить историю от красивой легенды →</a></section><!-- /experience-archive -->'
path=S/'history.html';t=strip(path.read_text(encoding='utf-8'),'experience-archive');t=strip(t,'experience-history-title')
t=re.sub(r'<h1>(.*?)</h1>',r'<h2 class="history-original-title">\1</h2>',t,flags=re.S)
history_intro='<!-- experience-history-title -->'+subnav+'<section class="editorial-intro portal-container history-intro"><p class="portal-eyebrow">Люди, материал и время</p><h1>История в деталях.</h1><p class="editorial-lead">Архивные лица, проверенные даты и события, которые меняли чулочную индустрию.</p></section><!-- /experience-history-title -->'
t=re.sub(r'(<main[^>]*>)',lambda m:m[1]+history_intro+archive,t,count=1);path.write_text(t,encoding='utf-8')

home='<!-- experience-home -->'+subnav+'<section class="portal-container home-editorial" data-reveal><div><p class="portal-eyebrow">Новый журнал ТОНКО</p><h2>Внимательнее<br>к каждой детали.</h2><p>Шесть историй о свете, узорах, устройстве вещи и людях за брендами. Начните с того, что вам любопытно.</p><a class="experience-text-link" href="journal.html">Выбрать, что почитать ↗</a><div class="home-editorial-links"><a href="textures.html">Рассмотреть под лупой →</a><a href="history.html#brand-archive">Путешествовать по истории →</a></div></div><a class="home-detail-photo" href="textures.html" aria-label="Рассмотреть кружево NOQ под лупой">'+image('noq-lace')+'<span>Кружево. Подойдите ближе ↗</span></a></section><!-- /experience-home -->'
p=S/'index.html'
t=p.read_text(encoding='utf-8')
# The new cover and its section directory are owned by stylebook, including the marker.
if '<section class="issue-cover"' not in t:
 t=strip(t,'experience-home')
 pos=t.index('<section class="portal-section">')
 p.write_text(t[:pos]+home+t[pos:],encoding='utf-8')

# Add useful routes to existing long-form sections without replacing their content.
bridges={'men.html':('Одежда в деталях','Посмотрите, как устроены пояс и стопа, или соберите свою подборку образов.','read-construction.html','Стопа, пояс, шортики','lookbook.html?filter=men','Мужские образы'), 'leggings.html':('Продолжить исследование','От посадки и движений — к внимательному чтению характеристик.','read-product-card.html','Читаем карточку изделия','textures.html','Рассмотреть полотно'), 'business.html':('У каждой марки — своя история','Свяжите экономику с людьми, производством и событиями.','read-making.html','От фабрики до витрины','history.html#brand-archive','Архив брендов'), 'guide.html':('Закрепить выбор','Разберите карточку товара и посмотрите на реальные фактуры.','read-product-card.html','Пять вопросов к одной паре','textures.html','Под лупой'), 'nylon.html':('От волокна к впечатлению','Посмотрите, как материал читается на настоящей фотографии.','read-light.html','Свет и блеск','textures.html','Исследовать детали'), 'lookbook.html':('Посмотреть внимательнее','Увеличение, сравнение и истории, которые объясняют фотографию.','textures.html','Открыть под лупой','journal.html','Читать журнал')}
for file,(title,copy,url,label,url2,label2) in bridges.items():
 p=S/file;t=strip(p.read_text(encoding='utf-8'),'experience-related');insert=f'<section class="portal-container experience-related" data-reveal><h2>{title}</h2><p>{copy}</p><a href="{url}">{label} ↗</a><a href="{url2}">{label2} →</a></section>';t=t.replace('</main>','<!-- experience-related -->'+insert+'<!-- /experience-related --></main>');p.write_text(t,encoding='utf-8')

# Gallery's enhanced controls are inside the real gallery, not a second disconnected collection.
p=S/'lookbook.html';t=p.read_text(encoding='utf-8');t=strip(t,'experience-gallery')
t=t.replace('<div id="editorial-gallery"', '<!-- experience-gallery --><div class="gallery-personal"><button type="button" data-gallery-filter="saved" aria-pressed="false">Мои фотографии <span id="photo-saved-count">0</span></button><div role="group" aria-label="Размер фотографий"><button type="button" data-gallery-density="standard" aria-pressed="true">Сетка</button><button type="button" data-gallery-density="large" aria-pressed="false">Крупнее</button></div><p class="experience-small">Сохранённое доступно в этом браузере.</p></div><!-- /experience-gallery --><div id="editorial-gallery"',1)
p.write_text(t,encoding='utf-8')

p=S/'wardrobe.html';t=strip(p.read_text(encoding='utf-8'),'experience-shelf');t=re.sub(r'(<main[^>]*>)',lambda m:m[1]+'<!-- experience-shelf --><nav class="experience-nav portal-container" aria-label="Ваши подборки"><a href="lookbook.html?filter=saved">Сохранённые фотографии →</a><a href="journal.html?topic=saved">Читать позже →</a><span class="experience-small">Подборки хранятся в этом браузере.</span></nav><!-- /experience-shelf -->',t,count=1);p.write_text(t,encoding='utf-8')
p=S/'privacy.html';t=strip(p.read_text(encoding='utf-8'),'experience-privacy');t=t.replace('</main>','<!-- experience-privacy --><section class="portal-container experience-related"><h2>Подборки и место чтения</h2><p>Сохранённые статьи, фотографии, размер текста и место чтения хранятся локально в этом браузере. Они не отправляются в базу ТОНКО и не синхронизируются между устройствами. Очистка данных сайта удаляет эти настройки. В приватном режиме браузер может не сохранять их после закрытия окна.</p></section><!-- /experience-privacy --></main>');p.write_text(t,encoding='utf-8')
p=S/'sources.html';t=p.read_text(encoding='utf-8').replace('15 брендов','17 брендов');t=strip(t,'experience-sources');t=t.replace('</main>','<!-- experience-sources --><section class="portal-container experience-related"><h2>Журнал и архив: выпуск 01</h2><p>Изучены Cecilia de Rafael, Calzedonia, FALKE, Gabriella, Golden Lady, OMSA, NOQ, Philippe Matignon, SPANX и Bracatus. Первые девять использованы как источники сведений о компаниях и изделиях; Bracatus — как ориентир журнальной структуры. Статьи ТОНКО написаны отдельно, ссылки приведены в конце каждого материала.</p><p>В фотоколлекцию добавлены 13 изображений: десять каталожных кадров и три архивные фотографии FALKE. Архивные события сопровождаются отдельной подписью о возрасте снимка; современные фотографии не выдаются за исторические.</p><a href="journal.html">Материалы и источники →</a></section><!-- /experience-sources --></main>');p.write_text(t,encoding='utf-8')
(S/'data/photos.js').write_text('window.PHOTO_DATA = '+json.dumps([m for m in M.values() if m['category'] not in ('business','archive')],ensure_ascii=False,indent=2)+';\n',encoding='utf-8')

nav=[('journal.html','Журнал'),('brands.html','Бренды'),('lookbook.html','Галерея'),('men.html','Мужчинам'),('leggings.html','Легинсы'),('business.html','Индустрия'),('guide.html','Как выбрать'),('search.html','Поиск')]
for p in S.glob('*.html'):
 t=p.read_text(encoding='utf-8');current='journal.html' if p.name.startswith('read-') else p.name
 n=''.join(f'<a href="{u}"'+(' class="active" aria-current="page"' if u==current else '')+f'>{label}</a>' for u,label in nav)
 t=re.sub(r'(<nav\b[^>]*class="portal-nav"[^>]*>).*?</nav>',lambda m:m[1]+n+'</nav>',t,count=1,flags=re.S)
 if 'href="experience.css"' not in t:t=t.replace('</head>','<link rel="stylesheet" href="experience.css"></head>')
 t=re.sub(r'<script src="experience\.js[^\"]*"[^>]*></script>','',t)
 t=t.replace('</body>','<script src="experience.js?v=20261117-17"></script></body>')
 # Search consumes the journal index synchronously; place it before its consumer.
 t=re.sub(r'<script src="data/journal\.js[^\"]*"[^>]*></script>','',t)
 if '<script src="tools.js' in t:t=t.replace('<script src="tools.js','<script src="data/journal.js?v=20261117-17"></script><script src="tools.js',1)
 else:t=t.replace('<script src="experience.js?v=20261117-17"></script>','<script src="data/journal.js?v=20261117-17"></script><script src="experience.js?v=20261117-17"></script>',1)
 p.write_text(t,encoding='utf-8')
print(f'Built journal, {len(STORIES)} articles, texture studio and {len(CHRONICLE)} archive events; linked all pages.')
