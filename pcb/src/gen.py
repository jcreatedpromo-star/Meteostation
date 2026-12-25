#!/usr/bin/env python3
"""Генератор платы метеостанции (KiCad 7, pcbnew API).
Координаты в «верхней» системе: x вправо, y вверх, 0..100 x 0..176 мм.
v1.2: модули впаиваются без гнёзд, сверху добавлена полоса 36 мм под Ethernet (W5500) и PoE.
Привязка к листу KiCad та же, что у v1.1 (OY + H = 170), поэтому старая разводка переносится как есть.
"""
import sys, pcbnew

OUT = sys.argv[1]
FPL = '/usr/share/kicad/footprints/'
W, H = 100.0, 176.0
OX, OY = 50.0, -6.0           # смещение в листе KiCad (OY + H = 170, как у v1.1)

def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + H - y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.2)
ds.m_ViasMinSize = pcbnew.FromMM(0.6)
ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
ds.m_CopperEdgeClearance = pcbnew.FromMM(0.4)
ds.m_HoleClearance = pcbnew.FromMM(0.25)
ds.m_HoleToHoleMin = pcbnew.FromMM(0.25)
ds.m_MinClearance = pcbnew.FromMM(0.2)
ns = ds.m_NetSettings
dc = ns.m_DefaultNetClass
dc.SetClearance(pcbnew.FromMM(0.2))
dc.SetTrackWidth(pcbnew.FromMM(0.3))
dc.SetViaDiameter(pcbnew.FromMM(0.7))
dc.SetViaDrill(pcbnew.FromMM(0.35))

nets = {}
def net(name):
    if name is None:
        return None
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

fps = {}
def place(ref, lib, name, x, y, rot=0, back=False, pads=None, value=None):
    fp = pcbnew.FootprintLoad(FPL + lib + '.pretty', name)
    if fp is None:
        raise SystemExit('нет футпринта ' + lib + ':' + name)
    fp.SetReference(ref)
    fp.SetValue(value or name)
    board.Add(fp)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    if back:
        fp.Flip(fp.GetPosition(), False)
    for p in fp.Pads():
        num = p.GetNumber()
        if pads and num in pads and pads[num]:
            p.SetNet(net(pads[num]))
    fps[ref] = fp
    return fp

R0805 = ('Resistor_SMD', 'R_0805_2012Metric')
C0805 = ('Capacitor_SMD', 'C_0805_2012Metric')
C1206 = ('Capacitor_SMD', 'C_1206_3216Metric')
def R(ref, x, y, a, b, val, rot=0):
    place(ref, *R0805, x, y, rot, pads={'1': a, '2': b}, value=val)
def C(ref, x, y, a, b, val, rot=0, big=False):
    place(ref, *(C1206 if big else C0805), x, y, rot, pads={'1': a, '2': b}, value=val)

# ---------------------------------------------------------------- ESP32 DOIT DevKit V1 (30 pin)
# v1.2: GPIO35 = MISO W5500 (вместо DO MQ-2), GPIO17 = CS W5500 (сброс дисплея и W5500 — от EN)
rowA = ['EN', 'IO36_VBUS_SENSE', 'IO39_VBAT_SENSE', 'MQ_AO_ADC', 'ETH_MISO', 'BTN1', 'BTN2',
        'BUZ_GPIO', 'MQ_PWR_GPIO', 'LEAK', 'DOOR', None, 'TFT_CS', 'GND', '+5V']
rowB = ['TFT_MOSI', 'I2C_SCL', None, None, 'I2C_SDA', 'ONEWIRE', 'TFT_SCK', 'SOL_DONE', 'ETH_CS',
        'TFT_DC', 'TFT_BL_GPIO', 'LED_GPIO', 'SOL_CHRG', 'GND', '+3V3']
ESP_X1 = 45.56
place('J1', 'Connector_PinHeader_2.54mm', 'PinHeader_1x15_P2.54mm_Vertical', ESP_X1, 62.0, 270,
      pads={str(i + 1): n for i, n in enumerate(rowA)}, value='ESP32 DevKit L')
