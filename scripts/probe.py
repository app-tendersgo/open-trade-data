import html, json, os, re, urllib.parse, urllib.request
A = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
os.makedirs('samples', exist_ok=True); log = []
def get(u, ref=''):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(html.unescape(u), safe=':/?&=%#()+,;@!~*'), headers={'User-Agent': A, 'Accept': '*/*', 'Accept-Language': 'en', 'Referer': ref}), timeout=90) as r: return r.read()
def keep(name, u, ref=''):
    try: b = get(u, ref); open('samples/' + name, 'wb').write(b); log.append([name, u, len(b)])
    except Exception as e: b = b''; log.append([name, u, str(e)[:120]])
    print(log[-1]); return b
e = keep('eaeu.html', 'https://eec.eaeunion.org/comission/department/catr/ett/').decode('utf-8', 'ignore')
links = list(dict.fromkeys(re.findall(r'href="([^"]*/ett/[^"]*?ru\.(\d\d)_2022[^"]*\.pdf)"', e))); log.append(['eaeu links', len(links), [l[0] for l in links]])
for l, c in links:
    if c in ('02', '61', '85', '87', '22'): keep(f'eaeu-{c}.pdf', 'https://eec.eaeunion.org' + l)
kr = 'https://www.data.go.kr/data/15051179/fileData.do'; k = keep('kr.html', kr).decode('utf-8', 'ignore')
d = re.search(r"fn_fileDataDown\('15051179', '([^']+)'", k)
if d:
    j = keep('kr-meta.json', f'https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?publicDataPk=15051179&publicDataDetailPk={d[1]}&fileDetailSn=1', kr)
    try:
        m = json.loads(j); a = m.get('atchFileId') or m.get('fileDataRegistVO', {}).get('atchFileId'); keep('kr.bin', f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={a}&fileDetailSn={m.get("fileDetailSn", 1)}&insertDataPrcus=N', kr)
    except Exception as x: print(x)
m = keep('my.html', 'https://ezhs.customs.gov.my/').decode('utf-8', 'ignore')
p = re.search(r'public-tariff\?tariff=[^"\']+', m)
if p: keep('my-pdk.html', 'https://ezhs.customs.gov.my/' + p[0])
keep('ph-mfn.html', 'https://finder.tariffcommission.gov.ph/mfn')
keep('sg-duties.html', 'https://www.customs.gov.sg/doing-business/importing-goods/duties-and-taxes/')
keep('hk.html', 'https://www.customs.gov.hk/en/service-enforcement-information/trade-facilitation/dutiable-commodities/index.html')
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
