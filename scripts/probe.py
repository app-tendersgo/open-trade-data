import concurrent.futures as cf, gzip, json, os, re, subprocess, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = []
def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*'}), timeout=120) as r: return r.read()
def keep(n, u, raw=False):
    try: b = get(u)
    except Exception as e: log.append([n, u, str(e)[:150]]); print(log[-1], flush=True); return b''
    t = b
    if b[:5] == b'%PDF-':
        open(f'/tmp/{n}.pdf', 'wb').write(b); t = subprocess.run(['pdftotext', '-layout', f'/tmp/{n}.pdf', '-'], capture_output=True).stdout
        info = subprocess.run(['pdfinfo', f'/tmp/{n}.pdf'], capture_output=True, text=True).stdout; pages = re.search(r'Pages:\s+(\d+)', info); log.append([n, len(b), 'pages', pages and pages[1], 'text', len(t)])
        if raw and len(b) < 45e6: open(f'samples/{n}.pdf', 'wb').write(b)
    else: log.append([n, len(b), b[:60].decode('latin1')])
    open(f'samples/{n}.gz', 'wb').write(gzip.compress(t)); print(log[-1], flush=True); return b
h = keep('btki', 'https://www.beacukai.go.id/btki-dan-tarif').decode('utf-8', 'ignore')
links = {int(c): u for u, c in re.findall(r'href="([^"]*?-chapter-(\d+)[^"]*\.pdf)"', h)}; log.append(['links', len(links), dict(list(links.items())[:3])])
F = [(f'c{c:02}', u, c in (1, 61, 87)) for c, u in links.items()] + [
 ('pmk62', 'https://jdih.kemenkeu.go.id/api/download/68f2717a-1383-48a2-a7e0-8a624030550a/2025pmkeuangan062.pdf', True), ('pmk50', 'https://api.insw.go.id/assets/upload/intr/1785136271629.pdf', False), ('pmk10', 'https://fiskal.kemenkeu.go.id/files/peraturan/file/1710981199_pmk_10.pdf', True)]
for y in ('pmk-68-tahun-2026', 'pmk-50-tahun-2026', '26-pmk-010-2022'):
    t = keep('page-' + y, 'https://jdih.kemenkeu.go.id/dok/' + y).decode('utf-8', 'ignore')
    for i, l in enumerate(dict.fromkeys(re.findall(r'(?:https://jdih\.kemenkeu\.go\.id)?/api/download/[^"\\<> ]+\.pdf', t))): F.append((f'{y}-{i}', l if l.startswith('http') else 'https://jdih.kemenkeu.go.id' + l, '68' in y))
with cf.ThreadPoolExecutor(6) as p: cf.wait([p.submit(keep, *f) for f in F])
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
