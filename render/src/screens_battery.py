# Значок аккумулятора в верхней строке экрана: зарядка, от сети, от батареи, от солнца.
# Макеты экранов 160x128 по координатам из прошивки (шрифт DejaVu шире Roboto, так что
# если строка влезает здесь, на устройстве она тоже влезет)
from PIL import Image, ImageDraw, ImageFont
import sys
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fs, fm = ImageFont.truetype(F, 11), ImageFont.truetype(F, 16)
BG, TX, DIM, OK, WARN, AL, AC = (0,0,0), (255,255,255), (138,138,138), (46,204,113), (241,196,15), (231,76,60), (52,152,219)
W, H, K = 160, 128, 4
def topbar(d, t, ac=True, chg=False, bp=100, ha=True, sun=False):
    # верхняя строка как в прошивке: время, заряд и значок аккумулятора, HA
    x1, y1, x2, y2 = d.textbbox((W - 4, 2), 'HA', font=fs, anchor='rt')
    t(W - 4, 2, 'HA', c=OK if ha else AL, al='rt')
    if not ha: d.line((x1 - 1, (y1 + y2) // 2, x2, (y1 + y2) // 2), fill=AL)
    bx, by = x1 - 22, 4
    fc = OK if ac else AL if bp < 25 else WARN if bp < 50 else OK
    oc = TX if ac else fc
    d.rectangle((bx, by, bx + 15, by + 7), outline=oc)
    d.rectangle((bx + 16, by + 2, bx + 17, by + 5), fill=oc)
    lvl = round(max(0, min(100, bp)) * 12 / 100)
    if chg: lvl = min(12, lvl + 3)   # кадр «бегущей» заливки
    if lvl: d.rectangle((bx + 2, by + 2, bx + 1 + lvl, by + 5), fill=fc)
    tx = bx - 3
    if sun:   # солнце 9x9: панель даёт ток
        cx, cy = bx - 7, by + 4
        d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=WARN)
        for a, b2 in [(4, 0), (-4, 0), (0, 4), (0, -4), (-3, -3), (3, -3), (-3, 3), (3, 3)]:
            d.point((cx + a, cy + b2), fill=WARN)
        tx = bx - 13
    elif chg:
        d.polygon([(bx - 3, by - 1), (bx - 8, by + 5), (bx - 4, by + 5)], fill=WARN)
        d.polygon([(bx - 6, by + 4), (bx - 2, by + 4), (bx - 7, by + 10)], fill=WARN)
        tx = bx - 10
    t(tx, 2, f'{bp:.0f}%', c=TX if chg else DIM if ac else fc, al='rt')
    px0 = d.textbbox((tx, 2), f'{bp:.0f}%', font=fs, anchor='rt')[0]
    ts = '14:32  19.10'   # дата прячется, если не помещается рядом с зарядом
    if d.textbbox((4, 2), ts, font=fs, anchor='lt')[2] + 3 > px0: ts = '14:32'
    t(4, 2, ts, c=DIM)
TB = {}
def screen(fn):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    def t(x, y, s, f=fs, c=TX, al='lt'):
        d.text((x, y), s, font=f, fill=c, anchor=al)
    topbar(d, t, **TB)
    d.line((0, 16, W, 16), fill=DIM)
    fn(d, t, im)
    return im.resize((W * K, H * K), Image.NEAREST)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
def main(d, t, im, rh=45):
    t(W/2, 22, '23.4°C', FB, OK, 'mt')
    if rh is None: t(W/2, 62, 'температура', c=DIM, al='mt')
    else: t(W/2, 60, f'влажность {rh}%', fm, WARN if (rh < 30 or rh > 70) else TX, 'mt')
    d.line((0, 80, W, 80), fill=DIM)
    t(4, 86, '753 мм', fm); t(W - 4, 86, 'дыма нет', fm, OK, 'rt')
    t(4, 108, 'IP 192.168.1.57', c=DIM); t(W - 4, 108, 'MQ-2', c=DIM, al='rt')
def sens(d, t, im):
    t(4, 20, 'Датчики', fm, AC); t(W - 4, 24, 'протечки нет', c=DIM, al='rt')
    t(4, 42, 'Давление:  1004.2 гПа')
    t(4, 56, 'Влажн. 45 %, DHT 23.1 °C')
    t(4, 70, 'MQ-2:  0.41 В,  Rs 9.9 кОм')
    t(4, 84, 'Воздух:  0.98  (порог 0.60)')
    t(4, 98, 'Пороги t:  27.0 / 32.0 °C')
    t(4, 112, 'Сеть, АКБ заряжен 4.19 В')
def st(**kw):
    TB.clear(); TB.update(kw); return screen(main)
shots = [(st(ac=True, chg=True, bp=62), 'Зарядка от USB'), (st(ac=True, bp=100), 'Заряжен, от сети'),
         (st(ac=False, chg=True, sun=True, bp=48), 'Зарядка от солнца'),
         (st(ac=False, sun=True, bp=100), 'Солнце, АКБ полный'),
         (st(ac=False, bp=63), 'От аккумулятора'), (st(ac=False, bp=18, ha=False), 'Садится, нет связи с HA')]
G = 36; LH = 50; ZH = 16 * K * 2; COLS = 3
CW, CH = W * K + G, H * K + ZH + LH + 2 * G
rows = (len(shots) + COLS - 1) // COLS
# под каждым экраном — верхняя строка справа крупно (в 8 раз)
out = Image.new('RGB', (COLS * CW + G, rows * CH + G), (236, 238, 241))
d = ImageDraw.Draw(out); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
for i, (im, cap) in enumerate(shots):
    x = G + (i % COLS) * CW; y0 = (i // COLS) * CH
    d.text((x, y0 + G), cap, font=ft, fill=(29, 33, 38))
    out.paste(im, (x, y0 + G + LH))
    zoom = im.crop((80 * K, 0, W * K, 16 * K)).resize((W * K, ZH), Image.NEAREST)
    out.paste(zoom, (x, y0 + 2 * G + LH + H * K))
out.save(sys.argv[1]); print(out.size)