place('J2', 'Connector_PinHeader_2.54mm', 'PinHeader_1x15_P2.54mm_Vertical', ESP_X1, 36.6, 270,
      pads={str(i + 1): n for i, n in enumerate(rowB)}, value='ESP32 DevKit R')

# ---------------------------------------------------------------- TFT 1.8" ST7735 (8 pin)
tft = ['+3V3', 'GND', 'TFT_CS', 'EN', 'TFT_DC', 'TFT_MOSI', 'TFT_SCK', 'TFT_LED']
place('J3', 'Connector_PinHeader_2.54mm', 'PinHeader_1x08_P2.54mm_Vertical', 24.0, 92.4, 0,
      pads={str(i + 1): n for i, n in enumerate(tft)}, value='TFT ST7735')
R('R1', 30, 90, 'TFT_BL_GPIO', 'TFT_LED', '22', 90)

# ---------------------------------------------------------------- Кнопки, LED, зуммер
place('SW1', 'Button_Switch_THT', 'SW_PUSH_6mm', 66.0, 44.0, 0, pads={'1': 'BTN1', '2': 'GND'}, value='6x6 h19')
place('SW2', 'Button_Switch_THT', 'SW_PUSH_6mm', 84.0, 44.0, 0, pads={'1': 'BTN2', '2': 'GND'}, value='6x6 h19')
place('D10', 'LED_THT', 'LED_D5.0mm', 77.5, 41.75, 0, pads={'1': 'GND', '2': 'LED_A'}, value='LED 5mm')
R('R2', 78.8, 47, 'LED_GPIO', 'LED_A', '330')
place('BZ1', 'Buzzer_Beeper', 'Buzzer_12x9.5RM7.6', 76.2, 56.0, 0, pads={'1': '+5V', '2': 'BUZ_N'}, value='Buzzer 5V active')
place('Q1', 'Package_TO_SOT_SMD', 'SOT-23', 90, 56, 0, pads={'1': 'BUZ_B', '2': 'GND', '3': 'BUZ_N'}, value='BC847')
R('R3', 94, 60, 'BUZ_GPIO', 'BUZ_B', '1k', 90)
R('R4', 94, 52, 'BUZ_B', 'GND', '100k', 90)
place('D11', 'Diode_SMD', 'D_SOD-123', 90, 62, 0, pads={'1': '+5V', '2': 'BUZ_N'}, value='1N4148W')

# ---------------------------------------------------------------- Делители MQ-2 и датчики питания (под дисплеем)
R('R5', 36, 84, 'MQ_AO', 'MQ_AO_ADC', '10k')
R('R6', 36, 80, 'MQ_AO_ADC', 'GND', '15k')
C('C1', 36, 76, 'MQ_AO_ADC', 'GND', '100n')
R('R9', 50, 84, 'VBUS', 'IO36_VBUS_SENSE', '22k')
R('R10', 50, 80, 'IO36_VBUS_SENSE', 'GND', '33k')
R('R11', 56, 84, 'VBAT', 'IO39_VBAT_SENSE', '100k')
R('R12', 56, 80, 'IO39_VBAT_SENSE', 'GND', '100k')
C('C2', 56, 76, 'IO39_VBAT_SENSE', 'GND', '100n')

# ключ питания нагревателя MQ-2 (PNP high-side + NPN)
place('Q2', 'Package_TO_SOT_SMD', 'SOT-23', 66, 94, 0, pads={'1': 'MQ_PB', '2': '+5V', '3': 'MQ_VCC'}, value='BC807')
place('Q3', 'Package_TO_SOT_SMD', 'SOT-23', 66, 84, 0, pads={'1': 'MQ_NB', '2': 'GND', '3': 'MQ_NC'}, value='BC847')
R('R13', 72, 96, '+5V', 'MQ_PB', '10k', 90)
R('R14', 66, 89, 'MQ_PB', 'MQ_NC', '1k', 90)
R('R15', 72, 84, 'MQ_PWR_GPIO', 'MQ_NB', '4.7k', 90)
R('R16', 72, 78, 'MQ_NB', 'GND', '100k', 90)
C('C3', 46, 98, '+3V3', 'GND', '10u', 0)
C('C4', 60, 98, '+5V', 'GND', '22u', 0, big=True)

