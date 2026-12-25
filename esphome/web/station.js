// Своя страница метеостанции вместо штатной страницы ESPHome.
// Прошивка отдаёт её из флеш-памяти (web_server: js_include / css_include), интернет не нужен.
// Данные приходят потоком /events (тот же, что у страницы ESPHome), команды уходят
// POST-запросами REST API ESPHome: /<домен>/<имя сущности>/<действие>.
// Сущности ищутся по английским именам из YAML; если какой-то нет (версия на проводах),
// её карточка или строка просто скрывается.

const E = {
  t: 'sensor/Temperature', rh: 'sensor/Humidity', tDht: 'sensor/Temperature DHT22',
  p: 'sensor/Pressure', pmm: 'sensor/Pressure mmHg',
  mqV: 'sensor/MQ-2 Voltage', mqRs: 'sensor/MQ-2 Rs', air: 'sensor/Air Quality Ratio', ppm: 'sensor/Smoke Estimate',
  vbat: 'sensor/Battery Voltage', bat: 'sensor/Battery', rssi: 'sensor/WiFi Signal', up: 'sensor/Uptime',
  ha: 'binary_sensor/Status', mains: 'binary_sensor/Mains Power', batLow: 'binary_sensor/Battery Low',
  chg: 'binary_sensor/Battery Charging', sol: 'binary_sensor/Solar Power', solChg: 'binary_sensor/Solar Charging',
  leak: 'binary_sensor/Water Leak', warm: 'binary_sensor/Overheat Warning',
  hot: 'binary_sensor/Overheat Critical', smoke: 'binary_sensor/Smoke', any: 'binary_sensor/Any Alarm',
  ip: 'text_sensor/IP Address', ssid: 'text_sensor/WiFi SSID', mac: 'text_sensor/MAC Address',
  fw: 'text_sensor/Firmware Version',
  // Ethernet (плата v1.2) и настройки сети
  eth: 'binary_sensor/Ethernet', ethIp: 'text_sensor/Ethernet IP', ethMac: 'text_sensor/Ethernet MAC',
  ethLink: 'text_sensor/Ethernet Link', netMsg: 'text_sensor/Network Settings Status',
  ipMode: 'select/Ethernet IP Mode', sIp: 'text/Static IP', sMask: 'text/Static Subnet', sGw: 'text/Static Gateway',
  sDns: 'text/Static DNS', wMode: 'select/WiFi Mode', wSsid: 'text/WiFi Network', wPass: 'text/WiFi Password',
  netApply: 'button/Apply Network Settings', wifiApply: 'button/Connect WiFi',
  tWarn: 'number/Temp Warn Threshold', tCrit: 'number/Temp Critical Threshold', gas: 'number/Gas Alarm Threshold',
  page: 'select/Display Page', heater: 'switch/MQ-2 Heater', mute: 'switch/Alarm Mute',
  calib: 'button/Calibrate MQ-2', restart: 'button/Restart', bl: 'light/Display Backlight',
};
const HIST = [E.t, E.rh, E.p];   // для этих датчиков рисуем график
const HIST_MAX = 240;              // точек на график (датчики шлют раз в 15–30 с, это 1–2 часа)

const S = {};                      // состояние сущностей: id -> последнее событие
const H = {};                      // история: id -> [[время, значение]]
const LOG = [];
let cfg = { title: 'Метеостанция' };
let uptime = null, uptimeAt = 0, lastEvent = 0, linkUp = false;

// ---------- мелочи ----------
const $ = (s) => document.querySelector(s);
const has = (id) => id in S;
const num = (id) => {
  const v = S[id]?.value;
  const x = typeof v === 'number' ? v : (typeof v === 'string' && v.trim() !== '' ? Number(v) : NaN);
  return Number.isFinite(x) ? x : NaN;
};
const on = (id) => S[id]?.value === true || S[id]?.state === 'ON';
const str = (id) => (typeof S[id]?.value === 'string' ? S[id].value : '') || '';
const f = (x, d = 1) => (Number.isFinite(x) ? x.toFixed(d).replace('.', ',').replace('-', '−') : '—');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const pct = (x, a, b) => Math.max(0, Math.min(100, ((x - a) / (b - a)) * 100));
function setText(sel, t) { const el = $(sel); if (el && el.textContent !== t) el.textContent = t; }
function setHTML(sel, t) { const el = $(sel); if (el && el._h !== t) { el.innerHTML = t; el._h = t; } }
function show(sel, yes) { const el = $(sel); if (el) el.classList.toggle('st-hidden', !yes); }
function cls(sel, base, extra) { const el = $(sel); if (el) el.className = base + (extra ? ' ' + extra : ''); }
function dur(s) {
  if (!Number.isFinite(s)) return '—';
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `${d} д ${h} ч ${m} мин` : h ? `${h} ч ${m} мин` : `${m} мин`;
}

