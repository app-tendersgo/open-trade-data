"""Facts for the import and export guides by country. Run once a week by .github/workflows/markets.yml.

Writes guides.json:
  t  parties of transport, sales and arbitration conventions: United Nations Treaty Collection, UNCITRAL, ICAO, WCO
  w  freight, trade and logistics indicators: World Bank, World Development Indicators, CC BY 4.0
  f  railways, ports, airports, borders and trade partners: The World Factbook, public domain, open copy github.com/factbook
A source that fails, shrinks or looks damaged keeps its last good data. Sources that stay late are listed in late-markets.txt.
"""
import datetime, html, io, json, os, re, subprocess, sys, tarfile, tempfile, unicodedata
from prices import ROOT, get, today
FILE = os.path.join(ROOT, 'guides.json')
FORMAT = 1  # A new number reads all sources again
UN = 'https://treaties.un.org/doc/Publication/MTDSG/'
PDF = {'tir': 'Volume%20I/Chapter%20XI/XI-A-16.en.pdf', 'cmr': 'Volume%20I/Chapter%20XI/XI-B-11.en.pdf', 'ecmr': 'Volume%20I/Chapter%20XI/XI-B-11-b.en.pdf',
  'adr': 'Volume%20I/Chapter%20XI/XI-B-14.en.pdf', 'atp': 'Volume%20I/Chapter%20XI/XI-B-22.en.pdf', 'nyc': 'Volume%20II/Chapter%20XXII/XXII-1.en.pdf'}
LEAST = {'tir': 75, 'cmr': 55, 'ecmr': 35, 'adr': 50, 'atp': 48, 'nyc': 165, 'cisg': 95, 'mc99': 135, 'mletr': 10, 'eata': 30}
WB = {'teu': 'IS.SHP.GOOD.TU', 'air': 'IS.AIR.GOOD.MT.K1', 'rail': 'IS.RRS.GOOD.MT.K6', 'km': 'IS.RRS.TOTL.KM', 'ex': 'TX.VAL.MRCH.CD.WT', 'im': 'TM.VAL.MRCH.CD.WT', 'lsci': 'IS.SHP.GCNW.XQ',
  'lo': 'LP.LPI.OVRL.XQ', 'lc': 'LP.LPI.CUST.XQ', 'li': 'LP.LPI.INFR.XQ', 'ls': 'LP.LPI.ITRN.XQ', 'll': 'LP.LPI.LOGS.XQ', 'lt': 'LP.LPI.TRAC.XQ', 'lm': 'LP.LPI.TIME.XQ'}
HERE = os.path.dirname(os.path.abspath(__file__))
PLACES = json.load(open(os.path.join(HERE, 'guide-places.json'), encoding='utf-8'))  # ISO code: [factbook file, names]
flat = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
NAME = {flat(n): c for c, (_, l) in PLACES.items() for n in l}
def code(name):
    k = flat(re.sub(r'\(.*?\)|\d.*', '', name)); return NAME.get(k)

def text(pdf):
    if pdf[:4] != b'%PDF': raise RuntimeError('not a PDF file')
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(pdf); f.flush()
        return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
DATE = r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s+\d{4}'
def united_nations(t):
    """Two columns of names. A name counts when a date of ratification, accession or succession stands next to it."""
    said = int(re.search(r'Parties:\s*(\d+)', t)[1]); out = set()
    end = re.search(r'\n\s*Declarations and Reservations|\n\s*Notes:|\n\s*(?:DECLARATIONS|NOTES)', t)
    lines = t[t.index('Participant'):end.start() if end else None].split('\n'); at = 0
    cols = [[], []]
    for l in lines:
        m = [x.start() for x in re.finditer('Participant', l)]
        if len(m) > 1: at = m[1]
        if re.search(r'XI [AB] \d|XXII 1|TRANSPORT AND COMM|COMMERCIAL ARB', l): continue
        cols[0].append(l[:at] if at else l); cols[1].append(l[at:] if at else '')
    whole = ' \n'.join(' '.join(c.split()) for c in cols[0]) + ' \n' + ' \n'.join(' '.join(c.split()) for c in cols[1])
    whole = whole.replace('’', "'")
    whole = re.sub(r'(?<=[A-Za-z\)])[\d,]+(?=\W)', '', whole)
    spots = []
    for c, (_, l) in PLACES.items():
        for n in l:
            p = r'(?<![A-Za-z])' + r'\s+'.join(re.escape(w) for w in n.split()) + r'(?![A-Za-z])'
            for m in re.finditer(p, whole): spots.append((m.start(), -len(n), m.end(), c))
    spots.sort(); keep = []; last = -1
    for a, _, b, c in spots:
        if a >= last: keep.append((a, b, c)); last = b
    for a, b, c in keep: out.add(c)
    return said, sorted(out)
