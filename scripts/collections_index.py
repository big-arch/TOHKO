"""Join the storefront and archive to the catalogue without changing the price sample."""
import json
import re

from catalog_links import model_key, normal, source_key


def model_name(title, brand):
    parts = [part.strip() for part in title.split('·')]
    if len(parts) > 1 and normal(parts[0]) == normal(brand):
        name = parts[1].split(',')[0]
    else:
        name = parts[0]
    return re.sub(rf'^{re.escape(brand)}\s+|\s+{re.escape(brand)}$', '', name, flags=re.I).strip()


def archive_entry(pack):
    name = model_name(pack['title'], pack['brand'])
    if not name or normal(name) in {'новая упаковка', 'упаковка', normal(pack['brand'])}:
        return None
    kind = pack.get('productKind') or 'колготки'
    return {
        **{key: pack.get(key) for key in ('brand', 'brandSlug', 'source', 'sourceName', 'image',
                                         'thumbnail', 'height', 'width', 'imageSource', 'den')},
        'id': 'archive-' + pack['id'], 'packageId': pack['id'], 'origin': 'archive',
        'title': pack['brand'] + ' ' + name, 'model': name,
        'productKind': kind, 'gender': pack.get('gender') or 'unknown', 'priceRub': None,
        'availability': 'unknown', 'checkedAt': pack['checked'] + 'T00:00:00Z' if pack.get('checked') else None,
        'description': 'Архивный образец. По оформлению коробки можно сверить серию и выпуск. Наличие в продаже не подтверждено.',
        'photos': [], 'categories': [{'name': 'Упаковка'}],
    }


def label_items(site):
    """The permanent reference selection plus verified arrivals, shared by search and the wardrobe."""
    data = site / 'data'
    labels = data / 'label-collection.json'
    rows = json.loads(labels.read_text('utf-8'))['items'] if labels.is_file() else []
    from club_catalog import series_items
    current = {row['id'] for row in rows}
    rows.extend(item for item in series_items(site) if item.get('origin')=='label' and item['id'] not in current)
    feed = data / 'publisher-feed.json'
    if feed.is_file():
        arrivals = json.loads(feed.read_text('utf-8')).get('labelArrivals', {}).get('items', [])
        seen = {token for row in rows for token in (row['id'], row['source'])}
        for row in arrivals:
            if row['id'] not in seen and row['source'] not in seen:
                rows.append(row)
                seen.update((row['id'], row['source']))
    return rows


def combined(site, retail):
    """Use the actual item and URL when known. Do not infer a price from a similar name."""
    data = site / 'data'
    items = [dict(item) for item in retail['items']]
    items.extend(label_items(site))
    sources, models = {}, {}
    def add(item):
        url = source_key(item.get('source'))
        if url:
            sources.setdefault((normal(item['brand']), url), item)
        if key := model_key(item):
            models.setdefault(key, item)
    for item in items:
        add(item)
    archive = data / 'packaging.json'
    if archive.is_file():
        for pack in json.loads(archive.read_text('utf-8')):
            entry = archive_entry(pack)
            if not entry:
                continue
            old = sources.get((normal(entry['brand']), source_key(entry.get('source')))) or models.get(model_key(entry))
            if old:
                # Never attach uncertain prices or transfer a link between distinct retailer cards.
                if old.get('origin') == 'label' and not old.get('packageId'):
                    old['packageId'] = pack['id']
                continue
            items.append(entry)
            add(entry)
    from club_catalog import enrich
    return {**retail, 'items': enrich(site, items)}
