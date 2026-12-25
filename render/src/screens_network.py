# Макеты экранов 160x128 по координатам из прошивки (шрифт DejaVu шире Roboto, так что
# если строка влезает здесь, на устройстве она тоже влезет)
from PIL import Image, ImageDraw, ImageFont
import qrcode, sys
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fs, fm = ImageFont.truetype(F, 11), ImageFont.truetype(F, 16)
BG, TX, DIM, OK, WARN, AL, AC = (0,0,0), (255,255,255), (138,138,138), (46,204,113), (241,196,15), (231,76,60), (52,152,219)
W, H, K = 160, 128, 4
def topbar(d, t, ac=True, chg=False, bp=100, ha=True):
    # верхняя строка как в прошивке: время, заряд и значок аккумулятора, HA
    t(4, 2, '14:32  19.10', c=DIM)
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
    if chg:
        d.polygon([(bx - 3, by - 1), (bx - 8, by + 5), (bx - 4, by + 5)], fill=WARN)
        d.polygon([(bx - 6, by + 4), (bx - 2, by + 4), (bx - 7, by + 10)], fill=WARN)
        tx = bx - 10
    t(tx, 2, f'{bp:.0f}%', c=TX if chg else DIM if ac else fc, al='rt')
TB = {}
def screen(fn):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    def t(x, y, s, f=fs, c=TX, al='lt'):
        d.text((x, y), s, font=f, fill=c, anchor=al)
    topbar(d, t, **TB)
    d.line((0, 16, W, 16), fill=DIM)
    fn(d, t, im)
    return im.resize((W * K, H * K), Image.NEAREST)
def net_eth(d, t, im):
    # по кабелю: справа скорость порта, Wi-Fi в режиме «запасной» выключен
    t(4, 20, 'Сеть', fm, AC); t(W - 4, 24, 'LAN 100M', c=OK, al='rt')
    t(4, 40, '192.168.100.200', fm)
    t(4, 60, 'Ethernet, DHCP')
    t(4, 73, 'Wi-Fi: запасной, выкл.', c=DIM)
    t(4, 86, 'server-room-station.local', c=DIM)
    t(4, 99, 'HA: подключен')
    t(4, 112, 'Работает: 3д 04ч 12м', c=DIM)
def net(d, t, im):
    t(4, 20, 'Сеть', fm, AC)
    for b in range(4):
        h = 4 + b * 3; x = W - 28 + b * 6
        if b < 3: d.rectangle((x, 36 - h, x + 3, 35), fill=OK)
        else: d.rectangle((x, 36 - h, x + 3, 35), outline=DIM)
    t(4, 40, '192.168.100.201', fm)
    t(4, 60, 'Wi-Fi: Office-WiF. -58 dBm')
    t(4, 73, 'Ethernet: нет кабеля', c=DIM)
    t(4, 86, 'server-room-station.local', c=DIM)
    t(4, 99, 'HA: подключен')
    t(4, 112, 'Работает: 3д 04ч 12м', c=DIM)
def web(d, t, im):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=0); q.add_data('http://192.168.100.200'); q.make(fit=True)
    m = q.get_matrix(); sz = len(m) * 3
    d.rectangle((4, 22, 4 + sz + 11, 22 + sz + 11), fill=TX)
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v: d.rectangle((10 + x * 3, 28 + y * 3, 12 + x * 3, 30 + y * 3), fill=BG)
    tx = sz + 22
    t(tx, 24, 'Веб', fm, AC); t(tx, 44, 'Наведите'); t(tx, 56, 'камеру'); t(tx, 68, 'телефона')
    t(tx, 84, 'логин', c=DIM); t(tx, 96, 'admin')
    t(4, H - 2, 'http://192.168.100.200', al='lb')
def ap(d, t, im):
    t(4, 20, 'Сеть', fm, AC); t(W - 4, 24, 'нет сети', c=AL, al='rt')
    t(4, 40, '192.168.4.1', fm, WARN)
    t(4, 60, 'Точка доступа Wi-Fi:'); t(4, 73, 'Meteo-Server Fallback')
    t(4, 86, 'Подключитесь к ней и', c=DIM); t(4, 99, 'откройте этот адрес,', c=DIM); t(4, 112, 'там выберите свой Wi-Fi', c=DIM)
shots = [(screen(net_eth), '«Сеть»: по кабелю'), (screen(net), '«Сеть»: кабеля нет, Wi-Fi'), (screen(web), 'Экран «Веб» с QR-кодом'), (screen(ap), 'Если сети нет совсем')]
G = 36; LH = 50
out = Image.new('RGB', (len(shots) * W * K + (len(shots) + 1) * G, H * K + LH + 2 * G), (236, 238, 241))
d = ImageDraw.Draw(out); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
for i, (im, cap) in enumerate(shots):
    x = G + i * (W * K + G)
    d.text((x, G), cap, font=ft, fill=(29, 33, 38))
    out.paste(im, (x, G + LH))
out.save(sys.argv[1]); print(out.size)