def uncitral(url):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '|', get(url).decode('utf-8', 'replace'))))
def treaties(old):
    out = dict(old); late = []
    def put(k, read):
        try:
            l = sorted(set(read()))
            if len(l) < max(LEAST[k], len(old.get(k, [])) - 2): raise RuntimeError(f'only {len(l)} parties')
            out[k] = l
        except Exception as e: late.append(f'{k}: {e}')
    for k, u in PDF.items():
        def read(k=k, u=u):
            said, l = united_nations(text(get(UN + u))); l = [c for c in l if c not in SIGNED.get(k, '').split()]
            if abs(said - len(l)) > 3: raise RuntimeError(f'{len(l)} names for {said} parties')
            return l
        put(k, read)
    def cisg():
        t = uncitral('https://uncitral.un.org/en/texts/salegoods/conventions/sale_of_goods/cisg/status'); l = []
        t = t[t.index('Entry into force'):]
        for r in re.split(r'(?=\|\s*[A-Z][a-zà-ÿ])', t):
            c = code(re.sub(r'\([a-f]\)|[|,]', ' ', re.split(r'\d', r)[0]).strip())
            if c and len(re.findall(r'\d\d/\d\d.\d{4}', r)) > 1: l.append(c)
        return l
    put('cisg', cisg)
    def mc99():
        l = []
        for r in text(get('https://www.icao.int/sites/default/files/secretariat/legal/List%20of%20Parties/Mtl99_EN.pdf')).split('\n'):
            m = re.match(r'\s*([A-Z][A-Za-zÀ-ÿ’\'\-\.,() ]+?)\s*(?:\([\d]+\))*\s{2,}(\S+)\s+(\S.*?)\s{2,}(\S+)\s*$', r)
            if m and re.match(r'\d', m[4]) and (c := code(m[1])): l.append(c)
        return l
    put('mc99', mc99)
    def mletr():
        t = uncitral('https://uncitral.un.org/en/texts/ecommerce/modellaw/electronic_transferable_records/status')
        t = t[t.index('jurisdictions'):]; return [c for c in map(code, t[:t.index('Disclaimer')].split('|')) if c]
    put('mletr', mletr)
    def eata():
        t = uncitral('https://www.wcoomd.org/en/topics/facilitation/instrument-and-tools/conventions/pf_ata_system_conven.aspx'); t = t[t.index('Activation Date'):t.index('Contact your issuing')]; l = []
        now = {}
        for part in re.finditer(r'([^|]*?[A-Za-z][^|]*?)\|[|\s]*(\d{1,2} \w+ 20\d\d)', t):
            day = datetime.datetime.strptime(part[2], '%d %B %Y').date().isoformat()
            for n in re.split(r'[,:]', part[1]):
                if c := code(n): now[c] = day
        out['eatad'] = {**old.get('eatad', {}), **now}
        return list(now)
    put('eata', eata)
    return out, late
SIGNED = {'ecmr': 'BE', 'atp': 'CH'}  # Signed, not ratified

def world_bank():
    out = {}
    for k, ind in WB.items():
        head, rows = json.loads(get(f'https://api.worldbank.org/v2/country/all/indicator/{ind}?format=json&per_page=20000&date={today.year - 12}:{today.year}'))
        n = 0
        for r in rows:
            c = r['country']['id']
            if r['value'] is None or c not in PLACES: continue
            o = out.setdefault(c, {})
            if k not in o or o[k][0] < int(r['date']): o[k] = [int(r['date']), round(r['value'], 2)]; n += 1
        if n < 40: raise RuntimeError(f'{ind}: only {n} countries')
    return out

T = lambda d, *p: (T(d.get(p[0]) or {}, *p[1:]) if p else (d.get('text', '') if isinstance(d, dict) else ''))
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
def factbook():
    out = {}
    with tarfile.open(fileobj=io.BytesIO(get('https://codeload.github.com/factbook/factbook.json/tar.gz/refs/heads/master'))) as tar:
        files = {'/'.join(m.name.split('/')[1:])[:-5]: m for m in tar.getmembers() if m.name.endswith('.json')}
        for c, (path, _) in PLACES.items():
            if path in files: out[c] = facts(json.loads(tar.extractfile(files[path]).read()))
    return out
