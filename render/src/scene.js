// 3D-сцена метеостанции: корпус v2 (STL из OpenSCAD), плата с текстурами KiCad,
// упрощённые модели модулей. Единицы — мм, оси корпуса: X вправо, Y вверх, Z от стены к зрителю.
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';

const OX = 9.4, OY = 3.4;          // плата -> корпус: X(x) = wall + side + x, Y(y) = wall + gap + y
const ZT = 28.0, ZB = 26.4;        // лицевая и задняя сторона платы
const MOD = 11;                     // низ дисплея, MQ-2 и датчиков над платой: высокая гребёнка (как прежнее гнездо)
const ESP = 2.5;                    // ESP32 впаян своей гребёнкой без гнезда: пластик 2,5 мм

const M = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, ...o });
const mat = {
  base: M(0xe4e5e1, { roughness: 0.8 }),
  lid: M(0x30353b, { roughness: 0.7 }),
  dome: M(0xb8bdc3, { roughness: 0.55 }),
  fr4: M(0xc9b27a, { roughness: 0.8 }),
  black: M(0x18191b, { roughness: 0.55 }),
  plastic: M(0x222326, { roughness: 0.5 }),
  metal: M(0xd5d7da, { metalness: 0.9, roughness: 0.3 }),
  mesh: M(0x9a9ea3, { metalness: 0.8, roughness: 0.65 }),
  gold: M(0xd8b04a, { metalness: 0.9, roughness: 0.35 }),
  espPcb: M(0x1e2227),
  wroom: M(0x1d2b3a),
  tftPcb: M(0xb1222b),
  glass: M(0x07080a, { roughness: 0.15, metalness: 0.2 }),
  mqPcb: M(0x1f50a3),
  bakelite: M(0x2a2420, { roughness: 0.7 }),
  bmePcb: M(0x6b2d93),
  shtPcb: M(0x1b6fb8),
  rtcPcb: M(0x1d4d9c),
  term: M(0x2a9a4a, { roughness: 0.5 }),
  smdR: M(0x141414),
  smdC: M(0xa88a5a),
  cap: M(0x1f3e86),
  cell: M(0x2f6fd0, { roughness: 0.35 }),
  ledG: M(0x39d26b, { transparent: true, opacity: 0.85, roughness: 0.2, emissive: 0x0c3a1a }),
  ledR: M(0xff4a3a, { emissive: 0x551010 }),
  ledGs: M(0x40e070, { emissive: 0x104a20 }),
  pot: M(0x2f6fe0),
  white: M(0xf2f2ee),
};

function box(g, x0, y0, z0, x1, y1, z1, m) {          // z в координатах корпуса
  const b = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), m);
  b.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  b.castShadow = b.receiveShadow = true; g.add(b); return b;
}
// детали сверху платы: x, y — координаты платы, z — высота над платой
const T = (g, x0, y0, z0, x1, y1, z1, m) => box(g, x0 + OX, y0 + OY, ZT + z0, x1 + OX, y1 + OY, ZT + z1, m);
// детали снизу платы: z — глубина под платой
const Bm = (g, x0, y0, z0, x1, y1, z1, m) => box(g, x0 + OX, y0 + OY, ZB - z1, x1 + OX, y1 + OY, ZB - z0, m);
function cyl(g, cx, cy, z0, z1, r, m, seg = 40) {        // ось Z, координаты корпуса
  const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, z1 - z0, seg), m);
  c.rotation.x = Math.PI / 2; c.position.set(cx, cy, (z0 + z1) / 2);
  c.castShadow = c.receiveShadow = true; g.add(c); return c;
}
const CT = (g, cx, cy, z0, z1, r, m, s) => cyl(g, cx + OX, cy + OY, ZT + z0, ZT + z1, r, m, s);
const CB = (g, cx, cy, z0, z1, r, m, s) => cyl(g, cx + OX, cy + OY, ZB - z1, ZB - z0, r, m, s);
function cylX(g, x0, x1, cy, cz, r, m) {                // ось X: плата по x/y, cz — корпус
  const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, x1 - x0, 48), m);
  c.rotation.z = Math.PI / 2; c.position.set((x0 + x1) / 2 + OX, cy + OY, cz);
  c.castShadow = c.receiveShadow = true; g.add(c); return c;
}

