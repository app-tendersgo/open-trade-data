"""Details behind the duties, read every day from official open sources. Run by .github/workflows/update.yml after update.py.

Writes one file for each chapter (detail/61.json) and overviews (overview/*.json):
  duties by country of origin in the European Union, the United Kingdom and the United States, national tariff lines,
  anti-dumping, countervailing and additional duties, import controls, legal notes, product names, binding rulings,
  trade figures, customs exchange rates and the additional duties of chapter 99 of the United States.
Sources
  EU  TARIC, European Commission, DG TAXUD. Reuse under Decision 2011/833/EU. Monthly extraction with start and end dates of
      every measure, so that a duty that starts on 1 January appears on 1 January. Read from the open copy
      github.com/rousseauxy/taric-opendata.
  GB  UK tariff, Department for Business and Trade, and Trade Tariff service, HMRC. Open Government Licence v3.0
  US  Harmonized Tariff Schedule, USITC, public domain
  Trade figures: Eurostat Comext, reuse with source, and UK Trade Info, HMRC, Open Government Licence v3.0
A part that fails keeps its last good data and is read again in the next run. detail/status.json holds the state of every part.
"""
import collections, concurrent.futures as cf, csv, datetime, io, itertools, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(__file__))
import update as u
from update import AGENT, CODES, HS, HEADINGS, RULE, get, joined, percent, tidy, load, save, today

MIRROR = 'https://github.com/rousseauxy/taric-opendata/releases/download/'
CHAPTERS = sorted({k[:2] for k in CODES} - {'77', '99'})
FORMAT = 3
# Days after which a part is read again. Everything else is read every day.
AGE = {'notes': 7, 'terms': 7, 'rulings': 7, 'trade-eu': 10, 'trade-gb': 10, 'agreements': 7}
def months(n=3):
    d = datetime.date.today()
    for _ in range(n): yield f'{d:%Y-%m}'; d = d.replace(day=1) - datetime.timedelta(days=1)
def mirrored(tag, name, **k):
    """A file of the open copy, from this month or, on the first days of a month, from the month before."""
    for m in months():
        try: return get(f'{MIRROR}{tag}-{m}/' + name.format(m=m), limit=600, **k)
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
    raise RuntimeError(f'no file {name} in the last months')
def area(code):
    """Two letters of a country. The tariffs use XS for Serbia."""
    return {'XS': 'RS'}.get(code, code)
PLACES = set(json.load(open(os.path.join(os.path.dirname(__file__), 'countries.json'), encoding='utf-8')).keys())
SKIP = {'1006', '1007', '2000', 'XC', 'XL'}  # Goods sent back and special territories
PREFER = {'142', '141', '106'}
REMEDY = {'551': 'Provisional anti-dumping duty', '552': 'Anti-dumping duty', '553': 'Provisional countervailing duty', '554': 'Countervailing duty', '695': 'Additional duty', '696': 'Additional duty'}
CONTROL = {'410': 'Veterinary control', '415': 'Plant health control', '710': 'CITES control for protected species', '747': 'FLEGT licence for timber', '761': 'REACH rules for chemicals', '769': 'Limits on persistent organic pollutants', '775': 'Carbon Border Adjustment Mechanism (CBAM)', '776': 'Deforestation rules', '719': 'Catch certificate against illegal fishing',
    '713': 'Rules for genetically modified organisms', '722': 'Food and feed restrictions', '360': 'Phytosanitary certificate', '362': 'Licence for controlled drugs', '351': 'Licence for firearms and ammunition', '357': 'Certificate of conformity'}

def euro(j):
    """One duty of TARIC in a short form."""
    r = re.sub(r'\s+', ' ', j or '').strip()
    # A surcharge that a declaration of origin takes away. Goods from the countries concerned have rows of their own.
    if m := re.fullmatch(r'Cond: B cert: Y-\d+ \(\d+\):.+?; B \(\d+\):(.+?);?', r): r = re.sub(r'\+ 0\.000 EUR [A-Z]{3}(?: [A-Z])?', '', m[1]).strip()
    if not r or r.startswith('Cond') or re.search(r'\bEAR?\b|ADSZ|ADFM|MIN|MAX', r): return RULE
    r = re.sub(r'(\d),(?=\d{3})', r'\1', r); r = re.sub(r'(\d+)\.(\d+)', lambda m: (m[1] + '.' + m[2]).rstrip('0').rstrip('.'), r).replace(' %', '%')
    units = {'DTN': '100 kg', 'TNE': 't', 'KGM': 'kg', 'HLT': 'hl', 'LTR': 'l', 'NAR': 'item', 'MIL': '1,000 items', 'MTQ': 'm³', 'MTK': 'm²', 'MTR': 'm', 'NPR': 'pair', 'GRM': 'g'}
    r = re.sub(r'(\d+(?:\.\d+)?) EUR ([A-Z]{3})(?: [A-Z])?\b', lambda m: f'€{m[1]}/{units[m[2]]}' if m[2] in units else '?', r)
    r = re.sub(r'\b0%(?: \+ (?=€))', '', r)
    if re.fullmatch(r'€0/[\w ]+', r): return 'Free'
    return RULE if '?' in r or re.search(r'EUR|[A-Z]{3}', r) or len(r) > 45 else 'Free' if r in ('0%', '') else r
