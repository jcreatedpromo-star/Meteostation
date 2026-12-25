"""Принципиальная схема meteo-board v1.2 в стиле «метки цепей» (три листа).
Каждый вывод подписан именем цепи — так же, как в разводке платы (gen.py).
Одинаковые имена = соединены."""
import sys
import schemdraw
import schemdraw.elements as elm
from schemdraw import Drawing

OUT = sys.argv[1]
schemdraw.config(fontsize=10, lw=1.2)
TH = {'left': 180, 'right': 0, 'up': 90, 'down': 270}
USED = []
PINS = []   # (элемент-обозначение, вывод, цепь) — для сверки с платой


def tag(d, at, net, side):
    """Короткий отвод + метка цепи (или символ земли)."""
    if net is None:
        d += elm.Line().at(at).length(0.3).theta(TH[side])
        d += elm.Label().label('×', loc='center', color='gray')
        return
    d += elm.Line().at(at).length(0.5).theta(TH[side])
    if net == 'GND':
        d += elm.Ground()
        return
    loc = {'left': 'left', 'right': 'right', 'up': 'top', 'down': 'bottom'}[side]
    d += elm.Dot(radius=0.06)
    d += elm.Label().label(net, loc=loc, color='#1a4f9c')


def two(d, cls, xy, horiz, a, b, text, ref=None, **kw):
    """Двухвыводной элемент от точки xy: вправо (horiz) или вниз, метки цепей на концах."""
    e = cls(**kw).at(xy)
    e = e.right(2.2) if horiz else e.down(2.2)
    e = e.label(text, loc='top' if horiz else 'bottom', ofst=0.25)
    d += e
    tag(d, e.start, a, 'left' if horiz else 'up')
    tag(d, e.end, b, 'right' if horiz else 'down')
    USED.append((text.split()[0], a, b))
    return e


def ic(d, xy, name, left, right, size=(3.2, None)):
    """IC с выводами слева/справа: списки (имя_вывода, номер, цепь)."""
    n = max(len(left), len(right), 1)
    h = size[1] or (n + 1) * 0.9
    pins = []
    for i, (pn, num, _) in enumerate(left):
        pins.append(elm.IcPin(name=pn, pin=num, side='left', slot=f'{len(left) - i}/{len(left)}', anchorname='L' + pn))
    for i, (pn, num, _) in enumerate(right):
        pins.append(elm.IcPin(name=pn, pin=num, side='right', slot=f'{len(right) - i}/{len(right)}', anchorname='R' + pn))
    e = elm.Ic(pins=pins, size=(size[0], h), label=name, lblloc='top', lblofst=0.3).at(xy).theta(0)
    d += e
    ref = name.split()[0]
    for side, lst in (('L', left), ('R', right)):
        for pn, num, net in lst:
            r = ref
            if ref == 'J1': r = 'J1' if side == 'L' else 'J2'
            for nn in num.split(','):
                PINS.append((r, nn, net))
    for pn, num, net in left:
        tag(d, e.absanchors['L' + pn], net, 'left')
    for pn, num, net in right:
        tag(d, e.absanchors['R' + pn], net, 'right')
    return e


def title(d, xy, text, size=11):
    d += elm.Label().at(xy).label(text, loc='right', fontsize=size)


def pfet(d, xy, text, s_net, g_net, d_net):
    q = elm.PFet(bulk=True).at(xy).theta(0).reverse()
    r = text.split()[0]; PINS.extend([(r, '1', g_net), (r, '2', s_net), (r, '3', d_net)])
    d += q
    d += elm.Label().at((q.drain[0] + 0.3, (q.source[1] + q.drain[1]) / 2)).label(text, loc='right')
    tag(d, q.source, s_net, 'up')
    tag(d, q.drain, d_net, 'down')
    tag(d, q.gate, g_net, 'left')


def bjt(d, cls, xy, text, e_net, b_net, c_net):
    q = cls(circle=True).at(xy).theta(0).label(text, loc='right', ofst=(0.25, 0.7))
    r = text.split()[0]; PINS.extend([(r, '1', b_net), (r, '2', e_net), (r, '3', c_net)])
    d += q
    up_is_c = cls is elm.BjtNpn
    tag(d, q.collector, c_net, 'up' if up_is_c else 'down')
    tag(d, q.emitter, e_net, 'down' if up_is_c else 'up')
    tag(d, q.base, b_net, 'left')