const ICON = {
  logo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0z"/><path d="M12 9v7"/></svg>',
  ok: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 7v6"/><circle cx="12" cy="17" r="1.2" fill="currentColor" stroke="none"/></svg>',
  alarm: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 17V11a6 6 0 0 1 12 0v6"/><path d="M4 17h16M10 20.5h4"/></svg>',
  temp: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0z"/></svg>',
  drop: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3.5s-6 6.6-6 11a6 6 0 0 0 12 0c0-4.4-6-11-6-11z"/></svg>',
  gauge: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 16a8 8 0 1 1 16 0"/><path d="m12 16 4-5"/></svg>',
  smoke: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 9h11a3 3 0 1 0-3-3M4 13h15a3 3 0 1 1-3 3M4 17h7"/></svg>',
  bolt: '<svg class="bolt" viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 2 4.5 13.5h6.5L9.5 22 19.5 9.5H13z" fill="currentColor"/></svg>',
  sun: '<svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  power: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 3 6 13.5h5L10 21l8-11h-5z"/></svg>',
  wifi: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 9a13 13 0 0 1 18 0M6 12.5a8.5 8.5 0 0 1 12 0M9 16a4 4 0 0 1 6 0"/><circle cx="12" cy="19" r="1" fill="currentColor"/></svg>',
  eth: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M4 7h16v10h-4v2H8v-2H4z"/><path d="M8 11v2M11 11v2M14 11v2M17 11v2" stroke-width="1.6"/></svg>',
  gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/></svg>',
  log: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 6h14M5 12h14M5 18h9"/></svg>',
};

// ---------- разметка ----------
function scale(id) {
  return `<div class="scale" id="${id}"><div class="bar"></div><div class="mk"></div><div class="lb"></div></div>`;
}
function spark(id) {
  return `<svg class="spark" id="${id}" viewBox="0 0 200 44" preserveAspectRatio="none" aria-hidden="true">
    <path class="a"/><path class="l"/></svg><div class="spark-cap"><span></span><span></span></div>`;
}
function rangeCtl(key, label, hint) {
  return `<div class="ctl" id="c-${key}"><label for="r-${key}">${label} <b class="num" id="v-${key}">—</b></label>
    <input type="range" id="r-${key}"><div class="hint">${hint}</div></div>`;
}

