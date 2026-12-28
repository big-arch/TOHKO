"""The photography and YouTube chapters of the fitting guide."""
from html import escape as esc
from pathlib import Path
import json
import re

from film_notes import note_markup, notes_by_id

SERIES = Path(__file__).parent / "series"
COVERS = [
    ("l34_0", "l34_5", "Глянцевое полотно"),
    ("l39_0", "l39_1", "Сердца на прозрачном фоне"),
    ("sw27_0", "sw27_3", "Шоколадный сатин"),
    ("sw6_1", "sw6_3", "Светлая сетка"),
]
FILMS = [
    ("zeWAPE2rf5I", "Задний шов · Emma S", "Посмотрите, как выровнять линию над пяткой. Под видео — разбор на русском."),
    ("MOBged3KuKU", "Одежда и обувь", "Сравните цвет обуви с колготками и найдите сочетание для своей длины юбки."),
    ("DE76_M8_hfc", "Бесшовный верх · Emma S", "Сравните линию пояса и центральную часть Wolford Fatal 15."),
    ("_O2yaw1Nk5U", "Плотность", "Сопоставьте просвет на колене у тонкой и плотной пары в одном ролике."),
    ("P7dGRVO50Ps", "Два слоя · Emma S", "Красный и песочный оттенки вместе. Посмотрите, что меняется при наложении."),
    ("klDYMnu2QV0", "Две модели Wolford", "Сравните глянцевый отсвет у Neon 40 и Satin Touch 20 в одном видео."),
    ("Pq2a9lr_CDc", "Блеск", "Рассмотрите две глянцевые пары разной плотности под одним светом."),
    ("F3wGbRa1WzM", "Мужчинам", "Посмотрите, какие вопросы стоит задать себе до покупки первой пары."),
    ("Si1bp6ZMtRQ", "Для зала", "Присмотритесь к положению швов и тому, как легинсы облегают фигуру."),
    ("UgubsH1t9jA", "Для прохлады · Emma S", "Посмотрите, как цвет утеплённых колготок сочетается с зимней одеждой."),
    ("VKc3xBz4EmI", "Оттенок Moreno", "Сравните две модели одного оттенка у Blossom Mayy."),
    ("fGWEw4WJOQc", "На вечер · Emma S", "В этом выпуске можно увидеть оттенок Black/Gold при смене позы."),
    ("3UqUrR1QGbM", "Как надевать", "Обратите внимание, как автор собирает ткань в руках перед надеванием."),
    ("dKSAbgZ8JA8", "После носки", "Сравните рекомендации по уходу со значками на этикетке своей пары."),
]
def read(path):
    return json.loads(path.read_text("utf-8"))


def albums(site):
    rows = read(SERIES / "choice-photos.json")
    stories = read(SERIES / "choice-stories.json")
    catalogue = {p["id"]: p for p in read(site / "data/label-collection.json")["items"]}
    photos = {}
    for key, row in rows.items():
        entry = catalogue[row["product"]]
        width, height = row["width"], row["height"]
        files = {n: f"assets/choice/{key}-{n}.webp" for n in (480, 900, width)}
        if (width < 1200 or height < 1440 or not entry["source"].startswith("https://")
                or not row["original"].startswith("https://cdn.shopify.com/")
                or not all((site / path).is_file() for path in files.values())):
            raise ValueError(f"Incomplete studio photo: {key}")
        photos[key] = dict(image=files[width], width=width, height=height, alt=row["alt"],
                           author=entry["brand"], source=entry["source"], model=entry["model"],
                           den=entry.get("den"), product=row["product"], srcset=", ".join(f"{path} {n}w" for n, path in files.items()))
    for group in stories:
        for item in group["items"]:
            a, b = item["shots"]
            if a == b or photos[a]["product"] != photos[b]["product"]:
                raise ValueError(f"Unmatched photographs: {a}, {b}")
    return photos, stories


def cover(img, photos):
    a, b, title = COVERS[0]
    def panel(key, sizes, priority):
        p = photos[key]
        return f'''<a class="choice-shot" data-choice-shot="{key}" href="{p['image']}">
             {img(key, True, priority, sizes)}<span aria-hidden="true">＋</span></a>'''
    return f'''<section class="portal-container choice-hero" aria-labelledby="choice-heading">
      <div class="choice-intro">
        <p class="issue-kicker">Фотогид ТОНКО</p>
        <h1 id="choice-heading">Как выбрать<br><em>колготки</em></h1>
        <p>Примерьте колготки на 3D-модели. Сравните плотность, цвет и блеск на фотографиях и подберите пару к своей одежде.</p>
        <div class="studio-links"><a class="studio-primary" href="#simulator">Примерить в 3D ↓</a><a href="#examples">Фотогид</a><a href="#picker">Подобрать пару</a></div>
      </div>
      <figure class="choice-diptych" aria-label="Одна модель, два ракурса">
        <div>{panel(a, '(max-width:760px) 54vw, 37vw', 'fetchpriority="high"')}
             {panel(b, '(max-width:760px) 40vw, 26vw', '')}</div>
        <figcaption><div aria-live="polite"><a href="catalog.html?product={photos[a]['product']}">{esc(photos[a]['author'])} · {title} →</a></div>
        <div class="choice-arrows" hidden><button type="button" data-step="-1" aria-label="Предыдущая модель">←</button>
          <span>01 / {len(COVERS):02d}</span><button type="button" data-step="1" aria-label="Следующая модель">→</button></div></figcaption>
      </figure>
    </section>'''


