# Выгружает посадочные места, контакты и отверстия платы в board.json для 3D-сцены
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1])
OX, OY, H = 50.0, -6.0, 176
mm = pcbnew.ToMM
def d(p): return [round(mm(p.x) - OX, 3), round(H - (mm(p.y) - OY), 3)]
fps = []; holes = []
for f in b.GetFootprints():
    back = f.IsFlipped()
    cb = f.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
    x0 = mm(cb.GetX()) - OX; x1 = x0 + mm(cb.GetWidth()); ky0 = mm(cb.GetY()) - OY; ky1 = ky0 + mm(cb.GetHeight())
    pads = []
    for p in f.Pads():
        pads.append({'n': p.GetNumber(), 'pos': d(p.GetPosition()), 'net': p.GetNetname(),
                     'drill': round(mm(p.GetDrillSize().x), 2), 'size': [round(mm(p.GetSize().x), 2), round(mm(p.GetSize().y), 2)]})
        if p.GetDrillSize().x > 0:
            holes.append([*d(p.GetPosition()), round(mm(p.GetDrillSize().x), 3), round(mm(p.GetDrillSize().y), 3), p.GetOrientationDegrees()])
    fps.append({'ref': f.GetReference(), 'val': f.GetValue(), 'fp': f.GetFPID().GetLibItemName().wx_str(),
                'back': back, 'pos': d(f.GetPosition()), 'rot': f.GetOrientationDegrees(),
                'crt': [round(x0, 2), round(H - ky1, 2), round(x1, 2), round(H - ky0, 2)], 'pads': pads})
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        holes.append([*d(t.GetPosition()), round(mm(t.GetDrillValue()), 3), round(mm(t.GetDrillValue()), 3), 0])
json.dump({'fps': fps, 'holes': holes}, open(sys.argv[2], 'w'), indent=0)
print(len(fps), 'fps', len(holes), 'holes')
