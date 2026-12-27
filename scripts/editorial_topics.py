"""Identify the subject from the article, never from the name of a publisher."""
import re
from urllib.parse import urlsplit

# Match whole concepts. A sale, the price of a single pair or "my story" is not industry news.
HISTORY = re.compile(
    r'\b(?:истори(?:я|ю|и|ей|ческ\w*)\s+(?:появления|создания|изобретения|моды|компании|бренда|марки|фабрики|чул\w*|нос\w*|колгот\w*|нейлон\w*|капрон\w*|трикотаж\w*|легин\w*|гольф\w*)'
    r'|(?:чул\w*|колгот\w*|носочн\w*|мод[аыеу])\s+(?:в истории|сквозь века|прошлого века)|эволюци\w*|ретроспектив\w*|ретро(?:спект\w*)?|музе\w*|архив\w*|изобрет\w*|юбиле\w*|винтаж\w*|памятные даты'
    r'|как (?:появил\w*|возник\w*|изобрел\w*)|(?:18|19)\d{2}(?:[-–хые]| год)|(?:xvi|xvii|xviii|xix|xx)\s*век\w*'
    r'|history of|historical|vintage|archive[s]?|museum|centenary|anniversary|invent(?:ed|ion|or)|(?:18|19)\d0s|origins of|histori[aię]|muzeum|archiw\w*)\b', re.I)
BUSINESS = re.compile(
    r'\b(?:производств\w*|производител\w*|фабрик\w*|отрасл\w*|индустри\w*|выручк\w*|рын(?:ок|к[аеу])|продаж\w*|спрос\w*|оборот\w*|ретейл\w*|ритейл\w*|бизнес\w*|франшиз\w*|инвестиц\w*|закуп\w*|себестоимост\w*|затрат\w*|экспорт\w*|импорт\w*|основател\w*|предпринимат\w*|предприяти\w*|поставк\w*|переработк\w*|упаковк\w*|динамика покупок|покупают чаще|итоги года|цены (?:выросли|снизились)'
    r'|factory|factories|manufactur\w*|recycling|production|supply chain|packaging|wholesale|textile industry|retail\w*|founder\w*|ceo|profits?|revenues?|investment|acquisition|earnings|sales (?:rose|fell|figures|growth)|business of|produkcj\w*|fabryk\w*|recykling\w*|sprzedaż\w*)\b', re.I)
RETAIL = re.compile(r'\b(?:продаж\w*|цен[ыау]|стоимост\w*|покуп\w*|спрос\w*|розниц\w*|рынок|retail\w*|sales|price\w*|revenues?)\b', re.I)
PACKAGING = re.compile(r'\b(?:упаков\w*|packag\w*)\b', re.I)
TOPICS = ('history', 'business')


def topics(item):
    title = ' '.join(str(item.get(k) or '') for k in ('displayTitle', 'title')).replace('ё', 'е')
    return [topic for topic, rule in zip(TOPICS, (HISTORY, BUSINESS)) if rule.search(title)]


def eligible(row, audience):
    if audience in TOPICS:
        return audience in row.get('topics', [])
    return audience != 'men' or row.get('men', False)


def editorial_brief(item):
    labels = topics(item)
    extra = ''
    if 'history' in labels:
        extra += ('Сохрани хронологию и различай изобретение материала, выпуск изделия и начало массовых продаж. '
                  'Приблизительная датировка и авторство должны остаться такими же осторожными, как у источника. ')
    if 'business' in labels:
        extra += ('Для отраслевого материала укажи, какое решение приняла компания и что о результате известно. '
                  'Сохраняй период, валюту, территорию и границы выборки. Различай продажи в штуках и выручку, '
                  'планы и уже сделанное. Опускай всё, чего нет в источнике. ')
    return extra


def publisher(row):
    return urlsplit(row.get('publisherUrl') or row.get('url') or '').hostname or row.get('sourceId')


def submission_order(candidates, completed, attempted, illustrated=()):
    """Offer one slot to an underserved beat, then recent material from other publishers.

    Keep the limit on model calls and the existing eligibility, retry and verification gates.
    """
    recent = list(reversed(completed[-6:]))
    by_date = sorted(candidates, key=lambda i: i.get('publishedAt') or '', reverse=True)
    fresh = [p for p in by_date if p.get('id') not in attempted]
    featured = []
    if not recent or not topics(recent[0]):
        ordered = sorted(TOPICS, key=lambda t: sum(t in topics(x) for x in recent))
        for topic in ordered:
            # Prefer an original source photo or a known subject among recent
            # candidates. Older matches cannot indefinitely displace new material.
            group = [p for p in fresh if topic in topics(p)][:5]
            if group:
                featured.append(next((p for p in group if p['id'] in illustrated), group[0]))
                break
    last = publisher(recent[0]) if recent else None
    diverse = []
    seen = {last, *(publisher(p) for p in featured)}
    for row in fresh:
        name = publisher(row)
        if name not in seen:
            seen.add(name)
            diverse.append(row)
            if len(diverse) == 2:
                break
    picked = {p['id'] for p in featured + diverse}
    # Include due retries even if there is a constant stream of new titles.
    return featured + diverse + [p for p in by_date if p['id'] not in picked]
