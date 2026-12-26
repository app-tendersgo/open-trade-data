import concurrent.futures as cf, gzip, html, json, os, re, time, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = {}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en'}), timeout=60) as r: return r.read(), dict(r.headers), r.geturl()
PAGES = {
 'eac': 'https://www.eac.int/documents/category/eac-common-external-tariff',
 'eaeu': 'https://eec.eaeunion.org/comission/department/catr/ett/',
 'mx': 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/FRACCIONESARANCELARIAS-LIGIE_20261014-20261014.xlsx',
 'pk': 'https://download1.fbr.gov.pk/Docs/20268251181330180Tariff-2026-27.pdf',
 'ph': 'https://finder.tariffcommission.gov.ph/mfn',
 'kr': 'https://www.data.go.kr/data/15051179/fileData.do',
 'my': 'https://ezhs.customs.gov.my/',
 'lk': 'https://www.customs.gov.lk/wp-content/uploads/2026/11/Tariff-Guide-Updated-03.11.2026.zip',
 'fj': 'https://frcs.org.fj/our-services/customs/trade-business/customs-tariff/hs/',
 'bo': 'https://www.aduana.gob.bo/arancel_importaciones', 'pa': 'https://www.ana.gob.pa/index.php/arancel-oficial/',
 'ec': 'https://mesadeservicios.aduana.gob.ec/arancel/', 'do': 'https://www.aduanas.gob.do/consultas/arancel-de-aduanas-7ma-enmienda-2022/',
 'bd': 'https://customs.gov.bd/portal/services/tariff', 'rs': 'https://www.carina.rs/privreda/tarifski-poslovi/carinska-tarifa.html',
 'eg': 'https://customs.gov.eg/Services/Tarif', 'sg': 'https://www.customs.gov.sg/', 'hk': 'https://www.customs.gov.hk/en/home/index.html',
 'co': 'https://www.dian.gov.co/', 'tw': 'https://web.customs.gov.tw/en/', 'jo': 'https://www.customs.gov.jo/en', 'mk': 'https://customs.gov.mk/', 'zw': 'https://www.zimra.co.zw/'}
def follow(k, x):
    """The files behind a page: the first ten that look like a tariff."""
    n = 0
    for u, name in x.get('links', []):
        if n >= 10 or not re.search(r'\.(xlsx?|csv|zip|docx?)(\?|$)|download\.file|\.pdf', u, re.I): continue
        n += 1
        try:
            b, h, f = get(u)
            if 20000 < len(b) < 45e6: open(f'samples/{k}-{n}.' + ('pdf' if b[:4] == b'%PDF' else 'zip' if b[:2] == b'PK' else 'bin'), 'wb').write(b)
            x.setdefault('files', []).append([n, name, u, len(b)])
        except Exception as e: x.setdefault('files', []).append([n, name, u, str(e)[:80]])
def one(item):
    k, u = item
    try:
        b, h, final = get(u); t = h.get('Content-Type', ''); pdf = b[:4] == b'%PDF'
        x = {'url': final, 'size': len(b), 'type': t}
        if pdf or b[:2] == b'PK': open(f'samples/{k}.' + ('pdf' if pdf else 'zip'), 'wb').write(b)
        else:
            s = b.decode('utf-8', 'ignore'); x['title'] = (re.findall(r'<title[^>]*>(.*?)</title>', s, re.S) or [''])[0].strip()[:90]
            l = [(urllib.parse.urljoin(final, html.unescape(a)), re.sub(r'<[^>]+>|\s+', ' ', n).strip()[:80]) for a, n in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', s, re.S)]
            x['links'] = [m for m in dict.fromkeys(l) if re.search(r'\.(xlsx?|csv|zip|pdf|docx?|xml)(\?|$)|tarif|arancel|tariff|douan|HS.?20|nomencl|cet\b|ncm|关税|税则|관세', ' '.join(m), re.I)][:60]
            open(f'samples/{k}.html', 'w').write(s[:3000000]); follow(k, x)
    except Exception as e: x = {'url': u, 'error': f'{type(e).__name__} {e}'[:160]}
    log[k] = x; print(k, x.get('size'), x.get('type'), x.get('error', ''), len(x.get('links', [])))
with cf.ThreadPoolExecutor(12) as p: list(p.map(one, PAGES.items()))
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