function build() {
  const root = document.createElement('div');
  root.className = 'st';
  root.innerHTML = `
  <header class="st-top">
    <div class="st-logo">${ICON.logo}</div>
    <div><div class="st-name" id="name">Метеостанция</div><div class="st-sub">метеостанция серверной</div></div>
    <div class="sp"></div>
    <div class="pills">
      <span class="pill"><span class="dot" id="link-dot"></span><span id="link">подключаюсь…</span></span>
      <span class="pill st-hidden" id="ha-pill"><span class="dot" id="ha-dot"></span><span id="ha">Home Assistant</span></span>
    </div>
  </header>

  <section class="st-banner" id="banner">
    <div class="ic" id="b-ic">${ICON.ok}</div>
    <div class="txt"><div class="t1" id="b-t1">Жду данные со станции…</div><div class="t2" id="b-t2"></div></div>
    <div class="chips" id="b-chips"></div>
    <button class="main st-hidden" id="b-mute">Выключить звук</button>
  </section>

  <main class="st-grid">
    <section class="card" id="k-t">
      <h2>${ICON.temp}Температура<span class="r num" id="t-dht"></span></h2>
      <div class="big num" id="t-val">—</div>
      ${scale('t-scale')}
      ${spark('t-spark')}
    </section>

    <section class="card" id="k-rh">
      <h2>${ICON.drop}Влажность<span class="r">DHT22</span></h2>
      <div class="big num" id="rh-val">—</div>
      ${scale('rh-scale')}
      ${spark('rh-spark')}
    </section>

    <section class="card" id="k-p">
      <h2>${ICON.gauge}Давление</h2>
      <div class="big num" id="p-val">—</div>
      <div class="rows"><div class="row"><span>в гектопаскалях</span><span class="num" id="p-hpa">—</span></div></div>
      ${spark('p-spark')}
    </section>

    <section class="card" id="k-gas">
      <h2>${ICON.smoke}Дым и газ<span class="r">MQ-2</span></h2>
      <div class="state" id="gas-state">—</div>
      ${scale('gas-scale')}
      <div class="rows">
        <div class="row"><span>Чистота воздуха</span><span class="num" id="gas-air">—</span></div>
        <div class="row"><span>Оценка дыма</span><span class="num" id="gas-ppm">—</span></div>
        <div class="row"><span>Датчик</span><span class="num" id="gas-raw">—</span></div>
      </div>
    </section>

    <section class="card" id="k-pw">
      <h2>${ICON.power}Питание</h2>
      <div class="state" id="pw-state">—</div>
      <div class="rows">
        <div class="row" id="pw-bat-row"><span>Аккумуляторы</span><span class="num"><span class="batt" id="pw-batt-box"><i id="pw-batt"></i>${ICON.bolt}</span><span id="pw-bat">—</span></span></div>
        <div class="row" id="pw-chg-row"><span>Зарядка</span><span id="pw-chg">—</span></div>
        <div class="row" id="pw-sol-row"><span>Солнечная панель</span><span id="pw-sol">—</span></div>
        <div class="row" id="pw-v-row"><span>Напряжение</span><span class="num" id="pw-v">—</span></div>
      </div>
    </section>

    <section class="card" id="k-net">
      <h2>${ICON.eth}Сеть<span class="r" id="net-via"></span></h2>
      <div class="state num" id="net-ip">—</div>
      <div class="rows">
        <div class="row" id="net-eth-row"><span>Ethernet</span><span id="net-eth">—</span></div>
        <div class="row"><span>Wi-Fi</span><span id="net-wifi">—</span></div>
        <div class="row"><span>Адрес в сети</span><span id="net-host">—</span></div>
        <div class="row" id="net-mac-row"><span>MAC</span><span class="num" id="net-mac">—</span></div>
        <div class="row"><span>Работает без перезагрузки</span><span class="num" id="net-up">—</span></div>
      </div>
    </section>

    <section class="card wide" id="k-set">
      <h2>${ICON.gear}Настройки</h2>
      <div class="set">
        ${rangeCtl('tWarn', 'Порог «жарко»', 'Выше — предупреждение в HA и жёлтая температура')}
        ${rangeCtl('tCrit', 'Порог «перегрев»', 'Выше — тревога: сирена и красный экран')}
        ${rangeCtl('gas', 'Порог дыма', 'Чистота воздуха ниже порога — тревога «дым». Чистый воздух ≈ 1,0')}
        <div class="ctl" id="c-page"><div class="lab">Экран станции</div><div class="seg" id="page-seg"></div>
          <div class="hint">«Авто» — экраны листаются сами каждые 10 с</div></div>
        <div class="ctl" id="c-bl"><div class="sw"><span>Подсветка экрана <b class="num" id="v-bl"></b></span><button class="tg" id="bl-tg" aria-label="Подсветка"></button></div>
          <input type="range" id="r-bl" min="5" max="100" step="5"></div>
        <div class="ctl">
          <div class="sw" id="c-heater"><span>Нагреватель MQ-2</span><button class="tg" id="heater-tg" aria-label="Нагреватель MQ-2"></button></div>
          <div class="sw" id="c-mute"><span>Звук тревоги выключен</span><button class="tg" id="mute-tg" aria-label="Звук тревоги"></button></div>
        </div>
        <div class="ctl"><div class="lab">Обслуживание</div>
          <div class="btns"><button id="calib">Калибровать MQ-2</button><button class="danger" id="restart">Перезагрузить станцию</button></div>
          <div class="hint">Калибровка — в чистом воздухе, после 3 минут прогрева</div></div>
      </div>
    </section>

    <section class="card wide" id="k-netset">
      <h2>${ICON.eth}Настройки сети</h2>
      <div class="set">
        <div class="ctl" id="c-ip">
          <div class="lab">Адрес станции в сети Ethernet</div>
          <div class="seg" id="ipmode-seg"><button data-o="DHCP">Автоматически (DHCP)</button><button data-o="Static">Вручную</button></div>
          <div class="fields" id="ip-fields">
            <label class="fld"><span>IP-адрес</span><input id="f-ip" inputmode="decimal" placeholder="192.168.1.50" autocomplete="off" spellcheck="false"></label>
            <label class="fld"><span>Маска</span><input id="f-mask" inputmode="decimal" placeholder="255.255.255.0" autocomplete="off" spellcheck="false"></label>
            <label class="fld"><span>Шлюз (роутер)</span><input id="f-gw" inputmode="decimal" placeholder="192.168.1.1" autocomplete="off" spellcheck="false"></label>
            <label class="fld"><span>DNS <i>· можно пусто</i></span><input id="f-dns" inputmode="decimal" placeholder="как у шлюза" autocomplete="off" spellcheck="false"></label>
          </div>
          <div class="btns"><button class="pri" id="net-apply">Сохранить и перезагрузить</button></div>
          <div class="hint">Станция перезагрузится и откроется по новому адресу. Если она пропала из сети,
            удерживайте на ней кнопку 2, пока не пискнет (10 секунд): вернётся DHCP.</div>
        </div>
        <div class="ctl" id="c-wifi">
          <div class="lab">Wi-Fi</div>
          <div class="seg" id="wmode-seg"><button data-o="Always On">Всегда включён</button><button data-o="Backup Only">Запасной</button></div>
          <div class="hint">Запасной выключается, пока работает кабель, и включается сам, если кабель пропал на минуту</div>
          <div class="fields">
            <label class="fld"><span>Сеть Wi-Fi</span><input id="f-ssid" autocomplete="off" spellcheck="false" maxlength="32"></label>
            <label class="fld"><span>Пароль</span><input id="f-pass" type="password" autocomplete="new-password" maxlength="64"></label>
          </div>
          <div class="btns"><button class="pri" id="wifi-apply">Подключить Wi-Fi</button></div>
          <div class="hint">Если за 30 секунд подключиться не получится, станция вернётся к прежней сети</div>
        </div>
      </div>
      <div class="netmsg st-hidden" id="net-msg"></div>
    </section>

    <details class="card wide" id="k-log">
      <summary>${ICON.log}Журнал станции</summary>
      <div class="log" id="log"></div>
    </details>
  </main>

  <footer class="foot">
    <span id="foot-fw"></span>
    <a href="#" id="stock">Стандартная страница ESPHome (нужен интернет)</a>
  </footer>
  <div class="toast" id="toast"></div>`;
  document.body.prepend(root);
}

// ---------- команды на станцию ----------
let toastT;
function toast(msg, err) {
  const el = $('#toast');
  el.textContent = msg;
  el.className = 'toast show' + (err ? ' err' : '');
  clearTimeout(toastT);
  toastT = setTimeout(() => (el.className = 'toast' + (err ? ' err' : '')), 2200);
}
async function send(id, action, params, okMsg) {
  const [dom, name] = [id.slice(0, id.indexOf('/')), id.slice(id.indexOf('/') + 1)];
  const q = params ? '?' + new URLSearchParams(params) : '';
  if (window.STATION_DEMO) return window.STATION_DEMO.send(id, action, params).then(() => okMsg && toast(okMsg));
  try {
    const r = await fetch(`/${dom}/${encodeURIComponent(name)}/${action}${q}`, { method: 'POST' });
    if (!r.ok) throw new Error(r.status);
    if (okMsg) toast(okMsg);
  } catch (e) {
    toast('Станция не ответила, попробуйте ещё раз', true);
  }
}

