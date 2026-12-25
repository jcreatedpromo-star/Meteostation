"""Второй проход трассировки: размещённая плата + дорожки из SES + вывод земли W5500 -> новый DSN.
python3 prep2.py placed.kicad_pcb in.ses out.dsn [--keep]"""
import sys, pcbnew
sys.path.insert(0, '.')
from sesimport import import_ses
import fanout
src, ses, dsn = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
print('import', import_ses(b, ses))
# питание W5500 у выводов разводим заново с зазором побольше (KiCad мерил 0,1986 мм до скруглённой площадки)
def mm(v): return pcbnew.ToMM(v.x) - 50.0, 170.0 - pcbnew.ToMM(v.y)
rm = [] if '--keep' in sys.argv else [t for t in b.GetTracks() if t.GetNetname() in ('3V3E', '3V3A')
      and any(41.0 <= x <= 52.0 and 159.5 <= y <= 170.5 for x, y in (mm(t.GetStart()), mm(t.GetEnd())))]
for t in rm:
    b.Remove(t)
print('removed near U4', len(rm), 'fanout', fanout.add(b))
pcbnew.SaveBoard(dsn.replace('.dsn', '.kicad_pcb'), b)
b = pcbnew.LoadBoard(dsn.replace('.dsn', '.kicad_pcb'))
print(pcbnew.ExportSpecctraDSN(b, dsn))