def pound(j):
    r = re.sub(r'\s+', ' ', j or '').strip()
    if r in ('', '#NA') or re.search(r'MIN|MAX|condition', r): return RULE
    r = re.sub(r'(\d+)\.(\d+)', lambda m: (m[1] + '.' + m[2]).rstrip('0').rstrip('.'), r).replace(' %', '%')
    r = re.sub(r'(\d+(?:\.\d+)?) GBP', r'£\1', r); r = re.sub(r'\s*/\s*', '/', r).replace('100 kg/net drained wt', '100 kg')
    r = re.sub(r'^0% \+ (?=£)', '', r)
    return RULE if len(r) > 45 or re.search(r'[A-Z]{3}', r) else 'Free' if r in ('0%', '0.00%') else r
def amount(r):
    """Order of duties of the same product: a lower percentage wins, amounts by weight stay behind."""
    p = percent(r); return (0, p) if p is not None else (1, float((re.findall(r'\d+(?:\.\d+)?', r) or [9e9])[0]))

def origins(lines, base, special, groups):
    """For every six-digit code: duties below the general one and the countries that get them.
    lines: national codes. base: general duty. special: national code -> [(area, duty, excluded areas)]."""
    out = {}
    by6 = collections.defaultdict(list)
    for c in lines:
        if c[:6] in HS and c in base: by6[c[:6]].append(c)
    for six, codes in by6.items():
        general = [base[c] for c in codes]
        if set(general) == {'Free'}: continue
        best = []
        for c in codes:
            mine = {}
            for a, duty, without in special.get(c, []):
                for x in groups.get(a, [a]):
                    x = area(x)
                    if x in without or x not in PLACES: continue
                    if x not in mine or amount(duty) < amount(mine[x]): mine[x] = duty
            best.append(mine)
        lands = set().union(*best); rates = collections.defaultdict(list); plain = joined([tidy(g) for g in general])
        for x in lands:
            text = joined([tidy(m[x]) if x in m and (g == RULE or m[x] == RULE or amount(m[x]) <= amount(g) or amount(g)[0]) else tidy(g) for m, g in zip(best, general)])
            if text != plain: rates[text].append(x)
        if rates: out[six] = sorted(([r, sorted(l)] for r, l in rates.items()), key=lambda p: (p[0] != 'Free', -len(p[1]), p[0]))
    return out
def remedy_list(rows, by, names):
    """Duties against dumping, subsidies and other additional duties, one entry for each measure and origin.
    rows: (type, code, origin code, origin name, regulation, link, start, end, percentages, other amounts)."""
    found = {}
    for t, code, o, oname, reg, link, start, end, nums, other in rows:
        k = (REMEDY[t], reg, o); e = found.setdefault(k, {'by': by, 'k': REMEDY[t], 'o': area(o) if len(o) == 2 and o.isalpha() else '', 'on': oname, 'reg': reg, 'url': link, 'from': start, 'to': end, '_n': [], '_x': set(), '_c': set()})
        e['_n'] += nums; e['_x'] |= set(other); e['_c'].add(code); e['from'] = min(e['from'], start); e['to'] = max(e['to'], end) if e['to'] and end else ''
    out = []
    for e in found.values():
        n = sorted(set(e.pop('_n'))); x = e.pop('_x'); c = sorted(e.pop('_c')); n = [v for v in n if v > 0] or n
        e['rate'] = (f'{n[0]:g}%' if len(n) == 1 else f'{n[0]:g}% to {n[-1]:g}%') + (', some lines by weight or quantity' if x else '') if n else 'By weight or quantity'
        six = sorted({k[:6] for k in c}); real = [s for s in six if s in HS]
        e['c'] = real or sorted({s[:4] if s[4:] == '00' and s[2:4] != '00' else s[:2] for s in six}); heads = collections.Counter(s[:4] for s in e['c'])
        text = [names.get(k, '') for k in c]; text = [t for t in dict.fromkeys(text) if t and not re.match(r'(other|consigned from|of a |for |with |containing)\b', t, re.I)]
        name = min(text, key=lambda t: abs(len(t) - 45)) if text else ''
        e['name'] = name if len(name) <= 140 else name[:140].rsplit(' ', 1)[0].rstrip(' ,;(') + ' …'; e['_top'] = n[-1] if n else 0; e['_low'] = n[0] if n else 0; out.append(e)
    # Later acts often give one more producer a rate of its own. Such acts belong to the same measure.
    out.sort(key=lambda e: e['from'], reverse=True); kept = []
    for e in out:
        a = set(e['c'])
        same = next((k for k in kept if k['k'] == e['k'] and k['o'] == e['o'] and k['on'] == e['on'] and k['_top'] == e['_top'] and e['_top'] and len(a & set(k['c'])) >= .5 * min(len(a), len(k['c']))), None)
        if not same: kept.append(e); continue
        same['c'] = sorted(a | set(same['c'])); same['from'] = min(same['from'], e['from']); same['_low'] = min(same['_low'], e['_low']); same['acts'] = same.get('acts', 1) + 1
        tail = ', some lines by weight or quantity' if 'some lines' in same['rate'] + e['rate'] else ''; same['rate'] = (f"{same['_low']:g}% to {same['_top']:g}%" if same['_low'] < same['_top'] else f"{same['_top']:g}%") + tail
    for e in kept: del e['_top'], e['_low']
    return sorted(kept, key=lambda e: e['from'], reverse=True)

