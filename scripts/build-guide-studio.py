"""Enhance the existing guide with a visual, accessible fitting studio."""
from pathlib import Path
from hashlib import sha256
from html import escape as H
import json
import re

SITE=Path(__file__).resolve().parents[1]/'tights-guide'


def build():
    path=SITE/'guide.html';text=path.read_text(encoding='utf-8')
    media={p['id']:p for p in json.loads((SITE/'data/editorial-media.json').read_text(encoding='utf-8'))}
    videos={p['id']:p for p in json.loads((SITE/'data/videos.json').read_text(encoding='utf-8'))}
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
    hero=f'''
    <section class="portal-container studio-hero">
      <div class="studio-intro">
        <p class="portal-eyebrow">Мастерская ТОНКО</p>
        <h1>Как выбрать<br><em>колготки</em></h1>
        <p>Подберите пару к одежде и погоде. Сравните на фото блеск, прозрачность и рисунок.</p>
        <div class="studio-links"><a class="studio-primary" href="#picker">Подобрать пару ↓</a><a href="#photo-lab">Сравнить фото</a></div>
      </div>
      <figure class="studio-cover">
        <div class="studio-glass">
          {image('campaign-red',True,'fetchpriority="high"',sizes='(max-width: 700px) 190vw, 95vw')}
          <div class="studio-lens" aria-hidden="true">{image('campaign-red',True,sizes='(max-width: 700px) 190vw, 95vw')}</div>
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
    chapters=[('picker','Подбор'),('photo-lab','Сравнение'),('den-lab','Ткань в 3D'),('motion-room','Видео'),('anatomy','Посадка'),('care','Уход и цена'),('quiz','Тест')]
    nav='<nav class="chapter-nav studio-nav" aria-label="Содержание мастерской">'+''.join(f'<a href="#{key}">{label}</a>' for key,label in chapters)+'<a href="fitting.html">Примерочная →</a><span id="tonko-help-slot"></span></nav>'
    picker=f'''
    <section class="portal-container studio-section" id="picker">
      <div class="studio-heading"><p class="portal-eyebrow">01 / Подбор</p><h2>Пара под ваш стиль</h2>
        <p>Меняйте ответы, чтобы увидеть образ и получить советы по примерке.</p>
      </div>
      <div class="studio-picker">
        <form id="studio-picker">
          <a class="studio-result-jump" href="#studio-choice-preview">
            {image("outfit-soft-knit",sizes="76px")}{image("conte-waist",sizes="36px",attrs='class="jump-detail"')}<span><strong></strong><small></small><b>Смотреть образ ↓</b></span>
          </a>
          {form}
          <div class="studio-form-actions"><button type="button" id="studio-save">Сохранить выбор</button><button type="reset">Сбросить</button></div>
          <p id="studio-save-status" class="studio-small" role="status">Выбор можно сохранить в этом браузере.</p>
        </form>
        <aside id="studio-choice-preview" class="studio-result" aria-label="Ваш ориентир" tabindex="-1">
          <figure id="studio-choice-photo">
            <a href="lookbook.html#photo-outfit-soft-knit">{image('outfit-soft-knit',sizes='(max-width:700px) 90vw, 30vw')}<span>Увеличить ＋</span></a>
            <figcaption>Пример образа</figcaption>
          </figure>
          <div id="studio-result" aria-live="polite" aria-atomic="true">
            <p class="portal-eyebrow">Для начала · 20 DEN</p>
            <h3>Прозрачная пара</h3>
            <p id="choice-style">Сравните оттенок на голени и на согнутом колене при дневном свете.</p>
            <p id="choice-weather"></p>
            <div id="choice-detail">{image("conte-waist",sizes="78px")}<p><strong></strong><span></span></p></div>
            <a class="studio-primary" href="read-product-card.html">Как прочитать карточку модели →</a>
            <a id="choice-fit" href="fitting.html?den=20&amp;print=plain">Примерить →</a>
          </div>
          <div id="choice-next"><a id="choice-lab" href="#den-lab">Посмотреть ткань</a><a id="choice-read" href="read-construction.html">Как проверить посадку →</a></div>
        </aside>
      </div>
      <dialog id="studio-zoom" aria-labelledby="zoom-caption">
        <header><p id="zoom-caption"></p><button type="button" autofocus>Закрыть ×</button></header>
        <div tabindex="0" role="region" aria-label="Фотография с прокруткой"></div>
        <footer><button type="button" aria-pressed="false">Крупнее ×2</button><a>Оригинал ↗</a></footer>
      </dialog>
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
        <div class="studio-heading"><p class="portal-eyebrow">02 / Сравнение на фото</p><h2>В чём разница?</h2>
          <p>Нажмите на снимок, чтобы рассмотреть детали.</p>
        </div>
        <div class="studio-compare-options" role="group" aria-label="Что сравнить">
          <button type="button" data-compare="den" aria-pressed="true">10 или 20 DEN</button>
          <button type="button" data-compare="surface" aria-pressed="false">Матовые или с блеском</button>
          <button type="button" data-compare="pattern" aria-pressed="false">Кружево или ромбы</button>
        </div>
        <div class="studio-photo-lab">
          <div class="compare-photos">
            <div class="studio-compare-stage is-pair" id="studio-compare-stage" data-pair="den">
              <div id="compare-front">{image('wolford-1')}</div>
              <div id="compare-back">{image('tummy')}</div>
              <div id="compare-line" aria-hidden="true"><span>↔</span></div>
            </div>
            <div id="compare-zoom">
              <a href="lookbook.html#photo-wolford-1">10 DEN</a><a href="lookbook.html#photo-tummy">20 DEN</a>
            </div>
            <div id="photo-control" hidden>
              <label for="photo-boundary" class="studio-range">Доля кадра с 10 DEN <output id="photo-boundary-value" for="photo-boundary">50%</output></label>
              <input id="photo-boundary" type="range" min="0" max="100" value="50">
            </div>
            <div class="studio-form-actions">
              <button type="button" id="compare-mode" aria-controls="studio-compare-stage photo-control">Наложить снимки</button>
              <button type="button" id="compare-reset" hidden>Вернуть в центр</button>
            </div>
          </div>
          <div class="studio-compare-copy" aria-live="polite">
            <h3 id="compare-title">Как выбрать под короткую юбку?</h3>
            <div id="compare-verdict"></div>
            <p id="compare-note">У этих моделей отличается и верхняя часть. Посмотрите, где проходит её край.</p>
            <a id="compare-read" href="read-product-card.html">Как читать карточку модели →</a>
            <div id="compare-credits">{credit('wolford-1')}{credit('tummy')}</div>
          </div>
        </div>
      </div>
    </section>'''
    clips=''
    for key,caption in [('snag-motion','Рассмотрите, как меняются петли и прозрачность при движении.'),('snag-details','Посмотрите, как цвет колготок работает вместе с обувью и одеждой.')]:
        v=videos[key]
        if v.get('provider')!='native' or not v.get('streamUrl','').startswith('https://snagtights.com/cdn/shop/videos/'):
            raise ValueError('Unverified native clip')
        clips+=f'''<article class="studio-clip"><div class="studio-video-frame"><video playsinline muted controls preload="none" poster="{H(v['thumbnail'])}" data-stream="{H(v['streamUrl'],quote=True)}" aria-label="{H(v['title'],quote=True)}"></video><button class="studio-video-start" type="button">▶ Смотреть</button></div><div><p class="portal-eyebrow">Видеопетля · {round(v['duration'])} секунд · Snag</p><h3>{H(v['title'])}</h3><p>{caption}</p><label class="studio-loop"><input type="checkbox" data-loop> Повторять как GIF</label><p class="studio-video-status" role="status">Запускается по нажатию, без звука.</p><a href="{H(v['url'],quote=True)}" target="_blank" rel="noopener noreferrer">Оригинал на Snag ↗</a></div></article>'''
    motion=f'''<section class="portal-container studio-section" id="motion-room"><div class="studio-heading"><p class="portal-eyebrow">03 / Живые детали</p><h2>Ткань в движении</h2><p>Запустите ролик и поставьте на паузу в момент шага. Обратите внимание на участки натяжения.</p></div><div class="studio-clips">{clips}</div><a class="studio-more" href="videos.html">Больше обзоров и примерок в видеотеке →</a></section>'''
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
          <a class="editorial-link" href="atlas.html">Разобрать проблему посадки →</a>
        </div>
      </div>
    </section>'''
    practice=Path(__file__).with_name('guide-practice.html').read_text('utf-8')
    sources='''<div class="portal-container studio-sources"><p><a href="sources.html#photography">Фото на обложке из подборки владельца ТОНКО</a>. Описание моделей <a href="https://www.wolford.com/en-ie/tights-and-hosiery/shop-by-category/tights/individual-10-tights-183827005.html" target="_blank" rel="noopener noreferrer">Wolford Individual 10</a> и <a href="https://wolford.ru/catalog/tights/kolgotki62/tummy-20-korrektiruyushchie-kolgotki/" target="_blank" rel="noopener noreferrer">Tummy Control Top 20</a>. Советы по уходу от <a href="https://snagtights.eu/blogs/snag-it-yourself/how-to-care-for-your-tights-to-help-them-last-longer" target="_blank" rel="noopener noreferrer">Snag</a>. Указания на ярлыке конкретной пары имеют приоритет. Посадка зависит от модели и размера. Медицинские компрессионные изделия требуют отдельного подбора.</p></div>'''
    body=hero+nav+picker+compare+den+motion+anatomy+practice+sources
    text=re.sub(r'<main\b[^>]*>.*?</main>','<main id="content">'+body+'</main>',text,flags=re.S)
    photo_ids=set('''wolford-1 wolford-2 wolford-3 wolford-5 tummy cdr-gloss noq-lace adrian-pattern
        swedish-rib nike-leggings campaign-red conte-waist toe wolford-leggings-detail wolford-leggings
        outfit-soft-knit outfit-street-leather outfit-city-heels outfit-lace-lakeside outfit-pattern-walk
        gabriella-arctic golden-lady-studio swedish-lace calzedonia-glitter noq-cocoa tezenis ss-clara ss-argyle
        cdr-gemini'''.split())
    config={'photos':{k:{field:p[field] for field in ('image','alt','width','height','source','author','srcset')} for k,p in media.items() if k in photo_ids}}
    config['photos']['cdr-gloss']['source']='https://www.ceciliaderafael.com/en/tights/eterno-super-lucido-10/'
    config['fabricVersion']=sha256((SITE/'guide-fabric.mjs').read_bytes()).hexdigest()[:12]
    version=sha256((SITE/'editorial.js').read_bytes()).hexdigest()[:12]
    text=re.sub(r'src="editorial\.js(?:\?v=[^"]*)?"',f'src="editorial.js?v={version}"',text)
    text=text.replace('assistant.css?v=2','assistant.css?v=3').replace('assistant.js?v=2','assistant.js?v=3')
    text=re.sub(r'<!-- guide-studio:.*?<!-- /guide-studio -->','',text,flags=re.S)
    seed=json.dumps(config,ensure_ascii=False).replace('<','\\u003c')
    for name,tag in [('guide-studio.css','style'),('guide-practice.css','style'),('guide-studio.js','script'),('guide-depth.js','script')]:
        version=sha256((SITE/name).read_bytes()).hexdigest()[:12]
        if tag=='style':text=text.replace('</head>',f'<!-- guide-studio:style --><link rel="stylesheet" href="{name}?v={version}"><!-- /guide-studio --></head>')
        else:
            payload=f'<script type="application/json" id="guide-studio-data">{seed}</script>' if name=='guide-studio.js' else ''
            text=text.replace('</body>',f'<!-- guide-studio:script -->{payload}<script src="{name}?v={version}" defer></script><!-- /guide-studio --></body>')
    path.write_text(text,encoding='utf-8')
    print('Built visual guide: cover, picker, photo comparison, DEN, videos, fit, care and quiz')


if __name__=='__main__':build()
