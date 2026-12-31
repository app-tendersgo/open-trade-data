"""Public buying by sector and country. Run once a day by .github/workflows/sectors.yml.

  python scripts/sectors.py quick   World Bank contracts, projects and indicators, U.S. federal contracts, EU trade
  python scripts/sectors.py ted     Notices of TED, the EU procurement journal

Writes sectors/{CC}.json (one file for each country), sectors/world.json (indicators) and sectors/index.json (short figures of all countries by sector).
Only counts, sums and names of public buyers are kept. A source that fails, shrinks or looks damaged keeps its last good data.
Sources: TED (EU, reuse with source), World Bank (CC BY 4.0), USAspending.gov (public domain), Eurostat (reuse with source).
"""
import collections, concurrent.futures as cf, csv, datetime, io, json, os, re, statistics, sys, time, urllib.error, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.join(ROOT, 'scripts'); OUT = os.path.join(ROOT, 'sectors')
AGENT = 'TendersGo-Data/1.0 (contact@tendersgo.com)'
MAP = json.load(open(os.path.join(HERE, 'sector-map.json'), encoding='utf-8')); S, ISO3 = MAP['sectors'], MAP['iso3']
NAMES = json.load(open(os.path.join(HERE, 'countries.json'), encoding='utf-8'))
WORDS = {k: re.compile(s['re'], re.I) for k, s in S.items()}
today = datetime.datetime.now(datetime.timezone.utc).date(); start = time.time(); late = []
os.makedirs(OUT, exist_ok=True)
def read(p, d):
    try: return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError): return d
def write(p, x):
    with open(p + '.new', 'w', encoding='utf-8') as f: json.dump(x, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    os.replace(p + '.new', p)
C = {k: read(os.path.join(OUT, k + '.json'), {}) for k in NAMES}
STATE = read(os.path.join(OUT, 'state.json'), {})
def age(key):
    d = STATE.get(key); return (today - datetime.date.fromisoformat(d)).days if d else 9999
def save():
    for k, v in C.items():
        if v: write(os.path.join(OUT, k + '.json'), v)
    write(os.path.join(OUT, 'state.json'), STATE)
def get(url, data=None, limit=120, tries=4):
    for n in range(tries):
        try:
            r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers={'User-Agent': AGENT, 'Accept': '*/*', **({'Content-Type': 'application/json'} if data is not None else {})})
            with urllib.request.urlopen(r, timeout=limit) as f: return f.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 413, 422) or n == tries - 1: raise
        except Exception:
            if n == tries - 1: raise
        time.sleep(8 * (n + 1) ** 2)
def r3(v): return float(f'{v:.3g}') if v else 0

# ---- World Bank -------------------------------------------------------------------------------------------------
WB = {'TP': 'TL', 'YF': 'RS', 'ZR': 'CD', 'GZ': 'PS', 'WB': 'PS', 'KV': 'XK', 'RY': 'YE', 'RO': 'RO', 'ZG': None}
def wbc(code): c = WB.get(code, code); return c if c in NAMES else None
def topics(text): return [k for k, w in WORDS.items() if w.search(text)]
ENGLISH = re.compile(r'\b(the|of|and|for|supply|construction|rehabilitation|procurement|services|works|equipment|installation)\b', re.I)
def title(t):
    """A readable English contract title without names of people. None when it is not suitable."""
    t = re.sub(r'\s+', ' ', t or '').strip(' .;-"')
    if not 25 <= len(t) <= 170 or not t.isascii() or len(ENGLISH.findall(t)) < 2 or re.search(r'\b(Mr|Mrs|Ms|Dr|Prof|Eng|lot\s*:?$)\b\.?|@|\d{6}', t): return None
    if re.search(r'\b(de|du|des|la|el|los|para|pour|dan|untuk)\b', t): return None
    return t.capitalize() if t.isupper() else t
