"""Prices of materials for contracts with price adjustment. Run every day by .github/workflows/markets.yml.

Writes prices.json with monthly series:
  wb   World Bank Commodity Price Data (The Pink Sheet), nominal US dollars, CC BY 4.0
  us   U.S. Bureau of Labor Statistics, Producer Price Index by commodity, not seasonally adjusted, public domain
  eu   Eurostat, producer prices in industry, domestic market, 2021 = 100, reuse with source
A source that fails, shrinks or looks damaged keeps its last good data. Sources that stay late are listed in late-markets.txt.
"""
import datetime, io, itertools, json, os, re, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, 'prices.json')
AGENT = 'TendersGo-Data/1.0 (contact@tendersgo.com)'
today = datetime.date.today()
def get(url, data=None, limit=90):
    for n in range(3):
        try:
            r = urllib.request.Request(url, data=data, headers={'User-Agent': AGENT, **({'Content-Type': 'application/json'} if data else {})})
            with urllib.request.urlopen(r, timeout=limit) as f: return f.read()
        except Exception:
            if n == 2: raise
            time.sleep(15 * (n + 1))
def month(start, n):
    y, m = map(int, start.split('-')); n += y * 12 + m - 1
    return f'{n // 12}-{n % 12 + 1:02d}'
def pack(points):
    """{'2026-11': 1.5} as first month and list of values. Months without a value are null."""
    ks = sorted(points); out = []; m = ks[0]
    while m <= ks[-1]: out.append(points.get(m)); m = month(m, 1)
    return {'f': ks[0], 'v': out}

WB = {'Crude oil, average': 'oil', 'Crude oil, Brent': 'brent', 'Crude oil, Dubai': 'dubai', 'Crude oil, WTI': 'wti', 'Coal, Australian': 'coal', 'Natural gas, US': 'gas-us', 'Natural gas, Europe': 'gas-eu', 'Liquefied natural gas, Japan': 'lng',
  'Coffee, Arabica': 'arabica', 'Coffee, Robusta': 'robusta', 'Tea, avg 3 auctions': 'tea', 'Palm oil': 'palm-oil', 'Soybeans': 'soybeans', 'Soybean oil': 'soybean-oil', 'Sunflower oil': 'sunflower-oil', 'Barley': 'barley', 'Maize': 'maize', 'Rice, Thai 5%': 'rice', 'Wheat, US SRW': 'wheat-srw', 'Wheat, US HRW': 'wheat-hrw',
  'Beef': 'beef', 'Chicken': 'chicken', 'Sugar, world': 'sugar', 'Sawnwood, Cameroon': 'sawnwood-cm', 'Sawnwood, Malaysian': 'sawnwood', 'Plywood': 'plywood', 'Cotton, A Index': 'cotton', 'Rubber, TSR20': 'rubber', 'Rubber, RSS3': 'rubber-rss3',
  'Phosphate rock': 'phosphate', 'DAP': 'dap', 'TSP': 'tsp', 'Urea': 'urea', 'Potassium chloride': 'potash', 'Aluminum': 'aluminium', 'Iron ore, cfr spot': 'iron-ore', 'Copper': 'copper', 'Lead': 'lead', 'Tin': 'tin', 'Nickel': 'nickel', 'Zinc': 'zinc'}
US = ['WPU1017', 'WPU1707', 'WPU1704', 'WPU1706', 'WPU1074', 'WPU102501', 'WPU102502', 'WPU1026', 'WPU057303', 'WPU058102', 'WPU1394', 'WPU1322', 'WPU1333', 'WPU1321', 'WPU1331', 'WPU1332', 'WPU1342', 'WPU1311', 'WPU137', 'WPU1392', 'WPU081', 'WPU083', 'WPU07210603', 'WPU0621', 'WPU1361']
US = ['WPU101704' if s == 'WPU1704' else 'WPU101707' if s == 'WPU1707' else 'WPU101706' if s == 'WPU1706' else s for s in US]
EU = ['C161', 'C192', 'C231', 'C233', 'C235', 'C2363', 'C241', 'C242', 'C2442', 'C2444', 'C251', 'C2732']

def world_bank():
    import openpyxl
    page = get('https://www.worldbank.org/en/research/commodity-markets').decode('utf-8', 'replace')
    link = re.search(r'https://thedocs[^"\']+CMO-Historical-Data-Monthly\.xlsx', page)
    if not link: raise RuntimeError('no link to the monthly file')
    rows = list(openpyxl.load_workbook(io.BytesIO(get(link[0])), read_only=True, data_only=True)['Monthly Prices'].iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if r and any(str(c).startswith('Crude oil, Brent') for c in r if c))
    said = next((re.search(r'(\w+ \d{1,2}, \d{4})', str(r[0])) for r in rows[:head] if r[0] and 'pdated' in str(r[0])), None)
    cols = {}
    for i, c in enumerate(rows[head]):
        name = re.sub(r'\s*\*+\s*$', '', str(c or '')).strip()
        if name in WB: cols[i] = WB[name]
    if set(cols.values()) != set(WB.values()): raise RuntimeError(f'missing columns: {sorted(set(WB.values()) - set(cols.values()))}')
    data = {k: {} for k in cols.values()}
    for r in rows[head + 2:]:
        m = re.fullmatch(r'(\d{4})M(\d\d)', str(r[0] or ''))
        if not m or m[1] < '2000': continue
        for i, k in cols.items():
            if isinstance(r[i], (int, float)) and r[i] > 0: data[k][f'{m[1]}-{m[2]}'] = float(f'{r[i]:.5g}')
    return {'updated': datetime.datetime.strptime(said[1], '%B %d, %Y').date().isoformat() if said else '', 's': {k: pack(v) for k, v in data.items()}}
