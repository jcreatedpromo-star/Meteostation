"""Местная переразводка после сдвига деталей: дорожки из SES кладутся на новую расстановку,
мешающие сдвинутым деталям и ведущие к их старым местам убираются, указанные цепи разводятся заново.
python3 reroute_local.py placed.kicad_pcb old_placed.kicad_pcb in.ses out.dsn REF[,REF] NET[,NET]"""
import sys, math, pcbnew
sys.path.insert(0, '.')
from sesimport import import_ses
import fanout
new_p, old_p, ses, dsn, refs, nets = sys.argv[1:7]
refs, nets = refs.split(','), set(nets.split(','))
b = pcbnew.LoadBoard(new_p); old = pcbnew.LoadBoard(old_p)
print('import', import_ses(b, ses))
def pads(board):
    out = []
    for r in refs:
        for p in board.FindFootprintByReference(r).Pads():
            q = p.GetPosition(); s = p.GetSize()
            out.append((q.x, q.y, max(s.x, s.y) / 2, p.GetNetname()))
    return out
newp, oldp = pads(b), pads(old)
def dist(px, py, t):
    a, c = t.GetStart(), t.GetEnd()
    dx, dy = c.x - a.x, c.y - a.y; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - a.x) * dx + (py - a.y) * dy) / L))
    return math.hypot(px - (a.x + u * dx), py - (a.y + u * dy))
CL = pcbnew.FromMM(0.25)
rm = []
for t in b.GetTracks():
    w = t.GetWidth() / 2
    if t.GetNetname() in nets:
        rm.append(t); continue
    if any(dist(x, y, t) < r + w + CL and n != t.GetNetname() for x, y, r, n in newp):
        rm.append(t); continue
    if any(dist(x, y, t) < r + w for x, y, r, n in oldp):
        rm.append(t)
for t in rm:
    b.Remove(t)
print('removed', len(rm), 'fanout', fanout.add(b))
pcbnew.SaveBoard(dsn.replace('.dsn', '.kicad_pcb'), b)
b = pcbnew.LoadBoard(dsn.replace('.dsn', '.kicad_pcb'))
print(pcbnew.ExportSpecctraDSN(b, dsn))
