// =====================================================================
//  Корпус v2.1 под плату meteo-board v1.2 (100 x 176 мм) с двумя аккумуляторами 18650
//
//  Плата крепится на 6 стоек (саморезы M3x6). Под платой — два держателя
//  18650 и модуль DS3231, над платой — ESP32, дисплей, MQ-2, датчики.
//  Перегородки проходят сквозь прорези платы и делят корпус на три отсека:
//    верх  — MQ-2 + зарядка USB и солнечной панели, преобразователь, Ethernet W5500 и PoE
//            (тепло уходит вверх, купол с решёткой); в стенке над платой слева направо:
//            RJ45 (LAN + PoE), USB-C, клеммы панели
//    карман — над платой, открыт к стене: вилки LAN и USB и провода панели прячутся
//            за корпусом, кабель ложится на стену и уходит вверх или вбок
//    центр — ESP32, дисплей, кнопки; под платой — аккумуляторы
//    низ   — датчики температуры/давления, клеммы протечки/двери/DHT22
//  Лицевая крышка добирает перегородки в местах «мостиков» платы.
//
//  Печать: PETG/ASA, 0.2 мм, 3 периметра, 20 %. Основание — задней стенкой
//  на столе, крышка — лицом на столе, купол MQ-2 — отдельно, решёткой вниз.
//
//  Экспорт:  openscad -D 'part="base"' -o meteo_case_v2_base.stl meteo_case_v2.scad
//            openscad -D 'part="lid"'  -o meteo_case_v2_lid.stl  meteo_case_v2.scad
//            openscad -D 'part="dome"' -o meteo_case_v2_dome.stl meteo_case_v2.scad
// =====================================================================

part = "assembly";   // "base" | "lid" | "dome" | "assembly"
explode = 0;         // раздвинуть детали на рендере

// ---------- Плата ----------
pcb_w = 100; pcb_h = 176; pcb_t = 1.6;
pcb_holes = [[4, 4], [96, 4], [4, 136], [96, 136], [4, 67], [96, 67], [96, 172]];
slot_lo = 28.25;   // центр нижней прорези платы (y)
slot_hi = 105.75;  // центр верхней прорези
// где у платы есть материал на линии прорезей (края и мостик)
bridge_lo = [[-1, 3.6], [37.4, 62.6], [96.4, 101]];
bridge_hi = [[-1, 3.6], [39.4, 58.6], [96.4, 101]];

// ---------- Корпус ----------
wall  = 2.4;
side  = 7;       // поле слева/справа от платы (там бобышки крышки)
gap   = 1;       // зазор платы сверху/снизу
lid_t = 2.4;
r     = 5;
z_pcb = wall + 24;              // низ платы: 24 мм под аккумулятор
z_top = z_pcb + pcb_t + 16.5;   // внутренняя сторона крышки (дисплей ~16 мм над платой)
W = pcb_w + 2 * side + 2 * wall;
H0 = pcb_h + 2 * gap + 2 * wall;   // отсеки с платой; стенка над платой стоит на H0
bay = 52;                          // карман для кабелей над платой (вилка RJ45 + изгиб кабеля R ~16 мм)
H = H0 + bay;
D = z_top;

// плата -> координаты корпуса
function X(x) = wall + side + x;
function Y(y) = wall + gap + y;
Z_FRONT = z_pcb + pcb_t;        // лицевая сторона платы

// ---------- Элементы на плате (координаты платы) ----------
tft_win_c = [45, 83.5];  // центр окна дисплея (зависит от модуля — проверьте!)
tft_win   = [36.5, 29.5];
btn1 = [69.25, 41.75]; btn2 = [87.25, 41.75]; led = [78.77, 41.75];
chg_leds = [[46, 127], [46, 131]];
mq_c = [25, 124];        // центр колпачка MQ-2 (модуль лежит плашмя на гнезде J5)
mq_dome_d = 30; mq_dome_h = 12;
usb_c = [60, 0];         // USB-C на верхнем крае платы (x)
solar_tb = [69.5, 81.5];  // окно под клеммы солнечной панели J12 на верхнем крае (x от..до)
rj45 = [4.0, 21.0];       // окно под RJ45 J13 на верхнем крае (x от..до), гнездо высотой до 14 мм
esp_usb_y = 49.3;        // разъём USB у ESP32 DevKit (левый край); модуль впаян без гнезда, ~5 мм над платой
tb = [[9, 34.5], [71, 87]];  // окна под клеммы на нижнем крае (x от..до)

