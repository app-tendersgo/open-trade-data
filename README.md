# Open trade data

Import duties of 47 official customs tariffs, valid in more than 120 countries and territories, by six-digit HS 2022 code, read every day from official open sources. The data feeds the free [customs tariff search of TendersGo](https://www.tendersgo.com/customs-tariffs).

| File | Content |
| --- | --- |
| `tariffs.json` | General (most favoured nation) duties by code. `m.US.r["854143"]` is the position of the duty in the list `m.US.n` |
| `changes.json` | Every duty that changed: date, market, code, old duty, new duty |
| `duty-averages.json` | Average applied tariffs of all countries, World Bank |
| `status.json` | Last good reading of every source |
| `markets.json` | Name, countries and source of the markets that were added later. The website reads this list, so a new market appears there without a release |

| Market | Source | Terms |
| --- | --- | --- |
| US, United States | [Harmonized Tariff Schedule, USITC](https://hts.usitc.gov/) | Public domain |
| EU, European Union | [TARIC measures, Trade Tariff service](https://www.trade-tariff.service.gov.uk/xi/find_commodity) | Open Government Licence v3.0 |
| GB, United Kingdom | [UK Trade Tariff](https://www.trade-tariff.service.gov.uk/) | Open Government Licence v3.0 |
| CA, Canada | [Customs Tariff, CBSA](https://www.cbsa-asfc.gc.ca/trade-commerce/tariff-tarif/menu-eng.html) | Federal law, not an official version |
| JP, Japan | [Japan's Tariff Schedule, Japan Customs](https://www.customs.go.jp/english/tariff/) | Public Data License 1.0, edited |
| AU, Australia | [Working Tariff, Australian Border Force](https://www.abf.gov.au/importing-exporting-and-manufacturing/tariff-classification/current-tariff) | Customs Tariff Act 1995, not an official version |
| NZ, New Zealand | [Working Tariff data files, New Zealand Customs Service](https://www.customs.govt.nz/business/tariffs/tariff-classifications-and-rates/) | No known rights |
| CH, Switzerland and Liechtenstein | [Tares data delivery, Federal Office for Customs and Border Security](https://www.bazg.admin.ch/en/tares-free-data-delivery-on-customers-request) | Free data delivery, not binding |
| NO, Norway | [Norwegian Customs](https://data.toll.no/) | CC BY 4.0 |
| BR, Brazil | [Current tariffs, MDIC and Camex](https://www.gov.br/mdic/pt-br/assuntos/camex/se-camex/strat/tarifas/vigentes) | Official act |
| MS, Argentina, Paraguay and Uruguay | Mercosur common external tariff, annex I of the same act | Official act. Each country keeps its own exceptions |
| MX, Mexico | [Tariff of the General Import and Export Tax Law, SNICE](https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html) | Official act |
| ZA, South Africa, Namibia, Botswana, Lesotho and Eswatini | [Schedule 1 Part 1, SARS](https://www.sars.gov.za/legal-counsel/primary-legislation/schedules-to-the-customs-and-excise-act-1964/) | Official act |
| EA, Kenya, Tanzania, Uganda, Rwanda, Burundi, South Sudan and DR Congo | [EAC Common External Tariff](https://www.eac.int/documents/category/eac-common-external-tariff) | Official act. Yearly national exceptions exist |
| RU, Russia, Belarus, Kazakhstan, Armenia and Kyrgyzstan | [Unified Customs Tariff, Eurasian Economic Commission](https://eec.eaeunion.org/comission/department/catr/ett/) | Official act. Some members keep exceptions |
| KR, South Korea | [Tariff rates by item, Korea Customs Service](https://www.data.go.kr/data/15051179/fileData.do) | Open data, free use with source |
| MY, Malaysia | [Customs Duties Order 2025, Royal Malaysian Customs](https://ezhs.customs.gov.my/) | Official act |
| PK, Pakistan | [Customs Tariff, Federal Board of Revenue](https://www.fbr.gov.pk/categ/customs-tariff/51149/70853/131188) | Official act |
| CN, China | [Import and Export Tariff, State Council Tariff Commission](https://gss.mof.gov.cn/gzdt/zhengcefabu/) | Official act |
| PH, Philippines | [AHTN 2022 Tariff Book, Tariff Commission](https://www.tariffcommission.gov.ph/tariff-book-2022) | Official act |
| MM, Myanmar | [Customs Tariff of Myanmar 2022, Customs Department](https://customs.gov.mm/) | Official act |
| LB, Lebanon | [Integrated tariff, Lebanese Customs](http://www.customs.gov.lb/Tariff/Tariff.aspx) | Official act |
| RS, Serbia | [Customs Tariff, Customs Administration](https://www.carina.rs/en/business-community/CustomsTariff.html) | Official act |
| MK, North Macedonia | [Customs Tariff, Customs Administration](https://customs.gov.mk/en-GB/carinska-tarifa.nspx) | Official act |
| PE, Peru | [Arancel de Aduanas, SUNAT](https://www.sunat.gob.pe/orientacionaduanera/aranceles/2022/arancel-ad-2022.pdf) | Official act |
| EC, Ecuador | [Arancel del Ecuador, Foreign Trade Committee](https://www.produccion.gob.ec/resoluciones-pleno-comex-2023/) | Official act |
| GT, Guatemala | [Central American import tariff, SIECA](https://www.sieca.int/recursos/arancel-centroamericano-importacion/) | Official act |
| SV, El Salvador | [Central American import tariff, SIECA](https://www.sieca.int/recursos/arancel-centroamericano-importacion/) | Official act |
| HN, Honduras | [Central American import tariff, SIECA](https://www.sieca.int/recursos/arancel-centroamericano-importacion/) | Official act |
| NI, Nicaragua | [Central American import tariff, SIECA](https://www.sieca.int/recursos/arancel-centroamericano-importacion/) | Official act |
| CR, Costa Rica | [Central American import tariff, SIECA](https://www.sieca.int/recursos/arancel-centroamericano-importacion/) | Official act |
| BZ, Belize | [Customs tariff, Belize Customs and Excise Department](https://www.customs.gov.bz/ttpg.html) | Official act |
| VC, Saint Vincent and the Grenadines | [Common External Tariff Order 2022, Customs and Excise Department](https://customs.gov.vc/) | Official act |
| LC, Saint Lucia | [Customs Tariff, Customs and Excise Department](https://www.customs.gov.lc/) | Official act |
| FJ, Fiji | [Customs Tariff, Fiji Revenue and Customs Service](https://frcs.org.fj/our-services/customs/trade-business/customs-tariff/) | Official act |
| PG, Papua New Guinea | [Customs Tariff Act, PNG Customs Service](https://customs.gov.pg/) | Official act |
| WA, West Africa, common external tariff (CI, SN, BJ, TG, BF, ML, NE, GW, GN, GH, NG, GM, SL) | [Common external tariff, Customs of Côte d’Ivoire](https://www.douanes.ci/info/tec) | Official act |
| MU, Mauritius | [Integrated Tariff, Mauritius Revenue Authority](https://www.mra.mu/index.php/customs1/tariff-information) | Official act |
| MG, Madagascar | [Tarif des Douanes, Malagasy Customs](https://www.douanes.gov.mg/) | Official act |
| ZW, Zimbabwe | [Customs and Excise Tariff Notice, ZIMRA](https://www.zimra.co.zw/customs/classification-of-goods/tariff-handbook) | Official act |
| GC, Gulf Cooperation Council (SA, AE, QA, KW, BH, OM) | [GCC Integrated Customs Tariff, Kuwait Customs](https://www.kgac.gov.kw/HSCode/HsCode) | Official public list, read once a week |
| VN, Vietnam | [Preferential import tariff, Official Gazette](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-26-2023-nd-cp-39522/45477.htm) | Official act |
| IL, Israel | [Customs Book, Israel Tax Authority](https://shaarolami-query.customs.mof.gov.il/CustomspilotWeb/he/CustomsBook/Home/LinkReports) | Official act |
| LK, Sri Lanka | [Tariff Guide, Sri Lanka Customs](https://www.customs.gov.lk/customs-tariff/import-tariff/) | Official act |
| GE, Georgia | [Tax Code of Georgia, article 197](https://matsne.gov.ge/en/document/view/1043717) | Official act |
| AW, Aruba | [Tarief van invoerrechten, Aruba Customs](https://www.douane.aw/) | Official act |
| ID, Indonesia | [Regulation 26/PMK.010/2022, Ministry of Finance](https://jdih.kemenkeu.go.id/dok/26-pmk-010-2022) | Official act |
| Averages | [World Development Indicators, World Bank](https://data.worldbank.org/) | CC BY 4.0 |

## How it runs

The workflow `Update` reads all sources every morning and repeats failed sources twice on the same day. New editions are found on the pages of the authorities. A source that fails, shrinks or looks damaged keeps its last good data. When a source has no good answer for more than five days, the workflow opens an issue and closes it when the source answers again.

## What is not included

Rates of trade agreements, anti-dumping duties, surtaxes, quotas and import taxes. National tariffs divide the six-digit codes further, so one code can have several duties. The official tariff takes precedence. No liability.

## Details behind the duties

`scripts/detail.py` adds what the general duty does not show. It runs every day after the tariffs.

| File | Content |
|---|---|
| `detail/61.json` | One file for each chapter: legal notes, product names, duties by country of origin in the EU, the UK and the US, national tariff lines, import controls, trade remedies, binding rulings and trade figures |
| `overview/remedies.json` | Anti-dumping, countervailing and additional duties of the EU and the UK |
| `overview/us.json` | Additional duties of chapter 99 of the U.S. schedule and a log of its changes |
| `overview/origins.json` | Every country as an origin: codes free of duty, measures against its goods, largest products |
| `overview/fx.json` | Exchange rates for the customs value |
| `overview/terms.json` | Everyday product names with their code |
| `detail/status.json` | Date and size of every part. A part that fails keeps its last good data |

| Source | Terms |
|---|---|
| TARIC, European Commission, DG TAXUD, read from the open copy [taric-opendata](https://github.com/rousseauxy/taric-opendata) | Reuse under Decision 2011/833/EU, © European Union |
| [UK tariff](https://data.api.trade.gov.uk/), [Trade Tariff service](https://www.trade-tariff.service.gov.uk/), advance tariff rulings and [UK Trade Info](https://www.uktradeinfo.com/) | Contains public sector information licensed under the Open Government Licence v3.0 |
| [Harmonized Tariff Schedule](https://hts.usitc.gov/), USITC | Public domain |
| [Comext](https://ec.europa.eu/eurostat/web/international-trade-in-goods), Eurostat | Reuse with source |

The rates by origin are compared with the general duties from a second service before they are published. The files are not an official source. The customs authority decides.

## Prices of materials and port codes

The workflow `Prices and ports` runs every day. `scripts/prices.py` reads the prices, `scripts/ports.py` reads ports and airports once a week. A source that fails keeps its last good data, and an issue is opened when it stays late.

| File | Content | Source | Terms |
|---|---|---|---|
| `prices.json`, `wb` | Monthly prices of energy, metals, food, wood and fertiliser in US dollars since 2000 | [Commodity Price Data (The Pink Sheet), World Bank](https://www.worldbank.org/en/research/commodity-markets) | CC BY 4.0 |
| `prices.json`, `us` | Producer price indexes of construction materials | [Producer Price Index by commodity, U.S. Bureau of Labor Statistics](https://www.bls.gov/ppi/) | Public domain |
| `prices.json`, `eu` | Producer prices in industry, domestic market, 2021 = 100 | [sts_inppd_m, Eurostat](https://ec.europa.eu/eurostat/databrowser/view/sts_inppd_m/default/table) | Reuse with source |
| `ports.json`, `p` | About 3,800 seaports with position, code, depths and facilities | World Port Index (Pub. 150), U.S. National Geospatial-Intelligence Agency, read from the open copy [world-port-index](https://github.com/datasets/world-port-index) | Public domain |
| `ports.json`, `a` | Airports with IATA code and scheduled service | [OurAirports](https://ourairports.com/data/) | Public domain |
| `guides.json`, `t` | Parties of the TIR, CMR, eCMR, ADR, ATP, New York, CISG and Montreal conventions, countries with electronic bills of lading and digital ATA carnets | [United Nations Treaty Collection](https://treaties.un.org), [UNCITRAL](https://uncitral.un.org), [ICAO](https://www.icao.int), [WCO](https://www.wcoomd.org) | Facts with source |
| `guides.json`, `w` | Container, air and rail freight, merchandise trade, Logistics Performance Index | [World Development Indicators, World Bank](https://databank.worldbank.org/source/world-development-indicators) | CC BY 4.0 |
| `guides.json`, `f` | Railways, gauges, airports, fleets, borders and trade partners | The World Factbook, read from the open copy [factbook.json](https://github.com/factbook/factbook.json) | Public domain |

BLS and Eurostat revise recent months. Port data is a planning aid and not for navigation.

## Public buying by sector and country

The folder `sectors` holds one small file for each country (`KE.json`), the indicators of all countries (`world.json`) and a short table by sector (`index.json`). It is read once a day by `scripts/sectors.py` and feeds the country and sector guides of [sectors.tendersgo.com](https://sectors.tendersgo.com/industry-tenders). It holds counts, sums and names of public buyers only.

| Part | Content | Source | Terms |
| --- | --- | --- | --- |
| `ted`, `eu` | Calls for offers and results by sector, offers for each contract, share of foreign winners, frequent product codes and buyers | [TED, Tenders Electronic Daily](https://ted.europa.eu/en/), search API | Reuse with source |
| `wb`, `pr` | Contracts and active projects | [World Bank](https://financesone.worldbank.org/contract-awards-in-investment-project-financing/DS00005) | CC BY 4.0 |
| `us` | U.S. federal contracts carried out in a country | [USAspending.gov](https://www.usaspending.gov/) | Public domain |
| `tr` | Exports of the EU to a country, imports of the member states | [Eurostat, DS-045409](https://ec.europa.eu/eurostat/web/international-trade-in-goods) | Reuse with source |
| `world.json` | Indicators such as health spending or electricity use | [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) | CC BY 4.0 |

Contracts of the World Bank are sorted into sectors by the words of their titles (`scripts/sector-map.json`), so one contract can belong to two sectors.
