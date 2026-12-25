// =====================================================================
//  Корпус метеостанции для серверной (настенный)
//  ESP32 DevKit + TFT 1.8" ST7735 + MQ-2 + BME/BMP280 + DS3231 (HW-084)
//
//  Три отсека сверху вниз:
//    верх  — MQ-2 (греется ~ +10 °C, тепло уходит в верхние щели)
//    центр — дисплей, ESP32, DS3231, кнопки
//    низ   — датчик температуры/давления/влажности, забор свежего воздуха снизу
//  Перегородки отсекают тепло ESP32 и MQ-2 от датчика температуры.
//
//  Печать: PETG (лучше) или ABS, 0.2 мм, 3 периметра, 20 % заполнения.
//  Основание печатать задней стенкой на столе, крышку — лицом вниз.
//  Крепление крышки: 4 самореза M3x12 (или винт M3 + термовставка).
//  Крепление на стену: 2 шурупа 4 мм в «замочные» отверстия, шаг 80 мм.
//
//  Экспорт:  openscad -D 'part="base"' -o base.stl meteo_case.scad
//            openscad -D 'part="lid"'  -o lid.stl  meteo_case.scad
// =====================================================================

part = "assembly";   // "base" | "lid" | "assembly"

// ---------- Габариты ----------
W      = 110;   // ширина
H      = 150;   // высота
D      = 42;    // глубина основания (без крышки)
wall   = 2.4;
lid_t  = 2.4;
r      = 5;     // скругление углов
tol    = 0.3;   // зазор посадки крышки

// Границы отсеков (от низа корпуса)
y_sensor_top = 32;    // верх нижнего отсека датчиков
y_mq_bottom  = 112;   // низ верхнего отсека MQ-2

// ---------- Дисплей (альбомная ориентация 160x128) ----------
// Измерьте свой модуль! Значения — для распространённой красной платы 1.8"
tft_pcb_w   = 57.0;  // длинная сторона платы
tft_pcb_h   = 35.0;
tft_win_w   = 36.5;  // окно под активную область (35.0 x 28.0) + запас
tft_win_h   = 29.5;
tft_win_dx  = 4.5;   // смещение окна от центра платы по X (у платы разъём с одного края)
tft_hole_dx = 51.0;  // расстояние между крепёжными отверстиями платы по X
tft_hole_dy = 29.5;  // ... по Y
tft_glass   = 4.0;   // высота от лицевой стороны платы до стекла (стойки)
tft_cy      = 84;    // центр дисплея по высоте корпуса

// ---------- Кнопки (тактовые 12x12 мм или 6x6 с длинным толкателем) ----------
btn_d   = 7.5;
btn_y   = 50;
btn_dx  = 36;        // расстояние между кнопками

// ---------- ESP32 DevKit (стойки на основании) ----------
esp_hole_dx = 47.5;  // 30-pin DevKit V1; для 38-pin ~ 48.3 x 25.4
esp_hole_dy = 23.5;
esp_cy      = 80;
esp_stand_h = 10;  // выводы гребёнки DevKit смотрят вниз — нужен зазор

// ---------- MQ-2 модуль ----------
mq_hole_d   = 2.5;
mq_hole_dx  = 0;     // у большинства плат MQ-2 одно отверстие по центру сбоку —
mq_pcb_w    = 32.5;  // плата крепится стойкой + фиксируется пазами
mq_pcb_h    = 22.5;
mq_cap_d    = 20;    // диаметр сетчатого колпачка сенсора
mq_cy       = 131;

// ---------- Замочные отверстия ----------
key_dx  = 80;
key_y   = 100;
key_head = 8.5;
key_shank = 4.5;

$fn = 48;

// =====================================================================
module rbox(w, h, d, rr) {
    linear_extrude(d)
        offset(r = rr) offset(delta = -rr) square([w, h]);
}

module vent_slots(n, len, slot_w = 2, pitch = 4.5) {
    for (i = [0 : n - 1])
        translate([i * pitch - (n - 1) * pitch / 2, 0, 0])
            hull() {
                translate([0, -len / 2 + slot_w / 2, 0]) cylinder(d = slot_w, h = 50, center = true);
                translate([0,  len / 2 - slot_w / 2, 0]) cylinder(d = slot_w, h = 50, center = true);
            }
}