$fn = 40;

// =====================================================================
module rbox(w, h, d, rr) {
    linear_extrude(d) offset(r = rr) offset(delta = -rr) square([w, h]);
}
module slots_x(n, len, pitch = 5, w = 2.2) {      // щели вдоль Y, ряд по X
    for (i = [0 : n - 1]) translate([i * pitch - (n - 1) * pitch / 2, 0, 0])
        hull() { translate([0, -len / 2 + w / 2]) circle(d = w); translate([0, len / 2 - w / 2]) circle(d = w); }
}
module keyhole() {
    translate([0, 0, -1]) cylinder(d = 8.5, h = 6);
    translate([0, 0, -1]) hull() { cylinder(d = 4.5, h = wall + 1); translate([0, 9, 0]) cylinder(d = 4.5, h = wall + 1); }
    translate([0, 0, wall]) hull() { cylinder(d = 8.5, h = 2.6); translate([0, 9, 0]) cylinder(d = 8.5, h = 2.6); }
}
lid_boss = [[wall + 3.5, wall + 8], [W - wall - 3.5, wall + 8],
            [wall + 3.5, H0 - wall - 8], [W - wall - 3.5, H0 - wall - 8],
            [wall + 3.5, H - wall - 8], [W - wall - 3.5, H - wall - 8]];
// карман: окно в задней стенке и выходы кабеля к стене (вверх и в стороны)
bay_x = [wall + 8, W - wall - 8];            // окно в задней стенке по X
bay_y = [H0 + 3, H - wall - 4];              // ... и по Y
cable_z = 9;                                 // высота выходов кабеля над задней стенкой
// замочные отверстия в верхнем отсеке: под центром платы стоят два 18650
key_pos = [[X(10), Y(120)], [X(90), Y(120)]];

// перегородка: полная стена минус выемки под материал платы (плата вставляется спереди)
module partition(yc, bridges) {
    difference() {
        translate([wall, Y(yc) - 0.7, 0]) cube([W - 2 * wall, 1.4, D]);
        for (b = bridges) translate([X(b[0]), Y(yc) - 2, z_pcb - 0.4]) cube([b[1] - b[0], 4, D]);
        // проход проводов в нижней части (под платой) не нужен — всё на плате
    }
}