def bls():
    out = {}
    body = json.dumps({'seriesid': US, 'startyear': str(today.year - 9), 'endyear': str(today.year)}).encode()
    j = json.loads(get('https://api.bls.gov/publicAPI/v1/timeseries/data/', body))
    if j.get('status') != 'REQUEST_SUCCEEDED': raise RuntimeError(str(j.get('message'))[:200])
    for s in j['Results']['series']:
        p = {f"{d['year']}-{d['period'][1:]}": float(d['value']) for d in s['data'] if re.fullmatch(r'M(0\d|1[0-2])', d['period']) and re.fullmatch(r'[\d.]+', d['value'])}
        if p: out[s['seriesID']] = {**pack(p), 'p': sum(any(f.get('code') == 'P' for f in d['footnotes']) for d in s['data'])}
    return {'updated': today.isoformat(), 's': out}
def eurostat():
    url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inppd_m?format=JSON&lang=EN&sinceTimePeriod=2018-01&s_adj=NSA&unit=I21&indic_bt=PRC_PRR_DOM' + ''.join('&nace_r2=' + c for c in EU)
    j = json.loads(get(url, limit=180)); ids, size = j['id'], j['size']
    cats = [sorted(j['dimension'][k]['category']['index'], key=j['dimension'][k]['category']['index'].get) for k in ids]
    out = {}
    step = [1] * len(size)
    for i in range(len(size) - 2, -1, -1): step[i] = step[i + 1] * size[i + 1]
    for pos, v in j['value'].items():
        at = {k: cats[i][int(pos) // step[i] % size[i]] for i, k in enumerate(ids)}
        if at['unit'] != 'I21' or v <= 0: continue
        geo = {'EU27_2020': 'EU', 'EL': 'GR', 'UK': 'GB'}.get(at['geo'], at['geo'])
        if len(geo) == 2: out.setdefault(at['nace_r2'], {}).setdefault(geo, {})[at['time']] = v
    old = month(f'{today:%Y-%m}', -14)
    # Countries that stopped to report are left out.
    return {'updated': str(j.get('updated', ''))[:10], 's': {n: {g: pack(p) for g, p in sorted(l.items()) if max(p) >= old and len(p) >= 24} for n, l in out.items()}}

def last(s): return month(s['f'], len(s['v']) - 1)
def flat(d): return {f'{k} {g}': s for k, l in d['s'].items() for g, s in (l.items() if 'v' not in l else [('', l)])}
def sound(new, old):
    """Plausible data: every value positive, no jump beyond a factor of six, and not less than before."""
    n = flat(new)
    if not n: return 'no series'
    for k, s in n.items():
        v = [x for x in s['v'] if x is not None]
        if min(v) <= 0: return f'{k}: value below zero'
        if any(b / a > 6 or a / b > 6 for a, b in itertools.pairwise(v)): return f'{k}: jump'
    if old:
        o = flat(old)
        if len(n) < len(o) * .85: return f'only {len(n)} of {len(o)} series'
        if max(map(last, n.values())) < max(map(last, o.values())): return 'older than the saved data'
    return ''
def main():
    data = json.load(open(FILE, encoding='utf-8')) if os.path.exists(FILE) else {}
    for name, read in (('wb', world_bank), ('us', bls), ('eu', eurostat)):
        try:
            new = read(); bad = sound(new, data.get(name))
            if bad: raise RuntimeError(bad)
            data[name] = {'read': today.isoformat(), **new}
            print(name, 'ok', len(flat(new)), 'series, last month', max(map(last, flat(new).values())), flush=True)
        except Exception as e: print(name, 'kept:', str(e)[:300], flush=True)
    if not data: sys.exit('no source answered')
    data['at'] = today.isoformat()
    json.dump(data, open(FILE + '.new', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False); os.replace(FILE + '.new', FILE)
    late = []
    for name, label in (('wb', 'World Bank commodity prices'), ('us', 'BLS producer prices'), ('eu', 'Eurostat producer prices')):
        d = data.get(name)
        if not d: late.append(f'- {label}: no data yet'); continue
        if (today - datetime.date.fromisoformat(d['read'])).days > 5: late.append(f"- {label}: last read on {d['read']}")
        if max(map(last, flat(d).values())) < month(f'{today:%Y-%m}', -4): late.append(f'- {label}: newest month is {max(map(last, flat(d).values()))}')
    open(os.path.join(ROOT, 'late-markets.txt'), 'a', encoding='utf-8').write(''.join(l + '\n' for l in late))
if __name__ == '__main__': main()
