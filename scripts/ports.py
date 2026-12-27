"""Seaports and airports with their codes. Run by .github/workflows/markets.yml, read again after seven days.

Writes ports.json:
  p  ports of the World Port Index (Pub. 150), U.S. National Geospatial-Intelligence Agency, public domain,
     read from the open copy github.com/datasets/world-port-index
  a  airports with an IATA code and scheduled service, OurAirports, public domain
A source that fails, shrinks or looks damaged keeps its last good data.
"""
import collections, csv, datetime, io, json, os, re, sys
from prices import ROOT, get, today
FILE = os.path.join(ROOT, 'ports.json')
FORMAT = 2  # A new number reads all sources again
WPI = 'https://raw.githubusercontent.com/datasets/world-port-index/main/'
# Names of the index without a usable code of their own.
FIX = {'Antarctica': 'AQ', 'Gibraltar': 'GI', 'Norfolk Island': 'NF', 'Palau': 'PW', 'Federated States of Micronesia': 'FM', 'Guadeloupe': 'GP', 'Svalbard': 'SJ', 'Western Sahara': 'EH', 'Kosovo': 'XK', 'Curacao': 'CW', 'Sint Maarten': 'SX', 'Caribbean Netherlands': 'BQ', 'Puerto Rico': 'PR', 'U.S. Virgin Islands': 'VI', 'Guam': 'GU', 'American Samoa': 'AS', 'Northern Mariana Islands': 'MP', 'Midway Islands': 'UM', 'Wake Island': 'UM', 'Johnson Atoll': 'UM'}
YES = {'facilities_container': 'co', 'facilities_solid_bulk': 'sb', 'facilities_liquid_bulk': 'lb', 'facilities_breakbulk': 'bb', 'facilities_ro_ro': 'ro', 'facilities_oil_terminal': 'ot', 'facilities_lng_terminal': 'ln', 'facilities_wharves': 'wh', 'facilities_anchorage': 'an', 'facilities_dangerous_cargo_anchorage': 'da',
  'cranes_fixed': 'cf', 'cranes_mobile': 'cm', 'cranes_floating': 'cl', 'cranes_container': 'cc', 'lifts_100_plus_tons': 'l1', 'lifts_50_100_tons': 'l5', 'lifts_25_49_tons': 'l2', 'lifts_0_24_tons': 'l0',
  'pilotage_compulsory': 'pc', 'pilotage_available': 'pa', 'tugs_assistance': 'tu', 'tugs_salvage': 'ts', 'vessel_traffic_service': 'vt', 'first_port_of_entry': 'fe', 'eta': '', 'communications_rail': 'ra', 'communications_airport': 'ap', 'port_security': 'se', 'medical_facilities': 'me', 'garbage_disposal': 'ga', 'dirty_ballast_disposal': 'ba',
  'services_longshoremen': 'st', 'services_electricity': 'el', 'services_ice_breaking': 'ib', 'services_diving': 'di', 'services_electrical_repair': 'er', 'services_navigation_equipment': 'ne', 'supplies_potable_water': 'wa', 'supplies_provisions': 'pr', 'supplies_fuel_oil': 'fo', 'supplies_diesel_oil': 'do', 'supplies_aviation_fuel': 'af',
  'entrance_restriction_tide': 'rt', 'entrance_restriction_heavy_swell': 'rs', 'entrance_restriction_ice': 'ri', 'overhead_limits': 'oh', 'turning_area': 'ta', 'good_holding_ground': 'gh'}
YES.pop('eta')
NUM = {'channel_depth_m': 'ch', 'cargo_pier_depth_m': 'cp', 'anchorage_depth_m': 'ad', 'oil_terminal_depth_m': 'od', 'lng_terminal_depth_m': 'gd', 'tidal_range_m': 'td', 'entrance_width_m': 'ew', 'maximum_vessel_length_m': 'vl', 'maximum_vessel_beam_m': 'vb', 'maximum_vessel_draft_m': 'vd'}
WORD = {'harbor_type': 'ty', 'harbor_use': 'us', 'shelter_afforded': 'sh', 'repairs': 'rp', 'dry_dock': 'dd', 'railway': 'rw', 'world_water_body': 'wb', 'navarea': 'na', 'alternate_name': 'al'}
def number(s):
    try: x = float(s)
    except ValueError: return None
    return None if x <= 0 else int(x) if x == int(x) else round(x, 2)
