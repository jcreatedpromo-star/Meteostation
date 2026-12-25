# Кварц W5500: убираем петлю ETH_XO через R41 и переходы и два отрезка земли между Y1 и C29,
# чтобы XO к C29 прошёл коротко по верху (дальше mroute.py)
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
def r2(v): return (round(mm(v.x), 2), round(mm(v.y), 2))
KEEP_XO = {((101.4, 4.75), (102.2, 4.75)), ((102.2, 4.75), (104.35, 6.9)), ((105.35, 6.9), (104.45, 6.9))}
DROP_GND = {((108.36, 7.42), (109.6, 8.65)), ((108.36, 4.85), (108.36, 7.42))}
n = 0
for t in list(b.GetTracks()):
    if t.GetNetname() == 'ETH_XO':
        if t.GetClass() == 'PCB_VIA' or (r2(t.GetStart()), r2(t.GetEnd())) not in KEEP_XO:
            b.Remove(t); n += 1
    elif t.GetNetname() == 'GND' and t.GetClass() == 'PCB_TRACK':
        k = (r2(t.GetStart()), r2(t.GetEnd()))
        if k in DROP_GND or k[::-1] in DROP_GND:
            b.Remove(t); n += 1
pcbnew.SaveBoard(sys.argv[2], b)
print('removed', n)
