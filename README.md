# Open trade data

Import duties of ten customs territories by six-digit HS 2022 code, read every day from official open sources. The data feeds the free [customs tariff search of TendersGo](https://www.tendersgo.com/customs-tariffs).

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
| Averages | [World Development Indicators, World Bank](https://data.worldbank.org/) | CC BY 4.0 |

## How it runs

The workflow `Update` reads all sources every morning and repeats failed sources twice on the same day. New editions are found on the pages of the authorities. A source that fails, shrinks or looks damaged keeps its last good data. When a source has no good answer for more than five days, the workflow opens an issue and closes it when the source answers again.

## What is not included

Rates of trade agreements, anti-dumping duties, surtaxes, quotas and import taxes. National tariffs divide the six-digit codes further, so one code can have several duties. The official tariff takes precedence. No liability.
