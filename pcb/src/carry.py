"""Перенос разводки прошлой ревизии на новую расстановку: копирует дорожки и переходные,
выбрасывает те, что мешают новым деталям или ведут к переставленным выводам.
python3 carry.py placed.kicad_pcb old_routed.kicad_pcb out.kicad_pcb"""
import sys, math, pcbnew

new_p, old_p, out_p = sys.argv[1:4]
b = pcbnew.LoadBoard(new_p)
old = pcbnew.LoadBoard(old_p)
OX, OY, H = 50.0, 30.0, 140.0

def mm(v):
    return pcbnew.ToMM(v.x) - OX, OY + H - pcbnew.ToMM(v.y)

def pads_of(board, refs):
    out = []
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        for p in fp.Pads():
            x, y = mm(p.GetPosition())
            r = max(pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y), pcbnew.ToMM(p.GetDrillSize().x)) / 2
            out.append((x, y, r, p.GetNetname(), ref))
    return out

# v1.2: полоса Ethernet/PoE, поднятые к новому верхнему краю J6 и J12, снятые R7/R8 (MQ-2 DO)
NEW = ['BR1', 'BR2', 'C20', 'C21', 'C22', 'C23', 'C24', 'C25', 'C26', 'C27', 'C28', 'C29', 'C30', 'C31', 'C32',
       'C33', 'C34', 'C35', 'C36', 'C37', 'D12', 'D9', 'FB1', 'H7', 'J13', 'R40', 'R41', 'R42', 'R43', 'R44',
       'R45', 'R46', 'TR1', 'U4', 'U5', 'U6', 'Y1', 'J6', 'J12']
MOVED = ['J6', 'J12', 'R7', 'R8']
obst = pads_of(b, NEW)
gone = pads_of(old, MOVED)           # старые места переставленных выводов

def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

# старые места J6 (USB-C) и J12 (солнечная клемма): их сигнальные дорожки ведут в никуда
OLD_AREAS = [(53.6, 130.4, 66.4, 143.8, {'CC1', 'CC2', 'USB_VBUS'}), (68.8, 125.5, 82.1, 141.0, {'SOL_IN'})]
def in_old(net, ax, ay, bx, by):
    return any(net in nets and (x0 <= ax <= x1 and y0 <= ay <= y1 or x0 <= bx <= x1 and y0 <= by <= y1)
               for x0, y0, x1, y1, nets in OLD_AREAS)

CL = 0.3
kept = dropped = 0
for t in old.GetTracks():
    net = t.GetNetname()
    w = pcbnew.ToMM(t.GetWidth()) / 2
    if t.GetClass() == 'PCB_VIA':
        ax, ay = bx, by = mm(t.GetPosition())
    else:
        ax, ay = mm(t.GetStart()); bx, by = mm(t.GetEnd())
    hit = any(seg_dist(ox, oy, ax, ay, bx, by) < r + w + CL and n != net for ox, oy, r, n, _ in obst)
    hit = hit or any(seg_dist(ox, oy, ax, ay, bx, by) < r + w for ox, oy, r, n, _ in gone)
    hit = hit or in_old(net, ax, ay, bx, by)
    if hit or b.FindNet(net) is None:      # сеть исчезла (TFT_RST, MQ_DO...)
        dropped += 1; continue
    nt = t.Duplicate()
    nt.SetNet(b.FindNet(net))
    b.Add(nt)
    kept += 1
print('kept', kept, 'dropped', dropped)
pcbnew.SaveBoard(out_p, b)
