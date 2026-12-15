# Harvest Interior Ministry execution statements from the Saudi Press Agency
# archive search (portalapi.spa.gov.sa): exact phrase, newest first, 10 a page.
#
# The API now and then answers a good page with no rows, so an empty page is
# retried before it is believed. Raw pages go to raw/spa/ (git-ignored: the
# text is SPA's; only extracted facts are published).
#   python3 tools/harvest_spa.py "تنفيذ حكم القتل" main
import json, os, sys, time, urllib.parse, urllib.request

API = 'https://portalapi.spa.gov.sa/api/v1/news/search'
HEADERS = {'User-Agent': 'Mozilla/5.0', 'Origin': 'https://www.spa.gov.sa', 'Referer': 'https://www.spa.gov.sa/'}
ROWS = 10                    # the API serves at most 10 a page
PAUSE_S = 2                  # one request every 2 s, to keep the load light
TRIES = 3                    # attempts before an empty page is believed

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'raw', 'spa')


def get(query, start):
    # One page as the site asks for it: page 1 is start=1, page n is start=10*(n-1).
    q = urllib.parse.urlencode({'title': query, 'exact_search': 1, 'by_latest': 1, 'start': start, 'rows': ROWS, 'l': 'ar'},
                               quote_via=urllib.parse.quote)
    try:
        with urllib.request.urlopen(urllib.request.Request(API + '?' + q, headers=HEADERS), timeout=60) as r:
            return json.load(r)
    except Exception as e:
        print('error', start, e, flush=True)
        return None


def page(query, start):
    # Retry until the page has rows, backing off a little each time.
    for attempt in range(TRIES):
        d = get(query, start)
        if d and d['data']:
            return d
        time.sleep(PAUSE_S * (attempt + 1))
    return d


def main():
    query, tag = sys.argv[1], sys.argv[2]
    os.makedirs(OUT, exist_ok=True)
    # Pages 1 and 2 fail on the server for every request; page 3 is the first
    # that answers, and it carries the total.
    first = page(query, 2 * ROWS)
    total = first['pagination']['total']
    pages = (total + ROWS - 1) // ROWS
    print(query, 'total', total, 'pages', pages, flush=True)
    missing = []
    for n in range(1, pages + 1):
        f = os.path.join(OUT, '%s_%04d.json' % (tag, n))
        if os.path.exists(f):
            continue
        d = first if n == 3 else page(query, 1 if n == 1 else ROWS * (n - 1))
        time.sleep(PAUSE_S)
        if not d or not d['data']:
            missing.append(n)
            continue
        json.dump(d, open(f, 'w'), ensure_ascii=False)
        if n % 20 == 0:
            print('page', n, flush=True)
    print('done', tag, 'missing pages', missing)


main()
