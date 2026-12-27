"""Permanent, offline-readable spreads backed by the photo and catalogue snapshots."""
from datetime import date, datetime, timedelta
from html import escape as h
import json
import re

from market_history import comparisons, edition, MSK

NOTES = {
    156429: (
        'Чулки с королевским вензелем',
        'Два светлых хлопковых чулка на чёрном фоне, на подъёме видна мелкая фактура.',
        'Издалека видно только два светлых силуэта на чёрном. Приблизьте снимок и пройдите взглядом от мыска к щиколотке. Над пальцами гладкая вязка уступает место едва заметному узору. Ещё труднее разглядеть задний шов. Именно его тонкость отмечают хранители музея.',
        'Сотрудники музея приобрели чулки во время экспедиции 1927 года. На них есть королевский вензель. По этому знаку хранители предположили, что пару могла носить королева Виктория. В музейном описании эта версия остаётся предположением.',
        'plain', 'ivory'
    ),
    121499: (
        'Куда поворачивает полоска',
        'Европейские шёлковые чулки в узкую синюю и золотистую полоску.',
        'Выберите синюю линию у верхнего края и попробуйте довести её взглядом до пальцев. У щиколотки линии расходятся. Одни огибают пятку, другие продолжаются вдоль подъёма. На подошве полосы кажутся поперечными.',
        'На однотонной паре форму стопы пришлось бы угадывать по контуру. Здесь сам орнамент показывает поворот полотна. Музей относит эти шёлковые чулки к концу XVIII века. В собрание они попали гораздо позже, в 1944 году, как дар Ли Симонсона.',
        'pin', 'ivory'
    ),
    121565: (
        'Цветочная дорожка от щиколотки',
        'Французская пара с петельками у края и цветочной дорожкой на видимой стороне одного чулка.',
        'Две стороны одной пары дают совершенно разный рисунок. Слева на фотографии узкий цветочный побег поднимается от стопы по голени. Справа спокойное светлое полотно, на котором легко проследить контур пятки. В верхней части видны небольшие петли.',
        'В карточке французских чулок XIX века указаны два материала, хлопок и шёлк. Какой из них пошёл на цветы, по одной фотографии определить нельзя. Попробуйте мысленно закрыть остальную часть пары краем юбки. Сколько побега останется видно при движении?',
        'flower', 'ivory'
    ),
}


def human_date(value):
    return date.fromisoformat(value[:10]).strftime('%d.%m.%Y')


def records(site):
    path = site / 'data/museum.json'
    if not path.is_file():
        return []
    data = json.loads(path.read_text('utf8'))
    result = []
    for obj in sorted(data['items'], key=lambda x: x['addedAt'], reverse=True):
        n = obj['id']
        if (type(n) is not int or obj.get('publicDomain') is not True or
                obj['source'] != f'https://www.metmuseum.org/art/collection/search/{n}'
                or obj['image'] != f'assets/museum/met-{n}.jpg' or not (site / obj['image']).is_file()):
            continue
        large = f'assets/museum/met-{n}-full.jpg'
        result.append(dict(obj, large=large if obj.get('full') == large and (site / large).is_file() else obj['image']))
    return result


def counterpart(item, rows):
    candidates = [r for r in rows if r['id'] != item['id'] and r['material'] != item['material']]
    return next((r for r in candidates if r['culture'] == item['culture']), candidates[0] if candidates else None)


def caption(item, rows):
    if item['id'] in NOTES:
        return NOTES[item['id']]
    period, culture, material = (item[k] for k in ('period', 'culture', 'material'))
    alternate = counterpart(item, rows)
    title = f'{culture} · {period}'
    first = (f'Музей относит эту пару к собранию Института костюма. В каталоге под номером {item["number"]} '
             f'указан состав — {material}. ')
    fibres = material.split(', ')
    if len(fibres) > 1:
        first += 'Список материалов не раскрывает, из чего связана основа и какие нити пошли на отделку.'
    elif material == 'шёлк':
        first += 'На увеличении ищите блики на сгибах полотна. Где поверхность отражает свет, а где выглядит матовой?'
    elif material == 'хлопок':
        first += 'Приблизьте подъём стопы. Посмотрите, как меняется масштаб петель от пятки к мыску.'
    elif material == 'шерсть':
        first += 'Посмотрите на контуры у края и на пятке. Где можно различить отдельные волокна?'
    else:
        first += 'Проследите за линией от верхнего края к пятке. Как вязка повторяет форму ноги?'
    second = 'По снимку трудно оценить толщину и растяжимость. Хороший ориентир для сравнения — форма пятки.'
    if alternate:
        second = (f'Для сравнения мы выбрали другую пару. {alternate["culture"]} · {alternate["period"]}. '
                  f'Её состав — {alternate["material"]}. Сначала сравните очертания стопы, затем рисунок на голени.')
    return (title, f'Чулки, {culture}, {period}, {material}. The Met.', first, second, 'plain', 'black')


