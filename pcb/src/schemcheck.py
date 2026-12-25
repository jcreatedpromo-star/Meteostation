"""Сверка схемы (schem_pins.json, schem_used.json из schem2.py) с цепями платы.
python3 schemcheck.py board.kicad_pcb img_dir"""
import json, re, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); D = sys.argv[2]
fp = {f.GetReference(): f for f in b.GetFootprints()}
bad = n = 0
seen = set()
for ref, num, net in json.load(open(f'{D}/schem_pins.json')):
    if num == 'S': num = 'S1'
    if ref not in fp: print('no', ref); bad += 1; continue
    pads = [p for p in fp[ref].Pads() if p.GetNumber() == num]
    if not pads: print('no pad', ref, num); bad += 1; continue
    got = pads[0].GetNetname() or None
    n += 1; seen.add(ref)
    if got != net: print('MISMATCH', ref, num, got, net); bad += 1
used = json.load(open(f'{D}/schem_used.json'))
m = 0
# в schem_used первым идёт первое слово подписи; групповые подписи («C9 C10», «C23 C24 C25») раскрываем
groups = {'C9': ['C9', 'C10'], 'C23': ['C23', 'C24', 'C25']}
for ref, a, c in used:
    for r in groups.get(ref, [ref]):
        if r not in fp: print('no', r); bad += 1; continue
        nets = set(p.GetNetname() for p in fp[r].Pads())
        m += 1; seen.add(r)
        if nets != {a, c}: print('MISMATCH2', r, nets, {a, c}); bad += 1
missing = sorted(set(fp) - seen, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
print('pins checked', n, '+ two-terminal', m, 'bad', bad)
print('not on schematic:', ' '.join(missing))
