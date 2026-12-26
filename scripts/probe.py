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
F = {
 'ci26': 'https://www.douanes.ci/sites/default/files/tec/le_tec_cedeao_enrichi_des_principaux_droits_et_taxes_relevant_de_la_taxation_nationale_-_27-03-2026.pdf',
 'zwt': 'https://www.zimra.co.zw/customs/classification-of-goods/tariff-handbook?download=393:download-tariff-handbook',
 'mu2': 'https://www.mra.mu/download/TariffInf011026.pdf',
 'fj': 'https://frcs.org.fj/wp-content/uploads/2025/10/HS-2022-with-2025-2026-Budget-Amendments-1.pdf',
 'pg': 'https://customs.gov.pg/uploads/HS%202022%20Import%20&%20Export%20Tariff%20Act.pdf',
 'ec': 'https://www.gob.ec/sites/default/files/regulations/2025-06/Resoluci%C3%B3n%20COMEX%20002-2023%20-%20SEPTIMA%20ENMIENDA-CKD.pdf',
 'ecp': 'https://www.produccion.gob.ec/wp-content/uploads/2023/03/Resolucio%CC%81n-002-2023.pdf',
 'ae2': 'https://www.dubaicustoms.gov.ae/en/PoliciesAndNotices/Documents/HSCodeMaster-v3.3customers.xlsx',
 'uaa': 'https://zakon.rada.gov.ua/laws/show/2697%D0%B0-20/print',
 'uab': 'https://zakon.rada.gov.ua/laws/show/2697%D0%B1-20/print',
 'ph02': 'https://drive.google.com/uc?export=download&id=1pmsEfzQyVvmYddDMvlkDppVpgBZ3C0Me',
 'ph03': 'https://drive.google.com/uc?export=download&id=1pfdwE8A9p2ReUTP2GY-JJlVb8quxrhiM',
}
P = [
 ('cncur', 'https://gss.mof.gov.cn/gzdt/zhengcefabu/', r'zzz', 0),
 ('idb', 'https://peraturan.bpk.go.id/Details/215104/pmk-no-26pmk0102022', r'\.pdf|Download/', 2),
 ('vu', 'https://customsinlandrevenue.gov.vu/index.php/customs-tariff-hs-2017', r'English|Digital', 2),
 ('fjp', 'https://frcs.org.fj/our-services/customs/trade-business/customs-tariff/', r'\.(pdf|xlsx?)', 0),
 ('kw', 'https://www.kgac.gov.kw/', r'\.(pdf|xlsx?)|tariff|\u062a\u0639\u0631\u0641', 2),
 ('kw2', 'https://www.pai.gov.kw/', r'\.(xlsx?)|HS|tariff', 2),
 ('om', 'https://www.customs.gov.om/', r'tariff|\u062a\u0639\u0631\u0641', 3),
 ('bh', 'https://www.customs.gov.bh/', r'tariff|\u062a\u0639\u0631\u0641', 3),
 ('bd', 'https://customs.gov.bd/', r'tariff|BCT', 3),
 ('bd2', 'https://nbr.gov.bd/taxtype/tariff-schedule/eng', r'\.pdf|tariff', 3),
 ('sg', 'https://www.customs.gov.sg/doing-business/importing-goods/duties-and-taxes/list-of-dutiable-goods/', r'dutiable|duty', 2),
 ('do3', 'https://www.aduanas.gob.do/consultas/arancel-de-aduanas-7ma-enmienda-2022/', r'\.pdf|media', 2),
 ('bt', 'https://www.mof.gov.bt/', r'tariff', 2),
 ('mv', 'https://www.customs.gov.mv/', r'tariff', 2),
 ('kh2', 'https://customs.gov.kh/', r'tariff', 3),
 ('ge2', 'https://www.rs.ge/', r'tariff', 2),
 ('md2', 'https://customs.gov.md/en', r'tariff|tarif', 3),
 ('al', 'https://www.dogana.gov.al/', r'tarif|nomenklatur', 3),
 ('ba', 'https://www.uino.gov.ba/portal/en/customs/customs-tariff/', r'\.(pdf|xlsx?|zip)|tariff', 3),
 ('me', 'https://www.gov.me/en/article/customs-tariff', r'\.(pdf|xlsx?)', 2),
 ('xk', 'https://dogana.rks-gov.net/en/', r'tari', 3),
 ('gy', 'https://www.gra.gov.gy/', r'tariff', 3),
 ('bb', 'https://customs.gov.bb/', r'tariff', 3),
 ('tt', 'https://www.customs.gov.tt/', r'tariff', 3),
 ('bz', 'https://www.customs.gov.bz/', r'tariff', 3),
 ('jm2', 'https://jca.gov.jm/', r'tariff', 4),
 ('bs', 'https://www.bahamascustoms.gov.bs/', r'tariff', 3),
 ('gd', 'https://customs.gov.gd/', r'tariff', 3),
 ('ag', 'https://customs.gov.ag/', r'tariff', 3),
 ('gt', 'https://portal.sat.gob.gt/portal/arancel-centroamericano-de-importacion/', r'\.(pdf|xlsx?)|arancel', 3),
 ('cr', 'https://www.hacienda.go.cr/AduanasArancel.html', r'\.(pdf|xlsx?|zip)|arancel', 3),
 ('cr2', 'https://www.comex.go.cr/', r'arancel', 3),
 ('sv', 'https://infotrade.economia.gob.sv/sistema-arancelario-centroamericano-2022/', r'\.(pdf|xlsx?|zip)|arancel', 4),
 ('hn', 'https://www.aduanas.gob.hn/arancel/', r'\.(pdf|xlsx?)|arancel', 3),
 ('ni', 'https://www.dga.gob.ni/', r'arancel|SAC', 3),
 ('co', 'https://www.dian.gov.co/aduanas/Paginas/Inicio.aspx', r'arancel', 3),
 ('tn', 'https://www.douane.gov.tn/', r'tarif', 3),
 ('dz', 'https://www.douane.gov.dz/', r'tarif', 3),
 ('mr', 'https://douanes.gov.mr/', r'tarif', 2),
 ('lb', 'http://www.customs.gov.lb/', r'tariff', 2),
 ('sc', 'https://src.gov.sc/', r'tariff', 3),
 ('mzp', 'https://www.at.gov.mz/', r'pauta', 3),
 ('aop', 'https://agt.minfin.gov.ao/', r'pauta', 3),
 ('cv', 'https://www.alfandegas.cv/', r'pauta', 3),
 ('ws', 'https://www.revenue.gov.ws/', r'tariff', 3),
 ('to', 'https://www.revenue.gov.to/', r'tariff', 3),
 ('sb', 'https://www.customs.gov.sb/', r'tariff', 3),
 ('uz', 'https://customs.uz/en', r'tariff|tarif', 3),
 ('az', 'https://customs.gov.az/en', r'tariff|tarif', 3),
 ('mn', 'https://customs.gov.mn/', r'tariff', 3),
 ('br', 'https://www.mof.gov.bn/', r'tariff', 2),
 ('ls', 'https://www.laotradeportal.gov.la/en-gb/', r'tariff', 3),
 ('gl', 'https://aka.gl/en', r'duty|tariff', 2),
 ('bm', 'https://www.gov.bm/customs-tariff', r'tariff', 3),
 ('ky', 'https://www.cbc.gov.ky/', r'tariff|duty', 3),
]
with cf.ThreadPoolExecutor(24) as pool:
    jobs = [pool.submit(keep, n, u) for n, u in F.items()] + [pool.submit(follow, *p) for p in P]
    cf.wait(jobs)
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