def museum(rows):
    if not rows:
        return ''
    entries, choices = [], []
    for i, row in enumerate(rows):
        ident = 'met-' + str(row['id'])
        title, alt, one, two, pattern, tone = caption(row, rows)
        number = {156429:'Королевский вензель', 121499:'Шёлк в полоску', 121565:'Цветочная дорожка'}.get(row['id'], row['number'])
        choices.append(f'<option value="{ident}">{i+1:02} · {h(number)}</option>')
        added = datetime.fromisoformat(row['addedAt'].replace('Z', '+00:00')).astimezone(MSK).date().isoformat()
        fit = (f'<a href="fitting.html?print={pattern}&amp;tone={tone}&amp;den=40">Примерить современный мотив →</a>'
               if row['id'] in NOTES else '')
        other = counterpart(row, rows)
        if not fit and other:
            fit = f'<a href="#met-{other["id"]}">Сравнить с парой № {h(other["number"])} →</a>'
        entries.append(f'''<article id="{ident}" class="met-record">
  <a href="{row['large']}" class="met-photo" data-met-zoom aria-label="Увеличить. {h(alt)}">
    <img src="{row['image']}" width="{row['width']}" height="{row['height']}" loading="lazy" decoding="async" alt="{h(alt)}">
    <span>Увеличить ＋</span></a>
  <div class="met-copy"><p class="issue-kicker">{h(row['culture'])} · {h(row['period'])}</p>
    <h3>{h(title)}</h3><p>{h(one)}</p><p>{h(two)}</p>
    <p class="met-caption">{h(row['material'].capitalize())} · № {h(row['number'])}<br>
      <a href="{row['source']}" target="_blank" rel="noopener">The Metropolitan Museum of Art ↗</a> · Public Domain<br>
      В архиве ТОНКО с <time datetime="{added}">{human_date(added)}</time></p>
    {fit}
  </div></article>''')
    return f'''<section class="portal-container periodical met-shelf" id="museum" aria-labelledby="met-heading">
  <div class="periodical-head"><div><p class="issue-kicker">Одна вещь из архива · The Met</p>
    <h2 id="met-heading">Музей <em>чулок</em></h2></div>
    <div class="met-controls" hidden><button type="button" data-met-step="-1" aria-label="Предыдущий экспонат">←</button>
    <select aria-label="Выбрать музейную пару">{"".join(choices)}</select>
    <button type="button" data-met-step="1" aria-label="Следующий экспонат">→</button></div></div>
  <div class="met-plates">{"".join(entries)}</div>
  <p class="met-index"><a href="one-from-the-archive.html">Чулки из трёх нитей →</a><a href="archive-blue-silk.html">Золото на синем шёлке →</a></p>
  <dialog class="met-dialog" aria-label="Музейная фотография"><div>
    <button type="button" data-met-more aria-pressed="false">Крупнее ＋</button>
    <button type="button" data-met-close autofocus>Закрыть ×</button></div>
    <div class="met-viewport" tabindex="0" aria-label="Фотография с прокруткой"></div>
  </dialog>
</section>'''


def numeric(number):
    return f'{number:,.2f}'.replace(',', '\u202f').replace('.', ',').removesuffix(',00')


def reference_day(days, target=7):
    boundary = date.fromisoformat(days[-1]['date']) - timedelta(days=target)
    return next((d for d in reversed(days[:-1]) if date.fromisoformat(d['date']) <= boundary), days[0])


