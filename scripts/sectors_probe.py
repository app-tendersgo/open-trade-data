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
bad = call('TED bad field', T, ted('buyer-country=DEU AND ' + D, ('publication-number', 'xx')), 100)
import re
names = sorted(set(re.findall(r"[a-z][a-z0-9-]+", bad)))
out.append('FIELDS ' + ' '.join(n for n in names if re.search(r'winner|received|submission|value|procedure-type|country|cpv|nuts|place-of|buyer-(name|legal|city|cou)|award|contract-nature|form|notice-type|deadline|funding|sme', n)) + '\n')
F = [f for f in ('publication-number', 'publication-date', 'buyer-name', 'buyer-country', 'classification-cpv', 'winner-country', 'received-submissions-type-val', 'received-submissions-type-code', 'total-value', 'total-value-cur', 'procedure-type', 'contract-nature', 'place-of-performance', 'buyer-legal-type', 'notice-type') if f in names]
def slim(b):
    j = json.loads(b)
    for n in j.get('notices', []): n.pop('links', None)
    return json.dumps({'total': j.get('totalNoticeCount'), 'n': j.get('notices')}, ensure_ascii=False)
for q, n in ((f'classification-cpv=33* AND buyer-country=DEU AND form-type=result AND {D} SORT BY publication-date DESC', 6), (f'classification-cpv=33* AND buyer-country=POL AND form-type=competition AND {D} SORT BY publication-date DESC', 3), ('place-of-performance=KEN AND publication-date>=20250101 SORT BY publication-date DESC', 3), ('place-of-performance=FRY1* AND ' + D, 2), ('place-of-performance=FRY4* AND ' + D, 1), ('place-of-performance=FI200 AND ' + D, 1), ('place-of-performance=GRL AND publication-date>=20240101', 1), ('buyer-country IN (GRL FRO) AND publication-date>=20240101', 1), ('buyer-country=GBR AND ' + D, 1), ('buyer-country=TUR AND ' + D, 1), ('buyer-country=GEO AND ' + D, 1), ('buyer-country=UKR AND ' + D, 1), ('buyer-country=MKD AND ' + D, 1), ('place-of-performance=PYF AND publication-date>=20240101', 1), ('place-of-performance=TUV AND publication-date>=20240101', 1)):
    b = call('TED2 ' + q, T, ted(q, F, n), 0)
    try: out.append(slim(b)[:6000] + '\n')
    except Exception as e: out.append(b[:600] + repr(e))
E = 'https://ec.europa.eu/eurostat/api/comext/dissemination/sdmx/2.1/data/DS-045409/'
b = call('Comext', E + 'A.EU27_2020..30+8471+9018+TOTAL.2.VALUE_IN_EUROS?startPeriod=2025&endPeriod=2025&format=SDMX-CSV', None, 400)
out.append('partners ' + ' '.join(sorted({l.split(',')[5] for l in b.splitlines()[1:] if ',30,' in l})) + '\n')
call('Comext members', E + 'A.DE+MT.INT_EU27_2020+EXT_EU27_2020+WORLD.30.1.VALUE_IN_EUROS?startPeriod=2025&endPeriod=2025&format=SDMX-CSV', None, 1500)
U = 'https://api.usaspending.gov/api/v2/search/spending_by_category/%s/'
f = {'filters': {'time_period': [{'start_date': '2025-10-01', 'end_date': '2026-09-30'}], 'award_type_codes': ['A', 'B', 'C', 'D'], 'place_of_performance_locations': [{'country': 'KEN'}]}, 'limit': 10, 'page': 1}
call('US agency', U % 'awarding_subagency', f, 900); call('US countries', U % 'country', {**f, 'filters': {**f['filters'], 'place_of_performance_locations': []}, 'limit': 100}, 900)
f['filters']['place_of_performance_locations'] = []; f['filters']['place_of_performance_scope'] = 'foreign'; call('US foreign countries', 'https://api.usaspending.gov/api/v2/search/spending_by_geography/', {'filters': f['filters'], 'scope': 'place_of_performance', 'geo_layer': 'country'}, 900)
W = 'https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice?datasetId=DS00005&resourceId=RS00005&type=json&top=%s&skip=%s'
for y in (2025, 2026, 2027): call(f'WB {y}', W % (1, 0) + f'&filter=fiscal_year={y}', None, 40)
b = call('WB projects 500', 'https://search.worldbank.org/api/v2/projects?format=json&rows=500&os=0&status_exact=Active&fl=id,project_name,countryshortname,countrycode,sector,sectorcode,mjsector,mjsector_namecode,sector_namecode,totalcommamt,closingdate,impagency,url', None, 1500)
j = json.loads(b); out.append('KEYS ' + str({k for p in j['projects'].values() for k in p}) + str(sum(1 for p in j['projects'].values() if p.get('impagency'))))
for i in 'SH.XPD.CHEX.CD SH.MED.BEDS.ZS SE.XPD.TOTL.GD.ZS IS.RRS.TOTL.KM IS.AIR.PSGR IS.SHP.GOOD.TU EG.ELC.RNEW.ZS EG.USE.ELEC.KH.PC AG.LND.AGRI.ZS SH.H2O.BASW.ZS SH.STA.BASS.ZS IT.NET.BBND.P2 IT.CEL.SETS.P2 MS.MIL.XPND.CD NV.IND.TOTL.ZS NY.GDP.TOTL.RT.ZS NY.GDP.MINR.RT.ZS NY.GDP.PETR.RT.ZS ST.INT.ARVL AG.LND.FRST.ZS SE.PRM.ENRL SL.TLF.TOTL.IN FS.AST.PRVT.GD.ZS BX.GSR.CCIS.CD TM.VAL.ICTG.ZS.UN TX.VAL.TECH.CD EG.IMP.CONS.ZS EG.USE.COMM.FO.ZS SP.URB.GROW IS.SHP.GCNW.XQ IP.PAT.RESD NE.GDI.FTOT.CD TM.VAL.FOOD.ZS.UN SH.DYN.MORT SP.POP.65UP.TO.ZS EN.ATM.PM25.MC.M3 LP.LPI.INFR.XQ GB.XPD.RSDV.GD.ZS NV.IND.MANF.CD NV.AGR.TOTL.CD NV.SRV.TOTL.CD AG.CON.FERT.ZS SH.MED.PHYS.ZS'.split():
    b = call('WDI ' + i, f'https://api.worldbank.org/v2/country/all/indicator/{i}?format=json&mrnev=1&per_page=400', None, 0)
    try: j = json.loads(b); out.append(f"{j[1][0]['indicator']['value']} | {len(j[1])} | {sorted({r['date'] for r in j[1]})[-1]}")
    except Exception as e: out.append(b[:150])
open('sector-probe.txt', 'w').write('\n'.join(out))