# ============================== Лист 1: питание ==============================
with Drawing(file=f'{OUT}/schematic-power.svg', show=False) as d:
    title(d, (0, 2.5), 'Лист 1. Питание: USB-C 5 В → зарядка 18650 (TP4056), солнечная панель → зарядка CN3791,\n'
                       'диодное «ИЛИ» → MT3608 5,1 В', 14)

    title(d, (0, 1.4), 'Вход USB-C (только питание)')
    ic(d, (1.5, -4.5), 'J6 USB-C 6P', [], [('VBUS', 'A9,B9', 'USB_VBUS'), ('CC1', 'A5', 'CC1'),
                                       ('CC2', 'B5', 'CC2'), ('GND', 'A12,B12,S', 'GND')], size=(2.6, None))
    two(d, elm.Resistor, (9, -1.2), False, 'CC1', 'GND', 'R17 5.1k')
    two(d, elm.Resistor, (12, -1.2), False, 'CC2', 'GND', 'R18 5.1k')
    two(d, elm.Fuse, (2, -7.5), True, 'USB_VBUS', 'VBUS', 'F1 PTC 1.5A')
    d += elm.Label().at((1.5, -10.6)).label('VBUS ещё питается от PoE\nчерез D9 (лист 3)', loc='right', color='gray')

    title(d, (17, 1.4), 'Зарядка Li-ion, ток ≈580 мА (R19 = 2 кОм)')
    ic(d, (20, -6), 'U1 TP4056', [('VCC', '4', 'VBUS'), ('CE', '8', 'VBUS'), ('PROG', '2', 'CHG_PROG'),
                                   ('TEMP', '1', 'GND'), ('GND', '3', 'GND'), ('EP', '9', 'GND')],
       [('BAT', '5', 'VBAT'), ('~CHRG', '7', 'CHG_CHRG'), ('~STDBY', '6', 'CHG_STDBY')])
    two(d, elm.Resistor, (31, -1.0), False, 'CHG_PROG', 'GND', 'R19 2k')
    two(d, elm.Capacitor, (34.5, -1.0), False, 'VBUS', 'GND', 'C6 10µ')
    two(d, elm.Capacitor, (38, -1.0), False, 'VBAT', 'GND', 'C7 10µ')
    two(d, elm.Resistor, (31, -6.0), True, 'VBUS', 'LED_R_A', 'R20 1k')
    two(d, elm.LED, (31, -8.2), True, 'LED_R_A', 'CHG_CHRG', 'D1 красный: заряд')
    two(d, elm.Resistor, (31, -10.4), True, 'VBUS', 'LED_G_A', 'R21 1k')
    two(d, elm.LED, (31, -12.6), True, 'LED_G_A', 'CHG_STDBY', 'D2 зелёный: заряжен')

    title(d, (42, 1.4), 'Аккумуляторы (снизу платы, параллельно)')
    for i, bx in enumerate((44, 49)):
        b = elm.BatteryCell().at((bx, -1.2)).down(2.2).label('BT%d 18650\nс платой\nзащиты' % (i + 1), loc='bottom', ofst=0.4)
        d += b
        tag(d, b.start, 'VBAT', 'up'); tag(d, b.end, 'GND', 'down')

    y = -16
    title(d, (0, y + 1.5), 'Диодное «ИЛИ»: при USB нагрузка питается от USB, батарея только заряжается; без USB — переход на батарею без разрыва')
    two(d, elm.Schottky, (1.5, y - 1), True, 'VBUS', 'VSYS', 'D3 SS34')
    two(d, elm.Schottky, (1.5, y - 3.5), True, 'VBAT', 'VSYS', 'D4 SS34')
    two(d, elm.Capacitor, (10, y - 0.6), False, 'VSYS', 'GND', 'C8 22µ')

    title(d, (14, y - 0.2), 'Повышающий преобразователь 5,1 В')
    ic(d, (17, y - 5), 'U2 MT3608', [('IN', '5', 'VSYS'), ('EN', '4', 'VSYS'), ('GND', '2', 'GND')],
       [('SW', '1', 'BOOST_SW'), ('FB', '3', 'BOOST_FB'), ('NC', '6', None)])
    two(d, elm.Inductor2, (27.5, y - 1.2), True, 'VSYS', 'BOOST_SW', 'L1 10µH ≥3A')
    two(d, elm.Schottky, (27.5, y - 3.7), True, 'BOOST_SW', '+5V', 'D5 SS34')
    two(d, elm.Resistor, (35.5, y - 0.6), False, '+5V', 'BOOST_FB', 'R22 75k')
    two(d, elm.Resistor, (39, y - 0.6), False, 'BOOST_FB', 'GND', 'R23 10k')
    two(d, elm.Capacitor, (42.5, y - 0.6), False, '+5V', 'GND', 'C9 C10 22µ')
    two(d, elm.Capacitor, (46.5, y - 0.6), False, '+5V', 'GND', 'C5 470µ')
    d += elm.Label().at((35.5, y - 6)).label('Uвых = 0,6 В × (1 + 75k/10k) = 5,1 В', loc='right')

    y = -25
    title(d, (0, y + 1.5), 'Контроль питания (входы АЦП ESP32)')
    two(d, elm.Resistor, (1.5, y), False, 'VBUS', 'IO36_VBUS_SENSE', 'R9 22k')
    two(d, elm.Resistor, (8, y), False, 'IO36_VBUS_SENSE', 'GND', 'R10 33k')
    two(d, elm.Resistor, (15, y), False, 'VBAT', 'IO39_VBAT_SENSE', 'R11 100k')
    two(d, elm.Resistor, (21.5, y), False, 'IO39_VBAT_SENSE', 'GND', 'R12 100k')
    two(d, elm.Capacitor, (28, y), False, 'IO39_VBAT_SENSE', 'GND', 'C2 100n')
    d += elm.Label().at((33, y - 1.2)).label('GPIO36: есть USB (5 В × 33/55 = 3,0 В)\n'
                                            'GPIO39: половина напряжения батареи', loc='right')

    y = -33
    title(d, (0, y + 1.5), 'Солнечная панель: MPPT-зарядка CN3791 прямо в аккумуляторы, ток 120 мВ / R27 = 2 А. '
                           'Панель «12 В» (Vmp ≈ 18 В, Voc до 24 В); панель «6 В» — замкнуть JP1')
    ic(d, (1.5, y - 4.2), 'J12 SOLAR', [], [('+', '1', 'SOL_IN'), ('-', '2', 'GND')], size=(2.4, None))
    two(d, elm.Schottky, (7.5, y - 1.2), True, 'SOL_IN', 'VSOL', 'D6 SS34')
    two(d, elm.Zener, (7.5, y - 4.2), False, 'VSOL', 'GND', 'D8 SMAJ24A', reverse=True)
    two(d, elm.Capacitor, (11, y - 4.2), False, 'VSOL', 'GND', 'C12 47µ 35В', polar=True)
    two(d, elm.Capacitor, (14.5, y - 4.2), False, 'VSOL', 'GND', 'C13 10µ 50В')
    two(d, elm.Capacitor, (18, y - 4.2), False, 'VSOL', 'GND', 'C14 100n')
    ic(d, (23.5, y - 6.5), 'U3 CN3791', [('VCC', '9', 'VSOL'), ('VG', '1', 'SOL_VG'), ('MPPT', '6', 'SOL_MPPT'),
                                         ('COM', '5', 'SOL_COM'), ('GND', '2', 'GND')],
       [('DRV', '10', 'SOL_DRV'), ('CSP', '8', 'SOL_CSP'), ('BAT', '7', 'VBAT'), ('~CHRG', '3', 'SOL_CHRG'),
        ('~DONE', '4', 'SOL_DONE')])
    pfet(d, (35, y - 2.6), 'Q4 AO3401A', 'VSOL', 'SOL_DRV', 'SOL_SW')
    two(d, elm.Schottky, (40, y - 4.6), False, 'SOL_SW', 'GND', 'D7 SS34', reverse=True)
    two(d, elm.Inductor2, (43, y - 1.2), True, 'SOL_SW', 'SOL_CSP', 'L2 22µH ≥3A')
    two(d, elm.Resistor, (43, y - 3.7), True, 'SOL_CSP', 'VBAT', 'R27 0,06 Ом 1 Вт')
    two(d, elm.Capacitor, (51.5, y - 4.2), False, 'VBAT', 'GND', 'C16 22µ')

    y = -44
    two(d, elm.Capacitor, (1.5, y), False, 'VSOL', 'SOL_VG', 'C15 100n')
    two(d, elm.Resistor, (6, y), False, 'SOL_COM', 'SOL_COMRC', 'R28 120')
    two(d, elm.Capacitor, (10.5, y), False, 'SOL_COMRC', 'GND', 'C17 220n')
    two(d, elm.Resistor, (15.5, y), False, 'VSOL', 'SOL_MPPT', 'R29 150k')
    two(d, elm.Resistor, (20.5, y), False, 'SOL_MPPT', 'GND', 'R30 11k')
    two(d, elm.Resistor, (25.5, y), False, 'SOL_MPPT', 'SOL_JP', 'R31 62k')
    two(d, elm.Switch, (30.5, y), False, 'SOL_JP', 'VSOL', 'JP1 «6 В»')
    d += elm.Label().at((40, y - 1.2)).label('Напряжение панели, которое держит MPPT:\n'
                                            '1,205 В × (1 + R29/R30) ≈ 17,6 В (+0,4 В на D6)\n'
                                            'JP1 замкнут: 1,205 В × (1 + (R29‖R31)/R30) ≈ 6,0 В\n'
                                            '~CHRG → GPIO15, ~DONE → GPIO5 (подтяжка в ESP32)', loc='right')