def report(days):
    if not days:
        return ''
    today, prior = days[-1], reference_day(days)
    groups = today['groups']
    recent = groups['all']
    headline = (f'Моделей колготок в выборке — {numeric(recent["count"])}. Медианная цена — {numeric(recent["median"])} ₽. '
                'Половина цен не выше этой отметки, половина не ниже.')
    date_label = human_date(today['date'])
    options = ''.join(f'<option value="{d["date"]}"{" selected" if d["date"] == prior["date"] else ""}>{human_date(d["date"])}</option>'
                      for d in reversed(days[:-1]))
    choices = (f'<label>Сравнить с <select id="market-since">{options}</select></label>' if options else '')
    max_median = max(g['median'] for g in groups.values())
    bars = []
    for key, group in groups.items():
        label = 'Все' if key == 'all' else key + ' DEN'
        percent = group['median'] / max_median * 100
        bars.append(f'''<button type="button" data-mark="{key}" aria-pressed="{str(key == "all").lower()}">
        <span>{label}</span><span class="price-line" aria-hidden="true"><i style="width:{percent:.2f}%"></i></span>
        <span>{numeric(group['median'])} ₽</span></button>''')
    payload = json.dumps(comparisons(days), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return f'''<section class="portal-container periodical market-panel" id="prices" aria-labelledby="market-heading">
  <div class="periodical-head"><div><p class="issue-kicker">Розница · Лоретта · <time datetime="{today['date']}">{date_label}</time></p>
    <h2 id="market-heading">Сколько стоит <em>пара</em></h2></div>
    <p>Выберите плотность. Сравните цены в разные дни. Проверьте, что изменилось у одних и тех же моделей.</p></div>
  <div class="market-spread"><div class="market-bars" role="group" aria-label="Медианная цена по плотности">{"".join(bars)}</div>
    <div class="market-detail">
      <div class="market-query"><h3 id="market-group">Все плотности</h3>{choices}</div>
      <div id="market-reading" aria-live="polite" aria-atomic="true"><p class="market-number">{numeric(recent['median'])} ₽</p><p>{headline}</p></div>
      <a id="market-link" href="catalog.html?kind=колготки&amp;stock=yes#catalog-collection">Посмотреть модели в наличии →</a>
    </div></div>
  <details class="market-method"><summary>Как посчитаны цены</summary>
    <p>Берём по одной рублёвой цене для каждого артикула колготок в наличии у одного продавца, включая скидки. Пропускаем цены «от» и карточки без цены. Выбор «Все» включает редкие плотности и модели без указанного DEN. Дата проверки каталога указана по Москве.</p>
    <p>Медиана делит упорядоченный список пополам. При чётном числе цен берём среднее двух центральных. Состав выборки меняется вместе с наличием, поэтому сдвиг медианы не означает, что те же пары подорожали или подешевели. Эти данные не показывают объём продаж или весь рынок.</p>
    <p>Для сравнения одних и тех же моделей берём только артикулы, которые были в наличии в обе даты. При выборе плотности проверяем и совпадение DEN. Сравниваем две цены на витрине. Промежуточные изменения и цена покупки по карте клиента в расчёт не входят.</p>
    <a href="https://xn--80ajrmkna.xn--p1ai/" target="_blank" rel="noopener">Источник цен · Лоретта ↗</a></details>
  <script type="application/json" id="market-days">{payload}</script>
</section>'''


def insert(text, body, jump):
    text = re.sub(r'<!-- periodical -->.*?<!-- /periodical -->', '', text, flags=re.S)
    text = re.sub(r'<!-- edition-jump -->.*?<!-- /edition-jump -->', '', text, flags=re.S)
    if not body:
        return text
    anchor = '<!-- live-sections -->'
    if anchor not in text:
        raise ValueError('The live publication section must be built first')
    text = text.replace(anchor, '<!-- periodical -->' + body + '<!-- /periodical -->' + anchor, 1)
    return text.replace('<div class="inspire-jump">', '<div class="inspire-jump"><!-- edition-jump -->' + jump + '<!-- /edition-jump -->', 1)


def dated_link(anchor, label, stamp, headline):
    day = datetime.fromisoformat(stamp.replace('Z', '+00:00')).astimezone(MSK).date().isoformat()
    return (f'<a class="edition-feature" href="#{anchor}" data-edition-at="{h(stamp)}">'
            f'<span>{label} · <time datetime="{day}">{human_date(day)}</time></span>'
            f'<strong>{h(headline)} ↓</strong></a>'
            '<button type="button" class="edition-update" hidden>Доступен новый выпуск. Обновить</button>')


def mount(site):
    rows = records(site)
    days = edition(site)
    archive, retail = '', ''
    if rows:
        issue = rows[0]
        archive = dated_link('museum', 'Музей чулок', issue['addedAt'], caption(issue, rows)[0])
    if days:
        latest = days[-1]
        summary = latest['groups']['all']
        retail = dated_link('prices', 'Цены в рознице', latest['checkedAt'],
                            f'Моделей у «Лоретты» — {numeric(summary["count"])}. Медиана — {numeric(summary["median"])} ₽')
    for page, body, jump in [
        ('history', museum(rows), archive + '<a href="#live-history">Статьи ↓</a>'),
        ('business', report(days), retail + '<a href="#live-business">Деловая хроника ↓</a>')
    ]:
        path = site / (page + '.html')
        old = path.read_text('utf8')
        result = insert(old, body, jump)
        if result != old:
            path.write_text(result, encoding='utf8')
    # Open tabs can offer a fresh price sheet or museum plate without moving a reader mid-article.
    status = site / 'data/feed-status.json'
    if status.is_file():
        meta = json.loads(status.read_text(encoding='utf8'))
        meta['issueDates'] = {'history': rows[0]['addedAt'] if rows else None,
                              'business': days[-1]['checkedAt'] if days else None}
        status.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return rows, days