def words(t):
    """Description without markup and with a decimal point."""
    t = re.sub(r'[\s|]+', ' ', re.sub(r'</?[A-Za-z][^>]*>', ' ', t or '')).strip()
    return re.sub(r'(?<=\d),(?=\d{1,2}(?!\d)|\d{4,})', '.', t)
def tree(rows):
    """Names of national codes with the text of the levels between the six-digit code and the line.
    rows: (ten digits, suffix, depth, text) in the order of the tariff."""
    names, path = {}, []
    for code, suffix, depth, text in rows:
        while path and path[-1][0] >= depth: path.pop()
        path.append((depth, words(text), code))
        if suffix == '80': names[code] = path[-1][1]; full[code] = [t for d, t, c in path if c[:6] == code[:6] and (d > 0) and not (c == code[:6] + '0000' and c != code)]
    return names
full = {}
def label(code, most=150):
    """Name of a line: its own text and, when that is only "Other", the level above it."""
    p = full.get(code) or ['']; text = p[-1]
    if re.fullmatch(r'others?', text, re.I) and len(p) > 1: text = p[-2] + ': other'
    elif len(p) > 1 and len(p[-2]) + len(text) < most - 2 and not re.fullmatch(r'others?', p[-2], re.I): text = p[-2] + ': ' + text
    return text if len(text) <= most else text[:most].rsplit(' ', 1)[0] + ' …'
def inherit(lines, measures):
    """Measures of a line are those of the line itself and of all levels above it."""
    for c in lines:
        got = []
        for n in range(10, 1, -1):
            k = c[:n] + '0' * (10 - n)
            if (n == 10 or c[n:] != '0' * (10 - n)) and k in measures: got += measures[k]
        yield c, got

def europe():
    pack = zipfile.ZipFile(io.BytesIO(mirrored('eu', 'eu-taric-{m}.zip'))); files = {n.rsplit('/', 1)[-1]: n for n in pack.namelist()}
    def rows(name): return itertools.islice(u.sheet(pack.read(files[name + '.xlsx'])), 1, None)
    def d(v):
        m = re.fullmatch(r'(\d\d)-(\d\d)-(\d{4})', v or ''); return f'{m[3]}-{m[2]}-{m[1]}' if m else u.day(v) if re.fullmatch(r'\d{4,6}(\.\d+)?', v or '') else ''
    def valid(a, b): return (not a or a <= today) and (not b or b >= today)
    note = re.search(r'(\d{4})(\d\d)(\d\d)', next(n for n in files if n.startswith('Taric measures')))
    names = tree((r['A'][:10], r['A'][-2:], r.get('F', '').count('-') if r['A'][2:10] != '00000000' else -1, r.get('G', '')) for r in rows('Nomenclature EN') if valid(d(r.get('B')), d(r.get('C'))))
    lines = sorted({r['A'][:10] for r in rows('Declarable codes') if r.get('D') == '1' and r['A'].endswith('80') and valid(d(r.get('C') or r.get('B')), d(r.get('E'))) and r['A'][:2] < '98'})
    groups = collections.defaultdict(set)
    for r in rows('Geographical areas composition'):
        if r.get('C') == 'EN' and valid(d(r.get('I')), d(r.get('J'))) and valid(d(r.get('B')), d(r.get('K'))): groups[r['A']].add(r['F'])
    without = collections.defaultdict(set)
    for r in rows('Measure exclusions'):
        if r.get('J') in PREFER and valid(d(r.get('D')), d(r.get('E'))): without[r['A'], r['I'], r['J']].add(area(r['K']))
    general, special, control, extra = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), []
    for r in rows('Duties Import 01-99'):
        t, start, end = r.get('L'), d(r.get('D')), d(r.get('E'))
        if not valid(start, end) or r['A'][:2] > '97': continue
        code, o = r['A'], r.get('K', '')
        if t == '103' and o == '1011': general[code].append((len(code.rstrip('0')), euro(r.get('J'))))
        elif t in PREFER and o not in SKIP: special[code].append((o, euro(r.get('J')), without.get((code, o, t), set())))
        elif t in REMEDY:
            j = re.sub(r'(\d),(?=\d{3})', r'\1', r.get('J', '')); reg = r.get('I', ''); m = re.fullmatch(r'(\w+) 0*(\d+)/(\d\d)', reg); y = m and (1900 if int(m[3]) > 57 else 2000) + int(m[3])
            link = f'https://eur-lex.europa.eu/eli/{ {"Regulation": "reg_impl", "Decision": "dec"}.get(m[1], "reg_impl")}/{y}/{m[2]}/oj' if m and y >= 2015 else 'https://eur-lex.europa.eu/homepage.html'
            extra.append((t, code, o, {'Viet Nam': 'Vietnam', 'Korea, Republic of (South Korea)': 'South Korea', 'Russian Federation': 'Russia', 'Moldova, Republic of': 'Moldova'}.get(r.get('G', ''), r.get('G', '')), f'{m[1]} (EU) {y}/{m[2]}' if m else reg, link, start, end, [float(x) for x in re.findall(r'(\d+(?:\.\d+)?) %', j)], re.findall(r'EUR (?:TNE|KGM|DTN|NAR|MTQ|WAT|MTK)', j)))
        elif t in CONTROL: control[code].append(CONTROL[t])
    base = {c: g[0][1] if g else '' for c, g in ((c, sorted(got, reverse=True)) for c, got in inherit(lines, general))}; base = {c: v for c, v in base.items() if v}
    own = {e[4] for e in extra if e[2] != '1011'}; extra = [e for e in extra if e[2] != '1011' or e[4] not in own]
    prefer = origins(lines, base, dict(inherit(lines, special)), groups)
    checks = collections.defaultdict(set)
    for c, got in inherit(lines, control): checks[c[:6]] |= set(got)
    national = collections.defaultdict(dict)
    for c in lines:
        if c in base: national[c[:6]].setdefault(c[:8], []).append(base[c])
    table = {six: [[k, label(k + '00') or label(next(c for c in lines if c.startswith(k))), joined([tidy(x) for x in v])] for k, v in sorted(l.items())] for six, l in national.items()}
    fx = sorted({r['B']: (d(r.get('C')), float(r['E'])) for r in sorted(rows('CCT Exchange rates'), key=lambda r: d(r.get('C'))) if valid(d(r.get('C')), d(r.get('D'))) and r.get('E')}.items())
    named = {g: {area(x) for x in l if len(x) == 2 and x.isalpha()} for g, l in groups.items() if g in ('2020', '2027', '2005', '5500', '2200', '2012', '1033', '1035', '1034', '2080')}
    return {'n': len(lines), 'pref': prefer, 'line': table, 'check': {k: sorted(v) for k, v in checks.items() if v}, 'remedy': remedy_list(extra, 'EU', names), 'fx': [[k, a, r] for k, (a, r) in fx], 'group': {k: sorted(v) for k, v in named.items()}}, '-'.join(note.groups()) if note else ''