async function post(id, action, params) {
  const [dom, name] = [id.slice(0, id.indexOf('/')), id.slice(id.indexOf('/') + 1)];
  const q = params ? '?' + new URLSearchParams(params) : '';
  if (window.STATION_DEMO) { await window.STATION_DEMO.send(id, action, params); return true; }
  try {
    const r = await fetch(`/${dom}/${encodeURIComponent(name)}/${action}${q}`, { method: 'POST' });
    return r.ok;
  } catch (e) {
    return false;
  }
}

// ---------- сетевые настройки ----------
const ip4 = (s) => {
  const m = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(String(s).trim());
  if (!m) return null;
  const o = m.slice(1).map(Number);
  return o.some((x) => x > 255) ? null : ((o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]) >>> 0;
};
// та же проверка, что в прошивке: ошибку видно сразу, до перезагрузки
function checkStatic(v) {
  const ip = ip4(v.ip), mask = ip4(v.mask), gw = ip4(v.gw);
  if (ip == null || ip === 0 || ip >>> 24 === 127 || ip >>> 28 >= 14) return ['f-ip', 'Неверный IP-адрес'];
  const inv = mask == null ? 1 : ~mask >>> 0;
  if (mask == null || ((inv & (inv + 1)) >>> 0) !== 0 || mask < 0xff000000 || inv < 3)
    return ['f-mask', 'Неверная маска, обычно 255.255.255.0'];
  if (((ip & inv) >>> 0) === 0 || ((ip & inv) >>> 0) === inv) return ['f-ip', 'Это адрес самой подсети, возьмите другой'];
  if (gw == null || gw === ip || ((gw & mask) >>> 0) !== ((ip & mask) >>> 0)) return ['f-gw', 'Шлюз должен быть в той же подсети, что и IP'];
  if (v.dns.trim() && !ip4(v.dns)) return ['f-dns', 'Неверный DNS (можно оставить пустым)'];
  return null;
}
const NET = { mode: null, dirty: false, wdirty: false, busy: false, newIp: '' };
const FIELDS = [['f-ip', 'sIp'], ['f-mask', 'sMask'], ['f-gw', 'sGw'], ['f-dns', 'sDns']];
async function applyNet() {
  const st = NET.mode === 'Static';
  const v = { ip: $('#f-ip').value.trim(), mask: $('#f-mask').value.trim(), gw: $('#f-gw').value.trim(), dns: $('#f-dns').value.trim() };
  document.querySelectorAll('#ip-fields input').forEach((i) => i.classList.remove('bad'));
  if (st) {
    const err = checkStatic(v);
    if (err) { $('#' + err[0]).classList.add('bad'); $('#' + err[0]).focus(); toast(err[1], true); return; }
  }
  const msg = st ? `Сохранить IP ${v.ip} и перезагрузить станцию? Страница откроется по новому адресу.`
    : 'Включить DHCP и перезагрузить станцию? Адрес выдаст роутер.';
  if (!confirm(msg)) return;
  const steps = [[E.ipMode, 'set', { option: st ? 'Static' : 'DHCP' }]];
  if (st) for (const [f, k] of FIELDS) steps.push([E[k], 'set', { value: v[f.slice(2)] }]);
  steps.push([E.netApply, 'press']);
  NET.busy = true; schedule();
  for (const [id, a, p] of steps) {
    if (!(await post(id, a, p))) { NET.busy = false; schedule(); toast('Станция не ответила, попробуйте ещё раз', true); return; }
  }
  NET.busy = false; NET.dirty = false;
  NET.newIp = st && v.ip !== location.hostname ? v.ip : '';
  schedule();
}
async function applyWifi() {
  const ssid = $('#f-ssid').value.trim(), pass = $('#f-pass').value;
  if (!ssid) { $('#f-ssid').classList.add('bad'); toast('Впишите имя сети Wi-Fi', true); return; }
  if (pass && (pass.length < 8 || pass.length > 63)) { $('#f-pass').classList.add('bad'); toast('Пароль Wi-Fi: от 8 до 63 символов', true); return; }
  $('#f-ssid').classList.remove('bad'); $('#f-pass').classList.remove('bad');
  NET.busy = true; schedule();
  const ok = (await post(E.wSsid, 'set', { value: ssid })) && (await post(E.wPass, 'set', { value: pass }))
    && (await post(E.wifiApply, 'press'));
  NET.busy = false; NET.wdirty = false;
  $('#f-pass').value = '';
  if (!ok) toast('Станция не ответила, попробуйте ещё раз', true);
  schedule();
}

// ---------- отрисовка ----------
function drawScale(sel, x, min, max, zones, labels) {
  const el = $(sel);
  if (!el) return;
  const bar = zones.map(([a, b, c]) => `<i class="${c}" style="width:${pct(b, min, max) - pct(a, min, max)}%"></i>`).join('');
  if (el._bar !== bar) { el.querySelector('.bar').innerHTML = bar; el._bar = bar; }
  const mk = el.querySelector('.mk');
  mk.style.display = Number.isFinite(x) ? '' : 'none';
  if (Number.isFinite(x)) mk.style.left = pct(x, min, max) + '%';
  const lb = labels.map(([v, t]) => `<span style="left:${pct(v, min, max)}%">${t}</span>`).join('');
  if (el._lb !== lb) { el.querySelector('.lb').innerHTML = lb; el._lb = lb; }
}

