import concurrent.futures as cf, gzip, html, json, os, re, time, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = {}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en'}), timeout=60) as r: return r.read(), dict(r.headers), r.geturl()
PAGES = {
 'za': 'https://www.sars.gov.za/legal-lprim-ce-sch1p1chpt1-to-99-schedule-no-1-part-1-chapters-1-to-99',
 'za-index': 'https://www.sars.gov.za/legal-counsel/primary-legislation/schedules-to-the-customs-and-excise-act-1964/',
 'eac-kra': 'https://www.kra.go.ke/images/publications/CET-2022-version-June-2023.pdf',
 'eac-browse': 'https://www.eac.int/online-tariff-browse',
 'eac-docs': 'https://www.eac.int/documents/category/eac-common-external-tariff',
 'caricom': 'https://caricom.org/wp-content/uploads/CET-based-on-HS2022-Final.pdf',
 'caricom2': 'https://caricom.org/wp-content/uploads/CETbased-on-HS2022-Final.pdf',
 'mercosur': 'https://www.mercosur.int/politica-comercial/ncm/',
 'eaeu': 'https://eec.eaeunion.org/comission/department/catr/ett/',
 'gcc-zatca': 'https://zatca.gov.sa/en/RulesRegulations/Taxes/Pages/Integrated-Tarrifs.aspx',
 'gcc-dubai': 'https://www.dubaicustoms.gov.ae/en/PoliciesAndNotices/Pages/IntegratedCustomsTariff.aspx',
 'gcc-qatar': 'https://www.customs.gov.qa/',
 'gcc-stat': 'https://www.gccsg.org/en/',
 'ecowas': 'https://ecotis.ecowas.int/?p=24111',
 'ng': 'https://customs.gov.ng/?page_id=3133',
 'sg': 'https://www.customs.gov.sg/businesses/valuation-duties-taxes-fees/duties-and-dutiable-goods/',
 'in': 'https://www.cbic.gov.in/entities/cbic-content-mst/MTEyMQ%3D%3D',
 'in2': 'https://www.indiantradeportal.in/',
 'kr': 'https://www.data.go.kr/data/15051179/fileData.do',
 'kr2': 'https://www.customs.go.kr/english/main.do',
 'cn': 'http://gss.mof.gov.cn/gzdt/zhengcefabu/',
 'mx': 'https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html',
 'cl': 'https://www.aduana.cl/arancel-aduanero-vigente/aduana/2021-12-28/123410.html',
 'pe': 'https://www.sunat.gob.pe/orientacionaduanera/aranceles/index.html',
 'co': 'https://www.dian.gov.co/aduanas/aranceles/Paginas/default.aspx',
 'id': 'https://www.insw.go.id/intr',
 'my': 'https://ezhs.customs.gov.my/', 'th': 'https://www.customs.go.th/tariff.php?lang=en',
 'ph': 'https://finder.tariffcommission.gov.ph/', 'vn': 'https://www.customs.gov.vn/',
 'is': 'https://www.skatturinn.is/english/companies/customs-matters/customs-tariff/', 'is2': 'https://www.tollur.is/english/companies/customs-matters/customs-tariff/',
 'il': 'https://data.gov.il/dataset?q=customs', 'ua': 'https://data.gov.ua/dataset?q=%D0%BC%D0%B8%D1%82%D0%BD%D0%B8%D0%B9+%D1%82%D0%B0%D1%80%D0%B8%D1%84',
 'pk': 'https://www.fbr.gov.pk/categ/customs-tariff/51149/70853/131188', 'bd': 'https://customs.gov.bd/', 'lk': 'https://www.customs.gov.lk/customs-tariff/import-tariff/',
 'eg': 'https://customs.gov.eg/', 'ma': 'https://www.douane.gov.ma/', 'tn': 'https://www.douane.gov.tn/', 'mu': 'https://www.mra.mu/index.php/customs1/tariff',
 'rs': 'https://www.carina.rs/', 'ge': 'https://www.rs.ge/', 'md': 'https://trade.gov.md/', 'fj': 'https://www.frcs.org.fj/our-services/customs/', 'cemac': 'https://www.cemac.int/',
 'cr': 'https://www.hacienda.go.cr/', 'sieca': 'https://www.sieca.int/', 'do': 'https://www.aduanas.gob.do/', 'pa': 'https://www.ana.gob.pa/', 'ec': 'https://www.aduana.gob.ec/', 'bo': 'https://www.aduana.gob.bo/', 'py': 'https://www.aduana.gov.py/', 'ar': 'https://www.argentina.gob.ar/', 'uy': 'https://www.aduanas.gub.uy/'}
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
    except Exception as e: x = {'url': u, 'error': f'{type(e).__name__} {e}'[:160]}
    log[k] = x; print(k, x.get('size'), x.get('type'), x.get('error', ''), len(x.get('links', [])))
with cf.ThreadPoolExecutor(12) as p: list(p.map(one, PAGES.items()))
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
