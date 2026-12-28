"""Enhance the existing guide with a visual, accessible fitting studio."""
from pathlib import Path
from hashlib import sha256
from html import escape as H
import json
import re

from guide_photos import albums, cover, cinema, examples, COVERS

SITE = Path(__file__).resolve().parents[1] / 'tights-guide'



def build():
    path=SITE/'guide.html';text=path.read_text(encoding='utf-8')
    media={p['id']:p for p in json.loads((SITE/'data/editorial-media.json').read_text(encoding='utf-8'))}
    videos={p['id']:p for p in json.loads((SITE/'data/videos.json').read_text(encoding='utf-8'))}
    collection,stories=albums(SITE)
    media.update(collection)
    def image(key, eager=False, attrs='', sizes='(max-width: 700px) 92vw, 48vw'):
        p=media[key]
        return (f'<img {attrs} src="{H(p["image"])}" srcset="{H(p["srcset"])}" sizes="{sizes}" '
                f'alt="{H(p["alt"])}" width="{p["width"]}" height="{p["height"]}" '
                f'loading="{"eager" if eager else "lazy"}" decoding="async">')

    def credit(key):
        p=media[key]
        return f'<a href="{H(p["source"],quote=True)}" target="_blank" rel="noopener noreferrer">{H(p["author"])} · источник фотографии ↗</a>'

    def choices(name,legend,options):
        return f'<fieldset><legend>{legend}</legend><div class="studio-options">'+''.join(f'<label><input type="radio" name="{name}" value="{value}" {"checked" if n==0 else ""}><span>{label}</span></label>' for n,(value,label) in enumerate(options))+'</div></fieldset>'
    form=choices('occasion','Для какого случая?',[('daily','На каждый день'),('evening','На выход'),('under','Под брюки'),('sport','На тренировку')])
    form+=choices('look','Какой эффект нравится?',[('sheer','Прозрачность'),('opaque','Плотная фактура'),('pattern','Рисунок')])
    form+=choices('weather','Где будете носить?',[('inside','В помещении'),('mild','В тёплую погоду'),('cold','В прохладу')])
    form+=choices('priority','Что важнее при примерке?',[('waist','Удобный пояс'),('seams','Плоские швы'),('wear','Долгая носка')])
    hero=cover(image,media)
    library=examples(image,media,stories)
    lens=f'''<section class="portal-container choice-loupe">
      <div><p class="issue-kicker">Лупа</p><h2>Три узора на одном фото</h2>
        <p>Переключайте мотивы и сравнивайте, сколько места они занимают над плотной частью колготок. Откройте тот же рисунок в примерочной.</p>
        <a class="choice-source" href="sources.html#photography">Снимок из подборки ТОНКО ↗</a></div>
      <figure class="studio-cover">
        <div class="studio-glass">
          {image('campaign-red',False,'',sizes='(max-width: 700px) 190vw, 95vw')}
          <div class="studio-lens" aria-hidden="true">{image('campaign-red',False,sizes='(max-width: 700px) 190vw, 95vw')}</div>
          <button id="pattern-tour" type="button" hidden>Показать узоры</button>
        </div>
        <figcaption>
          <div role="group" aria-label="Увеличить рисунок на фото">
            <button data-motif="dot" type="button" aria-pressed="true">Горошек</button>
            <button data-motif="net" type="button" aria-pressed="false">Сетка</button>
            <button data-motif="star" type="button" aria-pressed="false">Звёзды</button>
          </div>
          <a id="motif-fit" href="fitting.html?print=dot&amp;den=20">Примерить горошек →</a>
        </figcaption>
      </figure>
    </section>'''
    simulator=Path(__file__).with_name('guide-simulator.html').read_text('utf-8')
    # A real pair in two views stays available without JavaScript or WebGL.
    pair=''.join(f'<a class="choice-shot" data-choice-shot="{key}" href="{media[key]["image"]}">'
                 f'{image(key,sizes="(max-width: 760px) 44vw, 24vw")}<span aria-hidden="true">＋</span></a>'
                 for key in ('t48_6','t48_3'))
    simulator=simulator.replace('<!-- photo pair -->',pair)
    chapters=[('simulator','Симулятор 3D'),('examples','Фотогид'),('picker','Подбор'),('photo-lab','Сравнение'),('den-lab','Лаборатория DEN'),('motion-room','Видео'),('anatomy','Посадка'),('care','Уход и цена'),('quiz','Тест')]
    nav='<nav class="chapter-nav studio-nav" aria-label="Содержание мастерской">'+''.join(f'<a href="#{key}">{label}</a>' for key,label in chapters)+'<a href="fitting.html">Примерочная →</a><span id="tonko-help-slot"></span></nav>'
    picker=f'''
    <section class="portal-container studio-section" id="picker">
      <div class="studio-heading"><p class="portal-eyebrow">01 / Подбор</p><h2>Пара под ваш стиль</h2>
        <p>Меняйте ответы, чтобы увидеть образ и получить советы по примерке.</p>
      </div>
      <div class="studio-picker">
        <form id="studio-picker">
          <a class="studio-result-jump" href="#studio-choice-preview">
            {image("t48_6",sizes="76px")}{image("l80_0",sizes="36px",attrs='class="jump-detail"')}<span><strong></strong><small></small><b>Смотреть образ ↓</b></span>
          </a>
          {form}
          <div class="studio-form-actions"><button type="button" id="studio-save">Сохранить выбор</button><button type="reset">Сбросить</button></div>
          <p id="studio-save-status" class="studio-small" role="status">Выбор можно сохранить в этом браузере.</p>
        </form>
        <aside id="studio-choice-preview" class="studio-result" aria-label="Ваш ориентир" tabindex="-1">
          <figure id="studio-choice-photo">
            <a href="{media["t48_6"]["image"]}">{image('t48_6',sizes='(max-width:700px) 90vw, 30vw')}<span>Увеличить ＋</span></a>
            <figcaption>Пример образа</figcaption>
          </figure>
          <div id="studio-result" aria-live="polite" aria-atomic="true">
            <p class="portal-eyebrow">Для начала · 20 DEN</p>
            <h3>Прозрачная пара</h3>
            <p id="choice-style">Сравните оттенок на голени и на согнутом колене при дневном свете.</p>
            <p id="choice-weather"></p>
            <div id="choice-detail"><a href="{media['l80_0']['image']}" aria-label="Увеличить деталь">{image("l80_0",sizes="140px")}</a><p><strong></strong><span></span></p></div>
            <a class="studio-primary" href="read-product-card.html">Как прочитать карточку модели →</a>
            <a id="choice-fit" href="fitting.html?den=20&amp;print=plain">Примерить →</a>
          </div>
          <div id="choice-next"><a id="choice-sim" href="#simulator" hidden>На модели в 3D ↑</a><a id="choice-lab" href="#den-lab">Посмотреть ткань</a><a id="choice-read" href="read-construction.html">Как проверить посадку →</a></div>
        </aside>
      </div>
      <dialog id="studio-zoom" aria-labelledby="zoom-caption">
        <header><p id="zoom-caption"></p><button type="button" autofocus>Закрыть ×</button></header>
        <div tabindex="0" role="region" aria-label="Фотография с прокруткой"></div>
        <footer><button type="button" aria-pressed="false">Крупнее ×2</button><button type="button" id="choice-switch" hidden>Другой ракурс</button><a target="_blank" rel="noopener">Оригинал ↗</a></footer>
      </dialog>
      <section id="choice-also" aria-labelledby="more-choices-title" hidden>
        <h3 id="more-choices-title">Ещё три примера</h3>
        <div></div>
      </section>
      <details class="studio-size">
        <summary>Как проверить размер перед покупкой</summary>
        <ol>
          <li>Откройте таблицу именно этой модели. Найдите свои параметры на её шкалах. У одной марки это рост и вес, у другой может понадобиться обхват бёдер.</li>
          <li>Попали на границу двух размеров? Сверьтесь с подсказкой производителя. Одинаковая буква у разных марок может означать разную посадку.</li>
          <li>При примерке согните ногу и сядьте. Проверьте, не скатывается ли пояс и хватает ли длины до шагового шва.</li>
        </ol>
        <a href="read-product-card.html#section-size">Что проверить в карточке товара →</a>
      </details>
    </section>'''
    compare=f'''
    <section class="studio-band" id="photo-lab">
      <div class="portal-container studio-section">
        <div class="studio-heading"><p class="portal-eyebrow">02 / Сравнение на фото</p><h2>Какую пару выбрать?</h2>
          <p>Выберите, что важно для вашего комплекта. Нажмите на снимок, чтобы рассмотреть детали.</p>
        </div>
        <div class="studio-compare-options" role="group" aria-label="Что сравнить">
          <button type="button" data-compare="den" aria-pressed="true">20 или 60 DEN</button>
          <button type="button" data-compare="hem" aria-pressed="false">Под мини</button>
          <button type="button" data-compare="surface" aria-pressed="false">Матовые или с блеском</button>
          <button type="button" data-compare="pattern" aria-pressed="false">Горошек или сетка</button>
          <button type="button" data-compare="tone" aria-pressed="false">Два оттенка 15 DEN</button>
          <button type="button" data-compare="men" aria-pressed="false">Под мужские шорты</button>
        </div>
        <div class="studio-photo-lab">
          <div class="compare-photos">
            <div class="studio-compare-stage is-pair" id="studio-compare-stage" data-pair="den">
              <div id="compare-front">{image('t48_3')}</div>
              <div id="compare-back">{image('t49_6')}</div>
              <div id="compare-line" aria-hidden="true"><span>↔</span></div>
            </div>
            <div id="compare-zoom">
              <a href="{media['t48_3']['image']}">20 DEN</a><a href="{media['t49_6']['image']}">60 DEN</a>
            </div>
            <div id="photo-control" hidden>
              <label for="photo-boundary" class="studio-range">Доля кадра первого оттенка <output id="photo-boundary-value" for="photo-boundary">50%</output></label>
              <input id="photo-boundary" type="range" min="0" max="100" value="50">
            </div>
            <div class="studio-form-actions">
              <button type="button" id="compare-mode" aria-controls="studio-compare-stage photo-control">Наложить снимки</button>
              <button type="button" id="compare-reset" hidden>Вернуть в центр</button>
            </div>
          </div>
          <div class="studio-compare-copy" aria-live="polite">
            <h3 id="compare-title">Сколько видно кожи в чёрных колготках?</h3>
            <div id="compare-verdict"></div>
            <p id="compare-note">Сравните цвет на голени и на сгибе колена у двух чёрных пар Threads.</p>
            <a id="compare-read" href="read-product-card.html">Как читать карточку модели →</a>
            <div id="compare-credits">{credit('t48_3')}{credit('t49_6')}</div>
          </div>
        </div>
      </div>
    </section>'''
    motion=cinema(videos)
    den=Path(__file__).with_name('guide-fabric.html').read_text('utf-8')
    anatomy=f'''
    <section class="portal-container studio-section" id="anatomy">
      <div class="studio-heading"><p class="portal-eyebrow">04 / Посадка</p><h2>Где проверить посадку</h2>
        <p>Выберите деталь. Метка покажет её на колготках, а в круге появится крупный план.</p>
      </div>
      <div class="anatomy-layout">
        <figure>
          <div class="studio-map">
            {image('wolford-4',sizes='(max-width: 700px) 170vw, 970px')}
            <div class="studio-pin" aria-hidden="true"></div>
            <div class="studio-detail" aria-hidden="true">{image('wolford-4',sizes='(max-width: 700px) 170vw, 970px')}</div>
          </div>
          <figcaption>Individual 10 · {credit('wolford-4')}</figcaption>
        </figure>
        <div>
          <div class="editorial-filters" role="group" aria-label="Детали колготок">
            {''.join(f'<button type="button" data-part="{key}" aria-pressed="{str(key=="waist").lower()}">{label}</button>' for key,label in [('waist','Пояс'),('seam','Швы'),('gusset','Ластовица'),('toe','Мысок'),('leg','Длина')])}
          </div>
          <div aria-live="polite" class="choice-result" id="part-detail"></div>
          <a id="choice-inspect" class="choice-shot" href="{media['l80_0']['image']}" data-choice-shot="l80_0">{image('l80_0',sizes='260px')}<span aria-hidden="true">＋</span></a>
          <a class="editorial-link" href="atlas.html">Разобрать проблему посадки →</a>
        </div>
      </div>
    </section>'''
    practice=Path(__file__).with_name('guide-practice.html').read_text('utf-8')
    sources='''<div class="portal-container studio-sources"><p>Фото обложки — <a href="https://lesbelles.co/products/semi-gloss" target="_blank" rel="noopener noreferrer">Les Belles</a>. В фотогиде каждая пара связана с карточкой и источником. Сведения о конструкции и плотности —  <a href="https://www.wolford.com/en-ie/tights-and-hosiery/shop-by-category/tights/individual-10-tights-183827005.html" target="_blank" rel="noopener noreferrer">Wolford Individual 10</a> и <a href="https://swedishstockings.com/products/tuva-sculpting-tights-black" target="_blank" rel="noopener noreferrer">Swedish Stockings Tuva 20</a>. Советы по уходу от <a href="https://snagtights.eu/blogs/snag-it-yourself/how-to-care-for-your-tights-to-help-them-last-longer" target="_blank" rel="noopener noreferrer">Snag</a>. Указания на ярлыке конкретной пары имеют приоритет. Посадка зависит от модели и размера. Медицинские компрессионные изделия требуют отдельного подбора.</p></div>'''
    body=hero+nav+simulator+library+picker+compare+lens+den+motion+anatomy+practice+sources
    text=re.sub(r'<title>.*?</title>', '<title>Как выбрать колготки — фотогид по плотности, цвету и посадке · ТОНКО</title>',text,count=1)
    description="Примерьте колготки в 3D, потяните ткань и сравните оттенки, блеск и DEN. В фотогиде — реальные модели в двух ракурсах, советы по посадке и видео."
    for key, value in [('og:title','Как выбрать колготки · Фотогид ТОНКО'),('description',description),
                       ('og:description',description),('og:image','https://big-arch.github.io/TOHKO/'+media[COVERS[0][0]]['image']),
                       ('og:image:alt',media[COVERS[0][0]]['alt'])]:
        text=re.sub(r'(<meta (?:name|property)="'+key+r'" content=")[^"]*"', lambda m:m[1]+H(value)+'"', text)
    text=re.sub(r'<main\b[^>]*>.*?</main>','<main id="content">'+body+'</main>',text,flags=re.S)
    photo_ids=set('wolford-1 wolford-2 wolford-3 wolford-4 wolford-5 campaign-red tezenis nike-leggings'.split())
    config={'photos':{k:{field:p[field] for field in ('image','alt','width','height','source','author','srcset')} for k,p in media.items() if k in photo_ids}}
    config['photos'].update(collection)
    config['covers']=COVERS
    config['fabricVersion']=sha256((SITE/'guide-fabric.mjs').read_bytes()).hexdigest()[:12]
    config['simulator']={name:sha256((SITE/name).read_bytes()).hexdigest()[:12]
                         for name in ('guide-figure.mjs','guide-renderer.mjs')}
    products=json.loads((SITE/'data/catalog.json').read_text('utf-8'))['items']
    config['catalogDen']=sorted({p['den'] for p in products if p['productKind']=='колготки' and p.get('den')})
    version=sha256((SITE/'editorial.js').read_bytes()).hexdigest()[:12]
    text=re.sub(r'src="editorial\.js(?:\?v=[^"]*)?"',f'src="editorial.js?v={version}"',text)
    text=text.replace('assistant.css?v=2','assistant.css?v=3').replace('assistant.js?v=2','assistant.js?v=3')
    text=re.sub(r'<!-- guide-studio:.*?<!-- /guide-studio -->','',text,flags=re.S)
    seed=json.dumps(config,ensure_ascii=False).replace('<','\\u003c')
    for name,tag in [('guide-studio.css','style'),('guide-practice.css','style'),('choice.css','style'),('guide-simulator.css','style'),('video-sound.css','style'),('guide-studio.js','script'),('video-sound.js','script'),('choice.js','script'),('guide-depth.js','script'),('guide-simulator.js','script')]:
        version=sha256((SITE/name).read_bytes()).hexdigest()[:12]
        if tag=='style':text=text.replace('</head>',f'<!-- guide-studio:style --><link rel="stylesheet" href="{name}?v={version}"><!-- /guide-studio --></head>')
        else:
            payload=f'<script type="application/json" id="guide-studio-data">{seed}</script>' if name=='guide-studio.js' else ''
            text=text.replace('</body>',f'<!-- guide-studio:script -->{payload}<script src="{name}?v={version}" defer></script><!-- /guide-studio --></body>')
    path.write_text(text,encoding='utf-8')
    print('Built visual guide: cover, simulator, picker, photo comparison, DEN, videos, fit, care and quiz')


if __name__=='__main__':build()
