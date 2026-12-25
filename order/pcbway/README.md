# Заказ в PCBWay: плата с монтажом

PCBWay делает плату, сам покупает детали (Turnkey) и паяет **все SMD и выводные детали**, кроме модулей. Вам останется впаять ESP32, дисплей, MQ-2, BME/BMP280, SHT40 и DS3231 на длинных гребёнках и светодиод D10.

> ⚠️ **До заказа измерьте свой ESP32 DevKit:** расстояние между рядами выводов должно быть **25,4 мм**, выводов 30. Модуль впаивается прямо в плату, при другом шаге плата не подойдёт.

## Файлы

| Файл | Куда в форме PCBWay |
|---|---|
| [meteo-board-gerber.zip](meteo-board-gerber.zip) | Gerber (тот же архив, что для JLCPCB) |
| [meteo-board-pcbway-bom.xlsx](meteo-board-pcbway-bom.xlsx) | BOM. На втором листе список деталей, которые ставить не нужно |
| [meteo-board-pcbway-centroid.csv](meteo-board-pcbway-centroid.csv) | Centroid / Pick and place (координаты) |
| [meteo-board-pcbway-bom.csv](meteo-board-pcbway-bom.csv) | То же, что BOM, в CSV, если Excel не примут |

## 1. Плата (PCB Instant Quote)

| Поле | Значение |
|---|---|
| Board type | Single pieces |
| Size | 100 × 176 mm |
| Quantity | 5 |
| Layers | 2 |
| Material | FR-4, TG по умолчанию |
| Thickness | 1.6 mm |
| Min track/spacing | 6/6 mil (на плате 0,2 мм ≈ 8 mil) |
| Min hole size | 0.3 mm |
| Solder mask / Silkscreen | любой цвет / белая |
| Surface finish | HASL lead free или Immersion gold (ENIG) |
| Via process | Tenting vias |
| Finished copper | 1 oz |

Прорези между отсеками нарисованы в контуре, их фрезеруют без отдельного указания.

## 2. Монтаж (Assembly service)

Включите **Assembly service** в той же форме:

| Поле | Значение |
|---|---|
| Service | **Turnkey** (детали покупает PCBWay) |
| Quantity | сколько плат собрать (1–5) |
| Number of unique parts | 64 |
| Number of SMD parts | 99 |
| Number of BGA/QFP parts | 1 (W5500, LQFP-48, шаг 0,5 мм) |
| Number of through-hole parts | 12 |
| Assembly side | SMD только сверху. Держатели 18650 BT1, BT2 (выводные) стоят снизу: если форма спрашивает стороны, выберите Both sides |

Для справки: на плате 297 SMD-площадок и 41 вывод выводных деталей (плюс 4 ножки корпуса USB-C).

После загрузки файлов PCBWay проверит BOM, посчитает цену деталей и может предложить замены: на резисторы и керамические конденсаторы любые аналоги того же номинала, размера и напряжения подходят. Модуль PoE Ag9905LP, гнездо RJ45 54602-908LF и держатели 18650 они купят в DigiKey или Mouser, это уже указано в BOM.

**Вставьте в примечание к заказу** (Remark):

```
PCBA notes:
1. Turnkey. For resistors and ceramic capacitors any brand with the same value, size, tolerance and voltage rating is OK.
2. Do NOT populate: J1, J2, J3, J4, J5, J7, J8, D10, JP1 (leave the solder jumper open). H1-H7 are mounting holes.
3. All SMD parts are on the TOP side. BT1 and BT2 (18650 holders, through-hole) are mounted on the BOTTOM side.
4. Y1 is a 4-pad crystal: pins 1 and 3 are the crystal, pins 2 and 4 are GND. Keep pin 1 as in the centroid file.
5. Mind polarity of diodes, LEDs D1/D2, bridges BR1/BR2, electrolytics C5/C12/C34 and buzzer BZ1 (silkscreen marks).
6. Please send the placement/DFA drawing for confirmation before soldering.
7. No programming or testing needed. Do not install batteries.
```

Координаты в centroid-файле взяты из KiCad как есть, без поправок: инженеры PCBWay сами сверяют повороты с метками на шелкографии и присылают картинку расстановки на подтверждение. На ней посмотрите метку первого вывода у U1–U4, U6, TR1, Q1–Q4 и полярность диодов.

## 3. Что купить отдельно

- Модули: ESP32 DOIT DevKit V1 на 30 выводов, дисплей ST7735 1,8", MQ-2, BME280 (или BMP280), SHT40, DS3231 HW-084 с батарейкой CR2032, датчик DHT22 (AM2302).
- **Гребёнка 2,54 мм с длинными штырьками 19–21 мм**, однорядная: на плату нужно 28 штырьков (1 × 8, 2 × 1 × 6, 2 × 1 × 4). Как ставить модули на высоту 11 мм, написано в [pcb/README.md](../../pcb/README.md).
- Светодиод 5 мм любого цвета (D10): его верх должен быть на уровне крышки, около 19 мм над платой, поэтому он не в заводском монтаже.
- 2 аккумулятора 18650 **с защитой**, одной модели, и солнечная панель по желанию.
- Саморезы M3 × 6 (7 шт., плата), M3 × 12 с потайной головкой (6 шт., крышка), 2 дюбеля с шурупами.

## 4. Корпус

У PCBWay тоже есть 3D-печать. Подойдут те же STL из [jlc3dp/](../jlc3dp/) и тот же совет по материалу: нейлон PA12 (MJF или SLS) или PETG/ASA на FDM, но не смола и не PLA. Подробнее в [order/README.md](../README.md#3-jlc3dp-корпус).

## Что не проверено

Сайт pcbway.com из моей среды закрыт, поэтому поля формы описаны по их обычному порядку заказа, а цены и наличие деталей я посмотреть не смог. Если в форме что-то называется иначе или PCBWay пришлёт вопросы по BOM, пришлите их сюда.