// =====================================================================
module base() {
    difference() {
        union() {
            difference() {
                rbox(W, H, D, r);
                translate([wall, wall, wall]) rbox(W - 2 * wall, H - 2 * wall, D, r - wall);
            }
            partition(slot_lo, bridge_lo);
            partition(slot_hi, bridge_hi);
            // стенка между платой и карманом (в ней окна разъёмов и вентиляция)
            translate([wall, H0 - wall, 0]) cube([W - 2 * wall, wall, D]);
            // стойки платы
            for (p = pcb_holes) translate([X(p[0]), Y(p[1]), 0]) cylinder(d = 7, h = z_pcb);
            // бобышки крышки
            for (p = lid_boss) translate([p[0], p[1], 0]) cylinder(d = 6.5, h = D);
            // площадки замочных отверстий
            for (p = key_pos) translate([p[0] - 8, p[1] - 7, 0]) cube([16, 23, 6.5]);
            // выступы на задней стенке (зазор 3 мм до стены)
            for (p = [[12, 12], [W - 12, 12], [6, H - 12], [W - 6, H - 12]])
                translate([p[0], p[1], -3]) cylinder(d = 8, h = 3.01);
        }
        for (p = pcb_holes) translate([X(p[0]), Y(p[1]), 4]) cylinder(d = 2.6, h = z_pcb);
        for (p = lid_boss) translate([p[0], p[1], 6]) cylinder(d = 2.6, h = D);
        for (p = key_pos) translate([p[0], p[1], 0]) keyhole();

        // ---- USB-C (питание) в верхней стенке ----
        translate([X(usb_c[0]), H0 - wall / 2, Z_FRONT + 1.6]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) offset(r = 1.5) square([10, 4.5], center = true);
        // ---- USB ESP32 (прошивка) в левой стенке ----
        translate([wall / 2, Y(esp_usb_y), Z_FRONT + 5]) rotate([0, 90, 0])
            linear_extrude(wall + 2, center = true) offset(r = 1.5) square([8, 11], center = true);
        // ---- клеммы солнечной панели (J12) в верхней стенке ----
        translate([X(solar_tb[0]), H0 - wall - 1, Z_FRONT]) cube([solar_tb[1] - solar_tb[0], wall + 2, 11]);
        // ---- RJ45 (Ethernet + PoE) в верхней стенке слева ----
        translate([X(rj45[0]), H0 - wall - 1, Z_FRONT - 0.5]) cube([rj45[1] - rj45[0], wall + 2, 14.5]);
        // ---- карман для кабелей: окно к стене, выходы кабеля вверх и в стороны ----
        translate([bay_x[0], bay_y[0], -1]) cube([bay_x[1] - bay_x[0], bay_y[1] - bay_y[0], wall + 2]);
        translate([bay_x[0], H - wall - 5, -1]) cube([bay_x[1] - bay_x[0], wall + 6, cable_z + 1]);
        for (x = [-1, W - bay_x[0]]) translate([x, H0 + 6, -1]) cube([bay_x[0] + 1, H - H0 - wall - 22, cable_z + 1]);
        // ---- окна под клеммы и кабели снизу ----
        for (t = tb) translate([X(t[0]), -1, Z_FRONT]) cube([t[1] - t[0], wall + 2, 11]);

        // ---- вентиляция нижнего отсека: дно (под и над платой) + бока ----
        for (zc = [z_pcb / 2 + 1]) translate([W / 2, wall / 2, zc]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) rotate(90) slots_x(3, W - 30, 5);
        for (x = [0, W]) translate([x, Y(slot_lo / 2), D / 2]) rotate([0, 90, 0])
            linear_extrude(wall * 3, center = true) slots_x(6, Y(slot_lo) - 10, 5);
        // ---- вентиляция верхнего отсека: верх + бока ----
        translate([W / 2 + 25, H0 - wall / 2, z_pcb / 2 + 1]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) rotate(90) slots_x(2, 36, 5);
        // над платой справа щели обходят окно клемм солнечной панели
        for (xc = [[62, 10], [88.5, 11]]) translate([X(xc[0]), H0 - wall / 2, (Z_FRONT + D) / 2 + 3]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) rotate(90) slots_x(2, xc[1], 5);
        translate([W / 2 - 32, H0 - wall / 2, z_pcb / 2 + 1]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) rotate(90) slots_x(2, 30, 5);
        // над платой слева теперь окно RJ45, щели — между ним и USB-C
        translate([X(36), H0 - wall / 2, (Z_FRONT + D) / 2 + 3]) rotate([90, 0, 0])
            linear_extrude(wall + 2, center = true) rotate(90) slots_x(2, 22, 5);
        for (x = [0, W]) translate([x, Y((slot_hi + pcb_h) / 2), D / 2]) rotate([0, 90, 0])
            linear_extrude(wall * 3, center = true) slots_x(6, pcb_h - slot_hi - 12, 5);
        // ---- немного вентиляции центра (тепло ESP32), только над платой ----
        for (x = [0, W]) translate([x, Y(85), (Z_FRONT + D) / 2]) rotate([0, 90, 0])
            linear_extrude(wall * 3, center = true) rotate(90) slots_x(5, 9, 5);
    }
}

// =====================================================================
module lid() { translate([W, 0, 0]) mirror([1, 0, 0]) lid_body(); }

