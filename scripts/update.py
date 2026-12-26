"""Import duties of the world by HS 2022 code, read every day from official open sources.

Writes tariffs.json, duty-averages.json, changes.json and status.json. Run by .github/workflows/update.yml.
  US  Harmonized Tariff Schedule, USITC, public domain
  EU  TARIC measures from the Trade Tariff service for Northern Ireland, Open Government Licence v3.0
  GB  UK Trade Tariff, Open Government Licence v3.0
  CA  Customs Tariff, CBSA, federal law of Canada
  JP  Japan's Tariff Schedule, Japan Customs
  AU  Working Tariff, Schedule 3 of the Customs Tariff Act 1995, Australian Border Force
  NZ  Working Tariff data files, New Zealand Customs Service, no known rights
  CH  Duty rates, Federal Office for Customs and Border Security, free data delivery
  NO  Norwegian Customs, CC BY 4.0
  BR  Tarifa Externa Comum and Brazilian exceptions, Gecex resolution 272/2021, official act
  Averages: World Bank, World Development Indicators, CC BY 4.0
The links to new editions are found on the pages of the authorities, so nobody has to change an address by hand.
A source that fails or shrinks keeps its last good data and is read again in the next run.
"""
import concurrent.futures as cf, csv, datetime, gzip, html, io, json, os, re, sys, tarfile, time, urllib.error, urllib.request, zipfile
import xml.etree.ElementTree as ET
AGENT = 'OpenTradeData/1.0 (https://github.com/app-tendersgo/open-trade-data; contact@tendersgo.com)'
BROWSER = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
now = datetime.datetime.now(datetime.timezone.utc); today = now.date().isoformat()
problems = []

def load(name, empty):
    return json.load(open(name, encoding='utf-8')) if os.path.exists(name) else empty
def save(name, data):
    with open(name + '.new', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':')); f.write('\n')
    os.replace(name + '.new', name)