module standoff(h, od = 6, id = 2.2) {
    difference() {
        cylinder(d = od, h = h);
        translate([0, 0, 1]) cylinder(d = id, h = h);
    }
}

// Усиленная площадка вокруг замочного отверстия (добавляется к основанию)
module keyhole_pad() {
    translate([-8, -7, 0]) cube([16, 23, 6.5]);
}
// Вырез: шляпка шурупа входит в круглое отверстие, затем корпус сдвигается
// вниз и шляпка уходит в закрытый карман над узкой прорезью
module keyhole() {
    translate([0, 0, -1]) cylinder(d = key_head, h = 6);                 // вход шляпки
    translate([0, 0, -1]) hull() {                                        // прорезь под стержень
        cylinder(d = key_shank, h = wall + 1);
        translate([0, 9, 0]) cylinder(d = key_shank, h = wall + 1);
    }
    translate([0, 0, wall]) hull() {                                      // карман под шляпку
        cylinder(d = key_head, h = 2.6);
        translate([0, 9, 0]) cylinder(d = key_head, h = 2.6);
    }
}

// =====================================================================
//  ОСНОВАНИЕ
// =====================================================================
module base() {
    difference() {
        union() {
            difference() {
                rbox(W, H, D, r);
                translate([wall, wall, wall]) rbox(W - 2 * wall, H - 2 * wall, D, r - wall);
            }
            // перегородки между отсеками (с вырезом под провода)
            for (y = [y_sensor_top, y_mq_bottom])
                difference() {
                    translate([wall, y - wall / 2, 0]) cube([W - 2 * wall, wall, D - 1]);
                    translate([W - 22, y - 5, wall]) cube([12, 10, 6]);   // проход для шлейфа
                }
            // бобышки под саморезы крышки
            for (p = boss_pos()) translate([p[0], p[1], 0]) cylinder(d = 8, h = D);
            // стойки ESP32
            for (sx = [-1, 1], sy = [-1, 1])
                translate([W / 2 + sx * esp_hole_dx / 2, esp_cy + sy * esp_hole_dy / 2, wall - 0.01])
                    standoff(esp_stand_h);
            // площадка под DS3231 (HW-084) — на двусторонний скотч, с бортиками
            translate([W / 2 - 21, 40, wall - 0.01]) difference() {
                cube([42, 26, 3]);
                translate([1.5, 1.5, 1]) cube([39, 23, 5]);
            }
            // стойка MQ-2 (сенсор смотрит вперёд, в решётку крышки)
            translate([W / 2 - mq_pcb_w / 2 - 3, mq_cy, wall - 0.01]) standoff(18);
            translate([W / 2 + mq_pcb_w / 2 + 3, mq_cy, wall - 0.01]) standoff(18);
            // стойка под плату датчика BME/BMP280 (подвешен в потоке воздуха)
            translate([W / 2, 16, wall - 0.01]) standoff(22, 6, 2.2);
            // площадки замочных отверстий
            for (sx = [-1, 1]) translate([W / 2 + sx * key_dx / 2, key_y, 0]) keyhole_pad();
            // опорные выступы на задней стенке: зазор 3 мм до стены
            for (p = [[12, 12], [W - 12, 12], [12, H - 12], [W - 12, H - 12]])
                translate([p[0], p[1], -3]) cylinder(d = 8, h = 3.01);
        }
        // отверстия бобышек
        for (p = boss_pos()) translate([p[0], p[1], 6]) cylinder(d = 2.8, h = D);

        // ---- вентиляция нижнего отсека: дно + бока ----
        translate([W / 2, wall / 2, D / 2 + 2]) rotate([90, 0, 0]) rotate([0, 0, 90])
            vent_slots(5, W - 30, 2.2, 5.5);
        for (x = [0, W]) translate([x, y_sensor_top / 2, D / 2 + 3]) rotate([0, 90, 0])
            vent_slots(4, y_sensor_top - 12, 2.2, 6);
        // ---- вентиляция верхнего отсека MQ-2: верх + бока ----
        translate([W / 2, H - wall / 2, D / 2 + 2]) rotate([90, 0, 0]) rotate([0, 0, 90])
            vent_slots(5, W - 30, 2.2, 5.5);
        for (x = [0, W]) translate([x, (y_mq_bottom + H) / 2, D / 2 + 3]) rotate([0, 90, 0])
            vent_slots(4, H - y_mq_bottom - 14, 2.2, 6);
        // ---- задняя стенка нижнего отсека: тоже щели (воздух снизу-сзади) ----
        translate([W / 2, y_sensor_top / 2, 0]) vent_slots(9, 14, 2.2, 6);

        // ---- кабель USB: отверстие в боку центрального отсека + в задней стенке ----
        translate([-1, 45, wall + 8]) rotate([0, 90, 0]) cylinder(d = 9, h = wall + 2);
        translate([W - 18, 52, -5]) hull() {
            cylinder(d = 9, h = 10);
            translate([0, 10, 0]) cylinder(d = 9, h = 10);
        }

        // ---- замочные отверстия ----
        for (sx = [-1, 1]) translate([W / 2 + sx * key_dx / 2, key_y, 0]) keyhole();
    }
}

