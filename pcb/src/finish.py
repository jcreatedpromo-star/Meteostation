import sys, pcbnew
src, ses, out = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
sys.path.insert(0, '.')
from sesimport import import_ses
print('import', import_ses(b, ses))
import fanout
print('W5500 GND fanout', fanout.add(b))   # закреплённые дорожки в SES не возвращаются
# Freerouting сужает дорожку у выводов SSOP-10 до 0,15 мм — возвращаем минимум платы 0,2 мм
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetWidth() < pcbnew.FromMM(0.2):
        t.SetWidth(pcbnew.FromMM(0.2))
# висящие обрезки дорожек (остатки старой разводки): убираем, пока есть что убирать; землю не трогаем,
# её концы держит заливка
b.BuildConnectivity()
removed = 0
while True:
    conn = b.GetConnectivity()
    dang = [t for t in b.GetTracks() if t.GetClass() in ('PCB_TRACK', 'PCB_VIA') and t.GetNetname() != 'GND'
            and conn.TestTrackEndpointDangling(t, False)]
    if not dang:
        break
    for t in dang:
        b.Remove(t)
    removed += len(dang)
    b.BuildConnectivity()
print('dangling removed', removed)
OX, OY, W, H = 50.0, -6.0, 100.0, 176.0
def P(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + H - y))
gnd = b.FindNet('GND')
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.2)
ds.m_MinResolvedSpokes = 1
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

# Первичная сторона PoE (RJ45, половина трансформатора к кабелю, мосты, TVS, вход Ag9905):
# без заливки земли, чтобы развязка 1500 В модуля не замыкалась через медь
PRIMARY = [(0.5, 148.4), (27.3, 148.4), (27.3, 139.9), (34.3, 139.9), (34.3, 141.8), (40.0, 141.8),
           (40.0, 150.2), (34.3, 150.2), (34.3, 157.4), (28.0, 157.4), (28.0, 176.5), (0.5, 176.5)]
ra = pcbnew.ZONE(b)
ra.SetIsRuleArea(True)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
ra.SetLayerSet(ls)
ra.SetDoNotAllowCopperPour(True)
ra.SetDoNotAllowTracks(False); ra.SetDoNotAllowVias(False); ra.SetDoNotAllowPads(False); ra.SetDoNotAllowFootprints(False)
ra.SetZoneName('PoE primary')
o = ra.Outline(); o.NewOutline()
for (x, y) in PRIMARY:
    o.Append(P(x, y))
b.Add(ra)

# ---------------- Шелкография: подписи
def label(txt, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    b.Add(t)
for fp in b.GetFootprints():
    r = fp.Reference()
    r.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
    r.SetTextThickness(pcbnew.FromMM(0.12))
    if fp.GetReference().startswith('H') or fp.GetReference() in ('J3','J5','J7','J8','J9','J10','J11','BT1','BT2','J4'):
        r.SetVisible(False)
label('METEO-BOARD v1.2', 50, 101.5, 1.4, bold=True)
label('ESP32 DOIT DevKit V1 30pin  <- USB', 24, 66.0, 1.0)
label('ANT', 53, 49, 1.0)
label('TFT 1.8 ST7735', 50, 71, 1.0)
for i, n in enumerate(['VCC', 'GND', 'CS', 'RST', 'A0', 'SDA', 'SCK', 'LED']):
    label(n, 19.0, 92.4 - 2.54 * i, 0.8)
label('MQ-2', 12.0, 131.0, 1.2, bold=True)
for i, n in enumerate(['VCC', 'GND', '-', 'AO']):   # DO не подключён (GPIO35 у W5500)
    label(n, 5.6, 128 - 2.54 * i, 0.8)
label('USB-C 5V', 60, 164.8, 0.8)
label('CHG', 49.5, 127, 0.8); label('FULL', 49.8, 131, 0.8)
# вход солнечной панели и её зарядка
label('-', 72.92, 162.2, 1.3, bold=True); label('+', 78.0, 162.2, 1.3, bold=True); label('SOLAR', 75.46, 162.2, 0.8)
label('MPPT', 33.2, 112.6, 0.8); label('6V', 40.8, 122.0, 0.8)
# Ethernet и PoE
label('LAN  PoE 802.3af', 12.5, 157.2, 0.8)
label('BME/BMP280', 39.5, 22.5, 0.9)
label('V G CL DA CS DO', 39.5, 14.6, 0.8)
label('SHT40', 59, 22.5, 0.9)
label('VCC GND SCL SDA', 59, 14.6, 0.8)
label('LEAK', 14.5, 13.2, 0.9); label('DOOR', 28.5, 13.2, 0.9); label('DHT22', 79, 13.2, 0.9)
label('SIG  GND', 14.5, 1.6, 0.8); label('SIG  GND', 28.5, 1.6, 0.8); label('DAT', 74, 1.6, 0.8); label('3V3', 79.08, 1.6, 0.8); label('GND', 84.16, 1.6, 0.8)
label('BTN1', 69.3, 36.5, 0.8); label('BTN2', 87.3, 36.5, 0.8)
# снизу
label('18650 Li-ion (protected)', 50, 78, 1.2, pcbnew.B_SilkS)
label('+', 14, 74.5, 2.5, pcbnew.B_SilkS, bold=True); label('-', 86, 74.5, 2.5, pcbnew.B_SilkS, bold=True)
label('spring = -', 80, 62, 0.9, pcbnew.B_SilkS)
label('18650 #2 Li-ion (protected)', 48, 99.5, 1.2, pcbnew.B_SilkS)
label('+', 12, 96.0, 2.5, pcbnew.B_SilkS, bold=True); label('-', 84, 96.0, 2.5, pcbnew.B_SilkS, bold=True)
label('same charge in both cells', 48, 83.5, 0.9, pcbnew.B_SilkS)
label('DS3231 HW-084', 44, 46, 1.0, pcbnew.B_SilkS)
for i, n in enumerate(['32K', 'SQW', 'SCL', 'SDA', 'VCC', 'GND']):
    label(n, 66.4, 40 + 2.54 * i, 0.8, pcbnew.B_SilkS)
label('Meteo station / server room  2026', 50, 112, 1.0, pcbnew.B_SilkS)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(out, b)
