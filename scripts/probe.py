import concurrent.futures as cf, gzip, json, os, re, subprocess, urllib.parse, urllib.request
A = 'OpenTradeData/1.0 (https://github.com/app-tendersgo/open-trade-data; contact@tendersgo.com)'
os.makedirs('samples', exist_ok=True); log = []
def keep(name, u, most=60e6, headers={}):
    try:
        with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=':/?&=%#()+,;@!~*$[]\''), headers={'User-Agent': A, 'Accept': '*/*', **headers}), timeout=240) as r: b = r.read(int(most) + 1); size = r.headers.get('Content-Length')
    except Exception as e: log.append([name, u, str(e)[:160]]); print(log[-1], flush=True); return
    log.append([name, u, len(b), size, b[:80].decode('latin1')])
    if b[:5] == b'%PDF-':
        open(f'/tmp/{name}.pdf', 'wb').write(b); b = subprocess.run(['pdftotext', '-layout', f'/tmp/{name}.pdf', '-'], capture_output=True).stdout
    if len(b) <= most: open(f'samples/{name}.gz', 'wb').write(gzip.compress(b[:60000000]))
    print(log[-1], flush=True)
UK = 'https://www.trade-tariff.service.gov.uk/uk/api/'; XI = 'https://www.trade-tariff.service.gov.uk/xi/api/'; C = 'https://comtradeapi.un.org/public/v1/preview/C/A/HS?'
F = {
 'uk-heading': UK + 'headings/6109', 'uk-com': UK + 'commodities/6109100010', 'uk-chapter': UK + 'chapters/61', 'uk-sections': UK + 'sections/11', 'uk-search': UK + 'search_references', 'uk-roo': UK + 'rules_of_origin_schemes/610910/VN', 'uk-schemes': UK + 'rules_of_origin_schemes', 'uk-geo': UK + 'geographical_areas',
 'uk-ex': UK + 'exchange_rates/2026-12?filter[type]=monthly', 'uk-news': UK + 'news/items', 'uk-updates': UK + 'updates/latest', 'uk-changes': UK + 'changes', 'uk-mt': UK + 'measure_types', 'uk-guides': UK + 'guides', 'uk-chemicals': UK + 'headings/2841',
 'xi-heading': XI + 'headings/8712', 'xi-com': XI + 'commodities/8712003000', 'xi-chapter': XI + 'chapters/87', 'xi-search': XI + 'search_references',
 'dbt-meta': 'https://data.api.trade.gov.uk/v1/datasets?format=json', 'dbt-ver': 'https://data.api.trade.gov.uk/v1/datasets/uk-tariff-2021-01-01/versions?format=json', 'dbt-tab': 'https://data.api.trade.gov.uk/v1/datasets/uk-tariff-2021-01-01/versions/latest/tables?format=json',
 'us-99': 'https://hts.usitc.gov/reststop/exportList?from=9903&to=9904&format=JSON&styles=false', 'us-61': 'https://hts.usitc.gov/reststop/exportList?from=6109&to=6110&format=JSON&styles=false', 'us-72': 'https://hts.usitc.gov/reststop/exportList?from=7208&to=7209&format=JSON&styles=false', 'us-rel': 'https://hts.usitc.gov/reststop/releaseList', 'us-cur': 'https://hts.usitc.gov/reststop/currentRelease',
 'cross': 'https://rulings.cbp.gov/api/search?term=6109.10&collection=ALL&pageSize=30&page=1&sortBy=DATE_DESC', 'cross2': 'https://rulings.cbp.gov/api/stat/lastupdate',
 'ct-imp': C + 'cmdCode=6109&flowCode=M&period=2024&partnerCode=0&motCode=0&customsCode=C00&partner2Code=0', 'ct-imp25': C + 'cmdCode=6109&flowCode=M&period=2025&partnerCode=0&motCode=0&customsCode=C00&partner2Code=0', 'ct-ref': 'https://comtradeapi.un.org/files/v1/app/reference/Reporters.json', 'ct-hs': 'https://comtradeapi.un.org/files/v1/app/reference/H6.json',
 'ct-all': C + 'cmdCode=AG4&flowCode=M&period=2024&reporterCode=842&partnerCode=0&motCode=0&customsCode=C00&partner2Code=0',
 'es-comext': 'https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409?format=JSON&freq=A&reporter=EU27_2020&partner=EXT_EU27_2020&product=6109&flow=1&indicators=VALUE_IN_EUROS&time=2025',
 'es-partners': 'https://ec.europa.eu/eurostat/api/comext/dissemination/sdmx/2.1/data/DS-045409/A.EU27_2020..6109.1.VALUE_IN_EUROS?startPeriod=2025&format=SDMX-CSV',
 'uktrade': "https://api.uktradeinfo.com/Commodity?$filter=Hs4Code eq '6109'&$top=3", 'uktrade2': "https://api.uktradeinfo.com/OTS?$apply=filter(Commodity/Hs4Code eq '6109' and MonthId ge 202501 and MonthId le 202512 and FlowTypeId eq 1)/groupby((CountryId),aggregate(Value with sum as v))",
 'census': 'https://api.census.gov/data/timeseries/intltrade/imports/hs?get=CTY_CODE,CTY_NAME,GEN_VAL_YR&time=2025-12&COMM_LVL=HS4&I_COMMODITY=6109',
 'wits': 'https://wits.worldbank.org/API/V1/SDMX/V21/datasource/tradestats-tariff/reporter/usa/year/2022/partner/wld/product/all/indicator/MFN-SMPL-AVRG?format=JSON',
 'cn27': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L_202602163', 'cn27p': 'https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ:L_202602163',
 'cnrdf': 'https://data.europa.eu/api/hub/search/search?q=combined%20nomenclature%202027&limit=10', 'taric-lib': 'https://circabc.europa.eu/ui/group/0e5f18c2-4b2f-42e9-aed4-dfe50ae1263b/library/fdd6ab0a-1c5a-4ac9-a8d6-2ba5e3a2e7a5',
 'ebti': 'https://ec.europa.eu/taxation_customs/dds2/ebti/ebti_consultation.jsp?Lang=en&nomenc=6109', 'taric': 'https://ec.europa.eu/taxation_customs/dds2/taric/measures.jsp?Lang=en&Taric=8712003000',
 'wco28': 'https://www.wcoomd.org/en/topics/nomenclature/instrument-and-tools/hs-nomenclature-2028-edition/correlation-tables-hs-2022-2028.aspx', 'wco28a': 'https://www.wcoomd.org/-/media/wco/public/global/pdf/topics/nomenclature/instruments-and-tools/hs-nomenclature-2028/ng0304ba.pdf?db=web',
 'schb': 'https://www.census.gov/foreign-trade/schedules/b/2026/exp-code.txt', 'imp': 'https://www.census.gov/foreign-trade/schedules/b/2026/imp-code.txt', 'tdg': 'https://www.trade.gov/harmonized-system-hs-codes',
 'cbsa': 'https://www.cbsa-asfc.gc.ca/sima-lmsi/mif-mev-eng.html', 'usad': 'https://www.usitc.gov/sites/default/files/trade_remedy/documents/orders.xls', 'euvat': 'https://europa.eu/youreurope/business/taxation/vat/vat-rules-rates/index_en.htm',
}
with cf.ThreadPoolExecutor(16) as pool: cf.wait([pool.submit(keep, n, u) for n, u in F.items()])
json.dump(log, open('samples/log.json', 'w'), indent=1, ensure_ascii=False)