function labelTex(lines, w, h, bg, fg, font) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d'); c.fillStyle = bg; c.fillRect(0, 0, w, h);
  c.fillStyle = fg; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = font;
  lines.forEach((t, i) => c.fillText(t, w / 2, h * (i + 1) / (lines.length + 1)));
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// экран 160x128 — главная страница прошивки (рисуем в 4x)
function screenTex() {
  const S = 4, cv = document.createElement('canvas'); cv.width = 160 * S; cv.height = 128 * S;
  const c = cv.getContext('2d'); c.scale(S, S);
  c.fillStyle = '#000'; c.fillRect(0, 0, 160, 128);
  const txt = (s, x, y, size, col, al = 'left', w = 400) => {
    c.font = `${w} ${size}px Roboto, "DejaVu Sans", Arial, sans-serif`; c.fillStyle = col; c.textAlign = al; c.textBaseline = 'top'; c.fillText(s, x, y);
  };
  txt('14:32  19.10', 4, 3, 10, '#8a8a8a');
  txt('сеть', 160 - 46, 3, 10, '#2ecc71', 'right');
  txt('HA', 156, 3, 10, '#2ecc71', 'right');
  c.strokeStyle = '#8a8a8a'; c.lineWidth = 1;
  c.beginPath(); c.moveTo(0, 16.5); c.lineTo(160, 16.5); c.moveTo(0, 80.5); c.lineTo(160, 80.5); c.stroke();
  txt('23.4°C', 80, 22, 32, '#2ecc71', 'center', 600);
  txt('влажность 45%', 80, 61, 15, '#ffffff', 'center');
  txt('753 мм', 4, 86, 15, '#ffffff');
  txt('дыма нет', 156, 86, 15, '#2ecc71', 'right');
  txt('давление', 4, 109, 10, '#8a8a8a');
  txt('MQ-2', 156, 109, 10, '#8a8a8a', 'right');
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// обёртка аккумулятора: надпись читается на виде сзади
function cellTex() {
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 1200;
  const c = cv.getContext('2d'); c.fillStyle = '#2f6fd0'; c.fillRect(0, 0, 1024, 1200);
  c.fillStyle = '#ffffff'; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.translate(512, 600); c.rotate(-Math.PI / 2);
  c.font = 'bold 120px Roboto, "DejaVu Sans", Arial, sans-serif'; c.fillText('18650  3000 mAh', 0, -70);
  c.font = '70px Roboto, "DejaVu Sans", Arial, sans-serif'; c.fillText('Li-ion 3.7 V  protected', 0, 70);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

function rrShape(s, x0, y0, x1, y1, r, path = null) {
  const p = path || new THREE.Path();
  p.moveTo(x0 + r, y0); p.lineTo(x1 - r, y0); p.absarc(x1 - r, y0 + r, r, -Math.PI / 2, 0);
  p.lineTo(x1, y1 - r); p.absarc(x1 - r, y1 - r, r, 0, Math.PI / 2);
  p.lineTo(x0 + r, y1); p.absarc(x0 + r, y1 - r, r, Math.PI / 2, Math.PI);
  p.lineTo(x0, y0 + r); p.absarc(x0 + r, y0 + r, r, Math.PI, Math.PI * 1.5);
  return p;
}

const HOLES = [[4, 4], [96, 4], [4, 136], [96, 136], [4, 67], [96, 67], [96, 172]];

function buildPcb(g, texF, texB) {
  const shape = rrShape(null, 0, 0, 100, 176, 3, new THREE.Shape());
  for (const s of [[3, 27.0, 38, 29.5], [62, 27.0, 97, 29.5], [3, 104.5, 40, 107.0], [58, 104.5, 97, 107.0]])
    shape.holes.push(rrShape(null, ...s, 1.2));
  for (const [x, y] of HOLES) {
    const h = new THREE.Path(); h.absarc(x, y, 1.6, 0, Math.PI * 2, true); shape.holes.push(h);
  }
  const body = new THREE.ExtrudeGeometry(shape, { depth: 1.56, bevelEnabled: false, curveSegments: 16 });
  const inv = new THREE.MeshBasicMaterial({ visible: false });
  const m = new THREE.Mesh(body, [inv, mat.fr4]); m.position.set(OX, OY, ZB + 0.02); m.castShadow = m.receiveShadow = true; g.add(m);
  const flat = new THREE.ShapeGeometry(shape, 16);
  for (const [tex, z, side] of [[texF, ZT, THREE.FrontSide], [texB, ZB, THREE.BackSide]]) {
    tex.colorSpace = THREE.SRGBColorSpace; tex.repeat.set(1 / 100, 1 / 176); tex.anisotropy = 8;
    const p = new THREE.Mesh(flat, new THREE.MeshStandardMaterial({ map: tex, alphaTest: 0.5, roughness: 0.45, metalness: 0.05, side }));
    p.position.set(OX, OY, z); p.receiveShadow = p.castShadow = true; g.add(p);
  }
}

// гнёзда и гребёнки модулей по координатам выводов
function header(g, pads, top, z0, z1, m) {
  const xs = pads.map(p => p.pos[0]), ys = pads.map(p => p.pos[1]);
  const a = [Math.min(...xs) - 1.27, Math.min(...ys) - 1.27, z0, Math.max(...xs) + 1.27, Math.max(...ys) + 1.27, z1];
  return top ? T(g, ...a, m) : Bm(g, ...a, m);
}

// штырьки высокой гребёнки: от пластика на плате до верха модуля
function pins(g, pads, top, z0, z1) {
  for (const p of pads) {
    const a = [p.pos[0] - 0.32, p.pos[1] - 0.32, z0, p.pos[0] + 0.32, p.pos[1] + 0.32, z1];
    top ? T(g, ...a, mat.gold) : Bm(g, ...a, mat.gold);
  }
}

function smd(g, f) {
  const fp = f.fp, p = f.pads;
  const two = p.length === 2 ? p : null;
  const along = two && Math.abs(two[0].pos[1] - two[1].pos[1]) > Math.abs(two[0].pos[0] - two[1].pos[0]);
  const c = f.pos;
  const body = (L, W, H, m) => {           // L — вдоль выводов
    const [w, h] = along ? [W, L] : [L, W];
    return T(g, c[0] - w / 2, c[1] - h / 2, 0, c[0] + w / 2, c[1] + h / 2, H, m);
  };
  const ends = (L, W, H) => {               // посеребрённые торцы
    for (const s of [-1, 1]) {
      const [dx, dy] = along ? [0, s * (L / 2 - 0.2)] : [s * (L / 2 - 0.2), 0];
      const [w, h] = along ? [W, 0.4] : [0.4, W];
      T(g, c[0] + dx - w / 2, c[1] + dy - h / 2, 0, c[0] + dx + w / 2, c[1] + dy + h / 2, H + 0.02, mat.metal);
    }
  };
  if (fp.startsWith('R_0805')) { body(2.0, 1.25, 0.5, mat.smdR); ends(2.0, 1.25, 0.5); }
  else if (fp.startsWith('C_0805')) { body(2.0, 1.25, 0.8, mat.smdC); ends(2.0, 1.25, 0.8); }
  else if (fp.startsWith('C_1206')) { body(3.2, 1.6, 1.1, mat.smdC); ends(3.2, 1.6, 1.1); }
  else if (fp.startsWith('Fuse_1206')) { body(3.2, 1.6, 0.9, M(0xb8a050)); ends(3.2, 1.6, 0.9); }
  else if (fp.startsWith('LED_0805')) { body(2.0, 1.25, 0.8, mat.white); T(g, c[0] - 0.5, c[1] - 0.4, 0.8, c[0] + 0.5, c[1] + 0.4, 0.85, f.val.includes('red') ? mat.ledR : mat.ledGs); }
  else if (fp.startsWith('D_SMA')) { body(4.3, 2.6, 2.1, mat.smdR); }
  else if (fp.startsWith('D_SOD-123')) { body(2.7, 1.6, 1.1, mat.smdR); }
  else if (fp.startsWith('SOT-23')) T(g, c[0] - 1.45, c[1] - 0.65, 0, c[0] + 1.45, c[1] + 0.65, 1.0, mat.smdR);
  else if (fp.startsWith('SOIC-8')) T(g, c[0] - 2.45, c[1] - 1.95, 0, c[0] + 2.45, c[1] + 1.95, 1.5, mat.smdR);
  else if (fp.startsWith('L_7.3')) { T(g, c[0] - 3.65, c[1] - 3.65, 0, c[0] + 3.65, c[1] + 3.65, 4.5, M(0x3a3c40, { roughness: 0.8 })); }
  // солнечная зарядка (под модулем MQ-2)
  else if (fp.startsWith('L_12x12')) { T(g, c[0] - 6, c[1] - 6, 0, c[0] + 6, c[1] + 6, 6, M(0x3a3c40, { roughness: 0.8 })); }
  else if (fp.startsWith('SSOP-10')) T(g, c[0] - 1.95, c[1] - 2.45, 0, c[0] + 1.95, c[1] + 2.45, 1.5, mat.smdR);
  else if (fp.startsWith('R_2512')) { body(6.3, 3.2, 0.6, mat.smdR); ends(6.3, 3.2, 0.6); }
  // Ethernet W5500 и PoE
  else if (fp.startsWith('LQFP-48')) {
    T(g, c[0] - 3.5, c[1] - 3.5, 0, c[0] + 3.5, c[1] + 3.5, 1.4, mat.smdR);
    for (const s of [-1, 1]) {
      T(g, c[0] - 3.0, c[1] + s * 4.0 - 0.5, 0, c[0] + 3.0, c[1] + s * 4.0 + 0.5, 0.15, mat.metal);
      T(g, c[0] + s * 4.0 - 0.5, c[1] - 3.0, 0, c[0] + s * 4.0 + 0.5, c[1] + 3.0, 0.15, mat.metal);
    }
  }
  else if (fp.startsWith('Crystal_SMD_3225')) T(g, c[0] - 1.25, c[1] - 1.6, 0, c[0] + 1.25, c[1] + 1.6, 0.8, mat.metal);
  else if (fp.startsWith('SOT-223')) {
    T(g, c[0] - 3.25, c[1] - 1.75, 0, c[0] + 3.25, c[1] + 1.75, 1.6, mat.smdR);
    T(g, c[0] - 1.5, c[1] + 1.75, 0, c[0] + 1.5, c[1] + 3.3, 0.1, mat.metal);
  }
  else if (fp.startsWith('TO-269AA')) { body(4.2, 4.7, 2.5, mat.smdR); }
  else if (fp.startsWith('L_0805')) { body(2.0, 1.25, 0.9, M(0x2a2a2a)); ends(2.0, 1.25, 0.9); }
  else if (fp.startsWith('CP_Elec_6.3')) {
    T(g, c[0] - 3.3, c[1] - 3.3, 0, c[0] + 3.3, c[1] + 3.3, 1.0, mat.black);
    CT(g, c[0], c[1], 1.0, 7.7, 3.15, mat.metal, 32);
  }
}

function terminal(g, f) {
  const xs = f.pads.map(p => p.pos[0]), y = f.pads[0].pos[1];
  const x0 = Math.min(...xs) - 2.54, x1 = Math.max(...xs) + 2.54;
  const s = Math.abs(f.rot) > 90 ? -1 : 1;                        // повёрнутые на 180° — вход провода вверх (J12)
  T(g, x0, Math.min(y - s * 4.2, y + s * 3.8), 0, x1, Math.max(y - s * 4.2, y + s * 3.8), 10, mat.term);
  for (const x of xs) {
    CT(g, x, y + s * 0.6, 10, 10.4, 1.5, mat.metal);
    const e = y - s * 4.2;                                         // вход провода
    T(g, x - 1.6, Math.min(e, e - s * 0.05), 3.5, x + 1.6, Math.max(e, e - s * 0.05), 7.5, mat.black);
  }
}

function modules(g, byRef) {
  // ---------- ESP32 DOIT DevKit V1 (30 выводов), антенна вправо ----------
  let z = ESP;
  T(g, 6.2, 35.3, z, 57.6, 63.3, z + 1.6, mat.espPcb);
  T(g, 32.1, 40.3, z + 1.6, 57.6, 58.3, z + 2.4, mat.wroom);
  const sh = T(g, 32.6, 40.8, z + 2.4, 50.3, 57.8, z + 4.8, mat.metal);
  const wl = new THREE.Mesh(new THREE.PlaneGeometry(17.7, 17), new THREE.MeshStandardMaterial({ map: labelTex(['ESP32-WROOM-32', 'ESPRESSIF'], 512, 256, '#cfd2d5', '#3a3d40', 'bold 44px Roboto, "DejaVu Sans", Arial, sans-serif'), metalness: 0.6, roughness: 0.35 }));
  wl.position.set(41.45 + OX, 49.3 + OY, ZT + z + 4.81); g.add(wl);
  for (let i = 0; i < 6; i++) T(g, 51.5 + i * 1.0, 42, z + 2.4, 51.8 + i * 1.0, 56.6, z + 2.45, mat.gold);   // антенна
  T(g, 5.6, 45.5, z + 1.6, 11.2, 53.1, z + 4.4, mat.metal);       // micro-USB
  T(g, 14, 45, z + 1.6, 19, 50, z + 2.5, mat.smdR);               // CP2102
  T(g, 14, 54, z + 1.6, 20.5, 57.5, z + 3.2, mat.smdR);           // AMS1117
  for (const y of [37.2, 58.0]) { T(g, 8.5, y, z + 1.6, 12, y + 3, z + 3.1, mat.metal); CT(g, 10.25, y + 1.5, 3.1 + z, 3.6 + z, 0.8, mat.black, 16); }
  header(g, byRef.J1.pads, true, 0, z, mat.plastic); header(g, byRef.J2.pads, true, 0, z, mat.plastic);
  z = MOD;

  // ---------- TFT 1.8" ST7735 в альбомной ориентации ----------
  T(g, 21.5, 66.5, z, 77.5, 100.5, z + 1.6, mat.tftPcb);
  T(g, 25.5, 67.8, z + 1.6, 66.5, 99.2, z + 3.6, mat.glass);
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(35.0, 28.0), new THREE.MeshBasicMaterial({ map: screenTex() }));
  scr.position.set(45 + OX, 83.5 + OY, ZT + z + 3.62); g.add(scr);
  T(g, 66, 72, z - 2.6, 77, 95, z, mat.metal);                     // слот SD снизу модуля
  T(g, 72.5, 70, 0, 76.5, 97, z, M(0x2b2b2b, { roughness: 0.9 }));  // проставка 11 мм

  // ---------- MQ-2 плашмя, колпачок в купол крышки ----------
  T(g, 7.5, 113.2, z, 39.5, 135.2, z + 1.6, mat.mqPcb);
  CT(g, 25, 124, z + 1.6, z + 4.6, 10, mat.bakelite, 48);
  CT(g, 25, 124, z + 4.6, z + 13.5, 8.6, mat.mesh, 48);
  T(g, 12, 114.8, z + 1.6, 18.5, 121.3, z + 5.5, mat.pot);         // подстроечный резистор
  CT(g, 15.25, 118.05, z + 5.5, z + 6.5, 1.6, mat.white, 20);
  T(g, 13, 128, z + 1.6, 18, 132, z + 3.1, mat.smdR);              // LM393

  // ---------- BME/BMP280 и SHT40 плашмя, платой к клеммам ----------
  T(g, 31.9, 8.0, z, 46.9, 19.5, z + 1.6, mat.bmePcb);
  T(g, 40.5, 10.5, z + 1.6, 43.0, 13.0, z + 2.5, mat.metal);
  T(g, 34, 11, z + 1.6, 37, 13, z + 2.6, mat.smdR);
  T(g, 52.3, 9.3, z, 65.3, 19.3, z + 1.6, mat.shtPcb);
  T(g, 58.0, 12.2, z + 1.6, 59.6, 13.8, z + 2.2, mat.white);
  for (const r of ['J3', 'J5', 'J7', 'J8']) { header(g, byRef[r].pads, true, 0, 2.5, mat.black); pins(g, byRef[r].pads, true, 2.5, z + 2.2); }

  // ---------- кнопки, светодиод, зуммер, конденсатор, USB-C ----------
  for (const [cx, cy] of [[69.25, 41.75], [87.25, 41.75]]) {
    T(g, cx - 3, cy - 3, 0, cx + 3, cy + 3, 3.5, mat.black);
    T(g, cx - 3, cy - 3, 3.5, cx + 3, cy + 3, 3.8, mat.metal);
    CT(g, cx, cy, 3.8, 19.4, 1.75, mat.black, 24);
  }
  for (const x of [77.5, 80.04]) CT(g, x, 41.75, 0, 13.4, 0.25, mat.metal, 8);
  CT(g, 78.77, 41.75, 13.4, 14.4, 2.9, mat.ledG); CT(g, 78.77, 41.75, 14.4, 16.9, 2.5, mat.ledG);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(2.5, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat.ledG);
  dome.rotation.x = Math.PI / 2; dome.position.set(78.77 + OX, 41.75 + OY, ZT + 16.9); g.add(dome);
  CT(g, 80.0, 56, 0, 9.5, 6, mat.black, 48); CT(g, 80.0, 56, 9.5, 9.55, 1, M(0x050505), 16);
  CT(g, 48.75, 115, 0, 11.5, 4, mat.cap, 40); CT(g, 48.75, 115, 11.5, 11.6, 3.7, mat.metal, 40);
  T(g, 55.5, 169.6, 0, 64.5, 176.6, 3.2, mat.metal);               // USB-C
  T(g, 57.6, 176.5, 0.5, 62.4, 176.65, 2.7, mat.black);

  // ---------- Ethernet: RJ45 J13 (гнездо вверх), трансформатор TR1, PoE-модуль U5 ----------
  T(g, 4.84, 158.5, 0, 20.27, 176.36, 13.3, mat.black);
  T(g, 6.7, 176.3, 1.4, 18.4, 176.42, 11.4, M(0x050505, { roughness: 0.9 }));   // гнездо вилки
  T(g, 10.6, 176.3, 0.6, 14.5, 176.43, 2.2, M(0x050505, { roughness: 0.9 }));   // паз защёлки
  for (let i = 0; i < 8; i++) T(g, 8.8 + i * 1.02, 176.31, 10.0, 9.2 + i * 1.02, 176.44, 11.0, mat.gold);
  T(g, 23.55, 158.6, 0, 32.45, 171.4, 6.0, mat.black);
  for (let i = 0; i < 8; i++) for (const x of [22.9, 32.6])
    T(g, x - 0.45, 159.8 + i * 1.27 - 0.25, 0, x + 0.45, 159.8 + i * 1.27 + 0.25, 0.4, mat.metal);
  T(g, 4.48, 141.24, 0, 25.79, 155.3, 13.0, M(0x202226, { roughness: 0.7 }));   // Ag9905LP 14×21×13 мм
  const ag = new THREE.Mesh(new THREE.PlaneGeometry(14.0, 21.3), new THREE.MeshStandardMaterial({ map: labelTex(['SILVERTEL', 'Ag9905LP', 'PoE 5V'], 256, 384, '#202226', '#e8e8e2', 'bold 40px Roboto, "DejaVu Sans", Arial, sans-serif'), roughness: 0.7 }));
  ag.rotation.z = Math.PI / 2; ag.position.set(15.13 + OX, 148.27 + OY, ZT + 13.01); g.add(ag);
  for (const f of Object.values(byRef)) {
    if (f.back) continue;
    if (f.fp.startsWith('TerminalBlock')) terminal(g, f);
    else smd(g, f);
  }
  for (const [x, y] of HOLES) CT(g, x, y, 0, 2.2, 2.75, mat.metal, 24);

  // ---------- снизу: два держателя 18650 (BT1, BT2 параллельно) и DS3231 ----------
  const cz = ZB - 2.0 - 9.3;
  const cellMat = new THREE.MeshStandardMaterial({ map: cellTex(), roughness: 0.35 });
  for (const [dx, cy] of [[0, 70], [-2, 91.5]]) {                   // смещение по x и центр по y
    Bm(g, 11.5 + dx, cy - 10, 0, 88.5 + dx, cy + 10, 2.0, mat.black);  // основание держателя
    for (const y of [[-10, -8.5], [8.5, 10]]) Bm(g, 11.5 + dx, cy + y[0], 2.0, 88.5 + dx, cy + y[1], 12, mat.black);
    for (const x of [[11.5, 14.0], [86.0, 88.5]]) Bm(g, x[0] + dx, cy - 10, 2.0, x[1] + dx, cy + 10, 19, mat.black);
    cylX(g, 16.0 + dx, 84.0 + dx, cy, cz, 9.25, cellMat);
    cylX(g, 15.0 + dx, 16.0 + dx, cy, cz, 8.4, mat.metal); cylX(g, 14.2 + dx, 15.0 + dx, cy, cz, 3.0, mat.metal);
    cylX(g, 84.0 + dx, 86.0 + dx, cy, cz, 7, mat.metal);
  }
  header(g, byRef.J4.pads, false, 0, 2.5, mat.black); pins(g, byRef.J4.pads, false, 2.5, 13.2);
  Bm(g, 60.5, 35.35, 11, 98.5, 57.35, 12.6, mat.rtcPcb);
  CB(g, 82, 46.35, 12.6, 16.2, 10.6, mat.black, 48);
  CB(g, 82, 46.35, 16.2, 16.6, 10.0, mat.metal, 48);
  Bm(g, 66, 38, 9, 76, 45.5, 11, mat.smdR);                         // DS3231 на обращённой к плате стороне
}

export async function build(scene, base) {
  // STL лежат как base64-текст: артефакты не раздают двоичные файлы произвольного типа
  const load = u => fetch(base + u).then(r => { if (!r.ok) throw new Error(u + ': ' + r.status); return r.text(); })
    .then(t => new STLLoader().parse(Uint8Array.from(atob(t.trim()), ch => ch.charCodeAt(0)).buffer));
  const tl = new THREE.TextureLoader();
  const [gb, gl, gd, texF, texB, bj] = await Promise.all([
    load('models/base.stl.b64.txt'), load('models/lid.stl.b64.txt'), load('models/dome.stl.b64.txt'),
    tl.loadAsync(base + 'models/pcb_F.png'), tl.loadAsync(base + 'models/pcb_B.png'),
    fetch(base + 'models/board.json').then(r => r.json())]);
  const parts = {};
  const caseMesh = (geo, m, name) => {
    const g = new THREE.Group();
    const mesh = new THREE.Mesh(toCreasedNormals(geo, 0.6), m); mesh.castShadow = mesh.receiveShadow = true;
    const lines = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 28), new THREE.LineBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22 }));
    g.add(mesh, lines); g.userData.mat = m; g.userData.lines = lines; scene.add(g); parts[name] = g;
  };
  caseMesh(gb, mat.base, 'base'); caseMesh(gl, mat.lid, 'lid'); caseMesh(gd, mat.dome, 'dome');
  const board = new THREE.Group(); scene.add(board); parts.board = board;
  buildPcb(board, texF, texB);
  const byRef = Object.fromEntries(bj.fps.map(f => [f.ref, f]));
  modules(board, byRef);
  return parts;
}