def britain():
    """The daily file of the Department for Business and Trade, line by line because it is large."""
    url = 'https://data.api.trade.gov.uk/v1/datasets/uk-tariff-2021-01-01/versions/latest/tables/measures-on-declarable-commodities/data?format=csv&download'
    def stream(address): return urllib.request.urlopen(urllib.request.Request(address, headers={'User-Agent': AGENT}), timeout=600)
    try: f = stream(url)
    except Exception:
        v = json.loads(get('https://data.api.trade.gov.uk/v1/datasets/uk-tariff-2021-01-01/versions?format=json'))['versions'][0]['id']
        f = stream(f'{MIRROR}gb-{today[:7]}/measures-on-declarable-commodities-{v}.csv')
    groups = {}; j = json.loads(get('https://www.trade-tariff.service.gov.uk/uk/api/geographical_areas', agent=AGENT))
    for g in j['data']: groups[g['id']] = {x['id'] for x in g['relationships']['children_geographical_areas']['data']} or {g['id']}
    base, special, control, extra, names, seen = {}, collections.defaultdict(list), collections.defaultdict(set), [], {}, set()
    with f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8')):
            t = r['measure__type__id']
            if t not in ('103', '105') and t not in PREFER and t not in REMEDY and t not in CONTROL: continue
            start, end = r['measure__effective_start_date'], r['measure__effective_end_date'].replace('#NA', '')
            if start > today or end and end < today: continue
            code, o = r['commodity__code'], r['measure__geographical_area__id']; names[code] = words(r['commodity__description'])
            if t in ('103', '105') and o == '1011': base[code] = base.get(code) or pound(r['measure__duty_expression'])
            elif t in PREFER and o not in SKIP: special[code].append((o, pound(r['measure__duty_expression']), {area(x.strip()) for x in re.split(r'[|,]', r['measure__excluded_geographical_areas__ids'])}))
            elif t in REMEDY:
                j = r['measure__duty_expression'] + ' ' + r['measure__conditions']; name = {'Turkey': 'Türkiye'}.get(r['measure__geographical_area__description'], r['measure__geographical_area__description'])
                extra.append((t, code, o, name, re.sub(r'\s+', ' ', r['measure__regulation__id']).replace('Statutory Instruments ', 'S.I. '), r['measure__regulation__url'] if r['measure__regulation__url'].startswith('https://') else '', start, end, [float(x) for x in re.findall(r'(\d+(?:\.\d+)?)%', j)], re.findall(r'GBP', j)))
            elif t in CONTROL: control[code[:6]].add(CONTROL[t])
    if len(base) < 12000: raise RuntimeError(f'only {len(base)} lines of the UK tariff')
    national = collections.defaultdict(dict)
    for c in sorted(base): national[c[:6]].setdefault(c[:8], []).append(base[c])
    return {'n': len(base), 'pref': origins(sorted(base), base, special, groups), 'check': {k: sorted(v) for k, v in control.items()}, 'remedy': remedy_list(extra, 'GB', names), 'line': {s: [[k, '', joined([tidy(x) for x in v])] for k, v in l.items()] for s, l in national.items()}}, today

# Trade agreements named in the column "special" of the schedule. Preference programs without an agreement are not part of it.
FTA = {'AU': ['AU'], 'BH': ['BH'], 'CL': ['CL'], 'CO': ['CO'], 'IL': ['IL'], 'JO': ['JO'], 'KR': ['KR'], 'MA': ['MA'], 'OM': ['OM'], 'PA': ['PA'], 'PE': ['PE'], 'SG': ['SG'], 'S': ['CA', 'MX'], 'S+': ['CA', 'MX'], 'P': ['CR', 'DO', 'GT', 'HN', 'NI', 'SV'], 'P+': ['CR', 'DO', 'GT', 'HN', 'NI', 'SV']}
def hts():
    """All rows of the newest revision of the schedule."""
    y = datetime.date.today().year; site = 'https://www.usitc.gov/sites/default/files/tata/hts/hts_'
    try:
        now = json.loads(get('https://hts.usitc.gov/reststop/currentRelease')); rows = json.loads(get('https://hts.usitc.gov/reststop/exportList?from=0101&to=9999.99.99&format=JSON&styles=false', limit=600)); return rows, now.get('title') or now.get('description')
    except Exception:
        base = f'{MIRROR}us-{y}/'; return json.loads(get(base + 'hts-us.json', limit=600)), json.loads(get(base + 'hts-version.json')).get('title', '')
