"""Stops the publication when a file is damaged or a well-known duty looks impossible."""
import json, os, re, sys
def details():
    """The duties by origin must agree with the general duties, which come from another service."""
    d = json.load(open('tariffs.json'))['m']; files = sorted(f for f in os.listdir('detail') if re.fullmatch(r'\d\d\.json', f)); assert len(files) == 96, len(files)
    same = {'EU': [0, 0], 'GB': [0, 0], 'US': [0, 0]}; text = 0
    for f in files:
        raw = open('detail/' + f, encoding='utf-8').read(); assert not re.search(r'<[a-z/]|\bnan\b', raw), f; x = json.loads(raw); text += bool(x['note'])
        for c, v in x['c'].items():
            for k in same:
                y = v.get(k.lower(), {}); l = [i[2] for i in y.get('l', [])]
                for rate, i in y.get('p', []): assert 0 <= i < len(x['sets']) and x['sets'][i], f
                if l and k in d and c in d[k]['r']:
                    known = d[k]['n'][d[k]['r'][c]]; same[k][1] += 1; same[k][0] += (set(l) == {'Free'}) == (known == 'Free')
    print('General duties that agree:', same, 'notes:', text)
    for k, (a, b) in same.items(): assert b > 4000 and a > b * .97, f'{k}: {a} of {b} agree'
    r = json.load(open('overview/remedies.json'))['l']; assert len(r) > 200, len(r)
    for name in ('origins', 'us', 'terms', 'fx'): json.load(open(f'overview/{name}.json'))
if sys.argv[1:] == ['detail']: details(); sys.exit()
HS = set(open('scripts/hs2022.txt').read().split())
d = json.load(open('tariffs.json')); c = json.load(open('changes.json')); a = json.load(open('duty-averages.json')); json.load(open('status.json'))
assert len(d['m']) >= 1, 'no market'
for x in json.load(open('markets.json')): assert x['id'] and x['name'] and x['url'].startswith('http') and x['places'] and not re.search(r'[<>]', json.dumps(x)), x
for k, m in d['m'].items():
    assert len(m['r']) >= 4300, f'{k}: {len(m["r"])} codes'
    assert re.fullmatch(r'\d{4}-\d\d-\d\d', m['read']), k
    assert all(x in HS for x in m['r']) and max(m['r'].values()) < len(m['n']) and min(m['r'].values()) >= 0, k
    for r in m['n']: assert 0 < len(r) <= 130 and not re.search(r'[<>{}|]|\bNone\b|\bnan\b', r), f'{k}: {r!r}'
    free = sum(m['n'][i] == 'Free' for i in m['r'].values()) / len(m['r']); assert .005 < free < .999, f'{k}: {free:.0%} free'
    high = [float(x) for r in m['n'] for x in re.findall(r'(\d+(?:\.\d+)?)%', r)]; assert max(high, default=0) <= 3000, f'{k}: {max(high)}%'
for x in c['l'][:3000]: assert len(x) == 5 and x[1] in d['m'] and x[2] in HS and x[3] != x[4], x
assert len(a['c']) >= 150
print(', '.join(f'{k} {len(m["r"])}' for k, m in d['m'].items()), 'checked;', len(c['l']), 'changes since', c['since'])
