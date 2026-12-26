import json, os, re, time, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = []
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en'}), timeout=120) as r: return r.read(), dict(r.headers)
def keep(name, u):
    try:
        b, h = get(u); open('samples/' + name, 'wb').write(b); log.append([name, u, len(b), h.get('Last-Modified'), h.get('Content-Type')]); print(log[-1]); return b
    except Exception as e: log.append([name, u, str(e)]); print(log[-1]); return b''
keep('nz.tar.gz', 'https://www.customs.govt.nz/media/0nmaamqd/tariff.tar.gz')
keep('nz-readme.pdf', 'https://www.customs.govt.nz/media/y1dmuyec/tariff-and-concession-readme.pdf')
keep('nz.html', 'https://www.customs.govt.nz/business/tariffs/tariff-classifications-and-rates/')
s = 'https://www.bazg.admin.ch/dam/en/sd-web/'
page = keep('ch.html', 'https://www.bazg.admin.ch/en/tares-free-data-delivery-on-customers-request').decode('utf-8', 'ignore')
for i, p in enumerate(sorted(set(re.findall(r'/dam/[^"\s]+\.xlsx', page)))): keep('ch-' + p.split('/')[-1], 'https://www.bazg.admin.ch' + p)
keep('ch-edec.html', 'https://www.bazg.admin.ch/en/data-base-e-dec-specifications')
br = keep('br.html', 'https://www.gov.br/mdic/pt-br/assuntos/camex/se-camex/strat/tarifas/vigentes').decode('utf-8', 'ignore')
for u in re.findall(r'https?://[^"]+anexos-i-a-x[^"]+\.xlsx', br)[:1]: keep('br.xlsx', u)
jp = keep('jp.html', 'https://www.customs.go.jp/english/tariff/').decode('utf-8', 'ignore')
d = max(re.findall(r'(\d{4}_\d\d_\d\d)/index', jp)); keep('jp-index.html', f'https://www.customs.go.jp/english/tariff/{d}/index.htm')
for c in ('02', '61', '85'): keep(f'jp-{c}.html', f'https://www.customs.go.jp/english/tariff/{d}/data/e_{c}.htm')
a = 'https://www.abf.gov.au/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3'
for n, t in (('s3', ''), ('xvi', '/section-xvi'), ('85', '/section-xvi/chapter-85'), ('02', '/section-i/chapter-2')): keep(f'au-{n}.html', a + t); time.sleep(1)
keep('tw.csv', 'https://opendata.customs.gov.tw/data/80871/csv.csv')
keep('tw-api.json', 'https://opendata.customs.gov.tw/data/openapi.json')
json.dump(log, open('samples/log.json', 'w'), indent=1)