PROGRAMS = [  # Name, headings of chapter 99, text. A program disappears from the page when its headings leave the schedule.
 ('Section 301, country duties', r'9903\.05\.(2\d|[3-7]\d|8[0-4])', 'Additional duty on goods from about 60 economies.'),
 ('Section 301, Brazil', r'9903\.05\.01', 'Additional duty on goods from Brazil, on top of the country duty.'),
 ('Section 338, goods from Canada', r'9903\.03\.1[2-6]', 'Additional duty on listed goods from Canada.'),
 ('Section 301, China lists', r'9903\.88\.(01|02|03|04|15)', 'Additional duties on the products of China in the lists 1 to 4A.'),
 ('Section 301, China strategic goods', r'9903\.91\.\d\d', 'Higher duties on goods such as electric vehicles, semiconductors, batteries and solar cells from China.'),
 ('Section 232, steel, aluminum and copper', r'9903\.8[25]\.\d\d', 'Duties on metals and on many products made of them.'),
 ('Section 232, cars and parts', r'9903\.94\.\d\d', 'Duties on passenger vehicles, light trucks and their parts.'),
 ('Section 232, trucks and buses', r'9903\.74\.\d\d', 'Duties on medium and heavy vehicles, buses and their parts.'),
 ('Section 232, wood products', r'9903\.76\.\d\d', 'Duties on timber, upholstered furniture, kitchen cabinets and vanities.'),
 ('Section 232, semiconductors', r'9903\.79\.\d\d', 'Duties on certain semiconductor articles.'),
 ('Section 232, patented medicines', r'9903\.04\.[67]\d', 'Duties on patented pharmaceutical articles.')]
def america(old, countries):
    rows, title = hts(); clean = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t or '')).strip()
    if len(rows) < 25000: raise RuntimeError(f'only {len(rows)} rows of the schedule')
    lines, path, prefer, table = {}, [], collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(list)
    ninety = {}
    for r in rows:
        code = re.sub(r'\D', '', r.get('htsno') or ''); depth = int(r.get('indent') or 0); text = clean(r.get('description')).rstrip(':')
        while path and path[-1][0] >= depth: path.pop()
        path.append((depth, text))
        if (r.get('htsno') or '').startswith('9903.'): ninety[r['htsno']] = [text, clean(r.get('general'))]
        if len(code) not in (6, 8, 10) or code[:6] not in HS or not clean(r.get('general')): continue
        rate = tidy(re.sub(r'\s*\d+/$', '', clean(r['general']))); special = clean(r.get('special')); six = code[:6]
        name = text if not re.fullmatch('other', text, re.I) or len(path) < 2 else path[-2][1] + ': other'
        table[six].append([code[:4] + '.' + code[4:6] + '.' + (code[6:8] or '00'), name if len(name) <= 150 else name[:150].rsplit(' ', 1)[0] + ' …', rate])
        free = re.search(r'Free\s*\(([^)]*)\)', special)
        lands = {x for k in re.split(r'\s*,\s*', free[1]) for x in FTA.get(k.strip(), [])} if free else set()
        lines.setdefault(six, []).append((rate, lands))
    pref = {}
    for six, l in lines.items():
        if all(r == 'Free' for r, _ in l): continue
        plain = joined([r for r, _ in l]); by = collections.defaultdict(list)
        for x in set().union(*(a for _, a in l)):
            text = joined(['Free' if x in a else r for r, a in l])
            if text != plain: by[text].append(x)
        if by: pref[six] = sorted(([r, sorted(v)] for r, v in by.items()), key=lambda p: (p[0] != 'Free', -len(p[1]), p[0]))
    rate99 = {}
    for k, (text, general) in ninety.items():
        m = re.search(r'(?:\+|plus)\s*(\d+(?:\.\d+)?)%\s*$', general); rate99[k] = f'+{m[1]}%' if m else f'{general} in total' if re.fullmatch(r'\d+(\.\d+)?%', general) else ''
    byname = {}
    for k, (text, _) in ninety.items():
        if not re.fullmatch(PROGRAMS[0][1], k) or not rate99[k] or re.search(r"Compiler's note.*(expired|terminated|suspended)", text, re.I): continue
        m = re.search(r'articles the product of (?:the )?(.+?)(?:, (?:as provided|with an ad valorem|and)|$)', text)
        if not m: continue
        if 'Hong Kong' in m[1]: m = ['', 'Hong Kong']
        for part in re.split(r', (?:and |or )?| or | and (?=[A-Z])', m[1]) if m[1].lower() not in countries else [m[1]]:
            part = re.sub(r'^(?:a member state of )?the ', '', part.strip()).strip()
            byname.setdefault(part, {'c': countries.get(part.lower(), 'EU' if 'European Union' in part else ''), 'l': []})['l'].append([k, rate99[k], 'less' if 'less than' in text else 'equal' if 'equal to or greater' in text else ''])
    programs = [{'name': n, 'text': t, 'l': [[k, rate99[k], ninety[k][0][:260]] for k in sorted(ninety) if re.fullmatch(p, k) and rate99[k] and rate99[k] != '+0%' and not re.search(r'Compiler.s note.*(expired|terminated)', ninety[k][0], re.I)][:40]} for n, p, t in PROGRAMS]
    # What changed in chapter 99 since the last revision.
    before = (old or {}).get('all', {}); log = (old or {}).get('log', []); now = {k: v[1] for k, v in ninety.items()}
    if before and before != now:
        new = [[today, title, k, before.get(k, ''), now.get(k, ''), (ninety.get(k) or [''])[0][:200]] for k in sorted({*before, *now}) if before.get(k) != now.get(k)]
        log = (new if len(new) < 400 else [[today, title, '', '', '', f'{len(new)} headings changed']]) + log
    return {'n': sum(map(len, table.values())), 'pref': pref, 'line': dict(table), 'us': {'title': title, 'countries': byname, 'programs': [p for p in programs if p['l']], 'all': now, 'log': log[:300]}}, title