function drawSpark(sel, id, d, unit) {
  const el = $(sel);
  if (!el) return;
  const pts = H[id] || [];
  const cap = el.nextElementSibling.children;
  if (pts.length < 2) {
    el.querySelector('.l').setAttribute('d', '');
    el.querySelector('.a').setAttribute('d', '');
    cap[0].textContent = 'график появится через пару минут';
    cap[1].textContent = '';
    return;
  }
  const t0 = pts[0][0], t1 = pts[pts.length - 1][0];
  let lo = Math.min(...pts.map((p) => p[1])), hi = Math.max(...pts.map((p) => p[1]));
  const pad = Math.max((hi - lo) * 0.15, unit === '%' ? 1 : 0.2);
  lo -= pad; hi += pad;
  const X = (t) => (t1 === t0 ? 200 : ((t - t0) / (t1 - t0)) * 200);
  const Y = (v) => 42 - ((v - lo) / (hi - lo)) * 40;
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join('');
  el.querySelector('.l').setAttribute('d', line);
  el.querySelector('.a').setAttribute('d', `${line}L200,44L0,44Z`);
  const mins = Math.max(1, Math.round((t1 - t0) / 60000));
  const vals = pts.map((p) => p[1]);
  cap[0].textContent = `за ${mins} мин`;
  cap[1].textContent = `мин ${f(Math.min(...vals), d)} · макс ${f(Math.max(...vals), d)} ${unit}`;
}

