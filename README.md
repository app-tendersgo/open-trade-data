# Open trade data

Import duties of eighteen customs tariffs, valid in more than 60 countries, by six-digit HS 2022 code, read every day from official open sources. The data feeds the free [customs tariff search of TendersGo](https://www.tendersgo.com/customs-tariffs).

| File | Content |
| --- | --- |
| `tariffs.json` | General (most favoured nation) duties by code. `m.US.r["854143"]` is the position of the duty in the list `m.US.n` |
| `changes.json` | Every duty that changed: date, market, code, old duty, new duty |
| `duty-averages.json` | Average applied tariffs of all countries, World Bank |
| `status.json` | Last good reading of every source |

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
| Averages | [World Development Indicators, World Bank](https://data.worldbank.org/) | CC BY 4.0 |

## How it runs

The workflow `Update` reads all sources every morning and repeats failed sources twice on the same day. New editions are found on the pages of the authorities. A source that fails, shrinks or looks damaged keeps its last good data. When a source has no good answer for more than five days, the workflow opens an issue and closes it when the source answers again.

## What is not included

Rates of trade agreements, anti-dumping duties, surtaxes, quotas and import taxes. National tariffs divide the six-digit codes further, so one code can have several duties. The official tariff takes precedence. No liability.