def service(path): return json.loads(get('https://www.trade-tariff.service.gov.uk/uk/api/' + path, agent=AGENT))
def notes():
    """Legal notes of the chapters and sections. Links and headings of the text become plain text."""
    def clean(t): t = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', t or ''); t = re.sub(r'<[^>]+>|\*\*|\\', '', t); return re.sub(r'\n{3,}', '\n\n', t.replace('\r', '')).strip()
    out = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for c, j in zip(CHAPTERS, pool.map(lambda c: service('chapters/' + c), CHAPTERS)): out[c] = clean(j['data']['attributes'].get('chapter_note'))
    if sum(map(bool, out.values())) < 70: raise RuntimeError('too few notes')
    return out, today
def terms():
    """Everyday product names with their heading or six-digit code."""
    out = {}
    for x in service('search_references')['data']:
        a = x['attributes']; code = a['goods_nomenclature_item_id']; t = re.sub(r'\s+', ' ', a['title']).strip()
        k = code[:6] if code[:6] in HS else code[:4]
        if k in CODES_SET and 2 < len(t) <= 70 and a['referenced_class'] != 'Chapter' and not re.search(r'[<>|{}]', t): out.setdefault(t.lower(), (t, k))
    if len(out) < 5000: raise RuntimeError(f'only {len(out)} names')
    return sorted(out.values(), key=lambda x: x[0].lower()), today
CODES_SET = set(CODES)
def rulings():
    """The newest advance tariff rulings of HMRC for each heading, with a short description of the goods."""
    out = collections.defaultdict(list)
    for r in sorted(csv.DictReader(io.StringIO(mirrored('atar', 'atar.csv').decode('utf-8-sig'))), key=lambda r: r['StartDate'], reverse=True):
        h, text = r['CommodityCode'][:4], re.sub(r'\s+', ' ', r['Description']).strip()
        if h not in CODES_SET or r['EndDate'] < today or len(text) < 40 or re.search(r'https?:|@|[<>]', text) or len(out[h]) > 3: continue
        if len(text) > 260: text = text[:260].rsplit(' ', 1)[0].rstrip(' ,;.') + ' …'
        out[h].append([r['Reference'], r['CommodityCode'], r['StartDate'], text])
    if len(out) < 300: raise RuntimeError(f'only {len(out)} headings with rulings')
    return dict(out), today
def exchange():
    """Exchange rates of HMRC for customs values of this month."""
    d = datetime.date.today(); j = service(f'exchange_rates/{d.year}-{d.month}?filter[type]=monthly')
    out = {}
    for i in j['included']:
        if i['type'] == 'exchange_rate': a = i['attributes']; out.setdefault(a['currency_code'], [a['currency_code'], a['currency_description'], a['country'], float(a['rate']), a['validity_start_date'], a['validity_end_date']])
    if len(out) < 100: raise RuntimeError('too few exchange rates')
    return sorted(out.values()), today
def agreements():
    out = []
    for s in service('rules_of_origin_schemes')['data']:
        a = s['attributes']; c = sorted({area(x) for x in a.get('countries') or [] if len(x) == 2})
        if c: out.append({'id': s['id'], 'name': re.sub(r'\s+', ' ', a['title']).strip(), 'c': c, 'one': bool(a.get('unilateral'))})
    if len(out) < 25: raise RuntimeError('too few agreements')
    return out, today

