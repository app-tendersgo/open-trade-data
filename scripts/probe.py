import concurrent.futures as cf, gzip, html, json, os, re, subprocess, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = []
def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(html.unescape(u), safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en'}), timeout=60) as r: return r.read()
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
F = {'tw': 'https://opendata.customs.gov.tw/data/80871/csv.csv', 'ua1': 'https://zakon.rada.gov.ua/laws/show/2697%D0%B0-20', 'ua2': 'https://zakon.rada.gov.ua/laws/show/2697%D0%B1-20', 'ua3': 'https://zakon.rada.gov.ua/laws/show/2697%D0%B1-20/ed20221019', 'vn757': 'https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/5/39522/45401-1-2023757-75826-2023-nd-cp.pdf', 'vn749': 'https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/5/39522/45393-1-2023749-75026-2023-nd-cp.pdf', 'id2': 'https://peraturan.bcperak.net/sites/default/files/peraturan/2022/pmk_no._26_th_2022_btki_2022_compressed.pdf', 'ge': 'https://matsne.gov.ge/en/document/view/1043717', 'inx': 'https://taxinformation.cbic.gov.in/', 'eg': 'https://raw.githubusercontent.com/Mohamed-Reda1010/egypt-customs-tariff/main/README.md'}
P = [('vn', 'https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-26-2023-nd-cp-39522/45477.htm', '26-2023-N|\\.pdf', 0), ('id3', 'https://jdih-new.kemenkeu.go.id/dok/26-pmk-010-2022', 'unduh|download|\\.pdf', 2), ('id4', 'https://peraturan.bcperak.net/peraturan-menteri-keuangan-nomor-26pmk0102022', '\\.pdf', 1), ('id5', 'https://www.beacukai.go.id/btki-dan-tarif', '\\.pdf|btki|unduh', 2), ('bd3', 'https://nbr.gov.bd/budget/budget-at-a-glance/bangladesh-customs', 'first.?schedule|operative', 3), ('co4', 'https://www.mincit.gov.co/normatividad/decretos/2021', '1881', 2), ('il3', 'https://shaarolami-query.customs.mof.gov.il/CustomspilotWeb/he/CustomsBook/Home/LinkReports', 'report|pdf|download', 2), ('gh2', 'https://gra.gov.gh/customs/customs-tariffs-and-levies/', '\\.(pdf|xlsx?)', 2), ('md3', 'https://www.legis.md/cautare/getResults?doc_id=147129&lang=ro', '\\.(pdf|xlsx?|docx?)', 2), ('al3', 'https://www.dogana.gov.al/dokument/1/legjislacioni', 'tarif|nomenklatur', 2), ('jmx', 'https://jca.gov.jm/tariff/', '\\.(pdf|xlsx?)', 2), ('jmy', 'https://jca.gov.jm/publications/', 'tariff', 2), ('la2', 'https://www.laotradeportal.gov.la/site/listcommodity', 'commodity|tariff', 1), ('pa3', 'https://www.ana.gob.pa/index.php/arancel-oficial/', '\\.(pdf|xlsx?)|arancel', 3), ('mvt', 'https://www.customs.gov.mv/Business/Tariff', '\\.(pdf|xlsx?)', 2), ('btt', 'https://mof.gov.bt/pages/bhutan-trade-classification-and-tariff-schedule/', 'download|\\.pdf', 3), ('me2', 'https://www.gov.me/en/customs', 'tarif', 2), ('ba2', 'https://www.uino.gov.ba/', 'tarif', 3), ('tl', 'https://customs.gov.tl/', 'tariff', 2), ('kg', 'https://www.customs.gov.sz/', 'tariff', 0), ('mwl', 'https://www.mra.mw/', 'tariff', 3), ('rw', 'https://www.rra.gov.rw/', 'tariff', 0), ('zmz', 'https://www.zra.org.zm/', 'tariff', 3), ('np3', 'https://www.customs.gov.np/en/', 'tariff|tarrif', 2), ('lkx', 'https://www.customs.gov.lk/customs-tariff/import-tariff/', '\\.pdf|chapter', 2), ('sb2', 'https://solomoncustoms.gov.sb/', 'tariff', 2), ('to2', 'https://www.revenue.gov.to/', 'tariff', 0), ('ki', 'https://www.mfed.gov.ki/', 'tariff', 2), ('pw', 'https://www.palaugov.pw/', 'tariff|customs', 2), ('sr', 'https://www.douanesuriname.com/', 'tarief|tariff', 3), ('ht', 'https://www.douane.gouv.ht/', 'tarif', 3), ('cu', 'https://www.aduana.gob.cu/', 'arancel', 3), ('ve', 'https://www.seniat.gob.ve/', 'arancel', 2), ('py', 'https://www.dnit.gov.py/', 'arancel', 2), ('aw', 'https://www.douane.aw/', 'tarief|tariff', 3), ('cw', 'https://douane.cw/', 'tarief|tariff', 3), ('sx', 'https://www.sintmaartengov.org/', 'tariff', 0)]
with cf.ThreadPoolExecutor(24) as pool:
    jobs = [pool.submit(keep, n, u) for n, u in F.items()] + [pool.submit(follow, *p) for p in P]
    cf.wait(jobs)
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