# ---------------------------------------------------------------- Аккумулятор 18650 (снизу платы)
place('BT1', 'Battery', 'BatteryHolder_MPD_BH-18650-PC2', 14.0, 70.0, 0, back=True,
      pads={'1': 'VBAT', '2': 'GND'}, value='18650 holder')
# второй 18650 параллельно первому (1S2P): вдвое дольше работа от батареи
place('BT2', 'Battery', 'BatteryHolder_MPD_BH-18650-PC2', 12.0, 91.5, 0, back=True,
      pads={'1': 'VBAT', '2': 'GND'}, value='18650 holder')

# ---------------------------------------------------------------- DS3231 HW-084 (снизу платы)
rtc = [None, None, 'I2C_SCL', 'I2C_SDA', '+3V3', 'GND']
place('J4', 'Connector_PinHeader_2.54mm', 'PinHeader_1x06_P2.54mm_Vertical', 62.5, 40.0, 0, back=True,
      pads={str(i + 1): n for i, n in enumerate(rtc)}, value='DS3231 HW-084')

# ---------------------------------------------------------------- Верхний отсек: MQ-2 + питание
mq = ['MQ_VCC', 'GND', None, 'MQ_AO']   # DO не нужен: порог считается по AO
place('J5', 'Connector_PinHeader_2.54mm', 'PinHeader_1x04_P2.54mm_Vertical', 10.0, 128.0, 0,
      pads={str(i + 1): n for i, n in enumerate(mq)}, value='MQ-2')
place('C5', 'Capacitor_THT', 'CP_Radial_D8.0mm_P3.50mm', 47.0, 115.0, 0, pads={'1': '+5V', '2': 'GND'}, value='470u 10V')

# USB-C (только питание) на верхнем краю
place('J6', 'Connector_USB', 'USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal', 60.0, H - 2.825, 180,
      pads={'A9': 'USB_VBUS', 'B9': 'USB_VBUS', 'A12': 'GND', 'B12': 'GND', 'A5': 'CC1', 'B5': 'CC2', 'S1': 'GND'},
      value='USB-C 6P')
R('R17', 53, 131, 'CC1', 'GND', '5.1k', 90)
R('R18', 67, 131, 'CC2', 'GND', '5.1k', 90)
place('F1', 'Fuse', 'Fuse_1206_3216Metric', 60, 127, 0, pads={'1': 'USB_VBUS', '2': 'VBUS'}, value='PTC 1.5A')

# TP4056 зарядка
place('U1', 'Package_SO', 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm', 60, 119, 0,
      pads={'1': 'GND', '2': 'CHG_PROG', '3': 'GND', '4': 'VBUS', '5': 'VBAT', '6': 'CHG_STDBY',
            '7': 'CHG_CHRG', '8': 'VBUS', '9': 'GND'}, value='TP4056')
R('R19', 54, 114, 'CHG_PROG', 'GND', '2k', 90)
C('C6', 54, 121, 'VBUS', 'GND', '10u', 90)
C('C7', 62, 112, 'VBAT', 'GND', '10u', 0)
place('D1', 'LED_SMD', 'LED_0805_2012Metric', 46, 127, 0, pads={'1': 'CHG_CHRG', '2': 'LED_R_A'}, value='LED red')
place('D2', 'LED_SMD', 'LED_0805_2012Metric', 46, 131, 0, pads={'1': 'CHG_STDBY', '2': 'LED_G_A'}, value='LED green')
R('R20', 41, 127, 'VBUS', 'LED_R_A', '1k')
R('R21', 41, 131, 'VBUS', 'LED_G_A', '1k')

# Диодное «ИЛИ»: USB или аккумулятор -> VSYS
place('D3', 'Diode_SMD', 'D_SMA', 69, 121, 90, pads={'1': 'VSYS', '2': 'VBUS'}, value='SS34')
place('D4', 'Diode_SMD', 'D_SMA', 69, 112.5, 90, pads={'1': 'VSYS', '2': 'VBAT'}, value='SS34')
C('C8', 73, 122, 'VSYS', 'GND', '22u', 90, big=True)

