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
    form=choices('occasion','Куда собираетесь?',[('daily','На каждый день'),('evening','На выход'),('under','Под брюки'),('sport','На тренировку')])
    form+=choices('look','Какой эффект нравится?',[('sheer','Прозрачность'),('opaque','Плотная фактура'),('pattern','Рисунок')])
    form+=choices('weather','Какие будут условия?',[('inside','В помещении'),('mild','В тёплую погоду'),('cold','На улице в холод')])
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
    chapters=[('picker','Подбор'),('photo-lab','Сравнение'),('den-lab','Шкала DEN'),('motion-room','Видео'),('anatomy','Посадка'),('care','Уход и цена'),('quiz','Тест')]
    nav='<nav class="chapter-nav studio-nav" aria-label="Содержание мастерской">'+''.join(f'<a href="#{key}">{label}</a>' for key,label in chapters)+'<a href="fitting.html">Примерочная →</a><span id="tonko-help-slot"></span></nav>'
    picker=f'''
    <section class="portal-container studio-section" id="picker">
      <div class="studio-heading"><p class="portal-eyebrow">01 / Подбор</p><h2>Пара под ваш день</h2>
        <p>Измените любой из четырёх ответов. Подбор обновится сразу.</p>
      </div>
      <div class="studio-picker">
        <form id="studio-picker">
          {form}
          <a class="studio-result-jump" href="#studio-choice-preview">Мой выбор ↓</a>
          <div class="studio-form-actions"><button type="button" id="studio-save">Сохранить выбор</button><button type="reset">Сбросить</button></div>
          <p id="studio-save-status" class="studio-small" role="status">Выбор можно сохранить в этом браузере.</p>
        </form>
        <aside id="studio-choice-preview" class="studio-result" aria-label="Ваш ориентир" tabindex="-1">
          <figure id="studio-choice-photo">{image('wolford-1')}<figcaption>{credit('wolford-1')}</figcaption></figure>
          <div id="studio-result" aria-live="polite"><h3>Прозрачная пара</h3><p>Проверьте посадку и мысок в вашей обуви.</p><a href="read-product-card.html">Как прочитать карточку модели →</a></div>
        </aside>
      </div>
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
        <div class="studio-heading"><p class="portal-eyebrow">02 / Фотолаборатория</p><h2>Сравните две пары</h2>
          <p>Проведите по снимку или сдвиньте ползунок. Чтобы увидеть оба кадра целиком, нажмите «Рядом».</p>
        </div>
        <div class="studio-compare-options" role="group" aria-label="Выбрать фотографии">
          <button type="button" data-compare="surface" aria-pressed="true">Фактура и блеск</button>
          <button type="button" data-compare="den" aria-pressed="false">10 и 20 DEN</button>
          <button type="button" data-compare="pattern" aria-pressed="false">Кружево и ромбы</button>
        </div>
        <div class="studio-photo-lab"><div>
          <div class="studio-compare-stage" id="studio-compare-stage">
            {image('cdr-gloss',attrs='id="compare-back"')}
            <div id="compare-front">{image('wolford-3')}</div>
            <div id="compare-line" aria-hidden="true"><span>↔</span></div>
          </div>
          <div id="photo-control">
            <label class="studio-range" for="photo-boundary">Граница сравнения <output id="photo-boundary-value">50%</output></label>
            <input id="photo-boundary" type="range" min="0" max="100" value="50" aria-describedby="compare-note">
          </div>
          <div class="studio-form-actions"><button type="button" id="compare-mode" aria-pressed="false">Рядом</button><button type="button" id="compare-reset">Вернуть в центр</button></div>
        </div>
        <div class="studio-compare-copy">
          <p class="portal-eyebrow">На что смотреть</p><h3 id="compare-title">Как полотно ловит свет</h3>
          <p id="compare-note">Обратите внимание на светлые полосы и участки натяжения.</p>
          <div id="compare-credits">{credit('wolford-3')}{credit('cdr-gloss')}</div>
          <a href="textures.html">Рассмотреть под лупой →</a>
        </div></div>
      </div>
    </section>'''
    clips=''
    for key,caption in [('snag-motion','Рассмотрите, как меняются петли и прозрачность при движении.'),('snag-details','Посмотрите, как цвет колготок работает вместе с обувью и одеждой.')]:
        v=videos[key]
        if v.get('provider')!='native' or not v.get('streamUrl','').startswith('https://snagtights.com/cdn/shop/videos/'):
            raise ValueError('Unverified native clip')
        clips+=f'''<article class="studio-clip"><div class="studio-video-frame"><video playsinline muted controls preload="none" poster="{H(v['thumbnail'])}" data-stream="{H(v['streamUrl'],quote=True)}" aria-label="{H(v['title'],quote=True)}"></video><button class="studio-video-start" type="button">▶ Смотреть</button></div><div><p class="portal-eyebrow">Видеопетля · {round(v['duration'])} секунд · Snag</p><h3>{H(v['title'])}</h3><p>{caption}</p><label class="studio-loop"><input type="checkbox" data-loop> Повторять как GIF</label><p class="studio-video-status" role="status">Запускается по нажатию, без звука.</p><a href="{H(v['url'],quote=True)}" target="_blank" rel="noopener noreferrer">Оригинал на Snag ↗</a></div></article>'''
    motion=f'''<section class="portal-container studio-section" id="motion-room"><div class="studio-heading"><p class="portal-eyebrow">03 / Живые детали</p><h2>Ткань в движении</h2><p>Запустите ролик и поставьте на паузу в момент шага. Обратите внимание на участки натяжения.</p></div><div class="studio-clips">{clips}</div><a class="studio-more" href="videos.html">Больше обзоров и примерок в видеотеке →</a></section>'''
    den='''<section class="portal-section editorial-band" id="den-lab"><div class="portal-container"><div class="studio-heading"><p class="portal-eyebrow">Опыт / DEN</p><h2>Как меняется прозрачность</h2><p>Слева всегда 20 DEN. Справа меняйте плотность нити и растяжение. Посмотрите, насколько хорошо читаются буквы за полотном.</p></div>
      <div class="den-studio">
      <div class="den-controls">
        <label for="lab-den">Линейная плотность <output id="lab-den-number">20 DEN</output></label><input id="lab-den" type="range" min="5" max="120" step="5" value="20"><div class="preset-row"><button type="button" data-den="10">10</button><button type="button" data-den="20">20</button><button type="button" data-den="40">40</button><button type="button" data-den="80">80</button><button type="button" data-den="120">120 DEN</button></div>
        <label for="lab-tone">Оттенок основы<select id="lab-tone"><option value="light">Светлый</option><option value="medium">Средний</option><option value="deep">Тёмный</option></select></label>
        <label for="lab-stretch">Условное растяжение <output id="lab-stretch-number">1×</output></label><input id="lab-stretch" type="range" min="100" max="150" value="100"><button type="button" id="stretch-demo">Показать растяжение</button>
        <p id="lab-den-text" aria-live="polite"></p><p class="tonko-note">DEN показывает, сколько граммов весят 9 км нити. Здесь показана условная схема. На вид реальной пары влияют вязка, цвет, освещение и размер.</p></div>
      <div class="den-comparison"><div><span>20 DEN · образец</span><div class="fabric-swatch reference"><span>ТОНКО</span><i></i></div></div><div><span id="lab-current-label">20 DEN · ваш выбор</span><div class="fabric-swatch variable"><span>ТОНКО</span><i></i></div></div></div></div></div></section>'''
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
    config={'photos':{k:{field:p[field] for field in ('image','alt','width','height','source','author','srcset')} for k,p in media.items() if k in ['wolford-1','wolford-3','tummy','cdr-gloss','noq-lace','ss-argyle','swedish-rib','nike-leggings','style-nylo-white-shirt','campaign-red']}}
    version=sha256((SITE/'editorial.js').read_bytes()).hexdigest()[:12]
    text=re.sub(r'src="editorial\.js(?:\?v=[^"]*)?"',f'src="editorial.js?v={version}"',text)
    text=text.replace('assistant.css?v=2','assistant.css?v=3').replace('assistant.js?v=2','assistant.js?v=3')
    text=re.sub(r'<!-- guide-studio:.*?<!-- /guide-studio -->','',text,flags=re.S)
    for name,tag in [('guide-studio.css','style'),('guide-practice.css','style'),('guide-studio.js','script')]:
        version=sha256((SITE/name).read_bytes()).hexdigest()[:12]
        if tag=='style':text=text.replace('</head>',f'<!-- guide-studio:style --><link rel="stylesheet" href="{name}?v={version}"><!-- /guide-studio --></head>')
        else:
            seed=json.dumps(config,ensure_ascii=False).replace('<','\\u003c')
            text=text.replace('</body>',f'<!-- guide-studio:script --><script type="application/json" id="guide-studio-data">{seed}</script><script src="{name}?v={version}" defer></script><!-- /guide-studio --></body>')
    path.write_text(text,encoding='utf-8')
    print('Built visual guide: cover, picker, photo comparison, DEN, videos, fit, care and quiz')


if __name__=='__main__':build()
