import re, sys
s = open(sys.argv[1]).read()
classes = {'pwr': (['+5V', 'VSYS', 'VBAT', 'VBUS', 'USB_VBUS', 'BOOST_SW', 'MQ_VCC', 'SOL_IN', 'VSOL', 'SOL_SW', 'SOL_CSP',
                    'POE_5V'], 600, 250),
           'gnd': (['GND'], 500, 200.1), 'v33': (['+3V3'], 400, 200.1),
           # питание W5500: выводы 0,3 мм с шагом 0,5 мм, шире 0,25 мм к ним не подойти
           'fine': (['3V3E', '3V3A'], 250, 200.1),
           # первичная сторона PoE (до модуля Ag9905): шире зазор
           'poe': (['POE_A1', 'POE_A2', 'POE_B1', 'POE_B2', 'POE_VP', 'POE_VN'], 500, 400),
           'lan': (['LAN_TX_P', 'LAN_TX_N', 'LAN_RX_P', 'LAN_RX_N'], 250, 300)}
m = re.search(r'\(class kicad_default "" (.*?)\n      \(circuit', s, re.S)
names = m.group(1).split()
moved = set(n for c in classes.values() for n in c[0])
rest = [n for n in names if n not in moved]
new_default = '(class kicad_default "" ' + ' '.join(rest) + '\n      (circuit'
s = s[:m.start()] + new_default + s[m.end():]
extra = ''
for cname, (nl, w, cl) in classes.items():
    extra += '    (class %s %s\n      (circuit (use_via Via[0-1]_700:350_um))\n      (rule (width %d) (clearance %s))\n    )\n' % (cname, ' '.join(nl), w, cl)
i = s.rindex('  )\n  (wiring')
s = s[:i] + extra + s[i:]
open(sys.argv[2], 'w').write(s)