# MT3608 повышающий 5.1 В
place('U2', 'Package_TO_SOT_SMD', 'SOT-23-6', 78, 118, 0,
      pads={'1': 'BOOST_SW', '2': 'GND', '3': 'BOOST_FB', '4': 'VSYS', '5': 'VSYS'}, value='MT3608')
place('L1', 'Inductor_SMD', 'L_7.3x7.3_H4.5', 86, 127, 0, pads={'1': 'VSYS', '2': 'BOOST_SW'}, value='10uH 3A')
place('D5', 'Diode_SMD', 'D_SMA', 92, 117, 90, pads={'1': '+5V', '2': 'BOOST_SW'}, value='SS34')
R('R22', 84, 116, '+5V', 'BOOST_FB', '75k', 90)
R('R23', 79, 112.5, 'BOOST_FB', 'GND', '10k', 0)
C('C9', 85, 110.5, '+5V', 'GND', '22u', 0, big=True)
C('C10', 91, 110.5, '+5V', 'GND', '22u', 0, big=True)

TB2 = ('TerminalBlock_Phoenix', 'TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal')
TB3 = ('TerminalBlock_Phoenix', 'TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal')

# ---------------------------------------------------------------- Солнечная панель: MPPT-зарядка CN3791 -> аккумуляторы
# Клеммы на верхнем крае справа от USB-C, сам заряд — под модулем MQ-2 (детали ниже 6 мм).
# Панель «12 В» (Vmp 17-18 В, Voc до 24 В); JP1 замкнуть для панели «6 В». Ток заряда 120 мВ / R27 = 2 А.
# CHRG -> GPIO15, DONE -> GPIO5 (открытый сток, подтяжка внутри ESP32).
place('J12', *TB2, 78.0, H - 6.5, 180, pads={'1': 'SOL_IN', '2': 'GND'}, value='SOLAR')
place('D6', 'Diode_SMD', 'D_SMA', 34.0, 133.0, 0, pads={'1': 'VSOL', '2': 'SOL_IN'}, value='SS34')
place('D8', 'Diode_SMD', 'D_SMA', 34.0, 129.2, 0, pads={'1': 'VSOL', '2': 'GND'}, value='SMAJ24A')
place('C12', 'Capacitor_SMD', 'CP_Elec_6.3x7.7', 22.5, 131.0, 0, pads={'1': 'VSOL', '2': 'GND'}, value='47u 35V')
C('C13', 15.0, 128.6, 'VSOL', 'GND', '10u 50V', 0, big=True)
C('C14', 15.0, 131.6, 'VSOL', 'GND', '100n 50V')
place('Q4', 'Package_TO_SOT_SMD', 'SOT-23', 17.0, 124.3, 0, pads={'1': 'SOL_DRV', '2': 'VSOL', '3': 'SOL_SW'}, value='AO3401A')
place('D7', 'Diode_SMD', 'D_SMA', 22.5, 124.3, 0, pads={'1': 'SOL_SW', '2': 'GND'}, value='SS34')
place('L2', 'Inductor_SMD', 'L_12x12mm_H6mm', 19.5, 114.6, 270, pads={'1': 'SOL_SW', '2': 'SOL_CSP'}, value='22uH 3A')
place('U3', 'Package_SO', 'SSOP-10_3.9x4.9mm_P1.00mm', 32.5, 119.5, 180,
      pads={'1': 'SOL_VG', '2': 'GND', '3': 'SOL_CHRG', '4': 'SOL_DONE', '5': 'SOL_COM',
            '6': 'SOL_MPPT', '7': 'VBAT', '8': 'SOL_CSP', '9': 'VSOL', '10': 'SOL_DRV'}, value='CN3791')
