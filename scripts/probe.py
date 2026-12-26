import concurrent.futures as cf, gzip, html, json, os, re, subprocess, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = []
def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(html.unescape(u), safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en'}), timeout=120) as r: return r.read()
def keep(name, u):
    try: b = get(u)
    except Exception as e: log.append([name, u, str(e)[:140]]); print(log[-1], flush=True); return b''
    kind = 'pdf' if b[:5] == b'%PDF-' else 'xlsx' if b[:2] == b'PK' else 'xls' if b[:4] == b'\xd0\xcf\x11\xe0' else 'html'
    log.append([name, u, len(b), kind])
    if kind == 'pdf':
        p = f'/tmp/{name}.pdf'; open(p, 'wb').write(b)
        try: t = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, timeout=300).stdout
        except Exception as e: t = b''; log[-1].append(str(e)[:80])
        log[-1].append(len(t)); open(f'samples/{name}.txt.gz', 'wb').write(gzip.compress(t))
    elif len(b) < 40e6: open(f'samples/{name}.{kind}.gz', 'wb').write(gzip.compress(b))
    print(log[-1], flush=True); return b
def follow(name, u, pattern, most=3):
    b = keep(name, u); t = b.decode('utf-8', 'ignore'); done = []
    for h, x in re.findall(r'<a\b[^>]*?href\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>', t, re.S | re.I):
        x = re.sub(r'<[^>]+>|\s+', ' ', x).strip(); full = urllib.parse.urljoin(u, html.unescape(h).strip())
        if re.search(pattern, h + ' ' + x, re.I) and full not in done: done.append(full)
    log.append([name + ' links', len(done), done[:40]]); print(log[-1], flush=True)
    for i, l in enumerate(done[:most]): keep(f'{name}-{i + 1}', l)
