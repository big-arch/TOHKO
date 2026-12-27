"""Daily statistics for the TONKO business feature. A listing is not a sale."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
import json
import math

SITE = Path(__file__).resolve().parents[1] / 'tights-guide'
MSK = timezone(timedelta(hours=3))
FILE = 'data/market-history.json'
DENSITIES = (8, 10, 15, 20, 30, 40, 60, 80, 100, 150)


def summary(data):
    if (not isinstance(data, dict) or (data.get('coverage') or {}).get('complete') is not True
            or (data.get('source') or {}).get('id') != 'loretta' or not isinstance(data.get('items'), list)):
        return None
    try:
        stamp = datetime.fromisoformat(str(data.get('checkedAt')).replace('Z', '+00:00'))
    except ValueError:
        return None
    if not stamp.tzinfo:
        return None
    unique = {}
    for x in data['items']:
        if not isinstance(x, dict):
            return None
        if x.get('productKind') != 'колготки' or x.get('availability') != 'in_stock':
            continue
        amount = x.get('priceRub')
        if (not isinstance(x.get('id'), str) or not x.get('id') or x.get('priceCurrency') != 'RUB' or x.get('priceFrom') or
                type(amount) not in (int, float) or not math.isfinite(amount) or amount <= 0):
            continue
        if x['id'] in unique and unique[x['id']] != x:
            return None  # Conflicting prices for one SKU are not a complete snapshot.
        unique[x['id']] = x
    if not unique:
        return None
    groups = {}
    for density in (None, *DENSITIES):
        subset = [item for item in unique.values() if density is None or item.get('den') == density]
        if not subset:
            continue
        prices = [item['priceRub'] for item in subset]
        brands = Counter(item['brand'] for item in subset if item.get('brand'))
        groups[str(density or 'all')] = {
            'count': len(prices), 'median': round(median(prices), 2), 'brands': len(brands),
            'min': min(prices), 'max': max(prices)
        }
    offers = {k: [x['priceRub'], x.get('den')] for k, x in unique.items()}
    return {'date': stamp.astimezone(MSK).date().isoformat(), 'checkedAt': stamp.isoformat(), 'groups': groups, 'offers': offers}


def merge(days, current):
    if current is None:
        return days
    by_day = {row['date']: row for row in days}
    previous = by_day.get(current['date'])
    if not previous or datetime.fromisoformat(previous['checkedAt']) <= datetime.fromisoformat(current['checkedAt']):
        by_day[current['date']] = current
    return [by_day[k] for k in sorted(by_day)[-45:]]


def pack(days):
    # Keep only differences between successive snapshots on disk. The first
    # remaining day is always self-contained when the 45-day window moves.
    current = {}
    for day in days:
        values = day['offers']
        diff = {k: values.get(k) for k in sorted(current.keys() | values.keys()) if current.get(k) != values.get(k)}
        yield {k: v for k, v in day.items() if k != 'offers'} | {'changes': diff}
        current = values


def unpack(records):
    offers = {}
    for row in records:
        for key, value in row['changes'].items():
            if value is not None:
                offers[key] = value
            else:
                offers.pop(key, None)
        if len(offers) != row['groups']['all']['count']:
            raise ValueError("Incomplete price list")
        yield {k: v for k, v in row.items() if k != 'changes'} | {'offers': offers.copy()}


def comparisons(days):
    """Compare the same listings on both dates, independently of changes in the range."""
    today = days[-1]
    report = []
    for past in days[:-1]:
        changes = {}
        for sku in today['offers'].keys() & past['offers'].keys():
            price, density = today['offers'][sku]
            previous, then = past['offers'][sku]
            direction = 'up' if price > previous else 'down' if price < previous else 'stable'
            groups = ['all']
            if density == then and density in DENSITIES:
                groups.append(str(density))
            for group in groups:
                total = changes.setdefault(group, {'up': 0, 'down': 0, 'stable': 0})
                total[direction] += 1
        report.append({'date': past['date'], 'groups': {
            key: {'count': group['count'], 'median': group['median'], 'matched': changes.get(key)}
            for key, group in past['groups'].items()
        }})
    return report + [{'date': today['date'], 'groups': today['groups']}]


def edition(site):
    path = site / FILE
    previous = list(unpack(json.loads(path.read_text('utf8'))['days'])) if path.exists() else []
    catalogue = site / 'data/catalog.json'
    current = summary(json.loads(catalogue.read_text('utf8'))) if catalogue.exists() else None
    return merge(previous, current)


def save(site, days):
    if not days:
        return
    payload = {'version': 1, 'seller': 'loretta', 'days': list(pack(days))}
    file = site / FILE
    tmp = file.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf8')
    tmp.replace(file)


if __name__ == '__main__':
    save(SITE, edition(SITE))