# ============================== Лист 2: ESP32 и модули ==============================
with Drawing(file=f'{OUT}/schematic-io.svg', show=False) as d:
    title(d, (0, 2.5), 'Лист 2. ESP32 DevKit V1 (30 pin), разъёмы модулей и периферия', 14)
    left = [('EN', '1', 'EN'), ('VP/36', '2', 'IO36_VBUS_SENSE'), ('VN/39', '3', 'IO39_VBAT_SENSE'),
            ('D34', '4', 'MQ_AO_ADC'), ('D35', '5', 'ETH_MISO'), ('D32', '6', 'BTN1'), ('D33', '7', 'BTN2'),
            ('D25', '8', 'BUZ_GPIO'), ('D26', '9', 'MQ_PWR_GPIO'), ('D27', '10', 'LEAK'), ('D14', '11', 'DOOR'),
            ('D12', '12', None), ('D13', '13', 'TFT_CS'), ('GND', '14', 'GND'), ('VIN', '15', '+5V')]
    right = [('D23', '1', 'TFT_MOSI'), ('D22', '2', 'I2C_SCL'), ('TX0', '3', None), ('RX0', '4', None),
             ('D21', '5', 'I2C_SDA'), ('D19', '6', 'ONEWIRE'), ('D18', '7', 'TFT_SCK'), ('D5', '8', 'SOL_DONE'),
             ('TX2/17', '9', 'ETH_CS'), ('RX2/16', '10', 'TFT_DC'), ('D4', '11', 'TFT_BL_GPIO'),
             ('D2', '12', 'LED_GPIO'), ('D15', '13', 'SOL_CHRG'), ('GND', '14', 'GND'), ('3V3', '15', '+3V3')]
    ic(d, (6, -15.5), 'J1 (левый ряд)  ESP32 DevKit  J2 (правый ряд)', left, right, size=(5, None))

    def conn(xy, name, pins):
        return ic(d, xy, name, [], [(p, str(i + 1), n) for i, (p, n) in enumerate(pins)], size=(2.4, None))
    conn((24, -8.5), 'J3 TFT 1.8" ST7735', [('VCC', '+3V3'), ('GND', 'GND'), ('CS', 'TFT_CS'), ('RESET', 'EN'),
                                            ('A0', 'TFT_DC'), ('SDA', 'TFT_MOSI'), ('SCK', 'TFT_SCK'), ('LED', 'TFT_LED')])
    conn((24, -16.5), 'J7 BME/BMP280', [('VCC', '+3V3'), ('GND', 'GND'), ('SCL', 'I2C_SCL'), ('SDA', 'I2C_SDA'),
                                       ('CSB', '+3V3'), ('SDO', 'GND')])
    conn((36, -6.5), 'J4 DS3231 HW-084', [('32K', None), ('SQW', None), ('SCL', 'I2C_SCL'), ('SDA', 'I2C_SDA'),
                                          ('VCC', '+3V3'), ('GND', 'GND')])
    conn((36, -13), 'J5 MQ-2', [('VCC', 'MQ_VCC'), ('GND', 'GND'), ('DO', None), ('AO', 'MQ_AO')])
    conn((36, -18.5), 'J8 SHT40', [('VCC', '+3V3'), ('GND', 'GND'), ('SCL', 'I2C_SCL'), ('SDA', 'I2C_SDA')])
    conn((48, -4.5), 'J11 DHT22', [('DAT', 'ONEWIRE'), ('3V3', '+3V3'), ('GND', 'GND')])
    conn((48, -9.5), 'J9 LEAK', [('SIG', 'LEAK_EXT'), ('GND', 'GND')])
    conn((48, -13.5), 'J10 DOOR', [('SIG', 'DOOR_EXT'), ('GND', 'GND')])

    y = -25
    title(d, (0, y + 1.5), 'Ключ нагревателя MQ-2 (GPIO26 = 1 → нагреватель включён) и делители 5 В → 3 В')
    bjt(d, elm.BjtPnp, (2.5, y - 1.2), 'Q2 BC807', '+5V', 'MQ_PB', 'MQ_VCC')
    bjt(d, elm.BjtNpn, (10, y - 1.2), 'Q3 BC847', 'GND', 'MQ_NB', 'MQ_NC')
    two(d, elm.Resistor, (17, y), False, '+5V', 'MQ_PB', 'R13 10k')
    two(d, elm.Resistor, (21.5, y), False, 'MQ_PB', 'MQ_NC', 'R14 1k')
    two(d, elm.Resistor, (26, y), False, 'MQ_PWR_GPIO', 'MQ_NB', 'R15 4.7k')
    two(d, elm.Resistor, (31.5, y), False, 'MQ_NB', 'GND', 'R16 100k')
    two(d, elm.Resistor, (36, y), False, 'MQ_AO', 'MQ_AO_ADC', 'R5 10k')
    two(d, elm.Resistor, (41, y), False, 'MQ_AO_ADC', 'GND', 'R6 15k')
    two(d, elm.Capacitor, (45.5, y), False, 'MQ_AO_ADC', 'GND', 'C1 100n')
    d += elm.Label().at((50, y - 1.2)).label('DO модуля MQ-2 не подключён:\nGPIO35 занят MISO W5500,\nдым считается по AO', loc='right', color='gray')

    y = -33
    title(d, (0, y + 1.5), 'Зуммер, светодиод статуса, кнопки, подсветка экрана')
    two(d, elm.RBox, (1.5, y), False, '+5V', 'BUZ_N', 'BZ1 зуммер 5В')
    two(d, elm.Diode, (7.5, y), False, '+5V', 'BUZ_N', 'D11 1N4148W', reverse=True)
    bjt(d, elm.BjtNpn, (15, y - 1.2), 'Q1 BC847', 'GND', 'BUZ_B', 'BUZ_N')
    two(d, elm.Resistor, (21.5, y), False, 'BUZ_GPIO', 'BUZ_B', 'R3 1k')
    two(d, elm.Resistor, (26.5, y), False, 'BUZ_B', 'GND', 'R4 100k')
    two(d, elm.Resistor, (31.5, y), False, 'LED_GPIO', 'LED_A', 'R2 330')
    two(d, elm.LED, (36, y), False, 'LED_A', 'GND', 'D10 5мм')
    two(d, elm.Button, (40.5, y), False, 'BTN1', 'GND', 'SW1')
    two(d, elm.Button, (44.5, y), False, 'BTN2', 'GND', 'SW2')
    two(d, elm.Resistor, (48.5, y), False, 'TFT_BL_GPIO', 'TFT_LED', 'R1 22')

    y = -40.5
    title(d, (0, y + 1.5), 'Внешние датчики и развязка питания')
    two(d, elm.Resistor, (1.5, y), False, 'LEAK_EXT', 'LEAK', 'R24 1k')
    two(d, elm.Resistor, (7, y), False, 'DOOR_EXT', 'DOOR', 'R25 1k')
    two(d, elm.Resistor, (12.5, y), False, '+3V3', 'ONEWIRE', 'R26 4.7k')
    two(d, elm.Capacitor, (18, y), False, '+3V3', 'GND', 'C3 10µ')
    two(d, elm.Capacitor, (22.5, y), False, '+3V3', 'GND', 'C11 100n')
    two(d, elm.Capacitor, (27, y), False, '+5V', 'GND', 'C4 22µ')
    d += elm.Label().at((34, y - 1.2)).label('Цепи с одинаковыми именами соединены.  × — вывод не подключён.\n'
                                            'GPIO14/27/32/33: подтяжка к 3,3 В включается в прошивке.\n'
                                            'Сброс дисплея и W5500 — от EN ESP32. SPI общий: SCK 18, MOSI 23, MISO 35.', loc='right')