EUROSTAT = 'https://ec.europa.eu/eurostat/api/comext/dissemination/sdmx/2.1/data/DS-045409/'
def trade_eu():
    """Imports and exports of the EU with the rest of the world: value by heading, suppliers, buying member states and six-digit codes."""
    def ask(key, year): return csv.DictReader(io.StringIO(get(f'{EUROSTAT}{key}.VALUE_IN_EUROS?startPeriod={year}&endPeriod={year}&format=SDMX-CSV', limit=400).decode()))
    year = datetime.date.today().year - 1
    if not next((r for r in ask('A.EU27_2020.EXT_EU27_2020.TOTAL.1', year) if r['OBS_VALUE']), None): year -= 1
    out = {'y': year, 'h': {}, 'c': {}}
    def part(key): return [(r['reporter'], r['partner'], r['product'], r['flow'], float(r['OBS_VALUE'])) for r in ask(key, year) if r['OBS_VALUE']]
    packs = ['+'.join(HEADINGS[i:i + 25]) for i in range(0, len(HEADINGS), 25)]
    sixes = sorted(HS); more = ['+'.join(sixes[i:i + 60]) for i in range(0, len(sixes), 60)]
    keys = [f'A.EU27_2020..{p}.1' for p in packs] + [f'A..EXT_EU27_2020.{p}.1' for p in packs] + [f'A.EU27_2020.EXT_EU27_2020.{p}.1+2' for p in packs + more]
    lands, members, total = collections.defaultdict(list), collections.defaultdict(list), {}
    with cf.ThreadPoolExecutor(4) as pool:
        for l in pool.map(part, keys):
            for rep, par, code, flow, v in l:
                if rep == 'EU27_2020' and par == 'EXT_EU27_2020': total[code, flow] = v
                elif rep == 'EU27_2020' and flow == '1' and len(par) == 2 and par.isalpha() and par not in ('QP', 'QQ', 'QR', 'QS', 'QU', 'QV', 'QW', 'QX', 'QY', 'QZ'): lands[code].append((v, area(par)))
                elif par == 'EXT_EU27_2020' and flow == '1' and len(rep) == 2: members[code].append((v, {'EL': 'GR'}.get(rep, rep)))
    inside = {'AT', 'BE', 'BG', 'CY', 'CZ', 'DE', 'DK', 'EE', 'ES', 'FI', 'FR', 'GR', 'HR', 'HU', 'IE', 'IT', 'LT', 'LU', 'LV', 'MT', 'NL', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK', 'EU'}
    top = lambda l, n: [[c, round(v)] for v, c in sorted(l, reverse=True)[:n]]
    for h in HEADINGS:
        if (h, '1') in total: out['h'][h] = [round(total[h, '1']), round(total.get((h, '2'), 0)), top([x for x in lands[h] if x[1] not in inside], 6), top(members[h], 6)]
    for c in sixes:
        if (c, '1') in total: out['c'][c] = [round(total[c, '1']), round(total.get((c, '2'), 0))]
    if len(out['h']) < 1100 or len(out['c']) < 4500: raise RuntimeError(f"only {len(out['h'])} headings and {len(out['c'])} codes")
    # What the EU buys from each country, by heading.
    buys = collections.defaultdict(list)
    for h, l in lands.items():
        for v, c in l:
            if c not in inside: buys[c].append((v, h))
    out['from'] = {c: [round(sum(v for v, _ in l)), top(l, 8)] for c, l in buys.items() if sum(v for v, _ in l) > 1e6}
    return out, str(year)
def trade_gb():
    """Imports of the United Kingdom: value by heading and suppliers."""
    api = 'https://api.uktradeinfo.com/'; names = {}
    def ask(path):
        url = api + urllib.parse.quote(path, safe='?$=&,()/\''); got = []
        while url: j = json.loads(get(url, limit=300)); got += j['value']; url = j.get('@odata.nextLink')
        return got
    for c in ask('Country?$select=CountryId,CountryCodeAlpha,CountryName'): names[c['CountryId']] = area(c['CountryCodeAlpha'] or '')
    year = datetime.date.today().year - 1
    def part(c):
        out = collections.defaultdict(list)
        for f in (1, 3):  # 1: imports from the EU, 3: imports from other countries
            for r in ask(f"OTS?$apply=filter(Commodity/Hs2Code eq '{c}' and MonthId ge {year}01 and MonthId le {year}12 and FlowTypeId eq {f})/groupby((Commodity/Hs4Code,CountryId),aggregate(Value with sum as v))"):
                h = (r.get('Commodity') or {}).get('Hs4Code'); n = names.get(r['CountryId'], '')
                if h and r['v'] and len(n) == 2: out[h].append((r['v'], n))
        return out
    out = {'y': year, 'h': {}}; buys = collections.defaultdict(list)
    with cf.ThreadPoolExecutor(3) as pool:
        for l in pool.map(part, CHAPTERS):
            for h, v in l.items():
                if h in CODES_SET:
                    for x, c in v: buys[c].append((x, h))
                    out['h'][h] = [round(sum(x for x, _ in v)), [[c, round(x)] for x, c in sorted(v, reverse=True)[:6]]]
    if len(out['h']) < 1000: raise RuntimeError(f"only {len(out['h'])} headings")
    out['from'] = {c: [round(sum(v for v, _ in l)), [[h, round(v)] for v, h in sorted(l, reverse=True)[:8]]] for c, l in buys.items() if sum(v for v, _ in l) > 1e6}
    return out, str(year)

def build(d):
    """Files of the website: one for each chapter and the overviews."""
    os.makedirs('detail', exist_ok=True); os.makedirs('overview', exist_ok=True); e, g, a = d.get('eu', {}), d.get('gb', {}), d.get('us', {})
    remedies = [{'id': i, **r} for i, r in enumerate(e.get('remedy', []) + g.get('remedy', []))]
    at6 = collections.defaultdict(list)
    for r in remedies:
        for c in r['c']: at6[c].append(r['id'])
    names = collections.defaultdict(list)
    for t, c in d.get('terms', []): names[c].append(t)
    te, tg = d.get('trade-eu', {}), d.get('trade-gb', {})
    for c in CHAPTERS:
        sets, index = [], {}
        def pack(l):
            out = []
            for rate, lands in l:
                k = ' '.join(lands)
                if k not in index: index[k] = len(sets); sets.append(k)
                out.append([rate, index[k]])
            return out
        heads, codes, used = {}, {}, set(at6.get(c, []))
        for h in (k for k in HEADINGS if k.startswith(c)):
            x = {'t': names.get(h, [])[:16], 'r': d.get('rulings', {}).get(h, []), 'e': te.get('h', {}).get(h), 'g': tg.get('h', {}).get(h), 'm': at6.get(h, [])}; heads[h] = {k: v for k, v in x.items() if v}; used |= set(at6.get(h, []))
        for s in (k for k in CODES if len(k) == 6 and k.startswith(c)):
            x = {'t': names.get(s, [])[:12], 'v': te.get('c', {}).get(s), 'm': at6.get(s, [])}; used |= set(x['m'])
            for key, src in (('eu', e), ('gb', g), ('us', a)):
                y = {'p': pack(src.get('pref', {}).get(s, [])), 'k': src.get('check', {}).get(s), 'l': src.get('line', {}).get(s, [])[:60]}
                x[key] = {k: v for k, v in y.items() if v}
            codes[s] = {k: v for k, v in x.items() if v}
        save(f'detail/{c}.json', {'f': FORMAT, 'y': [te.get('y'), tg.get('y')], 'note': d.get('notes', {}).get(c, ''), 'sets': sets, 'h': heads, 'c': codes, 'm': [r for r in remedies if r['id'] in used]})
    save('overview/remedies.json', {'at': today, 'l': remedies})
    # Every country as an origin: codes that enter duty free and measures against its goods.
    lands = collections.defaultdict(lambda: {'eu': [0, 0], 'gb': [0, 0], 'us': [0, 0], 'm': []})
    size = {}
    for key, src in (('eu', e), ('gb', g), ('us', a)):
        lines = src.get('line', {}); size[key] = [len(lines), sum(all(x[2] == 'Free' for x in l) for l in lines.values())]
        for l in src.get('pref', {}).values():
            for rate, cs in l:
                for x in cs: lands[x][key][0 if rate == 'Free' else 1] += 1
    for r in remedies:
        if r['o']: lands[r['o']]['m'].append(r['id'])
    for x, v in te.get('from', {}).items(): lands[x]['t'] = v
    for x, v in tg.get('from', {}).items(): lands[x]['g'] = v
    # The six-digit codes with the largest trade. The site map starts with them.
    many = collections.Counter(k[:4] for k in HS); rank = sorted((k for k in te.get('c', {}) if many[k[:4]] > 1), key=lambda k: -sum(te['c'][k]))
    if rank: save('overview/codes.json', sorted(rank[:1500]))
    save('overview/origins.json', {'at': today, 'y': te.get('y'), 'size': size, 'c': dict(sorted(lands.items())), 'group': e.get('group', {}), 'uk': d.get('agreements', [])})
    save('overview/us.json', {'at': today, **a.get('us', {})}); save('overview/terms.json', d.get('terms', []))
    save('overview/fx.json', {'at': today, 'eu': e.get('fx', []), 'gb': d.get('fx', [])})

def main():
    os.makedirs('detail', exist_ok=True); status = load('detail/status.json', {}); only = set(sys.argv[1:]); names = {v.lower(): k for k, v in json.load(open(os.path.join(os.path.dirname(__file__), 'countries.json'), encoding='utf-8')).items()}
    names.update({'united kingdom': 'GB', 'bahamas': 'BS', 'the bahamas': 'BS', 'trinidad and tobago': 'TT', 'hong kong': 'HK', 'burma': 'MM', 'south korea': 'KR', 'korea': 'KR', 'macau': 'MO', 'czechia': 'CZ'})
    old = load('overview/us.json', {}); store = 'parts'; os.makedirs(store, exist_ok=True)
    parts = {'eu': europe, 'gb': britain, 'us': lambda: america(old, names), 'notes': notes, 'terms': terms, 'rulings': rulings, 'fx': exchange, 'agreements': agreements, 'trade-eu': trade_eu, 'trade-gb': trade_gb}
    data = {k: load(f'{store}/{k}.json', None) for k in parts}; bad = []
    for k, f in parts.items():
        s = status.setdefault(k, {}); due = data[k] is None or s.get('f') != FORMAT or (datetime.date.today() - datetime.date.fromisoformat(s.get('read', '2000-01-01'))).days >= AGE.get(k, 1)
        if k not in only if only else not due: continue
        start = time.time()
        try:
            new, note = f(); size = len(json.dumps(new)); before = s.get('size', 0)
            if s.get('f') == FORMAT and size < before * .6: raise RuntimeError(f'shrank from {before} to {size}')
            data[k] = new; save(f'{store}/{k}.json', new); s.clear(); s.update(read=today, note=note, size=size, seconds=round(time.time() - start), f=FORMAT); print(k, 'read,', note, size, f'{s["seconds"]} s', flush=True)
        except Exception as e:
            s['error'] = f'{type(e).__name__}: {e}'[:200]; print(k, s['error'], flush=True)
            if (datetime.date.today() - datetime.date.fromisoformat(s.get('read', '2000-01-01'))).days > AGE.get(k, 1) + 7: bad.append(k)
    build({k: v for k, v in data.items() if v}); save('detail/status.json', status)
    if bad: print('Without good data for more than a week:', ', '.join(bad)); sys.exit(1)
if __name__ == '__main__': main()