def ports():
    rows = list(csv.DictReader(io.StringIO(get(WPI + 'data/ports.csv').decode('utf-8-sig'))))
    said = re.search(r'captured by .*?\[(\d{1,2} \w+ \d{4})\]', get(WPI + 'README.md').decode('utf-8'), re.S)
    votes = collections.defaultdict(collections.Counter)
    for r in rows:
        if m := re.match(r'([A-Z]{2})', r['unlocode'].strip()): votes[r['country']][m[1]] += 1
    place = {c: FIX.get(c) or (votes[c].most_common(1)[0][0] if votes[c] else '') for c in {r['country'] for r in rows}}
    out = []; seen = set()
    for r in rows:
        if (r['wpi_number'], r['port_name']) in seen or not place[r['country']]: continue
        seen.add((r['wpi_number'], r['port_name']))
        p = {'i': int(float(r['wpi_number'])), 'n': r['port_name'].strip(), 'c': place[r['country']], 's': {'Large': 4, 'Medium': 3, 'Small': 2, 'Very Small': 1}.get(r['harbor_size'], 0), 'y': round(float(r['latitude']), 3), 'x': round(float(r['longitude']), 3)}
        if m := re.fullmatch(r'([A-Z]{2}) ?([A-Z2-9]{3})', r['unlocode'].strip()):
            if m[1] == p['c'] or p['c'] in FIX.values(): p['l'] = m[1] + m[2]
        for k, s in NUM.items():
            if (v := number(r[k])) is not None: p[s] = v
        for k, s in WORD.items():
            if r[k].strip() not in ('', 'Unknown', 'None', 'N/A'): p[s] = r[k].strip()
        p['f'] = ' '.join(s for k, s in YES.items() if r[k] == 'Yes'); p['o'] = ' '.join(s for k, s in YES.items() if r[k] == 'No' and s in ('rt', 'rs', 'ri', 'pc', 'oh', 'ra', 'co', 'cc'))
        out.append(p)
    return {'edition': datetime.datetime.strptime(said[1], '%d %B %Y').date().isoformat() if said else '', 'l': out}
def airports():
    out = []
    for r in csv.DictReader(io.StringIO(get('https://davidmegginson.github.io/ourairports-data/airports.csv').decode('utf-8'))):
        if re.fullmatch(r'[A-Z]{3}', r['iata_code'] or '') and r['scheduled_service'] == 'yes' and r['type'] in ('large_airport', 'medium_airport', 'small_airport'):
            out.append([r['iata_code'], r['icao_code'] or (r['ident'] if re.fullmatch(r'[A-Z]{4}', r['ident']) else ''), r['name'].strip(), (r['municipality'] or '').strip(), r['iso_country'], round(float(r['latitude_deg']), 3), round(float(r['longitude_deg']), 3), {'large_airport': 3, 'medium_airport': 2}.get(r['type'], 1)])
    return {'l': sorted(out, key=lambda a: (a[4], -a[7], a[0]))}
def main():
    data = json.load(open(FILE, encoding='utf-8')) if os.path.exists(FILE) else {}
    for name, read, least in (('p', ports, 3500), ('a', airports, 3500)):
        old = data.get(name)
        if old and old.get('v') == FORMAT and (today - datetime.date.fromisoformat(old['read'])).days < 7 and '--all' not in sys.argv: continue
        try:
            new = read()
            if len(new['l']) < max(least, len(old['l']) * .95 if old else 0): raise RuntimeError(f"only {len(new['l'])} entries")
            data[name] = {'read': today.isoformat(), 'v': FORMAT, **new}; print(name, 'ok', len(new['l']), flush=True)
        except Exception as e: print(name, 'kept:', str(e)[:300], flush=True)
    if not data: sys.exit('no source answered')
    json.dump(data, open(FILE + '.new', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False); os.replace(FILE + '.new', FILE)
    late = [f"- {t}: last read on {data[k]['read'] if k in data else 'never'}\n" for k, t in (('p', 'World Port Index'), ('a', 'OurAirports')) if k not in data or (today - datetime.date.fromisoformat(data[k]['read'])).days > 21]
    open(os.path.join(ROOT, 'late-markets.txt'), 'a', encoding='utf-8').write(''.join(late))
if __name__ == '__main__': main()