# ============================== Лист 3: Ethernet и PoE ==============================
with Drawing(file=f'{OUT}/schematic-eth.svg', show=False) as d:
    title(d, (0, 2.5), 'Лист 3. Ethernet: W5500 на общей шине SPI с дисплеем (CS GPIO17, MISO GPIO35, сброс от EN, без INT),\n'
                       'трансформатор Würth 749013011A, RJ45; питание по PoE 802.3af (режимы A и B) → Ag9905LP 5 В → VBUS', 14)
    ic(d, (6, -12.0), 'U4 W5500',
       [('TXN', '1', 'ETH_TXN'), ('TXP', '2', 'ETH_TXP'), ('RXN', '5', 'ETH_RXN'), ('RXP', '6', 'ETH_RXP'),
        ('EXRES1', '10', 'ETH_EXRES'), ('VBG', '18', None), ('TOCAP', '20', 'ETH_TOCAP'), ('1V2O', '22', 'ETH_1V2'),
        ('AVDD', '4,8,11,15,17,21', '3V3A'), ('AGND', '3,9,14,16,19,48', 'GND')],
       [('~SCS', '32', 'ETH_CS'), ('SCLK', '33', 'TFT_SCK'), ('MISO', '34', 'ETH_MISO'), ('MOSI', '35', 'TFT_MOSI'),
        ('~RST', '37', 'EN'), ('~INT', '36', None), ('XI', '30', 'ETH_XI'), ('XO', '31', 'ETH_XO'),
        ('VDD', '28', '3V3E'), ('GND RSVD', '29,23', 'GND'), ('PMODE0-2', '45,44,43', None)], size=(4.4, None))
    ic(d, (26, -8.0), 'TR1 749013011A',
       [('TD+', '1', 'ETH_TXP'), ('C_TD', '2', 'ETH_TCT'), ('TD-', '3', 'ETH_TXN'),
        ('RD+', '6', 'ETH_RDP'), ('C_RD', '7', 'ETH_RCT'), ('RD-', '8', 'ETH_RDN')],
       [('TX+', '16', 'LAN_TX_P'), ('C_TX', '15', 'POE_A1'), ('TX-', '14', 'LAN_TX_N'),
        ('RX+', '11', 'LAN_RX_P'), ('C_RX', '10', 'POE_A2'), ('RX-', '9', 'LAN_RX_N')], size=(4.2, None))
    ic(d, (44, -8.0), 'J13 RJ45',
       [('1 TX+', '1', 'LAN_TX_P'), ('2 TX-', '2', 'LAN_TX_N'), ('3 RX+', '3', 'LAN_RX_P'), ('6 RX-', '6', 'LAN_RX_N'),
        ('4,5', '4,5', 'POE_B1'), ('7,8', '7,8', 'POE_B2')], [], size=(3.0, None))
    d += elm.Label().at((44, -9.8)).label('PMODE не подключены: внутренняя подтяжка,\nавтоматический выбор 10/100, полный/полудуплекс', loc='right', color='gray')

    y = -17.5
    title(d, (0, y + 1.5), 'Аналоговая часть по образцу WIZ850io: TX 49,9 Ом на 3V3A, средняя точка TX через 10 Ом, RX через 6,8 нФ и 49,9 Ом на землю')
    for i, (a, b, t) in enumerate([('ETH_TXP', '3V3A', 'R42 49.9 1%'), ('ETH_TXN', '3V3A', 'R43 49.9 1%'),
                                   ('3V3A', 'ETH_TCT', 'R44 10'), ('ETH_RXP', 'GND', 'R45 49.9 1%'),
                                   ('ETH_RXN', 'GND', 'R46 49.9 1%'), ('ETH_EXRES', 'GND', 'R40 12.4k 1%')]):
        two(d, elm.Resistor, (1.5 + i * 4.6, y), False, a, b, t)
    for i, (a, b, t) in enumerate([('ETH_RDP', 'ETH_RXP', 'C32 6.8n'), ('ETH_RDN', 'ETH_RXN', 'C33 6.8n'),
                                   ('ETH_TCT', 'GND', 'C30 10n'), ('ETH_RCT', 'GND', 'C31 22n'),
                                   ('ETH_TOCAP', 'GND', 'C26 4.7µ'), ('ETH_1V2', 'GND', 'C27 10n')]):
        two(d, elm.Capacitor, (29 + i * 4.6, y), False, a, b, t)

    y = -25.5
    title(d, (0, y + 1.5), 'Кварц 25 МГц и питание W5500: свой стабилизатор 3,3 В от +5V, аналоговое питание через ферритовую бусину')
    ic(d, (1.5, y - 4.0), 'Y1 25MHz', [], [('XI', '1', 'ETH_XI'), ('XO', '3', 'ETH_XO'), ('GND', '2,4', 'GND')], size=(2.6, None))
    two(d, elm.Capacitor, (8.5, y), False, 'ETH_XI', 'GND', 'C28 18p')
    two(d, elm.Capacitor, (12.5, y), False, 'ETH_XO', 'GND', 'C29 18p')
    two(d, elm.Resistor, (16.5, y), False, 'ETH_XI', 'ETH_XO', 'R41 1M')
    ic(d, (21.5, y - 4.0), 'U6 AMS1117-3.3', [('IN', '3', '+5V'), ('GND', '1', 'GND')], [('OUT', '2', '3V3E')], size=(3.0, None))
    two(d, elm.Capacitor, (30.5, y), False, '+5V', 'GND', 'C36 10µ')
    two(d, elm.Capacitor, (34.5, y), False, '3V3E', 'GND', 'C37 22µ')
    two(d, elm.Capacitor, (38.5, y), False, '3V3E', 'GND', 'C21 100n')
    two(d, elm.Capacitor, (42.5, y), False, '3V3E', 'GND', 'C22 1µ')
    two(d, elm.Inductor2, (46.5, y - 0.4), True, '3V3E', '3V3A', 'FB1 120R@100MHz')
    two(d, elm.Capacitor, (46.5, y - 3.2), False, '3V3A', 'GND', 'C20 10µ')
    two(d, elm.Capacitor, (50.5, y - 3.2), False, '3V3A', 'GND', 'C23 C24 C25 100n')

    y = -34.5
    title(d, (0, y + 1.5), 'PoE 802.3af: мосты для режимов A (средние точки трансформатора) и B (свободные пары 4-5, 7-8), TVS, модуль Ag9905LP '
                           '(развязка 1500 В, 5 В)')
    ic(d, (1.5, y - 4.4), 'BR1 MB6S', [('~', '1', 'POE_A1'), ('~ ', '2', 'POE_A2')], [('+', '3', 'POE_VP'), ('-', '4', 'POE_VN')], size=(2.6, None))
    ic(d, (11, y - 4.4), 'BR2 MB6S', [('~', '1', 'POE_B1'), ('~ ', '2', 'POE_B2')], [('+', '3', 'POE_VP'), ('-', '4', 'POE_VN')], size=(2.6, None))
    two(d, elm.Zener, (20, y - 0.6), False, 'POE_VP', 'POE_VN', 'D12 SMAJ58A', reverse=True)
    ic(d, (27.5, y - 4.4), 'U5 Ag9905LP', [('VIN+', '5,6', 'POE_VP'), ('VIN-', '7,8', 'POE_VN')],
       [('+VDC', '1,2', 'POE_5V'), ('ADJ', '4', None), ('-VDC', '3', 'GND')], size=(3.4, None))
    two(d, elm.Capacitor, (38.5, y - 0.6), False, 'POE_5V', 'GND', 'C34 100µ 25В', polar=True)
    two(d, elm.Capacitor, (43, y - 0.6), False, 'POE_5V', 'GND', 'C35 10µ 25В')
    two(d, elm.Schottky, (47, y - 0.6), True, 'POE_5V', 'VBUS', 'D9 SS34')
    d += elm.Label().at((38.5, y - 4.8)).label('POE_* до U5 гальванически отделены от остальной схемы:\n'
                                              'на плате вокруг них нет заливки земли.\n'
                                              'Через D9 PoE питает VBUS, как USB: работает зарядка,\n'
                                              'в HA «Mains Power» = есть.', loc='right')
import json
json.dump(PINS, open(f'{OUT}/schem_pins.json', 'w'))
json.dump(USED, open(f'{OUT}/schem_used.json', 'w'), ensure_ascii=False)
print('ok', len(USED))
