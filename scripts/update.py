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
  MS  Mercosur common external tariff, annex I of the same act, for Argentina, Paraguay and Uruguay
  MX  Tariff of the General Import and Export Tax Law, SNICE, Secretariat of Economy
  ZA  Schedule 1 Part 1 of the Customs and Excise Act, SARS, common tariff of the Southern African Customs Union
  EA  Common External Tariff of the East African Community, EAC
  RU  Unified Customs Tariff of the Eurasian Economic Union, Eurasian Economic Commission
  KR  Tariff rates by item, Korea Customs Service, open data, free use with source
  MY  Customs Duties Order 2025, Royal Malaysian Customs Department
  PK  Pakistan Customs Tariff, Federal Board of Revenue
  CN  Import and Export Tariff of China, Customs Tariff Commission of the State Council
  WA  Common external tariff of West Africa, edition of the customs of Cote d'Ivoire
  GT SV HN NI CR  Central American import tariff, SIECA
  RS  Customs Tariff, Customs Administration of Serbia
  MK  Customs Tariff, Customs Administration of North Macedonia
  PH  AHTN 2022 Tariff Book, Tariff Commission
  MM  Customs Tariff of Myanmar, Customs Department
  LB  Integrated tariff, Lebanese Customs
  PE  Arancel de Aduanas, SUNAT
  EC  Arancel del Ecuador, resolution 002-2023, Comex
  BZ  Customs tariff, Belize Customs and Excise Department
  VC  Customs Duties (Common External Tariff) Order 2022, Saint Vincent and the Grenadines
  LC  Customs Tariff, Saint Lucia Customs and Excise Department
  FJ  Customs Tariff, Fiji Revenue and Customs Service
  PG  Customs Tariff Act, PNG Customs Service
  MU  Integrated Tariff, Mauritius Revenue Authority
  MG  Tarif des Douanes, Malagasy Customs
  ZW  Customs and Excise Tariff Notice 2022, ZIMRA
  GC  Integrated Customs Tariff of the Gulf states, public list of Kuwait Customs, read once a week
  IL  Customs Book, Israel Tax Authority
  VN  Preferential import tariff, decree 26/2023 in the Official Gazette of Viet Nam
  GE  Article 197 of the Tax Code of Georgia, Legislative Herald
  LK  Tariff Guide, Sri Lanka Customs
  AW  Tarief van invoerrechten, Aruba Customs
  ID  Regulation 26/PMK.010/2022 with all amendments, Ministry of Finance of Indonesia, read once a week
  Averages: World Bank, World Development Indicators, CC BY 4.0
