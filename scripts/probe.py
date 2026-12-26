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
F = {'sac1': 'http://infotrade.economia.gob.sv/wp-content/uploads/SAC-VII-ENMIENDA-VERSION-Enero-2022.pdf', 'sac2': 'http://infotrade.economia.gob.sv/wp-content/uploads/101-PARTE-II.pdf', 'sac3': 'http://infotrade.economia.gob.sv/wp-content/uploads/102-PARTE-III.pdf', 'bz02': 'https://www.customs.gov.bz/tariffs_PDF/7_CHAPTER 2_MeatAndEdibleMeadOffal.pdf', 'bz10': 'https://www.customs.gov.bz/tariffs_PDF/16_CHAPTER 10CEREALS.pdf', 'lb02': 'http://www.customs.gov.lb/Tariff/Tariff_Table.aspx?CH=2', 'lb87': 'http://www.customs.gov.lb/Tariff/Tariff_Table.aspx?CH=87', 'lb22': 'http://www.customs.gov.lb/Tariff/Tariff_Table.aspx?CH=22', 'phlog': 'https://finder.tariffcommission.gov.ph/', 'bnt': 'https://www.mof.gov.bn/customs-import-duties-order/', 'fjh': 'https://frcs.org.fj/our-services/customs/trade-business/customs-tariff/hs/', 'cncur3': 'https://gss.mof.gov.cn/gzdt/zhengcefabu/index_1.htm', 'cncur4': 'https://gss.mof.gov.cn/gzdt/zhengcefabu/index_2.htm'}
P = [('gcc', 'https://gcc-sg.org/en/', 'tariff', 3), ('mvf', 'https://www.customs.gov.mv/EServices/FindTariff', 'pdf|xls|chapter', 2), ('sieca3', 'https://www.sieca.int/recursos/arancel-centroamericano-importacion/', '\\\\.(pdf|xlsx?|zip)|descarga|download', 3), ('ago', 'https://agt.minfin.gov.ao/PortalAGT/', 'pauta', 2), ('rsall', 'https://www.carina.rs/en/business-community/CustomsTariff.html', 'zzz', 0), ('hk', 'https://www.customs.gov.hk/en/service-enforcement-information/trade-facilitation/dutiable-commodities/index.html', 'zzz', 0), ('sg2', 'https://www.customs.gov.sg/businesses/valuation-duties-taxes-fees/duties-and-dutiable-goods', 'dutiable|liquor|tobacco|motor', 3), ('nz', 'https://www.customs.govt.nz/', 'cook|niue', 0), ('tz', 'https://www.brb.org/', 'zzz', 0), ('ml', 'https://douanes.gouv.ml/', 'tec|tarif', 3), ('sn', 'https://www.douanes.sn/', 'tarif|tec', 3), ('bj', 'https://douanes.gouv.bj/', 'tarif|tec', 3), ('gh', 'https://gra.gov.gh/customs/', 'tariff', 3), ('st', 'https://alfandega.st/', 'pauta', 2), ('km', 'https://douane.gouv.km/', 'tarif', 2), ('dj', 'https://douanes.dj/', 'tarif', 2), ('np2', 'https://www.customs.gov.np/', 'tariff|tarrif', 3), ('mdv', 'https://trade.gov.mv/', 'tariff', 1), ('bn2', 'https://bdnsw.gov.bn/', 'tariff|pdf', 3)]
with cf.ThreadPoolExecutor(24) as pool:
    jobs = [pool.submit(keep, n, u) for n, u in F.items()] + [pool.submit(follow, *p) for p in P]
    cf.wait(jobs)
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
