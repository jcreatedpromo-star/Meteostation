# Сводные листы с подписями из отдельных рендеров
from PIL import Image, ImageDraw, ImageFont
import sys, shutil
src, dst = sys.argv[1], sys.argv[2]
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
F2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
TW, TH, LH = 640, 600, 84
def sheet(items, cols, title, out):
    rows = (len(items) + cols - 1) // cols
    im = Image.new('RGB', (cols * TW, rows * (TH + LH) + 90), (236, 238, 241))
    d = ImageDraw.Draw(im)
    d.text((28, 26), title, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40), fill=(29, 33, 38))
    for i, (f, name, sub) in enumerate(items):
        x, y = (i % cols) * TW, 90 + (i // cols) * (TH + LH)
        s = Image.open(f'{src}/{f}.png').convert('RGB').crop((167, 0, 1233, 1000)).resize((TW, TH), Image.LANCZOS)
        im.paste(s, (x, y + LH))
        d.text((x + 28, y + 10), name, font=F, fill=(29, 33, 38))
        d.text((x + 28, y + 48), sub, font=F2, fill=(93, 102, 112))
    im.save(out, optimize=True); print(out, im.size)
outside = [
    ('01_iso', '3/4 спереди', 'так станция висит на стене'),
    ('02_front', 'Спереди', 'экран, кнопки MENU и LIGHT, купол MQ-2'),
    ('03_back', 'Сзади', 'замочные отверстия и карман для кабелей'),
    ('08_isoback', '3/4 сзади', 'LAN, USB и SOLAR входят в карман у стены'),
    ('04_left', 'Слева', 'окно USB ESP32 для прошивки'),
    ('05_right', 'Справа', 'вентиляция верхнего и нижнего отсеков'),
    ('06_top', 'Сверху', 'разъёмов не видно, кабель уходит у стены'),
    ('07_bottom', 'Снизу', 'окна к клеммам: протечка, дверь, DHT22'),
]
inside = [
    ('09_open', 'Без крышки', 'модули впаяны в плату, проводов нет'),
    ('10_xray', 'Прозрачный корпус', 'перегородки проходят сквозь прорези платы'),
    ('11_explode', 'Разнесённый вид', 'основание, плата с модулями, крышка, купол'),
    ('12_board', 'Плата сверху', 'Ethernet с PoE, ESP32, дисплей, датчики'),
    ('13_boardback', 'Плата снизу', 'два аккумулятора 18650 и часы DS3231'),
    ('14_xrayback', 'Прозрачный, сзади', 'аккумуляторы под платой, 24 мм до дна'),
]
sheet(outside, 4, 'Метеостанция: корпус со всех сторон', f'{dst}/station-outside.png')
sheet(inside, 3, 'Метеостанция: внутри', f'{dst}/station-inside.png')
for f, _, _ in outside + inside:
    shutil.copy(f'{src}/{f}.png', f'{dst}/views/{f}.png')