// крышка в «монтажных» координатах (x как у основания), z = 0 — наружная сторона
module lid_body() {
    difference() {
        union() {
            rbox(W, H, lid_t, r);
            // посадочный бортик
            translate([0, 0, lid_t - 0.01]) difference() {
                translate([wall + 0.3, wall + 0.3, 0]) rbox(W - 2 * wall - 0.6, H - 2 * wall - 0.6, 2.5, r - wall);
                translate([wall + 1.9, wall + 1.9, -1]) rbox(W - 2 * wall - 3.8, H - 2 * wall - 3.8, 5, 1);
                for (p = lid_boss) translate([p[0], p[1], -1]) cylinder(d = 8, h = 6);
                for (yc = [slot_lo, slot_hi]) translate([0, Y(yc) - 1.2, -1]) cube([W, 2.4, 6]);
                translate([0, H0 - wall - 0.5, -1]) cube([W, wall + 1, 6]);
            }
            // рёбра-перегородки над мостиками платы (до платы остаётся 0.6 мм)
            for (s = [[slot_lo, bridge_lo], [slot_hi, bridge_hi]]) for (b = s[1])
                translate([X(max(b[0], -side + 0.5)), Y(s[0]) - 0.7, lid_t - 0.01])
                    cube([min(b[1], pcb_w + side - 0.5) - max(b[0], -side + 0.5), 1.4, D - Z_FRONT - 0.6]);
        }
        // окно дисплея с фаской
        translate([X(tft_win_c[0]), Y(tft_win_c[1]), 0]) {
            translate([0, 0, 5]) cube([tft_win[0], tft_win[1], 20], center = true);
            hull() {
                translate([0, 0, lid_t]) cube([tft_win[0], tft_win[1], 0.02], center = true);
                cube([tft_win[0] + 2 * lid_t, tft_win[1] + 2 * lid_t, 0.02], center = true);
            }
        }
        // кнопки и светодиоды
        for (p = [btn1, btn2]) translate([X(p[0]), Y(p[1]), -1]) cylinder(d = 4.4, h = 10);
        translate([X(led[0]), Y(led[1]), -1]) cylinder(d = 5.3, h = 10);
        for (p = chg_leds) translate([X(p[0]), Y(p[1]), -1]) cylinder(d = 2.4, h = 10);
        // отверстие под колпачок MQ-2 (в него вставляется купол)
        translate([X(mq_c[0]), Y(mq_c[1]), -1]) cylinder(d = mq_dome_d - 3.6, h = 10);
        // вентиляция лицевой панели: нижний и верхний отсеки
        translate([W / 2, Y(slot_lo / 2) + 3, -1]) linear_extrude(10) slots_x(12, 12, 6);
        translate([X(80), Y(122), -1]) linear_extrude(10) slots_x(5, 20, 5);
        // над стабилизатором W5500 и модулем PoE
        translate([X(56), Y(150), -1]) linear_extrude(10) slots_x(5, 14, 5);
        translate([X(14), Y(148), -1]) linear_extrude(10) slots_x(4, 12, 5);
        // отверстия под саморезы с потаем
        for (p = lid_boss) translate([p[0], p[1], -1]) {
            cylinder(d = 3.4, h = 10);
            cylinder(d1 = 7, d2 = 3.4, h = 2.2);
        }
        // подписи (гравировка, читаются снаружи)
        translate([X(78.5), Y(34.5), -0.01]) linear_extrude(0.6)
            text("MENU      LIGHT", size = 3.2, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([X(52), Y(129), -0.01]) linear_extrude(0.6)
            text("CHG", size = 3, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        // разъёмы спрятаны в кармане: подписи над ним показывают, где какой (клеммы панели: «-» и «+»)
        lab_y = pcb_h + gap + wall + bay / 2;
        for (t = [["SOLAR", 75.5, lab_y + 2, 2.6], ["-", 72.92, lab_y - 2.4, 3.4], ["+", 78, lab_y - 2.4, 3.4],
                  ["LAN PoE", 12.5, lab_y, 2.6], ["USB 5V", 60, lab_y, 2.6]])
            translate([X(t[1]), Y(t[2]), -0.01]) linear_extrude(0.6)
                text(t[0], size = t[3], halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

// =====================================================================
//  КУПОЛ над MQ-2 (отдельная деталь, вставляется в крышку снаружи и приклеивается)
//  Печатать решёткой вниз.
module dome() {
    difference() {
        union() {
            cylinder(d = mq_dome_d, h = mq_dome_h);                     // корпус купола
            translate([0, 0, mq_dome_h - 0.01]) cylinder(d = mq_dome_d - 4, h = lid_t);  // хвостовик в крышку
        }
        translate([0, 0, 1.6]) cylinder(d = mq_dome_d - 6, h = 40);     // внутренняя полость (колпачок MQ-2 ⌀20)
        translate([0, 0, -1]) linear_extrude(4) intersection() { circle(d = mq_dome_d - 6); slots_x(5, mq_dome_d, 4.2, 2.2); }
        for (a = [0 : 45 : 359]) rotate(a) translate([mq_dome_d / 2 - 1.5, 0, 6]) cube([5, 3, 6], center = true);
    }
}

// =====================================================================
if (part == "base") base();
else if (part == "dome") dome();
else if (part == "lid") lid();
else {
    color("lightgray") base();
    color("dimgray", 0.95) translate([W, 0, D + lid_t + explode]) rotate([0, 180, 0]) lid();
    color("silver") translate([X(mq_c[0]), Y(mq_c[1]), D + lid_t + explode * 1.6 + mq_dome_h]) rotate([180, 0, 0]) dome();
    // плата для наглядности
    color("green", 0.8) translate([X(0), Y(0), z_pcb]) cube([pcb_w, pcb_h, pcb_t]);
}