def contracts():
    base = 'https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice?datasetId=DS00005&resourceId=RS00005&type=json'
    rows = []; fy = today.year + (today.month > 6)
    for y in range(fy - 3, fy + 1):
        f = f'&filter=fiscal_year={y}'; n = json.loads(get(f'{base}&top=1&skip=0{f}'))['count']
        with cf.ThreadPoolExecutor(3) as p:
            for part in p.map(lambda s: json.loads(get(f'{base}&top=1000&skip={s}{f}', limit=240))['data'], range(0, n, 1000)): rows += part
    if len(rows) < 60000: raise RuntimeError(f'only {len(rows)} contracts')
    one = {}
    for r in rows:
        c = wbc(r.get('borrower_country_code') or '')
        if not c: continue
        k = (c, r['wb_contract_number']); e = one.setdefault(k, {'v': 0, 's': set(), 'r': r}); e['v'] += r.get('supplier_contract_amount_usd') or 0; e['s'].add(wbc(r.get('supplier_country_code') or '') or '?')
    by = collections.defaultdict(list)
    for (c, _), e in one.items(): by[c].append(e)
    def figures(l, full=False):
        kinds = collections.Counter(e['r'].get('procurement_category') or '' for e in l); ways = collections.Counter(e['r'].get('procurement_method') or '' for e in l)
        out = {'n': len(l), 'v': r3(sum(e['v'] for e in l)), 'k': [[k, n] for k, n in kinds.most_common(4) if k], 'w': [[k, n] for k, n in ways.most_common(4 if full else 2) if k]}
        far = collections.Counter(s for e in l for s in e['s'] if s not in ('?', c))
        out['f'] = round(100 * sum(1 for e in l if e['s'] - {'?', c}) / len(l)); out['o'] = [[s, n] for s, n in far.most_common(5)]
        return out
    for c in NAMES:
        l = by.get(c)
        if not l: C[c].pop('wb', None) if age('contracts') < 9000 else None; continue
        groups = collections.defaultdict(list)
        for e in l:
            for k in topics(e['r'].get('contract_description') or ''): groups[k].append(e)
        out = figures(l, True); out['from'] = f'{fy - 4}-07'; out['s'] = {}
        for k, g in groups.items():
            x = figures(g); shown = []; seen = set()
            for e in sorted(g, key=lambda e: datetime.datetime.strptime(e['r'].get('contract_signing_date') or '01-Jan-2000', '%d-%b-%Y'), reverse=True):
                r = e['r']; t = title(r.get('contract_description'))
                if not t or 'ndividual' in (r.get('procurement_method') or '') or e['v'] < 20000 or t.lower()[:45] in seen: continue
                seen.add(t.lower()[:45]); shown.append([t, datetime.datetime.strptime(r['contract_signing_date'], '%d-%b-%Y').strftime('%Y-%m'), r3(e['v']), r.get('project_id') or ''])
                if len(shown) == 4: break
            x['x'] = shown; out['s'][k] = x
        C[c]['wb'] = out
    return len(one)
def projects():
    all_ = {}; n = 0
    while True:
        j = json.loads(get(f'https://search.worldbank.org/api/v2/projects?format=json&rows=500&os={n}&status_exact=Active&fl=id,project_name,countrycode,totalcommamt,closingdate,impagency,mjsector_namecode,sector_namecode', limit=240))
        all_.update(j.get('projects') or {}); n += 500
        if n >= int(j['total']): break
    if len(all_) < 1200: raise RuntimeError(f'only {len(all_)} projects')
    by = collections.defaultdict(list)
    for p in all_.values():
        codes = p.get('countrycode') or []; codes = codes if isinstance(codes, list) else [codes]
        try: end = datetime.datetime.strptime((p.get('closingdate') or '').split(' ')[0], '%m/%d/%Y').date()
        except ValueError: continue
        if end < today or not p.get('project_name'): continue
        agency = re.sub(r'\s+', ' ', p.get('impagency') or '').strip()[:110]; sect = sorted({x['name'] for x in (p.get('sector_namecode') or p.get('mjsector_namecode') or []) if isinstance(x, dict) and x.get('name')})[:4]
        amount = int(re.sub(r'\D', '', str(p.get('totalcommamt') or '')) or 0)
        for c in codes:
            c = wbc(c)
            if c: by[c].append([re.sub(r'\s+', ' ', p['project_name']).strip()[:140], p['id'], end.isoformat()[:7], r3(amount), agency, topics(p['project_name'] + ' ' + ' '.join(sect)), sect])
    for c in NAMES:
        l = sorted(by.get(c, []), key=lambda p: -p[3])
        if l: C[c]['pr'] = {'n': len(l), 'v': r3(sum(p[3] for p in l)), 'l': l[:45]}
        else: C[c].pop('pr', None)
    return len(all_)