function render() {
  const t = num(E.t), tw = num(E.tWarn), tc = num(E.tCrit), rh = num(E.rh);
  const alarm = on(E.any), warm = on(E.warm), hot = on(E.hot), smoke = on(E.smoke), leak = on(E.leak);
  const mains = has(E.mains) ? on(E.mains) : true;
  const sol = on(E.sol), solChg = on(E.solChg);

  document.title = `${cfg.title} — метеостанция`;
  setText('#name', cfg.title);

  // связь со станцией и с HA
  const fresh = linkUp && Date.now() - lastEvent < 35000;
  cls('#link-dot', 'dot', fresh ? 'ok' : 'alarm');
  setText('#link', fresh ? 'на связи' : 'нет связи со станцией');
  show('#ha-pill', has(E.ha));
  cls('#ha-dot', 'dot', on(E.ha) ? 'ok' : 'warn');
  setText('#ha', on(E.ha) ? 'Home Assistant' : 'нет связи с HA');

  // сводка
  let lvl = 'ok', t1 = 'Всё в норме', t2 = '';
  if (alarm) {
    lvl = 'alarm';
    const why = [];
    if (hot) why.push(`перегрев ${f(t)} °C`);
    if (smoke) why.push('дым или газ');
    if (leak) why.push('протечка воды');
    t1 = 'Тревога: ' + (why.join(', ') || 'смотрите датчики');
    t2 = on(E.mute) ? 'Звук на станции выключен' : 'На станции звучит сирена';
  } else if (warm) {
    lvl = 'warn'; t1 = `Жарко: ${f(t)} °C`; t2 = `Выше порога ${f(tw)} °C. Тревога начнётся с ${f(tc)} °C`;
  } else if (on(E.batLow)) {
    lvl = 'warn'; t1 = 'Аккумуляторы почти разряжены'; t2 = 'Верните питание от сети';
  } else if (!mains && sol) {
    t1 = 'Питание от солнечной панели';
    t2 = solChg ? `Сети нет, солнце заряжает аккумуляторы: ${f(num(E.bat), 0)} %` : 'Сети нет, аккумуляторы заряжены от солнца';
  } else if (!mains) {
    lvl = 'warn'; t1 = 'Нет питания от сети'; t2 = `Станция работает от аккумуляторов, заряд ${f(num(E.bat), 0)} %`;
  } else if (Number.isFinite(t)) {
    t2 = `Температура ${f(t)} °C, порог ${f(tw)} °C. Дыма и протечки нет`;
  } else {
    t1 = has(E.t) ? 'Нет данных с датчика температуры' : 'Жду данные со станции…';
  }
  if (!fresh && lastEvent) { lvl = 'warn'; t1 = 'Нет связи со станцией'; t2 = 'Показаны последние полученные данные. Страница переподключится сама'; }
  cls('#banner', 'st-banner', lvl);
  setHTML('#b-ic', ICON[lvl]);
  setText('#b-t1', t1);
  setText('#b-t2', t2);
  const chip = (dot, text) => `<span class="chip"><span class="dot ${dot}"></span>${text}</span>`;
  setHTML('#b-chips', [
    has(E.hot) && chip(hot ? 'alarm' : warm ? 'warn' : 'ok', hot ? 'перегрев' : warm ? 'жарко' : 'не жарко'),
    has(E.smoke) && chip(smoke ? 'alarm' : 'ok', smoke ? 'дым' : 'дыма нет'),
    has(E.leak) && chip(leak ? 'alarm' : 'ok', leak ? 'протечка' : 'сухо'),
  ].filter(Boolean).join(''));
  const muteBtn = $('#b-mute');
  muteBtn.classList.toggle('st-hidden', !(alarm && has(E.mute) && !on(E.mute)));

  // температура
  const tl = hot ? 'alarm' : warm ? 'warn' : 'ok';
  setHTML('#t-val', Number.isFinite(t) ? `${f(t)}<small>°C</small>` : '—');
  cls('#t-val', 'big num', Number.isFinite(t) ? tl : '');
  setText('#t-dht', has(E.tDht) ? `DHT22: ${f(num(E.tDht))} °C` : '');
  if (Number.isFinite(tw) && Number.isFinite(tc)) {
    const lo = Math.min(15, Math.floor((t || 15) - 2)), hi = Math.max(tc + 6, Math.ceil((t || 0) + 2));
    drawScale('#t-scale', t, lo, hi, [[lo, tw, 'z-ok'], [tw, tc, 'z-warn'], [tc, hi, 'z-alarm']],
      [[lo, `${lo}°`], [tw, `${f(tw)}°`], [tc, `${f(tc)}°`], [hi, `${hi}°`]]);
  }
  drawSpark('#t-spark', E.t, 1, '°C');

  // влажность
  show('#k-rh', has(E.rh));
  const rl = !Number.isFinite(rh) ? '' : rh < 30 || rh > 70 ? 'warn' : 'ok';
  setHTML('#rh-val', Number.isFinite(rh) ? `${f(rh, 0)}<small>%</small>` : '—');
  cls('#rh-val', 'big num', rl);
  drawScale('#rh-scale', rh, 0, 100, [[0, 30, 'z-warn'], [30, 70, 'z-ok'], [70, 100, 'z-warn']],
    [[0, '0'], [30, '30'], [70, '70'], [100, '100 %']]);
  drawSpark('#rh-spark', E.rh, 0, '%');

  // давление
  show('#k-p', has(E.pmm) || has(E.p));
  setHTML('#p-val', Number.isFinite(num(E.pmm)) ? `${f(num(E.pmm), 0)}<small>мм рт. ст.</small>` : '—');
  setText('#p-hpa', Number.isFinite(num(E.p)) ? `${f(num(E.p))} гПа` : '—');
  drawSpark('#p-spark', E.p, 1, 'гПа');

  // дым и газ
  const air = num(E.air), gas = num(E.gas), heaterOff = has(E.heater) && !on(E.heater);
  let gs = 'Дыма нет', gl = 'ok';
  if (smoke) { gs = 'Обнаружен дым или газ'; gl = 'alarm'; }
  else if (heaterOff) { gs = 'Датчик выключен'; gl = 'off'; }
  else if (!Number.isFinite(air)) { gs = 'Прогрев датчика…'; gl = 'off'; }
  setText('#gas-state', gs);
  cls('#gas-state', 'state', gl);
  if (Number.isFinite(gas)) {
    drawScale('#gas-scale', Math.min(air, 1.3), 0, 1.3, [[0, gas, 'z-alarm'], [gas, 1.3, 'z-ok']],
      [[0, '0'], [gas, `порог ${f(gas, 2)}`], [1.3, '1,3']]);
  }
  setText('#gas-air', Number.isFinite(air) ? `${f(air, 2)} (1,0 — чистый)` : '—');
  setText('#gas-ppm', Number.isFinite(num(E.ppm)) ? `${f(num(E.ppm), 0)} ppm` : '—');
  setText('#gas-raw', `${f(num(E.mqV), 2)} В · Rs ${f(num(E.mqRs), 1)} кОм`);

  // питание
  show('#k-pw', has(E.mains) || has(E.bat));
  const bat = num(E.bat);
  // зарядка: от солнца прошивка знает точно (вывод CHRG зарядки CN3791), от USB судит
  // по сети и напряжению (TP4056 не сообщает её ESP32)
  const chg = has(E.chg) ? on(E.chg) : mains && num(E.vbat) < 4.15;
  setHTML('#pw-state', mains ? (chg ? `${ICON.bolt}Заряжается` : 'От сети')
    : sol ? `${ICON.sun}${solChg ? 'Заряжается от солнца' : 'От солнца'}` : 'От аккумуляторов');
  cls('#pw-state', 'state', mains || sol ? 'ok' : on(E.batLow) ? 'alarm' : 'warn');
  show('#pw-chg-row', (mains || sol) && has(E.vbat));
  setText('#pw-chg', !chg ? 'закончена, аккумуляторы полные'
    : solChg ? (mains ? 'идёт от сети и солнца' : 'идёт от солнечной панели') : 'идёт');
  show('#pw-sol-row', has(E.sol));
  setText('#pw-sol', solChg ? 'даёт ток, заряжает' : sol ? 'светит, аккумуляторы полные' : 'нет солнца');
  $('#pw-batt-box').classList.toggle('chg', chg);
  show('#pw-bat-row', has(E.bat));
  setText('#pw-bat', Number.isFinite(bat) ? `${f(bat, 0)} %` : '—');
  const bb = $('#pw-batt');
  bb.style.width = `calc(${Number.isFinite(bat) ? bat : 0}% - 4px)`;
  bb.style.setProperty('--lvl', bb.style.width);
  bb.style.background = bat < 25 ? 'var(--alarm)' : bat < 50 ? 'var(--warn)' : 'var(--ok)';
  show('#pw-v-row', has(E.vbat));
  setText('#pw-v', `${f(num(E.vbat), 2)} В`);

  // сеть: Ethernet главный, Wi-Fi рядом или запасной
  const eth = on(E.eth), wifiUp = !!str(E.ip);
  const ip = (eth && str(E.ethIp)) || str(E.ip) || location.hostname;
  setText('#net-ip', ip);
  setText('#net-via', !has(E.eth) ? '' : eth ? 'по кабелю' : wifiUp ? 'по Wi-Fi' : '');
  show('#net-eth-row', has(E.eth));
  setHTML('#net-eth', eth ? `<span class="dot ok"></span>${esc(str(E.ethLink) || 'подключён')}` : '<span class="dim">нет кабеля</span>');
  const r = num(E.rssi);
  const bars = !Number.isFinite(r) ? 0 : r > -55 ? 4 : r > -65 ? 3 : r > -75 ? 2 : 1;
  const bc = bars >= 3 ? 'var(--ok)' : bars === 2 ? 'var(--warn)' : 'var(--alarm)';
  const bi = [0, 1, 2, 3].map((b) => `<i class="${b < bars ? 'on' : ''}" style="height:${5 + b * 3.5}px"></i>`).join('');
  const wOff = !wifiUp && eth && str(E.wMode) === 'Backup Only';
  setHTML('#net-wifi', wOff ? '<span class="dim">запасной, выключен</span>'
    : !wifiUp && has(E.eth) ? '<span class="dim">не подключён</span>'
    : `<span class="bars" style="color:${bc}">${bi}</span>${esc(str(E.ssid) || 'Wi-Fi')}${Number.isFinite(r) ? `, ${f(r, 0)} dBm` : ''}`);
  setText('#net-host', 'server-room-station.local');
  const mac = (eth && str(E.ethMac)) || str(E.mac);
  show('#net-mac-row', !!mac);
  setText('#net-mac', mac);
  const upNow = uptime == null ? NaN : uptime + (Date.now() - uptimeAt) / 1000;
  setText('#net-up', dur(upNow));
  setText('#foot-fw', has(E.fw) ? `Прошивка ESPHome ${str(E.fw)}` : '');

  renderSettings();
}

