"""Ручной вывод земли W5500 (U4) под корпус микросхемы: от каждого вывода GND короткая
дорожка 0,25 мм внутрь и четыре переходных на нижнюю заливку. На двух слоях иначе выводы GND
зажаты между соседями с шагом 0,5 мм. Freerouting не возвращает закреплённые дорожки в SES,
поэтому finish.py добавляет их заново через add(board).  python3 fanout.py in.kicad_pcb out.kicad_pcb"""
import sys, pcbnew
OX, OY, H = 50.0, -6.0, 176.0
def P(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + H - y))
def add(b):
    u4 = b.FindFootprintByReference('U4')
    gnd = b.FindNet('GND')
    cx, cy = 46.5, 165.0
    def track(a, c, w=0.25):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd)
        t.SetLocked(True); b.Add(t)
    n = 0
    for p in u4.Pads():
        if p.GetNetname() != 'GND':
            continue
        q = p.GetPosition()
        x, y = pcbnew.ToMM(q.x) - OX, OY + H - pcbnew.ToMM(q.y)
        # внутрь: к центру по оси вывода, на 0,9 мм за внутренний край площадки
        if abs(x - cx) > abs(y - cy):
            e = (cx - 2.6 if x < cx else cx + 2.6, y)
        else:
            e = (x, cy - 2.6 if y < cy else cy + 2.6)
        track((x, y), e); n += 1
    for (x, y) in [(45.0, 163.6), (48.0, 163.6), (45.0, 166.4), (48.0, 166.4)]:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(x, y)); v.SetWidth(pcbnew.FromMM(0.7)); v.SetDrill(pcbnew.FromMM(0.35))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd); v.SetLocked(True); b.Add(v)
    # короткие перемычки от концов к ближайшим переходным, чтобы трассировщик видел их соединёнными
    for (a, c) in [((43.9, 166.75), (45.0, 166.4)), ((43.9, 163.75), (45.0, 163.6)), ((44.25, 162.4), (45.0, 163.6)),
                   ((45.25, 162.4), (45.0, 163.6)), ((46.75, 162.4), (48.0, 163.6)), ((48.75, 162.4), (48.0, 163.6)),
                   ((49.1, 164.25), (48.0, 163.6)), ((43.75, 167.6), (45.0, 166.4))]:
        track(a, c)
    return n


if __name__ == '__main__':
    b = pcbnew.LoadBoard(sys.argv[1])
    print('stubs', add(b))
    pcbnew.SaveBoard(sys.argv[2], b)
