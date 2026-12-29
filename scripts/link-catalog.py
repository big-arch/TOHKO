"""Link the price catalogue after all page builders, without touching assistant regions."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'tights-guide'


def insert_figure(text):
    """Use the same garment paths in the fitting room and the saved-look previews."""
    template = (ROOT / 'scripts/series/figure.html').read_text('utf-8').strip()
    for name in ('footwear', 'stockings', 'tailoring'):
        shapes = (ROOT / f'scripts/series/{name}.svg').read_text('utf-8').strip()
        template = template.replace(f'<!-- fit-{name} -->', shapes)
    region = r'<!-- tonko-figure -->.*?<!-- /tonko-figure -->'
    if len(re.findall(region, text, flags=re.S)) != 1:
        raise ValueError("Expected one fitting-room figure slot")
    return re.sub(region, lambda _: '<!-- tonko-figure -->' + template + '<!-- /tonko-figure -->', text, flags=re.S)


def brand_index(items, packages):
    """Keep researched profiles separate from storefront entries. Both can be found by brand name."""
    from collections import Counter
    from urllib.parse import urlencode
    groups = {}
    for item in items:
        groups.setdefault(item['brand'], []).append(item)
    counts = Counter(p['brand'] for p in packages)
    entries = []
    for name, group in sorted(groups.items(), key=lambda pair:pair[0].casefold()):
        query = urlencode({'brand': name})
        cover = next((row['thumbnail'] for row in group if row.get('thumbnail') and
                      re.fullmatch(r'assets/[\w/-]+\.webp', row['thumbnail'])), '')
        picture = (f'<img alt="" width="50" height="68" loading="lazy" decoding="async" src="{escape(cover)}">'
                   if cover else f'<span class="brand-initial">{escape(name[:1])}</span>')
        archive = (f'<a href="packaging.html?{query}">Упаковки · {counts[name]}</a>' if counts[name] else '')
        entries.append(f'<li data-label-name="{escape(name)}">{picture}<div>'
                       f'<a href="catalog.html?{query}"><strong>{escape(name)}</strong>'
                       f'<span>Модели · {len(group)}</span></a>{archive}</div></li>')
    return (f'<!-- catalog-brands --><details class="labels-list" id="labels-list">'
            f'<summary>Марки в каталоге <span id="labels-count">{len(groups)}</span></summary>'
            '<ul>' + ''.join(entries) + '</ul></details><!-- /catalog-brands -->')


def main():
    catalogue = json.loads((SITE / 'data/catalog.json').read_text('utf-8'))
    from collections_index import combined
    items = catalogue['items']
    all_items = combined(SITE, catalogue)['items']
    all_brands = len({item['brand'] for item in all_items})
    profile_count = len(re.findall(r'\bbrand\(', (SITE / 'data/brands.js').read_text('utf-8')))
    packages = json.loads((SITE / 'data/packaging.json').read_text('utf-8'))
    count, brands = len(items), len({item['brand'] for item in items})
    for path in SITE.glob('*.html'):
        old = path.read_text('utf-8')
        text = old
        def navigation(match):
            nav = match[0]
            if re.search(r'<a\b[^>]*href="catalog\.html"', nav):
                return nav
            link = '<a href="catalog.html"'+(' class="active" aria-current="page"' if path.name == 'catalog.html' else '')+'>Каталог</a>'
            target = re.search(r'<a\b[^>]*href="(?:packaging|brands)\.html"', nav)
            return nav[:target.start()]+link+nav[target.start():] if target else nav.replace('</nav>', link+'</nav>')
        text = re.sub(r'<nav\b[^>]*class="portal-nav"[^>]*>.*?</nav>', navigation, text, count=1, flags=re.S)
        if path.name in ('fitting.html', 'wardrobe.html'):
            text = insert_figure(text)
        if path.name == 'wardrobe.html' and 'style.html?picks=1' not in text:
            text = text.replace('<!-- experience-shelf --><nav class="experience-nav portal-container" aria-label="Ваши подборки">',
                                '<!-- experience-shelf --><nav class="experience-nav portal-container" aria-label="Ваши подборки"><a href="style.html?picks=1#wardrobe">Сохранённые образы →</a>',1)
        if path.name == 'sources.html':
            text = re.sub(r'<!-- catalog-sources -->.*?<!-- /catalog-sources -->', '', text, flags=re.S)
            text = text.replace('</main>', f'''<!-- catalog-sources --><section class="portal-container experience-related"><h2>Каталог и цены</h2><p>В каталоге ТОНКО собраны {len(all_items)} карточек от {all_brands} марок. В него входят архив упаковок, фотографии с витрин брендов и розничная подборка. Для каждой карточки сохранён адрес источника. Источник рублёвых цен — <a href="https://xn--80ajrmkna.xn--p1ai/" target="_blank" rel="noopener noreferrer">интернет-магазин «Лоретта»</a>. Собраны разделы колготок и чулок с объединением повторяющихся моделей. В розничной подборке {count} моделей от {brands} марок. Публикации 13 официальных витрин проверяем ежедневно. Дата на витрине показывает, когда появилась карточка товара. Старт продаж может с ней не совпадать. Дата проверки указана в карточках. Описания ТОНКО кратко передают характеристики, а изображения сохраняют подпись источника.</p><p>Доллары — приблизительный пересчёт по официальному курсу <a href="https://www.cbr.ru/currency_base/daily/" target="_blank" rel="noopener noreferrer">Банка России</a>; дата курса показана в каталоге. Сумма заказа, наличие размеров и доставка проверяются у продавца.</p><a href="catalog.html">Открыть каталог →</a></section><!-- /catalog-sources --></main>''', 1)
        if path.name == 'brands.html':
            text = re.sub(r'<!-- catalog-brands -->.*?<!-- /catalog-brands -->', '', text, flags=re.S)
            text = re.sub(r'<div class="portal-page-meta">.*?</div>', lambda _: (
                '<div class="portal-page-meta"><a href="#labels-list" class="portal-chip" data-all-labels>'
                f'{all_brands} марок в каталоге ↓</a><span class="portal-chip">'
                f'<strong data-brand-count>{profile_count}</strong>&nbsp;подробных досье</span>'
                f'<a class="portal-chip" href="packaging.html">Упаковки · {len(packages)}</a></div>'), text, count=1)
            text = text.replace('Бренды и модели.<br>С фактами и источниками.', 'Бренды и модели')
            text = text.replace('Ищите по названию компании или модели, сегменту, плотности и статусу данных. Откройте карточку бренда для подробной истории, хронологии и технических таблиц.',
                                'Найдите марку по названию, посмотрите коллекцию и упаковки. В досье можно сравнить историю, материалы и плотность моделей.')
            slot = '<div class="portal-catalog-grid" id="brand-catalog-grid">'
            text = text.replace(slot, brand_index(all_items, packages) + slot, 1)
        if path.name == 'lookbook.html':
            text = re.sub(r'<!-- related-looks -->.*?<!-- /related-looks -->', '', text, flags=re.S)
            slot = '<p class="gallery-feature-credit">'
            text = text.replace(slot, '<!-- related-looks --><nav class="gallery-edits" aria-label="Другие фотосерии">'
                                '<a href="style.html#gleam">Блеск крупно</a><a href="men.html#wardrobe">Мужские образы</a>'
                                '<a href="leggings.html#wardrobe">Легинсы и велосипедки</a></nav><!-- /related-looks -->'+slot, 1)
        if text != old:
            path.write_text(text, 'utf-8')
    print(f'Catalogue linked: {len(all_items)} entries, {all_brands} brands, {count} retail items')


if __name__ == '__main__':
    import edition
    import stylebook

    main()
    stylebook.mount(edition.SITE)
    import clubhouse
    import os
    selected = clubhouse.build(edition.SITE, refresh=os.environ.get('GITHUB_ACTIONS')=='true')
    edition.mount()
    clubhouse.promote(edition.SITE, selected)