function renderSettings() {
  for (const k of ['tWarn', 'tCrit', 'gas']) {
    const e = S[E[k]], box = $(`#c-${k}`);
    box.classList.toggle('st-hidden', !e);
    if (!e) continue;
    const r = $(`#r-${k}`), d = k === 'gas' ? 2 : 1;
    if (e.min_value != null) { r.min = e.min_value; r.max = e.max_value; r.step = e.step; }
    if (!r._drag) { r.value = num(E[k]); setText(`#v-${k}`, `${f(num(E[k]), d)}${k === 'gas' ? '' : ' °C'}`); }
  }
  const pg = S[E.page];
  $('#c-page').classList.toggle('st-hidden', !pg);
  if (pg && pg.option) {
    const html = pg.option.map((o) => `<button data-o="${esc(o)}" class="${o === pg.value ? 'sel' : ''}">${esc(o)}</button>`).join('');
    setHTML('#page-seg', html);
  }
  const bl = S[E.bl];
  $('#c-bl').classList.toggle('st-hidden', !bl);
  if (bl) {
    const blOn = bl.state === 'ON', br = Math.round(((bl.brightness ?? 255) / 255) * 100);
    $('#bl-tg').classList.toggle('on', blOn);
    const rb = $('#r-bl');
    if (!rb._drag) { rb.value = br; setText('#v-bl', blOn ? `${br} %` : 'выкл'); }
    rb.disabled = !blOn;
  }
  $('#c-heater').classList.toggle('st-hidden', !has(E.heater));
  $('#heater-tg').classList.toggle('on', on(E.heater));
  $('#c-mute').classList.toggle('st-hidden', !has(E.mute));
  $('#mute-tg').classList.toggle('on', on(E.mute));
  $('#calib').classList.toggle('st-hidden', !has(E.calib));
  $('#restart').classList.toggle('st-hidden', !has(E.restart));

  // настройки сети: поля заполняются со станции, пока человек их не трогал
  show('#k-netset', has(E.ipMode) || has(E.wSsid));
  show('#c-ip', has(E.ipMode));
  if (!NET.dirty) {
    NET.mode = str(E.ipMode) || 'DHCP';
    for (const [fid, k] of FIELDS) { const el = $('#' + fid); if (document.activeElement !== el) el.value = str(E[k]); }
  }
  setHTML('#ipmode-seg', ['DHCP', 'Static'].map((o) =>
    `<button data-o="${o}" class="${o === NET.mode ? 'sel' : ''}">${o === 'DHCP' ? 'Автоматически (DHCP)' : 'Вручную'}</button>`).join(''));
  const manual = NET.mode === 'Static';
  document.querySelectorAll('#ip-fields input').forEach((i) => { i.disabled = !manual; });
  $('#ip-fields').classList.toggle('off', !manual);
  show('#c-wifi', has(E.wSsid));
  const wm = str(E.wMode) || 'Always On';
  setHTML('#wmode-seg', ['Always On', 'Backup Only'].map((o) =>
    `<button data-o="${o}" class="${o === wm ? 'sel' : ''}">${o === 'Always On' ? 'Всегда включён' : 'Запасной'}</button>`).join(''));
  const fs = $('#f-ssid');
  if (!NET.wdirty && document.activeElement !== fs) fs.value = str(E.wSsid) || str(E.ssid);
  $('#net-apply').disabled = NET.busy; $('#wifi-apply').disabled = NET.busy;
  // ответ станции: что применено, ошибка в адресе, как идёт подключение Wi-Fi
  const m = str(E.netMsg), bad = /^Ошибка|не подключился/.test(m), good = /^Сохранено|подключён к/.test(m);
  show('#net-msg', !!m);
  cls('#net-msg', 'netmsg', bad ? 'err' : good ? 'ok' : '');
  const link = NET.newIp && /^Сохранено/.test(m)
    ? ` Через полминуты откройте <a href="http://${esc(NET.newIp)}/">http://${esc(NET.newIp)}</a>` : '';
  setHTML('#net-msg', esc(m) + link);
}

window.station = { S, H, send, render: () => schedule() };   // для отладки из консоли браузера

let raf = 0;
const schedule = () => raf || (raf = requestAnimationFrame(() => { raf = 0; render(); }));