C('C15', 32.5, 115.2, 'VSOL', 'SOL_VG', '100n 50V')
place('R27', 'Resistor_SMD', 'R_2512_6332Metric', 28.4, 111.8, 90, pads={'1': 'SOL_CSP', '2': 'VBAT'}, value='0.06 1W')
C('C16', 33.0, 110.0, 'VBAT', 'GND', '22u', 0, big=True)
R('R28', 38.0, 118.0, 'SOL_COM', 'SOL_COMRC', '120', 90)
C('C17', 38.0, 114.2, 'SOL_COMRC', 'GND', '220n', 90)
R('R29', 29.0, 124.8, 'VSOL', 'SOL_MPPT', '150k')
R('R30', 32.6, 124.8, 'SOL_MPPT', 'GND', '11k')
R('R31', 36.2, 124.8, 'SOL_MPPT', 'SOL_JP', '62k')
place('JP1', 'Jumper', 'SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm', 38.4, 122.0, 90,
      pads={'1': 'SOL_JP', '2': 'VSOL'}, value='6V panel')


# ---------------------------------------------------------------- v1.2: Ethernet W5500 + PoE (верхняя полоса, y 140..172)
# RJ45 смотрит вверх, рядом с USB-C. Трансформатор Würth 749013011A (центральные отводы для PoE),
# W5500 на общей шине SPI с дисплеем (SCK 18, MOSI 23, MISO 35, CS 17), сброс от EN, без INT (опрос).
# PoE: два моста (режимы A и B) -> модуль Ag9905LP (развязка 1500 В, 5 В) -> диод в VBUS, как USB.
place('J13', 'Connector_RJ', 'RJ45_Amphenol_54602-x08_Horizontal', 17.0, 162.33, 180,
      pads={'1': 'LAN_TX_P', '2': 'LAN_TX_N', '3': 'LAN_RX_P', '4': 'POE_B1', '5': 'POE_B1',
            '6': 'LAN_RX_N', '7': 'POE_B2', '8': 'POE_B2'}, value='RJ45 8P8C')
place('TR1', 'Transformer_SMD', 'Transformer_Ethernet_Wuerth_749013011A', 28.0, 165.0, 180,
      pads={'1': 'ETH_TXP', '2': 'ETH_TCT', '3': 'ETH_TXN', '6': 'ETH_RDP', '7': 'ETH_RCT', '8': 'ETH_RDN',
            '9': 'LAN_RX_N', '10': 'POE_A2', '11': 'LAN_RX_P', '14': 'LAN_TX_N', '15': 'POE_A1', '16': 'LAN_TX_P'},
      value='749013011A')
w5500 = {1: 'ETH_TXN', 2: 'ETH_TXP', 3: 'GND', 4: '3V3A', 5: 'ETH_RXN', 6: 'ETH_RXP', 8: '3V3A', 9: 'GND',
         10: 'ETH_EXRES', 11: '3V3A', 14: 'GND', 15: '3V3A', 16: 'GND', 17: '3V3A', 19: 'GND',
         20: 'ETH_TOCAP', 21: '3V3A', 22: 'ETH_1V2', 23: 'GND', 28: '3V3E', 29: 'GND', 30: 'ETH_XI', 31: 'ETH_XO',
         32: 'ETH_CS', 33: 'TFT_SCK', 34: 'ETH_MISO', 35: 'TFT_MOSI', 37: 'EN', 48: 'GND'}
place('U4', 'Package_QFP', 'LQFP-48_7x7mm_P0.5mm', 46.5, 165.0, 0,
      pads={str(k): v for k, v in w5500.items()}, value='W5500')
place('Y1', 'Crystal', 'Crystal_SMD_3225-4Pin_3.2x2.5mm', 56.2, 162.0, 90,
      pads={'1': 'ETH_XI', '2': 'GND', '3': 'ETH_XO', '4': 'GND'}, value='25MHz 18pF')