The links to new editions are found on the pages of the authorities, so nobody has to change an address by hand.
A source that fails or shrinks keeps its last good data and is read again in the next run.
"""
import concurrent.futures as cf, csv, datetime, gzip, html, io, json, os, re, subprocess, sys, tarfile, threading, time, urllib.error, urllib.parse, urllib.request, zipfile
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

RULE = 'Special rule, see the official tariff'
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
    if RULE in rates and set(rates) != {RULE}: rest = joined([r for r in rates if r != RULE]); return rest if 'some lines' in rest else rest + '; some lines by weight or quantity'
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
brazil_file = threading.Lock()
CACHE = {}
def brazil(common=False):
    links = re.findall(r'https?://[^"\s]+?/[^"\s/]*anexos?-i-a-x[^"\s/]*\.xlsx', page('https://www.gov.br/mdic/pt-br/assuntos/camex/se-camex/strat/tarifas/vigentes'))
    if not links: raise RuntimeError('no Excel file on the page of the current tariffs')
    rate = {}; exceptions = {}
    def number(v):
        m = re.match(r'\s*(\d+(?:[.,]\d+)?)', v or ''); return f'{float(m[1].replace(",", ".")):g}%' if m else ''
    with brazil_file:
        if links[0] not in CACHE: CACHE[links[0]] = get(links[0], limit=300)
    for name, rows in book(CACHE[links[0]]):
        part = re.match(r'Anexo ([IVX]+)', name); part = part[1] if part else ''; col = {}
        if part not in (('I',) if common else ('I', 'II', 'V', 'VI', 'IX', 'XI')): continue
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

def pdf(raw):
    """Text of a PDF file with the columns in place."""
    out = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw, capture_output=True, timeout=300)
    if out.returncode or len(out.stdout) < 500: raise RuntimeError('unreadable PDF file')
    return out.stdout.decode('utf-8', 'ignore')
def mexico():
    base = 'https://www.snice.gob.mx'; links = re.findall(r'/~oracle/SNICE_DOCS/FRACCIONESARANCELARIAS-LIGIE_(\d{8})-\d{8}\.xlsx', page(base + '/cs/avi/snice/ligie.info22.html'), re.I)
    day_ = max(links); out = []
    for r in sheet(get(f'{base}/~oracle/SNICE_DOCS/FRACCIONESARANCELARIAS-LIGIE_{day_}-{day_}.xlsx')):
        v = list(r.values()); i = next((i for i, x in enumerate(v) if re.fullmatch(r'\d{4}\.\d\d\.\d\d', x.strip())), None)
        col = sorted(r, key=lambda c: (len(c), c)); k = next((c for c in col if re.fullmatch(r'\d{4}\.\d\d\.\d\d', r[c].strip())), None)
        if i is None or not k: continue
        rate = r.get(chr(ord(k) + 3), '').strip()
        if re.match(r'Ex', rate): out.append((r[k], 'Free'))
        elif re.fullmatch(r'\d+(\.\d+)?', rate): out.append((r[k], f'{float(rate):.4g}%'))
        elif rate: out.append((r[k], 'Special rule, see the official tariff'))
    return collect(out), f'{day_[:4]}-{day_[4:6]}-{day_[6:]}'
def south_africa():
    text = pdf(get('https://www.sars.gov.za/legal-lprim-ce-sch1p1chpt1-to-99-schedule-no-1-part-1-chapters-1-to-99', limit=300)); lines = text.split('\n'); out = []
    good = re.compile(r'(free|\d+(?:[.,]\d+)?(?:%|c/))', re.I)
    for i, line in enumerate(lines):
        m = re.match(r'\s*(\d{4}\.\d\d(?:\.\d\d)?)\s+\d\s+\S', line)
        if not m: continue
        cells = [(x.start(), x[0]) for x in re.finditer(r'\S+(?: \S+)*', line)]
        if len(cells) < 9 and not (len(cells) >= 8 and all(good.match(c[1]) for c in cells[-6:])): continue
        at, rate = cells[-6]; nxt = cells[-5][0]
        if not good.match(rate): continue
        # "40% or" goes on in the same column of the next lines.
        for more in lines[i + 1:i + 3]:
            if not re.search(r'(or|plus|less|with a maximum of|/)$', rate): break
            rate += ' ' + more[max(0, at - 3):nxt - 1].strip()
        rate = re.sub(r'(\d+(?:[.,]\d+)?)c/ ?', lambda x: f'ZAR {float(x[1].replace(",", ".")) / 100:.10g}/', rate)
        rate = re.sub(r'\bfree\b', 'Free', rate.replace(',', '.')).strip()
        if re.search(r'(or|plus|less|of)$', rate): rate = 'Special rule, see the official tariff'
        out.append((m[1], rate.replace('/li', '/litre').replace('/u', '/item')))
    return collect(out), (re.search(r'Date: (\d{4}-\d\d-\d\d)', text) or ['', ''])[1]
def east_africa():
    base = 'https://www.eac.int'; links = re.findall(r'href="([^"]*task=download\.file[^"]*CET[^"]*\.pdf[^"]*)"', html.unescape(page(base + '/documents/category/eac-common-external-tariff')))
    if not links: raise RuntimeError('no file of the tariff on the page')
    link = links[0] if links[0].startswith('http') else base + '/' + links[0].lstrip('/')
    text = pdf(get(link.replace(' ', '%20'), limit=300)); cut = max(m.start() for m in re.finditer(r'SCHEDULE 2', text)); out = {}; own = {}
    row = re.compile(r'^\s*(?:\d\d\.\d\d\s+)?(\d{4}\.\d\d\.\d\d)\s+.*?\s{2,}(\d+(?:\.\d+)?%(?: or .*)?|SI)\s*$', re.M)
    for code, rate in row.findall(text[:cut]): out[code] = rate
    for code, rate in row.findall(text[cut:]): own[code] = re.sub(r'(\d+%) or \$ ?([\d.,]+)/ ?(\w+)', lambda m: f'{m[1]} or USD {m[2]}/{ {"MT": "tonne", "Kg": "kg", "KG": "kg"}.get(m[3], m[3])}, the higher', rate)
    # SI marks sensitive items with their own rate in schedule 2.
    return collect((c, own.get(c, 'Special rule, see the official tariff') if v == 'SI' else v) for c, v in out.items()), (re.search(r'updated[ %20]*(\w+)[ %20]*(\d{4})', link) or [''])[0].replace('%20', ' ')
def eurasia():
    base = 'https://eec.eaeunion.org'; links = dict(re.findall(r'href="([^"]*/ett/[^"]*?ru\.(\d\d)_2022[^"]*\.pdf)"', page(base + '/comission/department/catr/ett/')))
    if len(links) < 94: raise RuntimeError(f'only {len(links)} chapters')
    UNIT = {'кг': 'kg', 'шт': 'item', 'л': 'litre', 'пару': 'pair', 'пара': 'pair', 'см3': 'cm³', 'см3дв': 'cm³ of engine', 'м2': 'm²', 'м': 'metre', 'т': 'tonne'}
    def rate(v):
        v = re.sub(r'\s+', ' ', v).strip().replace(',', '.').replace('. ', ', '); n = r'(\d+(?:\.\d+)?)'; e = n + r' (евро|доллар\w* США) за (1000 |1 )?(\w+)'
        money = lambda m, i: f"{'EUR' if m[i + 1] == 'евро' else 'USD'} {m[i]}/{'1000 ' if (m[i + 2] or '').startswith('1000') else ''}{UNIT.get(m[i + 3], 'unit')}".replace('/1000 kg', '/tonne')
        # Numbers of footnotes stand directly behind a rate: 563С) is 5% with note 63. When two readings are possible, no rate is shown.
        v = re.sub(r'(?<=[а-я])\d+С\)| объема двигателя| а$', lambda x: ' of engine' if 'двиг' in x[0] else '', v).strip()
        if m := re.fullmatch(r'(\d+)С\)', v):
            known = {'0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', '15', '17', '18', '20', '25', '30', '40', '50', '65', '80'}
            fits = [m[1][:i] for i in (1, 2) if m[1][:i] in known and m[1][i:i + 1] not in ('', '0')]; v = fits[0] if len(fits) == 1 else '0' if m[1][0] == '0' else m[1] + '?'
        engine = v.endswith(' of engine'); v = v.replace(' of engine', '').replace('см3', 'см3дв') if engine else v
        if m := re.fullmatch(n + r'(?:\d\))?', v): return 'Free' if float(m[1]) == 0 else m[1] + '%'
        if m := re.fullmatch(e, v): return money(m, 1)
        if m := re.fullmatch(n + r',? но не менее ' + e, v): return f'{m[1]}%, minimum {money(m, 2)}'
        if m := re.fullmatch(n + r'(?:,)? плюс ' + e, v): return f'{m[1]}% + {money(m, 2)}'
        return 'Special rule, see the official tariff' if re.match(r'\d', v) else ''
    def one(link):
        out = []; col = 60; code = ''; text = ''
        def close():
            if code and (x := rate(text)): out.append((code, x))
        for line in pdf(get(base + link)).split('\n'):
            if (i := line.find('Доп.')) > 20 and not line[:i].strip(): col = i; close(); code = ''; continue
            m = re.match(r'\s{0,14}(\d{4} \d\d \d{3} \d)(\s{1,}.*)$', line)
            if m or re.match(r'\s{0,14}\d{4}\b|\s*[–-] |\s*Ставка', line): close(); code = ''; text = ''
            tail = line[col:] if len(line) > col else ''
            if m: code = m[1].replace(' ', ''); u = re.match(r'\s*(?:\S+ ?\S*)?\s{2,}(\d.*)$', tail) or re.match(r'\s*(?:–|[^\d\s]\S*(?: \S+)?)\s+(\d.*)$', tail); text = u[1] if u else ''
            elif code and text: text += ' ' + line[col + 5:].strip()
        close(); time.sleep(.3); return out
    with cf.ThreadPoolExecutor(3) as pool: rows = [x for l in pool.map(one, links) for x in l]
    dates = [f'{y}-{m}-{d}' for d, m, y in re.findall(r'_(\d\d)\.(\d\d)\.(\d{4})\.pdf', ' '.join(links))]
    return collect(rows), max((d for d in dates if d <= today), default='')
def korea():
    ref = 'https://www.data.go.kr/data/15051179/fileData.do'; key = re.search(r"fn_fileDataDown\('15051179', '([^']+)'", page(ref))[1]
    meta = json.loads(get(f'https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?publicDataPk=15051179&publicDataDetailPk={key}&fileDetailSn=1'))
    found = json.dumps(meta, ensure_ascii=False); file = meta.get('atchFileId') or re.search(r'"atchFileId": "(FILE_\d+)"', found)[1]
    raw = get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={file}&fileDetailSn={meta.get("fileDetailSn", 1)}&insertDataPrcus=N', limit=300)
    now_ = today.replace('-', ''); by = {}
    *_, (name, rows) = ((n, list(r)) for n, r in book(raw))
    for r in rows:
        code, kind = r.get('A', ''), r.get('B', '')
        if kind not in ('A', 'C', 'W1', 'W2') or not r.get('H', '') <= now_ <= r.get('I', '9'): continue
        by.setdefault(code.zfill(10), {})[kind] = float(r['C']) if r.get('C') else None
    out = []
    for code, k in by.items():
        # The WTO rate applies when it is lower than the basic rate. For farm goods with market access quotas the WTO rate goes first.
        v = [k.get('W2')] if k.get('W2') is not None else [min(x for x in (k.get('A'), k.get('C')) if x is not None)] if any(k.get(x) is not None for x in 'AC') else []
        out += [(code, 'Free' if x == 0 else f'{x:.6g}%') for x in v]
    return collect(out), (re.search(r'관세율표_(\d{8})', found) or ['', ''])[1]
def malaysia():
    base = 'https://ezhs.customs.gov.my/'; link = re.search(r'public-tariff\?tariff=[^"\']+(?="[^>]*>[^<]*PDK 20\d\d)|public-tariff\?tariff=[^"\']+', page(base))[0]; out = []
    # The cell with the description is not closed on this page, so the rows are cut at the beginning of each cell.
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', page(base + link, limit=300), re.S):
        c = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.split(r'<td[^>]*>', row)[1:]]
        i = next((i for i, x in enumerate(c) if re.fullmatch(r'\d{4}', x)), None)
        if i is None or len(c) < i + 6: continue
        # Heading, subheading, item, unit, description, import rate.
        code = ''.join(c[i:i + 3]); v = c[i + 5]
        if not re.fullmatch(r'\d{10}', code) or not re.match(r'\d+(\.\d+)?%|Nil|RM|In:|Free', v): continue
        m = re.match(r'In: ?(\S+) Out: ?(\S.*)$', v); v = (m[2] if m else v).replace('"', '').strip(); unit = {'u': 'item', 'kg': 'kg', 'l': 'litre', 'lit': 'litre'}.get(c[i + 3].lower(), 'unit')
        v = re.sub(r'(\d+(?:\.\d+)?%) and ', r'\1 + ', v).replace('Nil', 'Free')
        v = re.sub(r'RM ?(\d+(?:\.\d+)?)( per .*)?$', lambda x: f'MYR {float(x[1]):g}/' + ('litre of alcohol' if 'vol' in (x[2] or '') else 'item' if 'stk' in (x[2] or '') else unit), v)
        out.append((code, v))
    return collect(out), ''
def pakistan():
    links = re.findall(r'https://download1\.fbr\.gov\.pk/Docs/\d+[A-Za-z]*Tariff-(20\d\d-\d\d)\.pdf', page('https://www.fbr.gov.pk/categ/customs-tariff/51149/70853/131188')); newest = max(links)
    link = re.search(r'https://download1\.fbr\.gov\.pk/Docs/\d+[A-Za-z]*Tariff-' + newest + r'\.pdf', page('https://www.fbr.gov.pk/categ/customs-tariff/51149/70853/131188'))[0]
    lines = pdf(get(link, limit=300)).split('\n'); out = []; seen = set()
    for i, line in enumerate(lines):
        m = re.match(r'\s*(\d{4}\.\d{4})\s+(\S.*)$', line)
        if not m or m[1] in seen: continue
        v = re.search(r'\s{2,}(\d+|Rs\.? ?[\d,.]+ ?/ ?\w+)\s*$', m[2])
        if not v:
            for more in lines[i + 1:i + 4]:
                if re.match(r'\s*\d{4}\.\d{4}|\s*\d\d\.\d\d\b', more): break
                if v := re.search(r'\s{4,}(Rs\.? ?[\d,.]+ ?/ ?\w+)\s*$', more): break
        if not v: continue
        seen.add(m[1]); x = v[1]
        out.append((m[1], ('Free' if x == '0' else x + '%') if x.isdigit() else re.sub(r'Rs\.? ?([\d,]+)(?:\.0+)? ?/ ?', lambda k: 'PKR ' + k[1].replace(',', '') + '/', x).replace('/MT', '/tonne').replace('/set', '/item')))
    return collect(out), newest

def plain(v):
    """A percentage written as 20, 20.0, 0,5 or 20 %."""
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?) ?%?', v.strip()); return f'{float(m[1].replace(",", ".")):.6g}%'.replace('0%', 'Free' if float(m[1].replace(',', '.')) == 0 else '0%') if m else None
def blocks(text, code, most=6):
    """The code of each national line and the lines up to the next code, because names and duties often fill several lines."""
    lines = text.split('\n'); row = re.compile(code)
    for i, line in enumerate(lines):
        if m := row.match(line):
            part = [line[m.end():].rjust(len(line))]
            for more in lines[i + 1:i + most]:
                if row.match(more) or re.match(r'\s*\d\d\.\d\d\b|\s*\d{4}\.\d', more): break
                part.append(more)
            yield m[1], part
def china():
    base = 'https://gss.mof.gov.cn/gzdt/zhengcefabu/'; year = int(today[:4]); found = {2026: base + '202512/t20251231_3981044.htm'}
    for n in range(6):
        try: text = page(base + (f'index_{n}.htm' if n else ''), tries=2)
        except Exception: continue
        for link, title in re.findall(r'<a[^>]*href="([^"]+\.htm)"[^>]*>(.*?)</a>', text, re.S):
            if (m := re.search(r'进出口税则（(\d{4})）', title)) and int(m[1]) <= year: found[int(m[1])] = urllib.parse.urljoin(base, link)
    newest = max(found); link = urllib.parse.urljoin(found[newest], re.search(r'href="([^"]+\.pdf)"', page(found[newest]))[1])
    lines = pdf(get(link, limit=600)).split('\n'); out = []; marks = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
    row = re.compile(r'\s*\d+\s+(\d{4}\.\d{4})\s*(.*)$'); cell = re.compile(rf'\s{{2,}}(\d+(?:\.\d+)?)?([{marks}]?)(?=\s|$)')
    UNIT = {'千克': 'kg', '平方米': 'm²', '升': 'litre', '台': 'item', '吨': 'tonne', '米': 'metre'}
    for i, line in enumerate(lines):
        m = row.match(line)
        if not m: continue
        v = next((x for x in cell.finditer(' ' + m[2]) if x[1] or x[2]), None)
        # A name of two lines puts the duty on the next line.
        for more in lines[i + 1:i + 3]:
            if v or row.match(more) or not more.strip(): break
            v = next((x for x in cell.finditer(more) if (x[1] or x[2]) and x.start(1) > 20), None)
        if not v: continue
        if v[1]: out.append((m[1], plain(v[1]))); continue
        note = next((x for x in lines[i:i + 140] if re.match(rf'\s*{v[2]}\s*最惠国税率', x)), '')
        a = re.search(r'最惠国税率：\s*(\d+(?:\.\d+)?) ?元/(\S+?)。?\s*$', note); out.append((m[1], f'CNY {a[1]}/{UNIT[a[2]]}' if a and a[2] in UNIT else RULE))
    return collect(out), str(newest)
def west_africa():
    base = 'https://www.douanes.ci'; links = re.findall(r'href="([^"]*le_tec_cedeao_enrichi[^"]*?(\d\d)-(\d\d)-(\d{4})\.pdf)"', page(base + '/info/tec')); link, d, m_, y = max(links, key=lambda x: x[:0:-1])
    lines = pdf(get(urllib.parse.urljoin(base, link), limit=300)).split('\n'); out = []; at = None
    for line in lines:
        if (h := re.match(r'N°\s+CODE SH\s+LIBELLE\s+DD', line)): at = h.end(); continue
        m = re.match(r'\s*\d+\s+(\d{10})\b', line)
        if not m or at is None: continue
        near = [(abs(x.end(1) - at), x[1]) for x in re.finditer(r'(?<=\s)(\d+(?:[.,]\d+)?)(?=\s|$)', line[m.end():].rjust(len(line))) if abs(x.end(1) - at) <= 7]
        if near and float(min(near)[1].replace(',', '.')) in (0, 5, 10, 20, 35): out.append((m[1], plain(min(near)[1])))
    return collect(out), f'{y}-{m_}-{d}'
def central_america():
    base = 'https://www.sieca.int/recursos/arancel-centroamericano-importacion/'
    link = next(html.unescape(x) for x in re.findall(r'href="([^"]*filename=[^"]*)"', page(base)) if re.search(r'filename=SAC', x))
    text = pdf(get(link.replace(' ', '%20'), limit=300)); two = text.index('PARTE II\n'); three = text.index('PARTE III'); order = ['GT', 'SV', 'HN', 'NI', 'CR']; out = {k: [] for k in order}; own = {}; last = {}
    for m in re.finditer(r'^\s*(\d{4}\.\d\d\.\d\d\.\d\d) .*?\s{2,}(\d\S*(?:\s+\d\S*){4})\s*$', text[two:three], re.M): own[m[1]] = m[2].split()
    for m in re.finditer(r'^\s*(\d{4}\.\d\d\.\d\d\.\d\d) .*?\s{2,}(\d+(?:[.,]\d+)?)\s*$', text[three:], re.M): last[m[1]] = m[2]
    for m in re.finditer(r'^\s*(\d{4}\.\d\d\.\d\d\.\d\d) .*?\s{2,}(\d+(?:[.,]\d+)?|I{2,3}) ?\*?\s*$', text[:two], re.M):
        for i, k in enumerate(order):
            v = m[2] if m[2][0] != 'I' else last.get(m[1]) if k == 'NI' and m[1] in last else own[m[1]][i] if m[1] in own else ''
            v = ' or '.join(plain(x) or RULE for x in v.split('/')) if v else RULE
            out[k].append((m[1], RULE if RULE in v else v))
    when = re.search(r'VERSION(\d+)-([A-Z]+?)(\d\d)-', link); return {k: collect(v) for k, v in out.items()}, f'version {when[1]}' if when else ''
def north_macedonia():
    base = 'https://customs.gov.mk'; links = re.findall(r'href="([^"]*CT\s*(?:%20)*\s*(20\d\d)(?: ENG)?\.xlsx)"', page(base + '/en-GB/carinska-tarifa.nspx').replace('&#32;', ' ')); link, year = max((l for l in links if l[1] <= today[:4]), key=lambda x: x[1]); out = []
    for r in sheet(get(urllib.parse.urljoin(base, link).replace(' ', '%20'))):
        code = re.sub(r'\s', '', r.get('A', '')).lower().replace('o', '0'); v = r.get('C', '').strip().lower().replace('eur', 'EUR')
        if not re.fullmatch(r'\d{8,10}', code) or not v: continue
        n = r'(\d+(?:[.,]\d+)?)'; t = lambda x: x.replace(',', '.')
        if plain(v): out.append((code, plain(v)))
        elif m := re.fullmatch(rf'{n} ?\+ ?{n} ?EUR ?/ ?(kg|l|100 ?kg)(?: ?max\.? ?{n}%?)?', v): out.append((code, f'{t(m[1])}% + EUR {t(m[2])}/{m[3].replace("l", "litre")}' + (f', maximum {t(m[4])}%' if m[4] else '')))
        elif re.match(r'\d', v): out.append((code, RULE))
    return collect(out), year
def serbia():
    base = 'https://www.carina.rs'; links = re.findall(r'href="([^"]*/(\d{4})/(\d+)/(\d+)/\d+/[^"]*Customs_Tariff_nomenclature_for_the_(\d{4})[^"]*\.pdf)"', page(base + '/en/business-community/CustomsTariff.html')); link = max(links, key=lambda x: tuple(map(int, x[1:4]))); out = []
    lines = pdf(get(urllib.parse.urljoin(base, link[0]), limit=300)).split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'\s*(\d{4} \d\d \d\d \d\d)\s', line)
        if not m: continue
        for more in [line] + [x for x in lines[i + 1:i + 4]]:
            if more is not line and re.match(r'\s*\d{4} \d\d', more): break
            if v := re.search(r'\s(\d+(?:,\d+)?)\s+SAA', more): out.append((m[1], plain(v[1]))); break
    return collect(out), f'{link[1]}-{int(link[2]):02}-{int(link[3]):02}'
def mauritius():
    link = re.search(r'href="([^"]*TariffInf(\d\d)(\d\d)(\d\d)\.pdf)"', page('https://www.mra.mu/index.php/customs1/tariff-information')); lines = pdf(get(urllib.parse.urljoin('https://www.mra.mu/', link[1]), limit=400)).split('\n'); out = []; at = None
    for line in lines:
        if (h := re.search(r'\bGeneral\b', line)) and 'H.S. Code' in line: at = h.start(); continue
        m = re.match(r'\s*(?:\d\d\.\d\d\s+)?(\d{4}\.\d\d\.\d\d)\s', line)
        if not m or at is None: continue
        near = [x[1] for x in re.finditer(r'(?<=\s)(\d+(?:\.\d+)?)(?=\s|$)', line) if at - 4 <= x.start(1) <= at + 7]
        if near: out.append((m[1], plain(near[0])))
    return collect(out), f'20{link[4]}-{link[3]}-{link[2]}'
def zimbabwe():
    out = []; text = pdf(get('https://www.zimra.co.zw/customs/classification-of-goods/tariff-handbook?download=393:download-tariff-handbook', limit=300))
    for code, part in blocks(text, r'\s*(\d{4}\.\d\d\.\d\d)\b', 3):
        # Unit, general duty, duty for members of the WTO.
        m = re.search(r'\s{2,}(\d+(?:\.\d+)?%|[Ff]ree|(?:US)?\$ ?[\d.]+ ?/ ?\w+)\s+(\d+(?:\.\d+)?%|[Ff]ree|(?:US)?\$ ?[\d.]+ ?/ ?\w+)(.*)$', part[0])
        if m and not re.search(r'[+$\d]|or|plus', m[3] + ''.join(x[60:] for x in part[1:2] if re.search(r'[+$]', x))):
            out.append((code, plain(m[2]) or ('Free' if m[2].lower() == 'free' else re.sub(r'(?:US)?\$ ?([\d.]+?)(?:\.0+)? ?/ ?(\w+)', lambda x: f'USD {float(x[1]):g}/{x[2].lower().replace("kgs", "kg")}', m[2]))))
        elif re.search(r'\d ?%|\$', ' '.join(part)[50:]): out.append((code, RULE))
    return collect(out), '2022'
def fiji():
    base = 'https://frcs.org.fj/our-services/customs/trade-business/customs-tariff/hs/'; links = re.findall(r'href="([^"]*HS-?_?2022[^"]*\.pdf)"', page(base)); links.sort(key=lambda x: re.search(r'uploads/(\d{4}/\d\d)', x)[1] if 'uploads/' in x else '')
    link = links[-1] if links else 'https://frcs.org.fj/wp-content/uploads/2025/10/HS-2022-with-2025-2026-Budget-Amendments-1.pdf'; out = []
    for line in pdf(get(link, limit=300)).split('\n'):
        m = re.match(r'\W{0,8}(\d{4}\.\d\d\.\d\d)\s+(.*)$', line)
        v = m and re.search(r'\s{2,}(\d+(?:\.\d+)?%|Free)\s+(?:\S+ ?\S*\s+)??(?:\d+(?:\.\d+)?%|Free)\s', m[2] + ' ')
        if v: out.append((m[1], plain(v[1]) or 'Free'))
    return collect(out), (re.search(r'(\d{4})-(\d{4})-Budget', link) or [''])[0].replace('-Budget', '').replace('-', '/')
def fixed(link, row, when, fix=lambda v: plain(v) or ('Free' if re.fullmatch(r'free|zero|nil', v, re.I) else RULE)):
    """A tariff in one file with the code and the duty on one line."""
    def read(): return collect((m[1], fix(re.sub(r'\s+', ' ', m[2]).strip())) for m in re.finditer(row, pdf(get(link, limit=400)), re.M)), when
    return read
def papua_new_guinea():
    text = pdf(get('https://customs.gov.pg/uploads/HS%202022%20Import%20&%20Export%20Tariff%20Act.pdf', limit=300)); text = text[:re.search(r"(?i)excise", text[200000:]).start() + 200000]; out = []; one = r'(Free|\d+(?:\.\d+)?%|K ?[\d.]+ ?/ ?[\w. ]*?)'
    for code, part in blocks(text, r'\s*(\d{4}\.\d\d\.\d\d)\b', 4):
        # Duty until 2018, duty from 2022.
        if m := next((x for x in (re.search(rf'\s{{2,}}{one}\s{{2,}}{one}(?=\s{{2,}}|$)', p) for p in part) if x), None): out.append((code, plain(m[2]) or ('Free' if m[2] == 'Free' else RULE)))
    return collect(out), '2022'
def ecuador():
    text = pdf(get('https://www.produccion.gob.ec/wp-content/uploads/2023/03/Resolucio%CC%81n-002-2023.pdf', limit=300)); lines = text.split('\n'); out = []; n = r'(\d+(?:[.,]\d+)?)'
    for i, line in enumerate(lines):
        m = re.match(r'\s*(\d{4}\.\d\d\.\d\d\.\d\d)\b(.*)$', line)
        if not m: continue
        if v := re.search(rf'\s{{2,}}(?:\d?[A-Za-z]{{1,3}}\d?|m[²³])\s+{n}%?\s*$', m[2]): out.append((m[1], plain(v[1]))); continue
        # A mixed duty stands in the last column over two or three lines around the code.
        near = ' '.join(re.sub(r'\s+', ' ', x[58:]).strip() for k, x in enumerate(lines[max(0, i - 1):i + 3], max(0, i - 1)) if k == i or not re.match(r'\s*\d{4}\.\d\d', x))
        v = re.search(rf'{n}%? ?\+ ?USD ?{n}(?: ?\d?[a-z]{{1,2}})? ?(por(?: \d?[a-z])? kg|/ ?(?:2u )?par|/ ?kg)', near); out.append((m[1], f'{v[1].replace(",", ".")}% + USD {v[2].replace(",", ".")}/{"pair" if "par" in v[3] else "kg"}' if v else RULE))
    return collect(out), '2023'
def caribbean(link, code, when):
    def read():
        out = []
        for c, part in blocks(pdf(get(link, limit=300)), code, 4):
            v = next((x for x in (re.search(r'\s{2,}(Free|\d+(?:\.\d+)?%|\$ ?[\d.]+ ?/ ?\w+)(?=\s|$)', p[40:]) for p in part) if x), None)
            if v: out.append((c, plain(v[1]) or ('Free' if v[1] == 'Free' else re.sub(r'\$ ?([\d.]+) ?/ ?(\w+)', lambda x: f'XCD {float(x[1]):g}/{x[2].lower()}', v[1]))))
        return collect(out), when
    return read
peru = fixed('https://www.sunat.gob.pe/orientacionaduanera/aranceles/2022/arancel-ad-2022.pdf', r'^\s*(\d{4}\.\d\d\.\d\d\.\d\d)\s+-?.*?\s{2,}(\d{1,2})\s*$', '2022')
myanmar = fixed('https://customs.gov.mm/wp-content/uploads/2024/10/Customs-Tariff-of-Myanmar-2022-updated19.12.2022.pdf', r'^\s*(?:\d{4}\.\d\d\s+)?(\d{4}\.\d\d\.\d\d)\s+\d\d\s+\d\s.*?\s{2,}(\d+(?:\.\d+)?|zero|free|nil)\s*$', '2022-12-19')
st_vincent = caribbean('https://customs.gov.vc/downloads/Customs-Duties-Common-External-Tariff-Order-2022.pdf', r'\s*(\d{4}\.\d\d)\s{0,6}\d\d(?:\d\d)?\b', '2023-01-01')
st_lucia = caribbean('https://www.customs.gov.lc/assets/pdf/Final%20HS%202022%20Customs%20Tariff%20November%2020,%202025.pdf', r'\s*(\d{4}\.\d\d)\s+\d\d\s+\d\d\b', '2025-11-20')
def madagascar():
    year = int(today[:4]); text = ''
    for y in (year, 2026):
        try: text = pdf(get(f'https://www.douanes.gov.mg/srcs/uploads/{y}/01/TARIF-DES-DOUANES-{y}.pdf', tries=2, limit=300)); break
        except Exception:
            if y == 2026: raise
    out = []
    for code, part in blocks(text, r'\s*(\d{4}\.\d\d ?\d\d)\b', 5):
        # Unit, customs duty, value added tax.
        v = next((x for x in (re.search(r'\s(?:kg|u|l|m[23²³]?|p|2u|kwh|1000\S*|[A-Za-z]{1,3})\s+(\d+|ex)\s+(?:\d+|ex)(?=\s|$)', p) for p in part) if x), None)
        if v and (v[1] == 'ex' or int(v[1]) in (0, 5, 10, 15, 20)): out.append((code, plain(v[1]) or 'Free'))
    return collect(out), f'{y}-01'
def chapters(one, keys, most):
    """Reads the files of all chapters. A few damaged files do not stop the others. Their codes stay empty."""
    bad = []
    def read(k):
        try: return one(k)
        except Exception as e: bad.append(f'{k}: {type(e).__name__} {e}'[:120]); return []
    with cf.ThreadPoolExecutor(3) as pool: rows = [x for l in pool.map(read, keys) for x in l]
    if bad: print('chapters without data:', *bad, sep='\n  ', flush=True)
    if len(bad) > most: raise RuntimeError(f'{len(bad)} chapters failed, {bad[0]}')
    return rows
def philippines():
    links = dict((int(c), l) for l, c in re.findall(r'<a href="https://drive\.google\.com/file/d/([\w-]+)/view[^"]*">\s*Chapter (\d+)\s*</a>', page('https://www.tariffcommission.gov.ph/tariff-book-2022')))
    if len(links) < 90: raise RuntimeError(f'only {len(links)} chapters')
    def one(c):
        raw = get(f'https://drive.google.com/uc?export=download&id={links[c]}', limit=120)
        # Google shows a page in between for larger files.
        if raw[:5] != b'%PDF-': raw = get(f'https://drive.usercontent.google.com/download?id={links[c]}&export=download&confirm=t', limit=120)
        text = pdf(raw); time.sleep(.3); out = []; place = int(today[:4]) - 2028 - 1
        for m in re.finditer(r'^\s*(\d{4}\.\d\d\.\d\d[A-Z]?(?:\.\d+)?)\s.*?\s{2,}(\d+(?:\.\d+)?(?:\s+\d+(?:\.\d+)?){4,5})(?:\s+[a-z]\d?\S*)?\s*$', text, re.M): out.append((m[1], plain(m[2].split()[max(place, -5) if place < 0 else -1])))
        return out
    return collect(chapters(one, links, 5)), today[:4]
def belize():
    base = 'https://www.customs.gov.bz/'; links = [x for x, t in re.findall(r'href="(tariffs_PDF/[^"]+\.pdf)"[^>]*>(.*?)</a>', page(base + 'ttpg.html'), re.S) if re.search(r'Chapter\s*\d+', re.sub(r'<[^>]+>', ' ', t), re.I)]
    if len(links) < 85: raise RuntimeError(f'only {len(links)} chapters')
    def one(link):
        text = pdf(get(urllib.parse.quote(html.unescape(base + link), safe=':/%'))); time.sleep(.3)
        return [(m[1], plain(m[2]) or 'Free') for m in re.finditer(r'^\s*(\d{4}\.\d\d(?:\.\d\d)?)\s+\d\d\s.*?\s{2,}(\d+(?:\.\d+)?%|Free)(?=\s)', text, re.M)]
    return collect(chapters(one, links, 8)), '2022'
def lebanon():
    def one(c):
        rows = [(r[0], plain(r[2]) or RULE) for r in table(page(f'http://www.customs.gov.lb/Tariff/Tariff_Table.aspx?CH={c}')) if len(r) > 3 and re.fullmatch(r'\d{4}\.\d\d(\.\d\d)?', r[0]) and re.match(r'\d', r[2])]
        time.sleep(.3); return rows
    with cf.ThreadPoolExecutor(3) as pool: rows = [x for l in pool.map(one, [c for c in range(1, 98) if c != 77]) for x in l]
    return collect(rows), ''
def gulf():
    """The common tariff of the Gulf states from the public tariff list of Kuwait Customs, ten lines on each page."""
    base = 'https://www.kgac.gov.kw/HSCode/'; row = re.compile(r'DataSearch=(\d{4}\.\d\d)[\d.]*".*?<td>\s*([^<]*?)\s*</td>', re.S)
    first = page(base + 'HsCode'); last = max(map(int, re.findall(r'PageFilter\?page=(\d+)', first))); seen = {1: row.findall(first)}
    def one(n): seen[n] = row.findall(page(f'{base}PageFilter?page={n}', tries=3, limit=60)); time.sleep(.2)
    one(2)
    if seen[2] == seen[1] or not seen[2]: raise RuntimeError('the pages of the list do not open')
    with cf.ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(one, n) for n in range(3, last + 1)]: job.result()
    return collect((c, plain(v) or RULE) for l in seen.values() for c, v in l), f'{last} pages'
def israel():
    base = 'https://shaarolami-query.customs.mof.gov.il/CustomspilotWeb/he/CustomsBook/Home/DownloadFileWithName?fileName='; days = []
    def one(part):
        out = []; at = head = None; text = pdf(get(base + part + '.pdf', limit=120)); time.sleep(.3)
        for line in text.split('\n'):
            line = re.sub('[\u202a-\u202e\u200e\u200f\x0c]', '', line).replace('\x03', ' ').replace('\x10', '-')
            # The font of the file replaces the Hebrew letters: the first word is "general duty", the second one "free".
            if 'ʩʬʬʫ ʱʫʮ' in line: at = line.index('ʩʬʬʫ ʱʫʮ') + 4; continue
            if d := re.search(r'(\d\d)/(\d\d)/(20\d\d)', line): days.append(f'{d[3]}-{d[2]}-{d[1]}')
            if h := re.search(r'\s(\d\d\.\d\d)\s*$', line): head = h[1]; continue
            m = re.search(r'\s(\d{6})/\d\s*$', line)
            if not m or not head or at is None: continue
            near = min(((abs((x.start() + x.end()) / 2 - at), x[0]) for x in re.finditer(r'\S+(?: \S+)*', line[:m.start()])), default=(99, ''))
            if near[0] <= 11: out.append((head + m[1][:2], 'Free' if near[1] == 'ʸʥʨʴ' else plain(near[1]) or RULE))
        return out
    parts = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI']
    return collect(chapters(one, parts, 1)), max(days, default='')
def vietnam():
    links = sorted(set(re.findall(r'https://congbaocdn[^"\' ]+pdf', page('https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-26-2023-nd-cp-39522/45477.htm')))); out = []
    if len(links) < 13: raise RuntimeError(f'only {len(links)} parts of the gazette')
    for link in links:
        # The first part holds the export tariff.
        text = pdf(get(link, limit=120)); time.sleep(.3)
        start = re.search(r'BIỂU THUẾ\s+NHẬP KHẨU\s+ƯU\s+ĐÃI\s+THEO DANH MỤC', text); text = text[start.start():] if start else ''
        for m in re.finditer(r'^\s*(\d{4}\.\d\d\.\d\d)\b.*?\s{2,}(\d+(?:,\d+)?)\s*$', text, re.M):
            if m[1][:2] < '98': out.append((m[1], plain(m[2])))
    # Rates that decrees 73/2025 and 199/2025 changed. Groups whose single codes are not clear point to the official tariff.
    later = {'0207.14.20': '15%', '0802.51.00': '5%', '0808.10.00': '5%', '0809.29.00': '5%', '0806.20.00': '5%', '2207.20.11': '5%', '2207.20.19': '5%', '8703.23.57': '50%', '8703.23.63': '50%', '8703.24.51': '32%',
        '2711.11.00': '2%', '1005.90.99': 'Free', '7209.18.10': '7%'}
    unclear = ('0802.1', '3901', '9401.31', '9401.41', '9401.6', '9401.91', '9403.3', '9403.4', '9403.5', '9403.6', '9403.91')
    out = [(c, later.get(c) or ('Free' if c.startswith(('2304', '4421')) else RULE if c.startswith(unclear) else v)) for c, v in out]
    return collect(out), '2023, with the changes of 2025'
def georgia():
    """Article 197 of the Tax Code lists the goods with a duty of 12% and 5% and the drinks with a duty by volume. Everything else is free."""
    raw = page('https://matsne.gov.ge/en/document/view/1043717', limit=120); text = html.unescape(re.sub(r'<[^>]+>', '|', re.sub(r'(?s)<(script|style).*?</\1>', '', raw))); text = re.sub(r'[|\s]*\|[|\s]*', '|', text)
    text = text[text.index('|1. A 12% rate of import duty shall apply'):]; text = text[:text.index('Article 198')]; five = re.search(r'\|2\.\s+A 5% rate', text).start(); third = re.search(r'\|3\.\s', text[five:]).start() + five; rates = {}
    def codes(part): return [re.sub(r'\D', '', x) for x in re.findall(r'(?<=\|)\d{1,3}\|(\d{4}(?: \d\d)?(?: \d{3})?(?: \d\d)?(?: \d{3} \d\d)?)(?=\|)', part)]
    for part, v in ((text[:five], '12%'), (text[five:third], '5%'), (text[third:], RULE)):
        for c in codes(part):
            for h in HS:
                if h.startswith(c[:6]): rates.setdefault(h, set()).add(v); len(c) > 6 and c[6:].strip('0') and rates[h].add('Free')
    for h in HS:
        if h.startswith('8703'): rates[h] = {RULE}
    if len(rates) < 300: raise RuntimeError(f'only {len(rates)} codes with a duty')
    return {h: joined(rates.get(h, {'Free'})) for h in HS}, ''
def sri_lanka():
    links = {int(c): l for l, c in re.findall(r'href="([^"]*Tariff[^"]*_Chap_(\d\d)[^"]*\.pdf)"', page('https://www.customs.gov.lk/customs-tariff/import-tariff/'))}
    if len(links) < 90: raise RuntimeError(f'only {len(links)} chapters')
    def one(c):
        text = pdf(get(urllib.parse.quote(html.unescape(links[c]), safe=':/%()'), limit=120)); time.sleep(.3); return lanka_rows(text)
    when = re.search(r'Updated (\d\d)\.(\d\d)\.(20\d\d)', html.unescape(links[2])); return collect(chapters(one, sorted(links), 5)), f'{when[3]}-{when[2]}-{when[1]}' if when else ''
def lanka_rows(text):
    out = []; vat = None
    for page_ in text.split('\f'):
        v = [x.start() for x in re.finditer(r'(?m)(?<=\s)18%', page_)]; lines = page_.split('\n')
        seen = [m.start() for l in lines if (m := re.search(r'(?<=\s)18%(?=\s)', l))]; vat = max(set(seen), key=seen.count) if seen else vat
        if vat is None: continue
        for code, part in blocks(page_, r'\s*(?:\d\d\.\d\d\s+)?(\d{4}\.\d\d(?:\.\d\d)?)\w?\s', 9):
            for l in part:
                x = list(re.finditer(r'\S+', l)); k = next((n for n, t in enumerate(x) if abs(t.start() - vat) <= 4 and re.fullmatch(r'18%|Ex|Free', t[0])), None)
                if not k: continue
                before = x[k - 1]; near = x[k].start() - before.end() <= 14 and (plain(before[0]) if before[0].endswith('%') else 'Free' if before[0] == 'Free' else None)
                # A duty of several lines, such as 20% or Rs. 100 per item, stands above and below this line.
                many = any(re.search(r'Rs|\d/|\bor\b', q[max(0, vat - 24):vat - 1]) for q in part)
                out.append((code, RULE if many or not near else near)); break
    return out
def aruba():
    out = []; one = r'\.{4,}\s*(IR f.*|\d+(?:,\d+)? ?%?)\s*$'
    for code, part in blocks(pdf(get('https://www.douane.aw/wp-content/uploads/2023/07/Tarief-van-invoerrechten-versie-1-augustus-2023.pdf', limit=200)), r'\s*(\d{4}\.\d{2,4})\s', 9):
        if v := next((m for m in (re.search(one, p) for p in part) if m), None): out.append((code, plain(v[1]) or RULE))
    return collect(out), '2023-08-01'
def indonesia():
    """Regulation 26/PMK.010/2022 and its amendments. The amendments number all lines, so the clean codes of the second
    amendment and the rates of the first text are joined by number."""
    site = 'https://jdih.kemenkeu.go.id/'; first = page(site + 'dok/26-pmk-010-2022', limit=200)
    def law(markup): return pdf(get(site + re.search(r'api/download/[^"\\]+\.pdf', markup)[0], limit=400))
    acts = sorted(set(re.findall(r'dok/(pmk-\d+-tahun-20\d\d)', first)), key=lambda x: (x[-4:], x))
    if 'pmk-62-tahun-2025' not in acts: raise RuntimeError('the list of amendments is not complete')
    # The page also offers a short abstract, so the longest file counts.
    files = [pdf(get(site + x, limit=400)) for x in dict.fromkeys(re.findall(r'api/download/[^"\\]+\.pdf', first))]; text = max(files, key=len)
    def rows(t): return re.findall(r'(?m)^\s*(\d{1,5})\s+(\d{4}\.\d\d\.\d\d)\b(.*)$', t)
    known = {0, 2, 2.5, 5, 7, 7.5, 10, 12, 12.5, 15, 17, 17.5, 20, 22, 22.5, 25, 30, 35, 40, 45, 50, 60, 80, 90, 150}
    def rate(x):
        if m := re.search(r'Rp\.?\s*([\d.]+)\s*,?\s*-?\s*/\s*(\w+)', x): return f"IDR {m[1].replace('.', '')}/{ {'ltr': 'l', 'liter': 'l'}.get(m[2].lower(), m[2].lower())}"
        m = re.search(r'\s[^\dlIOoS\s]{0,2}([\dlIOoS]{1,3})[.,]([\dOoS]{2})\W*[%o]?[\W1oO]*$', x)
        if not m: return None
        a, b = (k.translate(str.maketrans('lIOoS', '11005')) for k in m.groups()); v = float(f'{a}.{b}'); return ('Free' if v == 0 else f'{v:g}%') if v in known else None
    base, codes = {}, {}
    # The scan of the first text has some damaged codes, but its numbers and rates are clear.
    for l in text.split('\n'):
        if (m := re.match(r'\s*(\d{1,5})\s+(\d{4}[.,]\s?[\dlO]{2}[.,]\s?[\dlO]{2})\b(.*)$', l)) and (v := rate(m[3])): base[int(m[1]), m[2][:2]] = v
    special, fresh_rates = set(), set()
    for a in acts:
        t = law(page(site + 'dok/' + a, limit=200)); start = t.find('LAMPIRAN'); start = len(t) if start < 0 else start
        for n, c, x in rows(t[start:]):
            if a == 'pmk-62-tahun-2025': codes[c] = int(n)
            if (v := rate(x)) and c < '98': base[c] = v; fresh_rates.add(c)
        for c in re.findall(r'\b\d{4}\.\d\d\.\d\d\b', t[:start]): special.add((a, c))
    out = []; lost = 0
    for c, n in codes.items():
        if c >= '98': continue
        v = base.get(c) or base.get((n, c[:2])); lost += not v
        # Plastic raw materials are free for six months from 9 October 2026. Other temporary duties point to the official text.
        named = {a for a, x in special if x == c and c not in fresh_rates}
        if named: v = 'Free' if named == {'pmk-68-tahun-2026'} and today <= '2027-04-08' else v if named == {'pmk-68-tahun-2026'} else RULE
        if v: out.append((c, v))
    if lost > 300: raise RuntimeError(f'{lost} lines without a rate')
    return collect(out), acts[-1].replace('pmk-', 'PMK ').replace('-tahun-', '/')
shared, lock = {}, threading.Lock()
def central(k):
    """The five countries of Central America stand in one file, which is read once."""
    def read():
        with lock:
            if 'sica' not in shared: shared['sica'] = central_america()
        rates, note = shared['sica']; return rates[k], note
    return read

# Raise this number when the way of writing a duty changes, so that the change log only shows real changes.
FORMAT = 4
MARKETS = {'US': usa, 'EU': lambda: gov_uk('xi'), 'GB': lambda: gov_uk('uk'), 'CA': canada, 'JP': japan, 'AU': australia, 'NZ': new_zealand, 'CH': switzerland, 'NO': norway, 'BR': brazil,
    'MX': mexico, 'MS': lambda: brazil(True), 'ZA': south_africa, 'EA': east_africa, 'RU': eurasia, 'KR': korea, 'MY': malaysia, 'PK': pakistan,
    'CN': china, 'WA': west_africa, **{k: central(k) for k in ('GT', 'SV', 'HN', 'NI', 'CR')}, 'RS': serbia, 'MK': north_macedonia, 'PH': philippines, 'MM': myanmar, 'LB': lebanon, 'PE': peru, 'EC': ecuador,
    'BZ': belize, 'VC': st_vincent, 'LC': st_lucia, 'FJ': fiji, 'PG': papua_new_guinea, 'MU': mauritius, 'MG': madagascar, 'ZW': zimbabwe, 'GC': gulf, 'IL': israel, 'VN': vietnam, 'GE': georgia, 'LK': sri_lanka, 'AW': aruba, 'ID': indonesia}
# A list of many small pages is read once a week, so that the server of the authority is not loaded every day.
WEEKLY = {'GC', 'ID'}
def fresh(k, s): return s.get('read', '') >= (now.date() - datetime.timedelta(days=6 if k in WEEKLY else 0)).isoformat()
def sound(rates):
    """A tariff with an impossible duty is damaged. It is refused, and the last good data of this market stays."""
    for c, r in rates.items():
        if not 0 < len(r) <= 130 or re.search(r'[<>{}|]|\bNone\b|\bnan\b|\de\+', r): raise RuntimeError(f'unreadable duty {c}: {r[:60]}')
        if any(float(x) > 1500 for x in re.findall(r'(\d+(?:\.\d+)?)%', r)): raise RuntimeError(f'impossible duty {c}: {r[:60]}')
    free = sum(r == 'Free' for r in rates.values()) / len(rates)
    if not .005 < free < .999: raise RuntimeError(f'{free:.0%} of the codes free')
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
    queues = [[k for k in q if k in only] for q in (['EU', 'GB'], ['US', 'CA', 'NO', 'MX'], ['JP', 'BR', 'MS'], ['AU', 'ZA', 'EA'], ['NZ', 'CH', 'PK'], ['RU'], ['KR', 'MY'], ['CN'], ['WA', 'MG', 'ZW'], ['GT', 'SV', 'HN', 'NI', 'CR', 'PE', 'EC'], ['RS', 'MK', 'MU'], ['PH'], ['MM', 'LB'], ['BZ'], ['VC', 'LC', 'FJ', 'PG'], ['GC'], ['IL'], ['VN', 'GE'], ['LK', 'AW'], ['ID'])]
    done = {}
    def line(queue):
        for k in queue: done[k] = work(k); print(time.strftime('%H:%M:%S'), k, done[k] if isinstance(done[k], str) else 'read', flush=True)
    pool = cf.ThreadPoolExecutor(len(queues)); cf.wait([pool.submit(line, q) for q in queues if q], timeout=25 * 60)
    # A server that does not answer in time holds up nobody. Its last good data stays, and the next run asks again.
    for k in only:
        if k in MARKETS and k not in done: done[k] = 'TimeoutError: no complete answer within 25 minutes'
    done = dict(done)
    for key, r in done.items():
        s = status.setdefault(key, {})
        if isinstance(r, str): problems.append(f'{key}: {r}'); s['error'] = r; continue
        if key == 'EU':
            # The service leaves out duties with a condition. The monthly extraction of TARIC has them.
            lines = (load('parts/eu.json', None) or {}).get('line', {}); r = ({**{c: joined([x[2] for x in l]) for c, l in lines.items() if c in HS and c not in r[0]}, **r[0]}, *r[1:])
        rates, note, took = r; s.pop('error', None); s.update(read=today, codes=len(rates), note=note, seconds=took); before = m.get(key)
        names = sorted(set(rates.values())); at = {n: i for i, n in enumerate(names)}; new = {k: at[v] for k, v in rates.items()}
        was = {k: before['n'][i] for k, i in before['r'].items()} if before else {}
        moved = [] if (before or {}).get('f') != FORMAT else [[today, key, k, was[k], rates[k]] for k in rates if k in was and was[k] != rates[k]]
        # Thousands of changes at once are a new edition of the tariff or another way of writing, and not news about single products.
        if len(moved) > 1200: log['e'].insert(0, [today, key, len(moved)])
        else: log['l'] = moved + log['l']
        m[key] = {'at': today if moved or not before or was.keys() != rates.keys() else before['at'], 'read': today, 'f': FORMAT, 'note': note, 'n': names, 'r': new}
        print(key, len(rates), 'codes,', len(names), 'different duties,', len(moved), 'changed,', note, f'{took} s;', *(f'{c}: {rates.get(c)} |' for c in ('854143', '870323', '020130', '610910', '220421', '100630')))
    # The website takes a list of fewer than 11 different duties for a damaged file. A tariff with fewer gets unused entries at the end.
    for x in m.values(): x['n'] += [t for t in (f'{i}%' for i in range(1, 30)) if t not in x['n']][:max(0, 12 - len(x['n']))]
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
    status = load('status.json', {'s': {}})['s']; todo = sys.argv[1:] or [k for k in [*MARKETS, 'averages'] if not fresh(k, status.get(k, {})) or k in MARKETS and load('tariffs.json', {'m': {}})['m'].get(k, {}).get('f') != FORMAT]
    if any(k in MARKETS for k in todo): duties(status, todo)
    if 'averages' in todo: averages(status)
    # Sources without a good answer for more than five days are named here. The workflow opens an issue about them.
    limit = lambda k: (now.date() - datetime.timedelta(days=12 if k in WEEKLY else 5)).isoformat(); late = sorted(k for k in [*MARKETS, 'averages'] if status.get(k, {}).get('read', status.get(k, {}).get('first', today)) < limit(k))
    for k in MARKETS: status.setdefault(k, {}).setdefault('first', today)
    save('status.json', {'run': now.isoformat(timespec='seconds'), 'late': late, 's': status})
    with open('late.txt', 'w') as f: f.write('\n'.join(f'{k}: last good data {status[k].get("read", "none")}. {status[k].get("error", "")}' for k in late))
    for p in problems: print('::warning::' + p)
    sys.stdout.flush(); os._exit(0)  # Readers of slow servers may still be waiting.