function boss_pos() = [[wall + 4, wall + 4], [W - wall - 4, wall + 4],
                       [wall + 4, H - wall - 4], [W - wall - 4, H - wall - 4]];

// =====================================================================
//  КРЫШКА (лицевая панель)
// =====================================================================
module lid() {
    difference() {
        union() {
            rbox(W, H, lid_t, r);
            // посадочный бортик внутрь основания
            translate([0, 0, lid_t - 0.01]) difference() {
                translate([wall + tol, wall + tol, 0]) rbox(W - 2 * (wall + tol), H - 2 * (wall + tol), 3, r - wall);
                translate([wall + tol + 1.6, wall + tol + 1.6, -1])
                    rbox(W - 2 * (wall + tol + 1.6), H - 2 * (wall + tol + 1.6), 5, max(0.5, r - wall - 1.6));
                // вырезы бортика под бобышки и перегородки
                for (p = boss_pos()) translate([p[0], p[1], -1]) cylinder(d = 9, h = 6);
                for (y = [y_sensor_top, y_mq_bottom]) translate([0, y - wall / 2 - 0.5, -1]) cube([W, wall + 1, 6]);
            }
            // стойки под плату дисплея (на внутренней стороне)
            for (sx = [-1, 1], sy = [-1, 1])
                translate([W / 2 - tft_win_dx + sx * tft_hole_dx / 2, tft_cy + sy * tft_hole_dy / 2, lid_t - 0.01])
                    standoff(tft_glass, 5, 2.2);
        }
        // окно дисплея с фаской снаружи
        translate([W / 2, tft_cy, -0.01]) hull() {
            translate([0, 0, lid_t]) cube([tft_win_w, tft_win_h, 0.02], center = true);
            cube([tft_win_w + 2 * lid_t, tft_win_h + 2 * lid_t, 0.02], center = true);
        }
        translate([W / 2, tft_cy, 0]) cube([tft_win_w, tft_win_h, 10], center = true);
        // кнопки
        for (sx = [-1, 1]) translate([W / 2 + sx * btn_dx / 2, btn_y, -1]) cylinder(d = btn_d, h = 10);
        // окошко под светодиод статуса (WS2812 / LED 5 мм)
        translate([W / 2, btn_y, -1]) cylinder(d = 5.2, h = 10);
        // решётка перед колпачком MQ-2
        translate([W / 2, mq_cy, 0]) intersection() {
            cylinder(d = mq_cap_d + 6, h = 20, center = true);
            vent_slots(6, mq_cap_d + 6, 2.2, 4.2);
        }
        // щели в отсеке MQ-2 по краям
        for (sx = [-1, 1]) translate([W / 2 + sx * 36, mq_cy, 0]) vent_slots(3, 22, 2.2, 4.5);
        // щели нижнего отсека
        translate([W / 2, y_sensor_top / 2 + 1, 0]) vent_slots(13, 16, 2.2, 6);
        // отверстия под саморезы с потаем
        for (p = boss_pos()) translate([p[0], p[1], -1]) {
            cylinder(d = 3.4, h = 10);
            cylinder(d1 = 7, d2 = 3.4, h = 2.2);
        }
        // надписи-подсказки (гравировка)
        translate([W / 2, 39, -0.01]) linear_extrude(0.6) mirror([1, 0, 0])
            text("SERVER ROOM", size = 5, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

// =====================================================================
if (part == "base") base();
else if (part == "lid") lid();
else {
    color("lightgray") base();
    color("dimgray", 0.9) translate([W, 0, D + lid_t + 8]) rotate([0, 180, 0]) lid();
}