C('C28', 59.6, 160.4, 'ETH_XI', 'GND', '18p', 90)
C('C29', 59.6, 164.2, 'ETH_XO', 'GND', '18p', 90)
R('R41', 56.2, 157.4, 'ETH_XI', 'ETH_XO', '1M', 0)
# аналоговая часть по образцу WIZ850io: TX 49,9 Ом на 3V3A, TCT через 10 Ом, RX через 6,8 нФ и 49,9 Ом на землю
R('R42', 37.4, 173.6, 'ETH_TXP', '3V3A', '49.9 1%', 0)
R('R43', 41.6, 173.6, 'ETH_TXN', '3V3A', '49.9 1%', 0)
C('C32', 36.6, 167.0, 'ETH_RDP', 'ETH_RXP', '6.8n', 90)
C('C33', 36.6, 162.6, 'ETH_RDN', 'ETH_RXN', '6.8n', 90)
R('R45', 38.8, 167.0, 'ETH_RXP', 'GND', '49.9 1%', 90)
R('R46', 38.8, 162.6, 'ETH_RXN', 'GND', '49.9 1%', 90)
R('R44', 34.6, 160.0, '3V3A', 'ETH_TCT', '10', 90)
C('C30', 36.6, 157.2, 'ETH_TCT', 'GND', '10n', 0)
C('C31', 27.0, 173.6, 'ETH_RCT', 'GND', '22n', 0)
R('R40', 39.8, 157.4, 'ETH_EXRES', 'GND', '12.4k 1%', 90)
C('C23', 41.0, 171.4, '3V3A', 'GND', '100n', 0)
C('C24', 42.4, 157.4, '3V3A', 'GND', '100n', 90)
C('C26', 45.0, 157.4, 'ETH_TOCAP', 'GND', '4.7u', 90)
C('C27', 47.6, 157.4, 'ETH_1V2', 'GND', '10n', 90)
C('C25', 50.2, 157.4, '3V3A', 'GND', '100n', 90)
C('C21', 54.6, 165.9, '3V3E', 'GND', '100n', 90)   # отодвинут: между ним и U4 выходят CS и SCK
C('C22', 52.9, 160.6, '3V3E', 'GND', '1u', 90)
C('C20', 46.0, 152.4, '3V3A', 'GND', '10u', 0, big=True)
place('FB1', 'Inductor_SMD', 'L_0805_2012Metric', 51.6, 152.4, 0, pads={'1': '3V3E', '2': '3V3A'}, value='120R@100MHz')
# отдельный стабилизатор 3,3 В для W5500 (130 мА) от +5V
place('U6', 'Package_TO_SOT_SMD', 'SOT-223-3_TabPin2', 64.0, 148.0, 0,
      pads={'1': 'GND', '2': '3V3E', '3': '+5V'}, value='AMS1117-3.3')
C('C36', 71.0, 144.6, '+5V', 'GND', '10u', 90, big=True)
C('C37', 57.0, 148.6, '3V3E', 'GND', '22u', 90, big=True)
# PoE: мосты, защита, модуль
place('BR1', 'Package_TO_SOT_SMD', 'TO-269AA', 31.0, 152.4, 90,
      pads={'1': 'POE_A1', '2': 'POE_A2', '3': 'POE_VP', '4': 'POE_VN'}, value='MB6S')
place('BR2', 'Package_TO_SOT_SMD', 'TO-269AA', 31.0, 144.6, 90,
      pads={'1': 'POE_B1', '2': 'POE_B2', '3': 'POE_VP', '4': 'POE_VN'}, value='MB6S')
place('D12', 'Diode_SMD', 'D_SMA', 37.4, 146.0, 90, pads={'1': 'POE_VP', '2': 'POE_VN'}, value='SMAJ58A')
place('U5', 'Converter_DCDC', 'Converter_DCDC_Silvertel_Ag99xxLP_THT', 5.8, 142.6, 90,
      pads={'1': 'POE_5V', '2': 'POE_5V', '3': 'GND', '5': 'POE_VP', '6': 'POE_VP', '7': 'POE_VN', '8': 'POE_VN'},
      value='Ag9905LP')
place('C34', 'Capacitor_SMD', 'CP_Elec_6.3x7.7', 12.4, 136.6, 0, pads={'1': 'POE_5V', '2': 'GND'}, value='100u 25V')
C('C35', 19.4, 137.2, 'POE_5V', 'GND', '10u 25V', 0, big=True)
place('D9', 'Diode_SMD', 'D_SMA', 26.5, 137.2, 180, pads={'1': 'VBUS', '2': 'POE_5V'}, value='SS34')