def indicators():
    old = read(os.path.join(OUT, 'world.json'), {'i': {}}); out = {}
    back = {v: k for k, v in ISO3.items()}
    for i in sorted({w for s in S.values() for w in s['wdi']}):
        try:
            rows = json.loads(get(f'https://api.worldbank.org/v2/country/all/indicator/{i}?format=json&mrnev=1&per_page=400'))[1]
            v = {back[r['countryiso3code']]: [float(f"{r['value']:.4g}"), int(r['date'])] for r in rows if r['countryiso3code'] in back and int(r['date']) >= today.year - 12}
            if len(v) < 70: raise RuntimeError(f'{i}: only {len(v)}')
            world = next(([float(f"{r['value']:.4g}"), int(r['date'])] for r in rows if r['countryiso3code'] == 'WLD'), None)
            out[i] = {'name': rows[0]['indicator']['value'], 'v': v, 'w': world}
        except Exception as e:
            if i in old['i']: out[i] = old['i'][i]
            print('kept', i, repr(e)[:100])
    if len(out) < 40: raise RuntimeError(f'only {len(out)} indicators')
    write(os.path.join(OUT, 'world.json'), {'d': today.isoformat(), 'i': out}); return len(out)

# ---- Trade: what the EU sells to a country, and what a member state buys abroad ----------------------------------
MEMBERS = 'AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK'.split()
def trade():
    base = 'https://ec.europa.eu/eurostat/api/comext/dissemination/sdmx/2.1/data/DS-045409/'; codes = sorted({h for s in S.values() for h in s['hs']} | {'TOTAL'})
    packs = ['+'.join(codes[i:i + 25]) for i in range(0, len(codes), 25)]
    misses = []
    def ask(key, y0, y1):
        try: return one(key, y0, y1)
        except urllib.error.HTTPError as e:
            a, b, c, d = key.split('.')[0], key.split('.')[1:-2], key.split('.')[-2].split('+'), key.split('.')[-1]
            if e.code != 400: raise
            if len(c) == 1:
                misses.append(key)
                if len(misses) > 12: raise RuntimeError(f'refused: {misses[:3]}')
                return []
            return [r for l in (c[:len(c) // 2], c[len(c) // 2:]) for r in ask('.'.join([a, *b, '+'.join(l), d]), y0, y1)]
    def one(key, y0, y1): return list(csv.DictReader(io.StringIO(get(f'{base}{key}.VALUE_IN_EUROS?startPeriod={y0}&endPeriod={y1}&format=SDMX-CSV', limit=400).decode())))
    y = today.year - 1
    if not any(r['OBS_VALUE'] for r in ask('A.EU27_2020.EXT_EU27_2020.TOTAL.2', y, y)): y -= 1
    got = collections.defaultdict(dict)
    for p in packs:
        for r in ask(f'A.EU27_2020..{p}.2', y - 1, y):
            c = {'XS': 'RS', 'XU': 'GB'}.get(r['partner'], r['partner'])
            if c in NAMES and c not in MEMBERS and r['OBS_VALUE']: got[c].setdefault(r['product'], [0, 0])[0 if int(r['TIME_PERIOD']) == y else 1] = r3(float(r['OBS_VALUE']))
        for r in ask(f"A.{'+'.join(MEMBERS)}.WORLD.{p}.1", y - 1, y):
            if r['OBS_VALUE']: got[r['reporter']].setdefault(r['product'], [0, 0])[0 if int(r['TIME_PERIOD']) == y else 1] = r3(float(r['OBS_VALUE']))
    if len(got) < 200 or set(MEMBERS) - set(got) or sum(len(v) for v in got.values()) < 15000: raise RuntimeError(f'only {len(got)} countries')
    for c, v in got.items(): C[c]['tr'] = {'y': y, 'm': int(c in MEMBERS), 'h': v}
    return len(got)

# ---- U.S. federal contracts carried out in a country --------------------------------------------------------------
STATES = {'PR': 'PR', 'GU': 'GU', 'VI': 'VI', 'AS': 'AS', 'MP': 'MP', 'UM': 'UM'}
def psc_of(code): return [k for k, s in S.items() if any(code.startswith(p) for p in s['psc'])]
def us_one(c):
    where = {'country': 'USA', 'state': STATES[c]} if c in STATES else {'country': {'XK': 'XKS'}.get(c, ISO3[c])}
    end = datetime.date(today.year, today.month, 1) - datetime.timedelta(days=1); begin = datetime.date(end.year - 1, end.month, 1) + datetime.timedelta(days=32); begin = begin.replace(day=1)
    f = {'time_period': [{'start_date': begin.isoformat(), 'end_date': end.isoformat()}], 'award_type_codes': ['A', 'B', 'C', 'D'], 'place_of_performance_locations': [where]}
    url = 'https://api.usaspending.gov/api/v2/search/spending_by_category/%s/'; rows = []
    for page in range(1, 6 if c == 'US' else 4):
        j = json.loads(get(url % 'psc', {'filters': f, 'limit': 100, 'page': page})); rows += j['results']
        if not j['page_metadata']['hasNext']: break
    rows = [r for r in rows if r['amount'] and r['amount'] > 0 and r['code']]
    if not rows: return c, None
    who = [[r['name'], r3(r['amount'])] for r in json.loads(get(url % 'awarding_subagency', {'filters': f, 'limit': 8, 'page': 1}))['results'] if r['amount'] and r['amount'] > 0]
    out = collections.defaultdict(lambda: [0, []])
    for r in rows:
        for k in psc_of(r['code']): out[k][0] += r['amount']; out[k][1].append([r['name'], r3(r['amount'])])
    return c, {'from': begin.isoformat()[:7], 'to': end.isoformat()[:7], 'v': r3(sum(r['amount'] for r in rows)), 'a': who, 's': {k: [r3(v), l[:5]] for k, (v, l) in out.items()}}
def usa():
    todo = sorted((c for c in NAMES if c in ISO3 and age('us:' + c) >= 5), key=lambda c: -age('us:' + c)); todo = todo if any(age('us:' + c) > 900 for c in todo) else todo[:60]; bad = 0
    with cf.ThreadPoolExecutor(3) as p:
        for f in cf.as_completed([p.submit(us_one, c) for c in todo]):
            try:
                c, x = f.result()
                if x: C[c]['us'] = x
                else: C[c].pop('us', None)
                STATE['us:' + c] = today.isoformat()
            except Exception as e: bad += 1; print('us', repr(e)[:120])
    if bad > 10: raise RuntimeError(f'{bad} countries failed')
    return len(todo)

# ---- TED ----------------------------------------------------------------------------------------------------------
BIG = MEMBERS + ['NO', 'CH', 'IS', 'LI', 'MK']
NUTS = {'GP': 'FRY1*', 'MQ': 'FRY2*', 'GF': 'FRY3*', 'RE': 'FRY4*', 'YT': 'FRY5*', 'AX': 'FI200', 'SJ': 'NO0B*'}
PARENT = {'GP': 'FRA', 'MQ': 'FRA', 'GF': 'FRA', 'RE': 'FRA', 'YT': 'FRA', 'AX': 'FIN', 'SJ': 'NOR'}
FIELDS = ['publication-number', 'publication-date', 'buyer-name', 'buyer-country', 'classification-cpv', 'form-type', 'winner-country', 'received-submissions-type-val', 'received-submissions-type-code', 'total-value', 'total-value-cur']
last = [0.0]; gap = [1.0]
def ted(q, n, page=1):
    for t in range(6):
        time.sleep(max(0, last[0] + gap[0] - time.time())); last[0] = time.time()
        try:
            j = json.loads(get('https://api.ted.europa.eu/v3/notices/search', dict(query=q, fields=FIELDS, limit=n, page=page, scope='ALL', checkQuerySyntax=False, paginationMode='PAGE_NUMBER'), tries=1))
            if j.get('timedOut'): raise TimeoutError
            return j['totalNoticeCount'], j['notices']
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
            if e.code == 429: gap[0] = min(3, gap[0] + .1)
            time.sleep(15 * (t + 1))
        except (OSError, TimeoutError): time.sleep(15 * (t + 1))
    raise RuntimeError('TED does not answer')
def buyer(n):
    names = n.get('buyer-name') or {}; l = names.get('eng') or next(iter(names.values()), None)
    x = re.sub(r'\s+', ' ', l[0] if isinstance(l, list) and l else l or '').strip(' ,;'); x = re.split(r'[,;:(] ', x)[0].strip() if len(x) > 70 else x
    return x if 3 < len(x) <= 90 and '@' not in x else ''
def cpvs(n): return {str(x)[:8] for x in n.get('classification-cpv') or []}
def fit(codes, k): return [x for x in codes if any(x.startswith(p) for p in S[k]['cpv'])]
def names_of(l):
    seen = {}; count = collections.Counter()
    for n in l:
        b = buyer(n)
        if b: key = b.lower(); seen.setdefault(key, b); count[key] += 1
    return [[seen[b], n] for b, n in count.most_common(6)]
def competition(l, home=None):
    offers, far, known, values = [], 0, 0, []
    for n in l:
        code, val = n.get('received-submissions-type-code') or [], n.get('received-submissions-type-val') or []
        if len(code) == len(val):
            for a, b in zip(code, val):
                if a == 'tenders' and str(b).isdigit() and 0 < int(b) < 500: offers.append(int(b))
        w = set(n.get('winner-country') or [])
        if w and home: known += 1; far += bool(w - {home})
        v = n.get('total-value')
        if set(n.get('total-value-cur') or []) == {'EUR'} and isinstance(v, (int, float)) and 1000 < v < 5e9: values.append(v)
    out = {}
    if len(offers) >= 12: out['o'] = [statistics.median(offers), round(100 * offers.count(1) / len(offers)), len(offers)]
    if known >= 12: out['w'] = [round(100 * far / known), known]
    if len(values) >= 12: out['v'] = r3(statistics.median(values))
    return out
def ted_pair(c, k):
    home = ISO3[c]; since = f"publication-date>={(today - datetime.timedelta(days=365)):%Y%m%d}"; what = f"classification-cpv IN ({' '.join((p + '*') if len(p) < 8 else p for p in S[k]['cpv'])}) AND buyer-country={home}"
    n, l = ted(f'{what} AND form-type=competition AND {since} SORT BY publication-date DESC', 100)
    out = {'n': n, 'd': today.isoformat()}
    if n:
        m, r = ted(f'{what} AND form-type=result AND {since} SORT BY publication-date DESC', 100)
        codes = collections.Counter(x for y in l + r for x in fit(cpvs(y), k) if not x.endswith('000000') or len(S[k]['cpv'][0]) > 2)
        out.update(r=m, b=names_of(l + r), c=[[x, z] for x, z in codes.most_common(8)], **competition(r, home))
    C[c].setdefault('ted', {'s': {}})['s'][k] = out
def ted_place(c):
    since = f"publication-date>={(today - datetime.timedelta(days=730)):%Y%m%d}"; q = f"place-of-performance={NUTS.get(c, ISO3[c])} AND {since} SORT BY publication-date DESC"; l = []; n = 0
    for page in range(1, 5):
        n, part = ted(q, 250, page); l += part
        if len(l) >= n or not part: break
    if not l: C[c].pop('eu', None); return
    out = {'n': n, 'z': len(l), 'd': today.isoformat(), 'b': names_of(l), 's': {}}
    for k in S:
        g = [x for x in l if fit(cpvs(x), k)]
        if g: codes = collections.Counter(x for y in g for x in fit(cpvs(y), k)); out['s'][k] = {'n': len(g), 'b': names_of(g)[:4], 'c': [[x, z] for x, z in codes.most_common(5)], **competition([x for x in g if x.get('form-type') == 'result'], PARENT.get(c) or ISO3[c])}
    C[c]['eu'] = out
def ted_all():
    jobs = [(f'ted:{c}:{k}', c, k) for c in BIG for k in S] + [(f'place:{c}', c, None) for c in NAMES if c not in BIG and (c in ISO3 or c in NUTS)]
    order = {j[0]: i for i, j in enumerate(sorted(jobs, key=lambda j: (j[2] is not None, int(j[2] or 0), j[1])))}
    jobs = sorted((j for j in jobs if age(j[0]) >= 1), key=lambda j: (-age(j[0]), order[j[0]])); budget = 60 * 40; done = bad = 0
    for key, c, k in jobs:
        if time.time() - start > budget: break
        try: ted_pair(c, k) if k else ted_place(c); STATE[key] = today.isoformat(); done += 1
        except Exception as e:
            bad += 1; print(key, repr(e)[:160], flush=True)
            if bad > 25: raise RuntimeError(f'{bad} readings failed')
        if done % 200 == 0: save(); print(done, 'of', len(jobs), f'{gap[0]:.1f}s', flush=True)
    # The first filling needs several rounds. The workflow starts the next one while this file exists.
    open(os.path.join(ROOT, 'sectors-more.txt'), 'w').write('1') if done and any(age(j[0]) > 900 for j in jobs) else os.path.exists(os.path.join(ROOT, 'sectors-more.txt')) and os.remove(os.path.join(ROOT, 'sectors-more.txt'))
    return done

def index():
    """Short figures by sector for the region pages: notices in TED, contracts and value of World Bank projects, U.S. contracts, trade."""
    out = {k: {} for k in S}
    for c, v in C.items():
        for k, s in S.items():
            t = (v.get('ted') or {}).get('s', {}).get(k) or {}; w = (v.get('wb') or {}).get('s', {}).get(k) or {}; u = (v.get('us') or {}).get('s', {}).get(k) or [0]; e = (v.get('eu') or {}).get('s', {}).get(k) or {}
            h = (v.get('tr') or {}).get('h', {}); hs = [x for x in s['hs'] if not any(x != y and x.startswith(y) for y in s['hs'])]; m = r3(sum(h.get(x, [0])[0] for x in hs))
            row = [t.get('n', 0), e.get('n', 0), w.get('n', 0), w.get('v', 0), u[0], m]
            if any(row): out[k][c] = row
    write(os.path.join(OUT, 'index.json'), {'d': today.isoformat(), 's': out})

part = sys.argv[1] if len(sys.argv) > 1 else 'quick'
JOBS = {'quick': [('contracts', contracts, 6), ('projects', projects, 1), ('indicators', indicators, 6), ('trade', trade, 6), ('usa', usa, 0)], 'ted': [('ted', ted_all, 0)]}
for name, work, days in JOBS[part]:
    if age(name) < days: print(name, 'is recent'); continue
    t = time.time()
    try: n = work(); STATE[name] = today.isoformat(); print(f'{name}: {n} in {time.time() - t:.0f}s', flush=True)
    except Exception as e: print(f'::warning::{name}: {repr(e)[:300]}', flush=True)
    save()
for name, _, days in [j for l in JOBS.values() for j in l]:
    if age(name) > max(days, 1) + 5: late.append(f'- {name}: last good reading {STATE.get(name, "never")}')
index()
p = os.path.join(ROOT, 'late-sectors.txt')
if late: open(p, 'w').write('\n'.join(late) + '\n')
elif os.path.exists(p): os.remove(p)