def examples(img, photos, stories):
    pills, panels = [], []
    for group in stories:
        slug = group["slug"]
        pills.append(f'''<button type="button" data-story="{slug}" aria-pressed="false" aria-controls="examples-{slug}">{esc(group["tab"])}</button>''')
        cards = []
        for row in group["items"]:
            key, second = row["shots"]
            item = photos[key]
            picture = img(key, sizes="(max-width: 760px) 46vw, (max-width: 1120px) 32vw, 24vw")
            cards.append(f'''<article class="choice-example">
              <a class="choice-shot" data-choice-shot="{key}" data-angles="{key} {second}" href="{item['image']}">{picture}<span aria-hidden="true">＋</span></a>
              <p class="choice-mark">{esc(row['tag'])}</p><h3>{esc(row['caption'])}</h3>
              <p>{esc(row['tip'])}</p>
              <a class="choice-item-link" aria-label="Модель в каталоге · {esc(item['author'])} {esc(item['model'])}" href="catalog.html?product={item['product']}">{esc(item['author'])} <span>→</span></a>
            </article>''')
        panels.append(f'''<section class="choice-panel" data-panel="{slug}" id="examples-{slug}" aria-labelledby="choice-topic-{slug}">
            <div class="choice-context"><h3 id="choice-topic-{slug}">{esc(group['title'])}</h3><p>{esc(group['guide'])}</p></div>
            <div class="choice-four">{''.join(cards)}</div></section>''')
    return f'''<section class="portal-container choice-library" id="examples">
      <div class="choice-library-top"><h2>На ноге и в деталях</h2>
      <div class="choice-view" role="group" aria-label="Ракурс всех фотографий" hidden>
        <button type="button" data-angle="0" aria-pressed="true">Общий план</button>
        <button type="button" data-angle="1" aria-pressed="false">Второй ракурс</button>
      </div></div>
      <div class="choice-chips" role="group" aria-label="Выберите тему фото" hidden>{''.join(pills)}</div>
      {''.join(panels)}
      <div class="choice-tail" hidden><button type="button" class="choice-next">К следующей теме →</button><a href="#photo-lab">Сравнить две пары ↓</a></div>
    </section>'''


def cinema(videos):
    """Use locally stored official YouTube posters. Connect on explicit play only."""
    notes = notes_by_id(videos)
    articles = ''.join(note_markup(notes[key], videos, True) for key, _, _ in FILMS if key in notes)
    queue = []
    for index,(key, label, note) in enumerate(FILMS):
        v = videos[key]
        if (v.get("provider") != "youtube" or not re.fullmatch(r"[\w-]{11}", key, re.ASCII)
                or v["url"] != "https://www.youtube.com/watch?v=" + key or v["thumbnailWidth"] < 1200):
            raise ValueError(f"Invalid guide film or poster: {key}")
        queue.append(f'''<a href="videos.html?video={key}#video-player" class="choice-film" data-film="{key}"
             data-advice="{esc(note)}" data-lang="{esc(v['language'])}" data-by="{esc(v['author'])}" {'aria-current="true"' if not index else ''}>
             <img loading="lazy" src="{v['thumbnail']}" width="{v['thumbnailWidth']}" height="{v['thumbnailHeight']}" alt="">
             <span><small>{esc(label)}{' · ' + esc(v['duration']) if v.get('duration') else ''}</small><strong>{esc(v['title'])}</strong></span></a>''')
    first, _, note = FILMS[0]
    v = videos[first]
    return f'''<section class="portal-container studio-section" id="motion-room">
      <div class="studio-heading"><p class="portal-eyebrow">03 / YouTube</p><h2>Посмотрите в движении</h2></div>
      <div class="film-compare choice-more-films">
        <a href="videos.html?channel=sirusly-nylons-youtube">Emma S · @SiruslyNylons →</a>
        <a href="videos.html?section=notes">Все разборы на русском →</a>
      </div>
      <div class="choice-cinema"><div>
        <div class="choice-screen" id="choice-screen">
          <a class="choice-play" href="videos.html?video={first}#video-player">
            <img loading="lazy" src="{v['thumbnail']}" width="{v['thumbnailWidth']}" height="{v['thumbnailHeight']}" alt="">
            <span>▶&ensp; Смотреть со звуком</span>
          </a>
        </div>
        <div class="choice-film-info" aria-live="polite">
          <div><p class="choice-by">{esc(v['author'])} · YouTube</p><button type="button" hidden>Закрыть плеер ×</button></div>
          <h3>{esc(v['title'])}</h3><p class="choice-note">{esc(note)}</p>
        </div>
        {articles}
        <p class="studio-small">Плеер YouTube подключается после нажатия на фото. Иногда YouTube запрашивает вход.</p>
      </div><div class="choice-queue" aria-label="Выпуски YouTube">{''.join(queue)}</div></div>
      <a href="videos.html?topic=reviews#video-library" class="studio-more">Больше обзоров и примерок в видеотеке →</a>
    </section>'''
