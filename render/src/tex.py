# Собирает реалистичные текстуры платы (верх/низ) из послойных SVG KiCad
import cairosvg, io, json, sys
import numpy as np
from PIL import Image, ImageDraw
D = sys.argv[1]
PX = 12                       # px/мм
import re
_e = open(f'{D}/tex/edge.svg').read()
SW, SH = (float(v) for v in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', _e).groups())   # страница SVG, мм
_pts = []
for _d in re.findall(r'd="([^"]+)"', _e):
    for _c, _a in re.findall(r'([MLA])([^MLAZ]*)', _d):
        _n = [float(v) for v in _a.split()]
        _pts.append(tuple(_n[-2:]) if _c == 'A' else tuple(_n[:2]))
BX, BY = min(x for x, y in _pts), min(y for x, y in _pts)   # угол платы в SVG (верхний левый край контура)
W, H = 100, 176
def layer(name):
    png = cairosvg.svg2png(url=f'{D}/tex/{name}.svg', output_width=round(SW * PX), output_height=round(SH * PX), background_color='white')
    a = np.array(Image.open(io.BytesIO(png)).convert('L'))
    x0, y0 = round(BX * PX), round(BY * PX)
    return a[y0:y0 + H * PX, x0:x0 + W * PX] < 128
edge = layer('edge')
# маска платы: контур со скруглениями минус прорези минус отверстия
m = Image.new('L', (W * PX, H * PX), 0)
dr = ImageDraw.Draw(m)
def rr(x0, y0, x1, y1, r, v):   # координаты платы с осью Y вверх
    dr.rounded_rectangle([x0 * PX, (H - y1) * PX, x1 * PX, (H - y0) * PX], r * PX, fill=v)
rr(0, 0, W, H, 3, 255)
for s in [(3, 27.0, 38, 29.5), (62, 27.0, 97, 29.5), (3, 104.5, 40, 107.0), (58, 104.5, 97, 107.0)]:
    rr(*s, 1.2, 0)
bj = json.load(open(f'{D}/board.json'))
for x, y, dx, dy, rot in bj['holes']:
    r = max(dx, dy) / 2
    dr.ellipse([(x - r) * PX, (H - y - r) * PX, (x + r) * PX, (H - y + r) * PX], fill=0)
alpha = np.array(m)
GREEN = np.array([22, 92, 48]); GREEN_CU = np.array([46, 128, 62])
HASL = np.array([206, 206, 198]); FR4 = np.array([196, 170, 110]); SILK = np.array([240, 240, 232])
for side in 'FB':
    cu, mask, silk = layer(f'{side}.Cu'), layer(f'{side}.Mask'), layer(f'{side}.Silkscreen')
    img = np.zeros((H * PX, W * PX, 3), np.uint8); img[:] = GREEN
    img[cu] = GREEN_CU
    img[mask & ~cu] = FR4
    img[mask & cu] = HASL
    img[silk & ~mask] = SILK
    img[edge] = FR4
    out = np.dstack([img, alpha])
    Image.fromarray(out, 'RGBA').save(f'{D}/models/pcb_{side}.png', optimize=True)
    print(side, out.shape)
