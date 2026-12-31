"""One-time look at the open sources for the sector pages: form of the answers, filters and speed. Writes sector-probe.txt."""
import json, time, urllib.request, urllib.error
A = 'TendersGo-Data/1.0 (contact@tendersgo.com)'; out = []
def call(name, url, data=None, cut=900):
    t = time.time()
    try:
        r = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={'User-Agent': A, 'Accept': 'application/json', **({'Content-Type': 'application/json'} if data else {})})
        with urllib.request.urlopen(r, timeout=60) as f: s, b, h = f.status, f.read().decode('utf-8', 'replace'), {k: v for k, v in f.headers.items() if 'limit' in k.lower() or 'retry' in k.lower()}
    except urllib.error.HTTPError as e: s, b, h = e.code, e.read().decode('utf-8', 'replace'), dict(e.headers)
    except Exception as e: s, b, h = 0, repr(e), {}
    out.append(f'## {name} | {s} | {time.time()-t:.2f}s | {len(b)} | {h}\n{b[:cut]}\n'); print(name, s, flush=True); return b
T = 'https://api.ted.europa.eu/v3/notices/search'
def ted(q, fields=('publication-number',), limit=1): return dict(query=q, fields=list(fields), limit=limit, page=1, scope='ALL', checkQuerySyntax=False, paginationMode='PAGE_NUMBER')
D = 'publication-date>=20260101'
for q in (f'classification-cpv=33* AND buyer-country=DEU AND {D}', f'classification-cpv IN (33000000) AND buyer-country IN (DEU) AND {D}', f'classification-cpv IN (33* 85*) AND buyer-country IN (DEU) AND {D}', f'classification-cpv=33* AND place-of-performance=GUF AND {D}', f'classification-cpv=33* AND buyer-country=DEU AND form-type=result AND {D}', f'classification-cpv=33* AND buyer-country=KEN AND publication-date>=20250101', f'buyer-country=ALB AND {D}'):
    call('TED ' + q, T, ted(q), 260)
call('TED fields', T, ted(f'classification-cpv=33* AND buyer-country=DEU AND form-type=result AND {D} SORT BY publication-date DESC', ('publication-number', 'buyer-name', 'classification-cpv', 'winner-name', 'publication-date', 'organisation-city-buyer'), 3), 2500)
U = 'https://api.usaspending.gov/api/v2/search/spending_by_category/psc/'
def us(loc, cat=None): return {'filters': {'time_period': [{'start_date': '2025-10-01', 'end_date': '2026-09-30'}], 'award_type_codes': ['A', 'B', 'C', 'D'], 'place_of_performance_locations': [loc]}, 'limit': 100, 'page': 1}
for loc in ({'country': 'KEN'}, {'country': 'TUV'}, {'country': 'USA'}, {'country': 'USA', 'state': 'PR'}, {'country': 'GLP'}): call(f'US {loc}', U, us(loc), 700)
W = 'https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice?datasetId=DS00005&resourceId=RS00005&type=json&top=%s&skip=%s'
call('WB contracts', W % (2, 0), None, 2500); call('WB contracts 1000', W % (1000, 0), None, 60)
call('WB contracts Kenya', W % (2, 0) + '&filter=borrower_country=%27Kenya%27', None, 1500)
call('WB projects', 'https://search.worldbank.org/api/v2/projects?format=json&rows=2&os=0&status_exact=Active&fl=id,project_name,countryshortname,countrycode,sector1,sector,sector_exact,theme1,totalamt,totalcommamt,boardapprovaldate,closingdate,impagency,url', None, 3500)
call('WDI', 'https://api.worldbank.org/v2/country/all/indicator/SH.XPD.CHEX.GD.ZS?format=json&mrnev=1&per_page=400', None, 700)
call('UNGM', 'https://www.ungm.org/Shared/KnowledgeCenter/Pages/ASR', None, 200)
open('sector-probe.txt', 'w').write('\n'.join(out))