def facts(d):
    a, e, g = d.get('Transportation', {}), d.get('Economy', {}), d.get('Geography', {}); o = {}
    year = lambda s: (re.findall(r'\((\d{4})', s) or [''])[-1]
    def first(s, p=r'([\d,.]+)'):
        m = re.search(p, s); return float(m[1].replace(',', '')) if m else None
    r = a.get('Railways', {}); t = clean(T(r, 'total') or T(r))
    if (v := first(t, r'([\d,.]+) km')) is not None:
        o['rail'] = [int(v), year(t)]
        if m := re.search(r'([\d,]+) km electrified', ' '.join(clean(T(r, k)) for k in r if isinstance(r[k], dict)) + t): o['rail'].append(int(m[1].replace(',', '')))
    gauges = []
    for k in r:
        if isinstance(r[k], dict) and 'dual' not in k:
            for m in re.finditer(r'([\d,.]+) km (?:\(\d{4}\) ?)?([01]\.\d+)-?\s?m', clean(T(r, k))): gauges.append([round(float(m[2]) * 1000), int(float(m[1].replace(',', '')))])
    if gauges: o['gauge'] = sorted(gauges, key=lambda x: -x[1])
    for k, n in (('Airports', 'air'), ('Roadways', 'road'), ('Waterways', 'water')):
        t = clean(T(a, k, 'total') or T(a, k))
        if (v := first(t)) is not None: o[n] = [int(v), year(t)]
    t = clean(T(a, 'Merchant marine', 'total'))
    if (v := first(t)) is not None: o['fleet'] = [int(v), year(t)]
    t = clean(T(a, 'Ports', 'key ports'))
    if t: o['ports'] = t
    t = clean(T(g, 'Coastline'))
    if (v := first(t, r'([\d,.]+) km')) is not None: o['coast'] = int(v)
    t = clean(T(g, 'Land boundaries', 'border countries') or next((T(g, 'Land boundaries', k) for k in g.get('Land boundaries', {}) if k.startswith('border countries')), ''))
    o['border'] = [[c, int(float(m[2].replace(',', '')))] for m in re.finditer(r'([A-Z][^;\d]*?)\s*([\d,.]+) km', t) if (c := code(m[1]))]
    for k, n in (('Exports', 'x'), ('Imports', 'm')):
        l = sorted((y for y in e.get(k, {}) if re.search(r'\d{4}$', y)), reverse=True)
        if l and (m := re.match(r'\$([\d.,]+) (trillion|billion|million)', clean(T(e, k, l[0])))): o[n] = [int(l[0][-4:]), round(float(m[1].replace(',', '')) * {'trillion': 1e6, 'billion': 1e3, 'million': 1}[m[2]], 1)]
        t = clean(T(e, k + ' - partners')); v = [[c, int(m[2])] for m in re.finditer(r'([A-Z][^,\d]*?(?:, The)?) (\d+)%', t) if (c := code(m[1])) and c != 'GM']  # The code GM of the source means Germany
        if v: o[n + 'p'] = [year(t), v[:5]]
        t = clean(T(e, k + ' - commodities'))
        if t and t != 'NA': o[n + 'c'] = [year(t), re.sub(r'\s*\((?:\d{4}|NA).*', '', t)]
    return {k: v for k, v in o.items() if v not in ([], None)}

def main():
    data = json.load(open(FILE, encoding='utf-8')) if os.path.exists(FILE) else {}
    late = []; fresh = data.get('v') == FORMAT and '--all' not in sys.argv
    due = lambda k, days: not (fresh and k in data and (today - datetime.date.fromisoformat(data[k]['read'])).days < days)
    if due('t', 7):
        l, bad = treaties(data.get('t', {}).get('l', {}))
        data['t'] = {'read': today.isoformat() if not bad else data.get('t', {}).get('read', '2000-01-01'), 'l': l}; late += bad
    for k, read, least, days in (('w', world_bank, 200, 28), ('f', factbook, 225, 28)):
        if not due(k, days): continue
        try:
            l = read()
            if len(l) < least: raise RuntimeError(f'only {len(l)} countries')
            data[k] = {'read': today.isoformat(), 'l': l}
        except Exception as e: late.append(f'{k}: {e}')
    data['v'] = FORMAT
    if all(k in data and data[k]['l'] for k in 'twf'):
        with open(FILE, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(late or 'All sources read')
    old = [x for x in late if x[0] in data and (today - datetime.date.fromisoformat(data[x[0]]['read'])).days > 40 or x[:1] not in data]
    treaty = data.get('t', {}).get('read', '2000-01-01')
    if late and (old or (today - datetime.date.fromisoformat(treaty)).days > 21):
        with open(os.path.join(ROOT, 'late-markets.txt'), 'a', encoding='utf-8') as f: f.write('\n'.join('Guides, ' + x for x in late) + '\n')
if __name__ == '__main__': main()