def get(url, tries=4, agent=BROWSER, limit=120):
    for i in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': agent, 'Accept': '*/*', 'Accept-Encoding': 'gzip', 'Accept-Language': 'en'}), timeout=limit) as r:
                body = r.read(); return gzip.decompress(body) if r.headers.get('Content-Encoding') == 'gzip' else body
        except urllib.error.HTTPError as e:
            if e.code in (404, 410) or i == tries: raise
            time.sleep(15 * i if e.code == 429 else 4 * i)
        except Exception:
            if i == tries: raise
            time.sleep(4 * i)
def page(url, **k): return get(url, **k).decode('utf-8', 'ignore')
def book(raw):
    """Worksheets of an Excel file: name and rows as dictionaries by column letter, read piece by piece."""
    z = zipfile.ZipFile(io.BytesIO(raw)); n = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'; rel = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
    strings = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for _, s in ET.iterparse(z.open('xl/sharedStrings.xml')):
            if s.tag == n + 'si': strings.append(''.join(t.text or '' for t in s.iter(n + 't'))); s.clear()
    files = {r.get('Id'): r.get('Target').lstrip('/') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    def rows(path):
        for _, row in ET.iterparse(z.open(path)):
            if row.tag != n + 'row': continue
            out = {}
            for c in row.iter(n + 'c'):
                v = c.find(n + 'v'); text = v.text if v is not None else ''.join(t.text or '' for t in c.iter(n + 't'))
                if text: out[re.sub(r'\d', '', c.get('r'))] = strings[int(text)] if c.get('t') == 's' else text
            row.clear(); yield out
    for s in ET.fromstring(z.read('xl/workbook.xml')).iter(n + 'sheet'):
        path = files[s.get(rel)]; yield s.get('name'), rows(path if path.startswith('xl/') else 'xl/' + path)
def sheet(raw): return next(book(raw))[1]
def day(v):
    """Date of an Excel cell as text."""
    if re.fullmatch(r'\d+(\.\d+)?', v or ''): return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v)))).isoformat()
    m = re.match(r'(\d\d)/(\d\d)/(\d{4})', v or ''); return f'{m[3]}-{m[2]}-{m[1]}' if m else ''
def table(markup, row=r'<tr[^>]*>(.*?)</tr>'):
    """Cells of all rows of a web page as plain text."""
    for r in re.finditer(row, markup, re.S):
        yield [re.sub(r'[\s\u200b]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r[1], re.S)]

CODES = open(os.path.join(os.path.dirname(__file__), 'hs2022.txt')).read().split()
HS = {k for k in CODES if len(k) == 6}
HEADINGS = [k for k in CODES if len(k) == 4]

def tidy(rate):
    """One duty in a short form: Free, 6.5%, 4.4¢/kg + 5%."""
    r = re.sub(r'\s+', ' ', str(rate)).strip().replace(' %', '%')
    r = re.sub(r'(?<![$\d.])(\d+)\.(\d*?)0+(?=%| |$|¢|/)', lambda m: m[1] + ('.' + m[2] if m[2] else ''), r)
    if re.fullmatch(r'0?%|0|Free(?: .*)?', r, re.I): return 'Free'
    return r
def percent(r):
    if r == 'Free': return 0.0
    m = re.fullmatch(r'(\d+(?:\.\d+)?)%', r); return float(m[1]) if m else None
def joined(rates):
    """All duties of the national lines below one six-digit code as one text."""
    rates = sorted(set(rates), key=lambda r: (percent(r) is None, percent(r) or 0, float((re.findall(r'\d+(?:\.\d+)?', r) or [0])[0]), r))
    simple = [r for r in rates if percent(r) is not None]; other = [r for r in rates if percent(r) is None]
    if len(rates) == 1: return rates[0] if len(rates[0]) <= 60 else 'Special rule, see the official tariff'
    if len(rates) == 2 and sum(map(len, rates)) <= 60: return ' or '.join(rates)
    if not simple:
        # The same currency and unit in all lines: lowest and highest amount.
        units = {re.sub(r'\d+(\.\d+)?', '#', r, count=1) for r in other}
        if len(units) == 1 and '#' in (u := units.pop()) and not re.search(r'\d', u.replace('100 kg', '')):
            amounts = sorted(float(re.search(r'\d+(\.\d+)?', r)[0]) for r in other); return u.replace('#', f'{amounts[0]:g} to {amounts[-1]:g}')
        first = min(other, key=len); return first + '; other lines differ' if len(first) <= 40 else 'By weight or quantity, see the official tariff'
    span = simple[0] if len(simple) == 1 else simple[0] + ' to ' + simple[-1]
    return span + ('; some lines by weight or quantity' if other else '')
def collect(pairs):
    by = {}
    for code, rate in pairs:
        code = re.sub(r'\D', '', code)[:6]
        if len(code) == 6 and code in HS and rate and rate.strip() != 'N/A': by.setdefault(code, []).append(tidy(rate))
    return {k: joined(v) for k, v in sorted(by.items())}

def usa():
    """The newest file of the schedule. The USITC publishes a new revision about twice a month."""
    y = datetime.date.today().year; site = 'https://www.usitc.gov/sites/default/files/tata/hts/hts_'; rows = None; note = ''
    for name in [f'{year}_{e}' for year in (y, y - 1) for e in [f'revision_{n}' for n in range(45, 0, -1)] + ['basic_edition']]:
        try: rows = json.loads(get(site + name + '_json.json', tries=2)); note = name.replace('_', ' '); break
        except urllib.error.HTTPError as e:
            if e.code != 404: break
        except Exception: break
    if not rows:
        # An open copy of the same public domain file, refreshed twice a day.
        base = f'https://github.com/rousseauxy/taric-opendata/releases/download/us-{y}/'
        rows = json.loads(get(base + 'hts-us.json')); note = json.loads(get(base + 'hts-version.json')).get('title', '')
    out = []
    for r in rows:
        code = re.sub(r'\D', '', r.get('htsno') or ''); g = re.sub(r'\s*\d+/$', '', re.sub(r'<[^>]+>', '', r.get('general') or '')).strip()
        if len(code) in (6, 8, 10) and g: out.append((code, g))
    return collect(out), note
def gov_uk(service):
    base = f'https://www.trade-tariff.service.gov.uk/{service}/api/'
    def one(h):
        try: j = json.loads(get(base + 'headings/' + h, agent=AGENT))
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            raise
        by = {(i['type'], i['id']): i for i in j.get('included', [])}
        def duties(refs):
            for m in refs:
                x = by.get((m['type'], m['id'])); rel = (x or {}).get('relationships', {})
                if ((rel.get('measure_type') or {}).get('data') or {}).get('id') != '103': continue
                d = by.get(('duty_expression', ((rel.get('duty_expression') or {}).get('data') or {}).get('id')))
                if d: yield re.sub(r'<[^>]+>', '', d['attributes'].get('base') or '')
        out = []
        for i in j.get('included', []):
            if i['type'] == 'commodity' and i['attributes'].get('declarable'):
                refs = ((i.get('relationships', {}).get('overview_measures') or {}).get('data')) or []
                out += [(i['attributes']['goods_nomenclature_item_id'], d) for d in duties(refs)]
        if not out and j['data']['attributes'].get('declarable', True):
            # Headings without subdivisions carry their measures themselves.
            refs = (j['data'].get('relationships', {}).get('import_measures') or {}).get('data') or []
            out = [(h + '00', d) for d in duties(refs)]
        return out
    rows = []; failed = 0
    with cf.ThreadPoolExecutor(5) as pool:
        for f in cf.as_completed([pool.submit(one, h) for h in HEADINGS]):
            try: rows += f.result()
            except Exception: failed += 1
    if failed > 15: raise RuntimeError(f'{failed} headings failed')
    return collect(rows), ''
def canada():
    y = datetime.date.today().year; site = 'https://www.cbsa-asfc.gc.ca'
    files = []
    for year in (y, y - 1):
        try: page = get(f'{site}/trade-commerce/tariff-tarif/{year}/menu-eng.html').decode('utf-8', 'ignore')
        except Exception: continue
        files = re.findall(r'href="([^"]*01-99-(\d{4})-(\d+)-eng\.xlsx)"', page)
        if files: break
    if not files: raise RuntimeError('no Excel file on the page of the Customs Tariff')
    path, year, edition = max(files, key=lambda f: (int(f[1]), int(f[2])))
    rows = list(sheet(get(site + path if path.startswith('/') else path)))
    head = {v: k for k, v in rows[0].items()}
    return collect((r.get(head['TARIFF'], ''), r.get(head['MFN'], '')) for r in rows[1:]), f'T{year}-{edition}'
def norway():
    pack = json.loads(get('https://data.toll.no/api/3/action/package_show?id=tollavgiftssats'))['result']
    url = next(r['url'] for r in pack['resources'] if 'json' in ((r.get('format') or '') + (r.get('url') or '')).lower())
    out = []
    for v in json.loads(get(url, limit=300))['varer']:
        for a in v['avtalesatser']:
            if a['landgruppe'] != 'TALL': continue
            for s in a['sats']:
                if s.get('tomdato') and s['tomdato'] < today or (s.get('fomdato') or '') > today: continue
                n = float(s['satsVerdi'].replace('\xa0', '').replace(' ', '').replace(',', '.')); unit = (s.get('satsEnhetBeskrivelse') or 'unit').lower().replace('per ', '').strip('. ').replace('stk', 'item').replace('stykk', 'item')
                out.append((v['id'], 'Free' if n == 0 else 'Special rule, see the official tariff' if s['satsEnhet'] == 'P' and n > 1500 else f'{n:.10g}%' if s['satsEnhet'] == 'P' else f'NOK {n:.10g}/{unit}'))
    return collect(out), ''

def japan():
    site = 'https://www.customs.go.jp/english/tariff/'
    # Editions are published before they apply, so the newest one that is already in force counts.
    edition = max(d for d in re.findall(r'(\d{4}_\d\d_\d\d)/index', page(site)) if d.replace('_', '-') <= (now + datetime.timedelta(hours=9)).date().isoformat())
    chapters = sorted(set(re.findall(r'data/(e_\d\d)\.htm', page(f'{site}{edition}/index.htm'))))
    closed = lambda v: bool(re.match(r'[(（]', v))
    def bare(v):
        v = re.sub(r'\s*[～〜~]\s*', ' to ', re.sub(r'[()（）#*＊●※]', '', v)).strip(); v = re.sub(r'^Exemption$', 'Free', re.sub(r'(\d) ?yen ?/ ?', r'\1 yen/', v))
        # Some cells name parts of a product before each rate. Only the rates are kept.
        return v if re.match(r'\d|Free', v) else ' or '.join(dict.fromkeys(re.findall(r'\d+(?:\.\d+)?%', v)))
    out = []
    for name in chapters:
        code = ''; group = []; general = temporary = ''
        def close():
            """The WTO rate applies when it is lower. Otherwise the temporary rate goes before the general rate. Rates in brackets do not apply."""
            for i, (g, t, w, head) in enumerate(group):
                if not w:
                    # A rate that only introduces lines with their own WTO rate is no line of its own.
                    later = next((x for x in group[i + 1:] if x[2] or x[3]), None)
                    if later and later[2] and not later[3]: continue
                rate = w if w and not closed(w) else t or ('' if closed(g) else g)
                if rate: out.append((code, bare(rate)))
        for c in table(get(f'{site}{edition}/data/{name}.htm').decode('cp932', 'ignore'), r'<tr name="[^"]*">(.*?)</tr>'):
            if len(c) < 6: continue
            k = re.sub(r'\D', '', c[0])
            if k:
                close(); group = []; code = k
                if len(k) == 4: general = temporary = ''
                if len(k) == 6 and (c[3] or c[4]): general = temporary = ''
            if c[3] or c[4]: general, temporary = c[3] or (general if c[4] and closed(general) else ''), c[4]
            if c[3] or c[4] or c[5]: group.append((general, temporary, c[5], bool(c[3] or c[4])))
        close(); time.sleep(.5)
    return collect(out), edition.replace('_', '-')
def australia():
    base = 'https://www.abf.gov.au'; at = '/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3'
    chapters = sorted(set(re.findall(re.escape(at) + r'/section-[ivx]+/chapter-\d+', page(base + at))))
    if len(chapters) < 95: raise RuntimeError(f'only {len(chapters)} chapters')
    def rate(v):
        # The general rate comes first, then rates of groups such as DCS:4%. Steps with a date that has passed replace the first rate.
        steps = re.split(r'From\s*(\d{1,2} [A-Z][a-z]+ \d{4})\s*:?', v); best = steps[0]
        for when, text in zip(steps[1::2], steps[2::2]):
            if datetime.datetime.strptime(when, '%d %B %Y').date() <= now.date(): best = text
        best = re.split(r'\s*\b[A-Z][A-Z&, ]{1,30}\s*:|\s+[A-Z]{2} ?/', best)[0].strip(' ;,')
        return re.sub(r'\$([\d,]+(?:\.\d+)?) ?/', lambda m: 'A$' + format(float(m[1].replace(',', '')), 'g') + '/', best) if re.match(r'Free|[\d$]', best) else ''
    def one(path):
        out = []; code = ''
        for c in table(page(base + path)):
            if c and re.fullmatch(r'\d{4}(\.\d\d)*(\.\d)?', c[0]): code = re.sub(r'\D', '', c[0]); v = c[4] if len(c) > 4 else ''
            elif len(c) in (4, 5): v = c[3]
            else: continue
            if len(code) == 8 and v and rate(v): out.append((code, rate(v)))
        return out
    with cf.ThreadPoolExecutor(3) as pool: rows = [r for l in pool.map(one, chapters) for r in l]
    return collect(rows), ''
def new_zealand():
    base = 'https://www.customs.govt.nz'; link = re.search(r'/media/[^"\s]+/tariff\.tar\.gz', page(base + '/business/tariffs/tariff-classifications-and-rates/'))[0]
    files = tarfile.open(fileobj=io.BytesIO(get(base + link, limit=300)))
    read = lambda name: csv.reader(io.TextIOWrapper(files.extractfile(name), 'latin-1'), delimiter='~')
    def date(v):
        m = re.match(r'([A-Z][a-z]{2})\s+(\d+)\s+(\d{4})', v); return f'{m[3]}-{"JanFebMarAprMayJunJulAugSepOctNovDec".index(m[1]) // 3 + 1:02}-{int(m[2]):02}' if m else v[:10]
    unit = {}
    for r in read('Tariff_Details.csv'):
        if len(r) > 13 and date(r[12]) <= today <= date(r[13]): unit[tuple(r[:5])] = {'LTR': 'litre', 'KGM': 'kg', 'NMB': 'item', 'LAL': 'litre of alcohol', 'LPA': 'litre of alcohol', 'TNE': 'tonne', 'PRS': 'pair', 'MTR': 'metre', 'MTK': 'm²', 'MTQ': 'm³', 'NPR': 'pair', 'DZN': 'dozen', 'GRM': 'gram', 'KTC': 'kg of tobacco', 'MIL': 'thousand'}.get(r[7], 'unit')
    out = []
    for r in read('Tariff_Rates.csv'):
        if len(r) < 12 or r[5] != 'NML' or not date(r[6]) <= today <= date(r[7]): continue
        a, b = (f'{float(v or 0):g}' for v in r[10:12]); u = unit.get(tuple(r[:5]), 'unit')
        out.append((''.join(r[:5]), {'1': 'Free', '3': a + '%', '4': f'NZ${a}/{u}', '5': f'{a}% + NZ${b}/{u}'}.get(r[9], 'Special rule, see the official tariff')))
    return collect(out), files.extractfile('time_stamp.txt').read().decode().strip()[:40]
def switzerland():
    base = 'https://www.bazg.admin.ch'; links = sorted(set(re.findall(r'/dam/[^"\s]+/duty_rates_chapter_[^"\s]+\.xlsx', page(base + '/en/tares-free-data-delivery-on-customers-request'))))
    if len(links) < 4: raise RuntimeError(f'only {len(links)} files')
    lines = {}; edition = ''
    for link in links:
        edition, rows = next(book(get(base + link, limit=300))); col = {}
        for r in rows:
            if not col:
                if 'ANS Ansatzart' in r.values(): col = {v: k for k, v in r.items()}
                continue
            v = lambda n: r.get(col[n], '')
            # Normal rate, no relief for a certain use, no import permit within a quota.
            if v('ANS Ansatzart') != 'NT' or v('ZCO Code') not in ('00', '0', '') or v('ANS Generaleinfuhrbewilligungscode') == '1': continue
            a = float(v('ANS berechnet') or 0); per = re.sub(r'^per 1 |^per | gross$', '', v('BGL Txt E Faktor')).replace('piece(s)', 'piece') or 'unit'
            lines.setdefault(v('TN8 Nr'), []).append((day(v('ANS Vdat berechnet')), day(v('ANS Bdat berechnet')) or '9', 'Free' if a == 0 else f'CHF {a:g}/{per}'))
    out = []
    for code, l in lines.items():
        valid = [x for x in l if x[0] <= today <= x[1]] or sorted(l)[:1]; out += [(code, x[2]) for x in valid]
    return collect(out), edition
def brazil():
    links = re.findall(r'https?://[^"\s]+?/[^"\s/]*anexos?-i-a-x[^"\s/]*\.xlsx', page('https://www.gov.br/mdic/pt-br/assuntos/camex/se-camex/strat/tarifas/vigentes'))
    if not links: raise RuntimeError('no Excel file on the page of the current tariffs')
    rate = {}; exceptions = {}
    def number(v):
        m = re.match(r'\s*(\d+(?:[.,]\d+)?)', v or ''); return f'{float(m[1].replace(",", ".")):g}%' if m else ''
    for name, rows in book(get(links[0], limit=300)):
        part = re.match(r'Anexo ([IVX]+)', name); part = part[1] if part else ''; col = {}
        if part not in ('I', 'II', 'V', 'VI', 'IX', 'XI'): continue
        for r in rows:
            if not col:
                if 'NCM' in [v.strip() for v in r.values()]: col = {re.sub(r'\s+', ' ', v).strip().lower(): k for k, v in r.items()}
                continue
            code = r.get(col['ncm'], '').strip()
            if not re.fullmatch(r'\d{4}\.\d\d\.\d\d', code): continue
            v = lambda *n: next((r.get(k, '').strip() for h, k in col.items() if h.startswith(n)), '')
            if part == 'I': rate.setdefault(code, number(v('tec')))
            elif part == 'II': rate[code] = number(v('alíquota aplicada')) or rate.get(code, '')
            # Lists of exceptions count for whole codes without a quota and only in their time.
            elif v('nº ex') in ('', '-') and v('quota') in ('', '-') and (day(v('início')) or '0') <= today <= (day(v('término')) or '9') and number(v('alíquota')): exceptions[code] = number(v('alíquota'))
    return collect({**rate, **exceptions}.items()), re.sub(r'^(\d\d)-(\d\d)-(\d{4}).*', r'\3-\2-\1', links[0].split('/')[-1])[:10]

# Raise this number when the way of writing a duty changes, so that the change log only shows real changes.
FORMAT = 2
MARKETS = {'US': usa, 'EU': lambda: gov_uk('xi'), 'GB': lambda: gov_uk('uk'), 'CA': canada, 'JP': japan, 'AU': australia, 'NZ': new_zealand, 'CH': switzerland, 'NO': norway, 'BR': brazil}
def sound(rates):
    """A tariff with an impossible duty is damaged. It is refused, and the last good data of this market stays."""
    for c, r in rates.items():
        if not 0 < len(r) <= 130 or re.search(r'[<>{}|]|\bNone\b|\bnan\b|\de\+', r): raise RuntimeError(f'unreadable duty {c}: {r[:60]}')
        if any(float(x) > 1500 for x in re.findall(r'(\d+(?:\.\d+)?)%', r)): raise RuntimeError(f'impossible duty {c}: {r[:60]}')
    free = sum(r == 'Free' for r in rates.values()) / len(rates)
    if not .02 < free < .999: raise RuntimeError(f'{free:.0%} of the codes free')
def duties(status, only):
    old = load('tariffs.json', {'m': {}}); m = dict(old['m']); log = load('changes.json', {'since': today, 'l': [], 'e': []})
    def work(key):
        start = time.time()
        for i in (1, 2):
            try:
                rates, note = MARKETS[key](); before = old['m'].get(key)
                # The six-digit codes of a country are complete in all good files, so a smaller answer is a broken one.
                if len(rates) < 4300 or before and len(rates) < len(before['r']) * .95: raise RuntimeError(f'only {len(rates)} codes')
                sound(rates); return rates, note, round(time.time() - start)
            except Exception as e: error = f'{type(e).__name__}: {e}'[:300]; time.sleep(30 * (2 - i))
        return error
    # One queue for each server, so that nobody gets more than one visitor at a time.
    queues = [[k for k in q if k in only] for q in (['EU', 'GB'], ['US', 'CA', 'NO'], ['JP', 'BR'], ['AU'], ['NZ', 'CH'])]
    with cf.ThreadPoolExecutor(len(queues)) as pool: done = {k: r for part in pool.map(lambda q: [(k, work(k)) for k in q], queues) for k, r in part}
    for key, r in done.items():
        s = status.setdefault(key, {})
        if isinstance(r, str): problems.append(f'{key}: {r}'); s['error'] = r; continue
        rates, note, took = r; s.pop('error', None); s.update(read=today, codes=len(rates), note=note, seconds=took); before = m.get(key)
        names = sorted(set(rates.values())); at = {n: i for i, n in enumerate(names)}; new = {k: at[v] for k, v in rates.items()}
        was = {k: before['n'][i] for k, i in before['r'].items()} if before else {}
        moved = [] if old.get('format') != FORMAT else [[today, key, k, was[k], rates[k]] for k in rates if k in was and was[k] != rates[k]]
        # Thousands of changes at once are a new edition of the tariff or another way of writing, and not news about single products.
        if len(moved) > 1200: log['e'].insert(0, [today, key, len(moved)])
        else: log['l'] = moved + log['l']
        m[key] = {'at': today if moved or not before or was.keys() != rates.keys() else before['at'], 'read': today, 'note': note, 'n': names, 'r': new}
        print(key, len(rates), 'codes,', len(names), 'different duties,', len(moved), 'changed,', note, f'{took} s;', *(f'{c}: {rates.get(c)} |' for c in ('854143', '870323', '020130', '610910', '220421', '100630')))
    save('tariffs.json', {'at': today, 'format': FORMAT, 'm': m}); log['l'] = log['l'][:3000]; log['e'] = log['e'][:100]; save('changes.json', {'at': today, **{k: log[k] for k in ('since', 'l', 'e')}})

AVERAGES = {'all': 'TM.TAX.MRCH.SM.AR.ZS', 'weighted': 'TM.TAX.MRCH.WM.AR.ZS', 'mfn': 'TM.TAX.MRCH.SM.FN.ZS', 'industry': 'TM.TAX.MANF.SM.AR.ZS', 'primary': 'TM.TAX.TCOM.SM.AR.ZS'}
def averages(status):
    old = load('duty-averages.json', {'c': {}}); out = {}
    try:
        for key, code in AVERAGES.items():
            j = json.loads(get(f'https://api.worldbank.org/v2/country/all/indicator/{code}?source=2&mrv=15&per_page=6000&format=json'))
            for r in j[1] or []:
                if r['value'] is None: continue
                o = out.setdefault(r['country']['id'], {})
                if key not in o or int(r['date']) > o[key][1]: o[key] = [round(r['value'], 2), int(r['date'])]
        if len(out) < 150: raise RuntimeError(f'only {len(out)} countries')
        print('averages', len(out)); status['averages'] = {'read': today, 'countries': len(out)}
    except Exception as e:
        problems.append(f'averages: {e}'); out = old['c'] or out
    save('duty-averages.json', {'at': today, 'c': out})

if __name__ == '__main__':
    # The first run of the day reads everything. Later runs repeat only what failed. Names of markets as arguments limit the work.
    status = load('status.json', {'s': {}})['s']; todo = sys.argv[1:] or [k for k in [*MARKETS, 'averages'] if status.get(k, {}).get('read') != today or k in MARKETS and load('tariffs.json', {}).get('format') != FORMAT]
    if any(k in MARKETS for k in todo): duties(status, todo)
    if 'averages' in todo: averages(status)
    # Sources without a good answer for more than five days are named here. The workflow opens an issue about them.
    limit = (now.date() - datetime.timedelta(days=5)).isoformat(); late = sorted(k for k in [*MARKETS, 'averages'] if status.get(k, {}).get('read', status.get(k, {}).get('first', today)) < limit)
    for k in MARKETS: status.setdefault(k, {}).setdefault('first', today)
    save('status.json', {'run': now.isoformat(timespec='seconds'), 'late': late, 's': status})
    with open('late.txt', 'w') as f: f.write('\n'.join(f'{k}: last good data {status[k].get("read", "none")}. {status[k].get("error", "")}' for k in late))
    for p in problems: print('::warning::' + p)