F = {
 'ae': 'https://www.dubaicustoms.gov.ae/en/PoliciesAndNotices/Documents/HSCodeMaster-v3.3customers.xlsx',
 'pe': 'https://www.sunat.gob.pe/orientacionaduanera/aranceles/2022/arancel-ad-2022.pdf',
 'id': 'https://api.insw.go.id/assets/upload/intr/1649036633120.pdf',
 'bd': 'https://customs.gov.bd/files/BCT-2026-2027-02-06-2026.pdf',
 'mg': 'https://www.douanes.gov.mg/srcs/uploads/2026/01/TARIF-DES-DOUANES-2026.pdf',
 'cemac': 'https://douanes.ga/med/pdf/tarif-des-douanes-de-la-cemac-version-originale-pdf-210608020644.pdf',
 'mm': 'https://customs.gov.mm/wp-content/uploads/2024/10/Customs-Tariff-of-Myanmar-2022-updated19.12.2022.pdf',
 'zm': 'https://www.zra.org.zm/wp-content/uploads/2026/08/Customs-Tariff-Book.pdf',
 'mw': 'https://www.mra.mw/admin/storage/downloads/MALAWI_CUSTOMS_AND_EXCISE_TARIFFS_ORDER_HS_2022_VERSION_LATEST.pdf',
 'vc': 'https://customs.gov.vc/downloads/Customs-Duties-Common-External-Tariff-Order-2022.pdf',
 'lc': 'https://www.customs.gov.lc/assets/pdf/Final%20HS%202022%20Customs%20Tariff%20November%2020,%202025.pdf',
 'jm': 'https://jca.gov.jm/wp-content/uploads/2024/12/PRINTABLE-TARIFF-based-on-HS-2022-effective-September-25-2024.x12065.pdf',
}
P = [
 ('cn', 'https://gss.mof.gov.cn/gzdt/zhengcefabu/202512/t20251231_3981044.htm', r'\.pdf', 1),
 ('cn-list', 'https://gss.mof.gov.cn/gzdt/zhengcefabu/', r'\u7a0e\u5219', 0),
 ('bo', 'https://economiayfinanzas.gob.bo/node/17899', r'\.pdf', 2),
 ('bo2', 'https://www.economiayfinanzas.gob.bo/aranceles-aduaneros', r'\.pdf|libro|arancel.*2026', 2),
 ('ci', 'https://www.douanes.ci/info/tec', r'\.(pdf|xlsx?)|T.l.charger', 2),
 ('tg', 'https://www.otr.tg/index.php/fr/douanes/reglementation-douaniere/tarifs-des-douanes/605-tec-cedeao-actualise.html', r'\.pdf|T.l.charger|file$', 1),
 ('cl', 'https://www.aduana.cl/arancel-aduanero-vigente/aduana/2016-12-30/090118.html', r'\.xlsx?|Excel', 2),
 ('sieca', 'https://www.sieca.int/producto/arancel-centroamericano-de-importacion/', r'\.(pdf|xlsx?)|Descargar|download', 2),
 ('ph', 'https://www.tariffcommission.gov.ph/tariff-book-2022', r'\.(pdf|xlsx?)|chapter|download', 3),
 ('np', 'https://customs.gov.np/content/50/customs-tarrif/', r'\.(pdf|xlsx?)|2026|2083', 2),
 ('mk', 'https://customs.gov.mk/en-GB/carinska-tarifa.nspx', r'\.(pdf|xlsx?|zip)|2026', 2),
 ('rs', 'https://www.carina.rs/en/business-community/CustomsTariff.html', r'\.(pdf|xlsx?|zip)|here', 2),
 ('mu', 'https://www.mra.mu/index.php/customs1/tariff-information', r'Integrated Tariff', 2),
 ('is', 'https://www.skatturinn.is/english/companies/customs-matters/customs-tariff/', r'2022 version|2026|2025|database', 3),
 ('zw', 'https://www.zimra.co.zw/customs/classification-of-goods/tariff-handbook', r'\.pdf|download', 2),
 ('ma', 'https://www.douane.gov.ma/dms/loadDocument?documentId=97273&application=circulaire', r'zzz', 0),
 ('il', 'https://www.gov.il/en/service/2customs-tariff', r'\.(pdf|zip|rar)|shaarolami', 2),
 ('kh', 'https://www.customs.gov.kh/en/publication-and-resources/customs-tariff-of-cambodia', r'\.(pdf|xlsx?)', 2),
 ('do', 'https://www.aduanas.gob.do/transparencia/arancel', r'\.(pdf|xlsx?)', 2),
 ('do2', 'https://www.aduanas.gob.do/', r'arancel', 2),
 ('pa', 'https://www.ana.gob.pa/w_ana/index.php/servicios/arancel', r'\.(pdf|xlsx?)|arancel', 2),
 ('ec', 'https://www.aduana.gob.ec/gaceta-boletin/entrada-en-vigor-resolucion-comex-nro-002-2023--arancel-del-ecuador/', r'\.(pdf|xlsx?)', 3),
 ('ng', 'https://customs.gov.ng/publications/tariff', r'\.(pdf|xlsx?)|tariff', 2),
 ('td', 'https://douanes.td/douane/tarif-exterieur-commun-tec/', r'\.(pdf|xlsx?)', 2),
 ('fj', 'https://www.frcs.org.fj/our-services/customs/customs-tariff/', r'\.(pdf|xlsx?)', 2),
 ('eg', 'https://github.com/Mohamed-Reda1010/egypt-customs-tariff', r'zzz', 0),
 ('ge', 'https://www.rs.ge/CustomsTariff', r'\.(pdf|xlsx?)', 2),
 ('md', 'https://customs.gov.md/en/articles/customs-tariff', r'\.(pdf|xlsx?)', 2),
 ('ua', 'https://data.gov.ua/dataset?q=%D1%83%D0%BA%D1%82%D0%B7%D0%B5%D0%B4', r'/dataset/', 3),
 ('tw', 'https://data.gov.tw/en/datasets/search?p=1&size=10&s=_score_desc&q=tariff', r'dataset/', 2),
 ('et', 'https://www.ecc.gov.et/index.php/en/tariff', r'\.(pdf|xlsx?)', 3),
 ('jo', 'https://www.customs.gov.jo/en/tariff.shtm', r'\.(pdf|xlsx?)', 2),
 ('mz', 'https://www.at.gov.mz/por/Media/Files/Pauta-Aduaneira', r'\.(pdf|xlsx?)', 2),
 ('la', 'https://www.laotradeportal.gov.la/en-gb/site/display/1', r'\.(pdf|xlsx?)|tariff', 2),
 ('th', 'https://data.go.th/dataset?q=tariff', r'/dataset/', 3),
]
with cf.ThreadPoolExecutor(12) as pool:
    jobs = [pool.submit(keep, n, u) for n, u in F.items()] + [pool.submit(follow, *p) for p in P]
    cf.wait(jobs)
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