// ---------- элементы управления ----------
function wire() {
  for (const k of ['tWarn', 'tCrit', 'gas']) {
    const r = $(`#r-${k}`), d = k === 'gas' ? 2 : 1, u = k === 'gas' ? '' : ' °C';
    r.addEventListener('input', () => { r._drag = true; setText(`#v-${k}`, `${f(Number(r.value), d)}${u}`); });
    r.addEventListener('change', () => {
      r._drag = false;
      send(E[k], 'set', { value: r.value }, 'Порог сохранён');
    });
  }
  $('#page-seg').addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (b) send(E.page, 'set', { option: b.dataset.o }, 'Экран выбран');
  });
  $('#bl-tg').addEventListener('click', () => send(E.bl, S[E.bl]?.state === 'ON' ? 'turn_off' : 'turn_on'));
  const rb = $('#r-bl');
  rb.addEventListener('input', () => { rb._drag = true; setText('#v-bl', `${rb.value} %`); });
  rb.addEventListener('change', () => {
    rb._drag = false;
    send(E.bl, 'turn_on', { brightness: Math.round((rb.value / 100) * 255) });
  });
  $('#heater-tg').addEventListener('click', () => send(E.heater, on(E.heater) ? 'turn_off' : 'turn_on'));
  $('#mute-tg').addEventListener('click', () => send(E.mute, on(E.mute) ? 'turn_off' : 'turn_on'));
  $('#b-mute').addEventListener('click', () => send(E.mute, 'turn_on', null, 'Звук выключен'));
  $('#calib').addEventListener('click', () => {
    if (confirm('Калибровать MQ-2? Датчик должен быть в чистом воздухе и прогрет не меньше 3 минут.'))
      send(E.calib, 'press', null, 'Калибровка сохранена');
  });
  $('#restart').addEventListener('click', () => {
    if (confirm('Перезагрузить станцию? Она пропадёт из сети примерно на 20 секунд.'))
      send(E.restart, 'press', null, 'Станция перезагружается');
  });
  $('#ipmode-seg').addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (b) { NET.mode = b.dataset.o; NET.dirty = true; schedule(); }
  });
  for (const [fid] of FIELDS) $('#' + fid).addEventListener('input', (ev) => { NET.dirty = true; ev.target.classList.remove('bad'); });
  $('#net-apply').addEventListener('click', applyNet);
  $('#wmode-seg').addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (b) send(E.wMode, 'set', { option: b.dataset.o }, b.dataset.o === 'Always On' ? 'Wi-Fi всегда включён' : 'Wi-Fi теперь запасной');
  });
  $('#f-ssid').addEventListener('input', (ev) => { NET.wdirty = true; ev.target.classList.remove('bad'); });
  $('#f-pass').addEventListener('input', (ev) => ev.target.classList.remove('bad'));
  $('#f-pass').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') applyWifi(); });
  $('#wifi-apply').addEventListener('click', applyWifi);
  $('#stock').addEventListener('click', (ev) => {
    ev.preventDefault();
    const s = document.createElement('script');
    s.src = 'https://oi.esphome.io/v3/www.js';
    s.onerror = () => toast('Нет интернета, стандартная страница не загрузилась', true);
    s.onload = () => { $('.st').classList.add('st-hidden'); document.querySelector('esp-app')?.classList.add('on'); };
    document.body.append(s);
  });
}

// ---------- поток событий ----------
function onState(d) {
  const old = S[d.id] || {};
  S[d.id] = Object.assign(old, d);
  if (HIST.includes(d.id) && typeof d.value === 'number' && Number.isFinite(d.value)) {
    const h = (H[d.id] ||= []);
    h.push([Date.now(), d.value]);
    if (h.length > HIST_MAX) h.shift();
  }
  schedule();
}
function onLog(line) {
  const clean = line.replace(/\x1b\[[0-9;]*m/g, '');
  const lvl = (clean.match(/^\[([EWIDV])\]/) || [])[1] || 'D';
  LOG.push(`<span class="${lvl}">${esc(clean)}</span>`);
  if (LOG.length > 80) LOG.shift();
  const el = $('#log');
  const atEnd = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
  el.innerHTML = LOG.join('\n');
  if (atEnd) el.scrollTop = el.scrollHeight;
}
function connect() {
  if (window.STATION_DEMO) { window.STATION_DEMO.start({ onState, onLog, onPing }); return; }
  const es = new EventSource('/events');
  es.addEventListener('open', () => { linkUp = true; schedule(); });
  es.addEventListener('error', () => { linkUp = false; schedule(); });
  es.addEventListener('ping', (e) => onPing(e.data));
  es.addEventListener('state', (e) => { lastEvent = Date.now(); linkUp = true; onState(JSON.parse(e.data)); });
  es.addEventListener('log', (e) => onLog(e.data));
}
function onPing(data) {
  lastEvent = Date.now(); linkUp = true;
  if (data) {
    try {
      const j = JSON.parse(data);
      if (j.title) cfg = j;
      if (j.uptime != null) { uptime = j.uptime; uptimeAt = Date.now(); }
    } catch (e) { /* пустой ping */ }
  }
  schedule();
}

// ---------- старт ----------
function boot() {
  document.documentElement.lang = 'ru';
  if (!document.querySelector('meta[name=viewport]')) {
    const m = document.createElement('meta');
    m.name = 'viewport'; m.content = 'width=device-width, initial-scale=1';
    document.head.append(m);
  }
  build();
  wire();
  connect();
  setInterval(schedule, 5000);  // «работает N мин» и проверка связи
  schedule();
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
