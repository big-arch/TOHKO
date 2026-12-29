"""Read only public TONKO ballots. No server credentials or private diary data."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen

REPO = 'https://api.github.com/repos/big-arch/TOHKO/issues'
CACHE = 'https://big-arch.github.io/TOHKO/data/club-board.json'
EMPTY = {'version': 1, 'asOf': '', 'votes': {}, 'ratings': {}, 'letters': []}
# All free text needs explicit editorial selection. Closed submissions are excluded.


def review_label(title, body):
    """Associate moderation with the text and the target. A later edit must be re-reviewed."""
    return 'tonko-approved-' + sha256((title+'\n'+body.strip()).encode()).hexdigest()[:12]


def aggregate(issues, products, stamp):
    latest = {}
    letters = []
    for row in issues:
        if 'pull_request' in row or row.get('state') != 'open':
            continue
        user = row.get('user') or {}
        if user.get('type') != 'User' or not isinstance(user.get('id'), int):
            continue
        title = row.get('title') or ''
        match = re.fullmatch(r'\[TONKO (battle|question|review)\] ([\w-]{1,96}) ([1-5])', title)
        if not match:
            continue
        kind, code, number = match.groups()
        value = int(number)
        if kind == 'review':
            if code not in products:
                continue
        elif not re.fullmatch(r'20\d\d-\d\d-\d\d', code) or value > (2 if kind == 'battle' else 3):
            continue
        key = (kind, code, user['id'])
        order = row.get('number')
        if not isinstance(order, int) or order < 1 or order <= latest.get(key, (0,))[0]:
            continue
        latest[key] = (order, value, row)
    result = {'version': 1, 'asOf': stamp, 'votes': {}, 'ratings': {}, 'letters': letters}
    counts = Counter()
    for (kind, code, _), (num, value, row) in latest.items():
        if kind == 'review':
            rec = result['ratings'].setdefault(code, {'sum': 0, 'count': 0})
            rec['count'] += 1
            rec['sum'] += value
            labels = {l.get('name') for l in row.get('labels', []) if isinstance(l, dict)}
            body = (row.get('body') or '').strip()
            tag = review_label(row['title'], body)
            if tag not in labels:
                if body:
                    print(f'Club review #{num}: pending manual review ({tag}).')
                continue
            # Public excerpts only. Never render Markdown, handles, links, files or contact details.
            if not 12 <= len(body) <= 600 or re.search(r'[<>{}@\\/\[\]]|https?:|www\.|(?:\d[ -]?){7}', body, re.I):
                continue
            letters.append({'product': code, 'number': num, 'stars': value, 'text': body})
        else:
            counts[(kind, code, value)] += 1
    for (kind, code, number), n in counts.items():
        result['votes'].setdefault(kind + ':' + code, [0]*(2 if kind == 'battle' else 3))[number-1] = n
    letters.sort(key=lambda e: -e['number'])
    del letters[100:]
    return result


def request_json(url):
    request = Request(url, headers={'User-Agent': 'TONKO-public-club', 'Accept': 'application/json'})
    with urlopen(request, timeout=9) as response:
        return json.loads(response.read(10_000_000))


def board(site, products, online=False):
    path = site / 'data/club-board.json'
    data = json.loads(path.read_text('utf-8')) if path.is_file() else EMPTY
    if online:
        try:
            posts = []
            for page in range(1, 51):
                chunk = request_json(f'{REPO}?state=open&per_page=100&page={page}&sort=created&direction=desc')
                if not isinstance(chunk, list):
                    raise ValueError('Unexpected issues response')
                posts.extend(chunk)
                if len(chunk) < 100:
                    break
            else:
                raise ValueError('Partial response, keeping complete ballot')
            stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
            data = aggregate(posts, products, stamp)
        except (ValueError, OSError, KeyError, TypeError, HTTPException) as exc:
            print('Club unavailable, restoring last complete public counters:', type(exc).__name__)
            try:
                previous = request_json(CACHE)
                if isinstance(previous, dict) and previous.get('version') == 1 and set(previous) == set(EMPTY):
                    data = previous
            except (ValueError, OSError, HTTPException):
                pass
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n', 'utf-8')
    return data