# ---------------------------------------------------------------- Нижний отсек: датчики и клеммы
bme = ['+3V3', 'GND', 'I2C_SCL', 'I2C_SDA', '+3V3', 'GND']
place('J7', 'Connector_PinHeader_2.54mm', 'PinHeader_1x06_P2.54mm_Vertical', 33.0, 18.0, 90,
      pads={str(i + 1): n for i, n in enumerate(bme)}, value='BME/BMP280')
sht = ['+3V3', 'GND', 'I2C_SCL', 'I2C_SDA']
place('J8', 'Connector_PinHeader_2.54mm', 'PinHeader_1x04_P2.54mm_Vertical', 55.0, 18.0, 90,
      pads={str(i + 1): n for i, n in enumerate(sht)}, value='SHT40')
place('J9', *TB2, 12.0, 7.0, 0, pads={'1': 'LEAK_EXT', '2': 'GND'}, value='LEAK')
place('J10', *TB2, 26.0, 7.0, 0, pads={'1': 'DOOR_EXT', '2': 'GND'}, value='DOOR')
# клеммы DHT22 в порядке выводов красного модуля AM2302: DAT, VCC (3.3 В), GND
place('J11', *TB3, 74.0, 7.0, 0, pads={'1': 'ONEWIRE', '2': '+3V3', '3': 'GND'}, value='DHT22')
R('R24', 40, 8, 'LEAK_EXT', 'LEAK', '1k', 90)
R('R25', 44, 8, 'DOOR_EXT', 'DOOR', '1k', 90)
R('R26', 70, 16, '+3V3', 'ONEWIRE', '4.7k', 0)
C('C11', 48, 22, '+3V3', 'GND', '100n', 0)

# ---------------------------------------------------------------- Крепёжные отверстия
for i, (x, y) in enumerate([(4, 4), (96, 4), (4, 136), (96, 136), (4, 67), (96, 67), (96, 172)]):
    place('H%d' % (i + 1), 'MountingHole', 'MountingHole_3.2mm_M3_Pad', x, y, pads={'1': 'GND'}, value='M3')

# ---------------------------------------------------------------- Контур и прорези
def edge_line(a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    board.Add(s)
def edge_arc(c, start, angle):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    s.SetCenter(P(*c)); s.SetStart(P(*start))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
    board.Add(s)
def rrect(x0, y0, x1, y1, r):
    edge_line((x0 + r, y0), (x1 - r, y0)); edge_line((x1, y0 + r), (x1, y1 - r))
    edge_line((x1 - r, y1), (x0 + r, y1)); edge_line((x0, y1 - r), (x0, y0 + r))
    # углы (в координатах KiCad ось Y вниз, дуги против часовой = отрицательный угол)
    edge_arc((x1 - r, y0 + r), (x1 - r, y0), -90)
    edge_arc((x1 - r, y1 - r), (x1, y1 - r), -90)
    edge_arc((x0 + r, y1 - r), (x0 + r, y1), -90)
    edge_arc((x0 + r, y0 + r), (x0, y0 + r), -90)
rrect(0, 0, W, H, 3)
SLOTS = [(3, 27.0, 38, 29.5), (62, 27.0, 97, 29.5), (3, 104.5, 40, 107.0), (58, 104.5, 97, 107.0)]
for s in SLOTS:
    rrect(s[0], s[1], s[2], s[3], 1.2)

# Запрет меди под антенной ESP32
def keepout(x0, y0, x1, y1):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for (x, y) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(P(x, y))
    board.Add(z)
keepout(48.0, 33.0, 59.0, 65.0)
# Полосы запрета трасс у края платы и вокруг прорезей (зазор до края >= 0.6 мм)
E = 0.7
for (x0, y0, x1, y1) in [(0, 0, W, E), (0, H - E, W, H), (0, 0, E, H), (W - E, 0, W, H)]:
    keepout(x0, y0, x1, y1)
for s_ in SLOTS:
    keepout(s_[0] - E, s_[1] - E, s_[2] + E, s_[3] + E)

pcbnew.SaveBoard(OUT, board)
print('footprints', len(fps), 'nets', len(nets))
