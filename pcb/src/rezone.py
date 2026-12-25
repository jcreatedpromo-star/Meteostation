# Заново добавляет заливки GND на обоих слоях (как finish.py) и заливает: rezone.py in out
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
# снятые заливки держим в списке: если питон удалит их обёртки, ZONE().Outline() теряет тип SWIG
removed = [z for z in b.Zones() if not z.GetIsRuleArea()]
for old in removed:
    b.Remove(old)
OX, OY, W, H = 50.0, -6.0, 100.0, 176.0
def P(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + H - y))
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.4))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for (x, y) in [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]:
        o.Append(P(x, y))
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
print('zones', sum(1 for z in b.Zones() if not z.GetIsRuleArea()), 'rule areas', sum(1 for z in b.Zones() if z.GetIsRuleArea()))
