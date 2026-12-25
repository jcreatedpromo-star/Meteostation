"""Mock of the station's ESPHome web_server v3: serves the real UI page and an SSE /events
stream built the same way web_server.cpp builds it (ping -> sorting groups -> states -> logs)."""
import json, random, sys, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).parent
PAGE = (HERE / 'index.html').read_bytes()
ENT = json.loads((HERE / 'entities.json').read_text())
GROUPS = {'grp_alarm': ('Тревоги', 10), 'grp_climate': ('Климат', 20), 'grp_gas': ('Дым и газ (MQ-2)', 30),
          'grp_power': ('Питание и аккумулятор', 40), 'grp_net': ('Сеть', 50), 'grp_netcfg': ('Настройки сети', 55),
          'grp_settings': ('Настройки', 60)}
CAT = {'': 0, 'config': 1, 'diagnostic': 2}
START = time.time() - 273_604  # ~3 days of uptime

# example values (what a healthy server room would show)
VAL = {
    'Temperature': 23.4, 'Humidity': 45, 'Temperature DHT22': 23.1, 'Pressure': 1004.2, 'Pressure mmHg': 753, 'MQ-2 Voltage': 0.41, 'MQ-2 Rs': 9.85,
    'Air Quality Ratio': 0.98, 'Smoke Estimate': 12, 'Battery Voltage': 4.19, 'Battery': 100, 'Battery Charging': False, 'Solar Power': False, 'Solar Charging': False, 'WiFi Signal': -58,
    'Status': True, 'Mains Power': True, 'Battery Low': False, 'Water Leak': False,
    'Overheat Warning': False, 'Overheat Critical': False, 'Smoke': False, 'Any Alarm': False,
    'IP Address': '192.168.1.57', 'WiFi SSID': 'HomeNet', 'MAC Address': 'A4:CF:12:8B:3E:70',
    'Firmware Version': '2026.9.1', 'Temp Warn Threshold': 27.0, 'Temp Critical Threshold': 32.0,
    'Gas Alarm Threshold': 0.6, 'Display Page': 'Авто', 'MQ-2 Heater': True, 'Alarm Mute': False,
    # Ethernet (плата v1.2) и настройки сети
    'Ethernet': True, 'Ethernet IP': '192.168.1.50', 'Ethernet Link': '100 Мбит/с', 'Ethernet MAC': 'A4:CF:12:8B:3E:73',
    'Ethernet IP Mode': 'DHCP', 'Static IP': '', 'Static Subnet': '255.255.255.0', 'Static Gateway': '', 'Static DNS': '',
    'WiFi Mode': 'Always On', 'WiFi Network': '', 'WiFi Password': '', 'Network Settings Status': 'Ethernet: адрес по DHCP',
}
if '--alarm' in sys.argv:  # overheat scenario
    VAL.update({'Temperature': 28.6, 'Overheat Warning': True, 'Any Alarm': True})
JITTER = {'Temperature': 0.3, 'Humidity': 2, 'Temperature DHT22': 0.3, 'Pressure': 0.4, 'Pressure mmHg': 0.6, 'MQ-2 Voltage': 0.03, 'MQ-2 Rs': 0.4,
          'Air Quality Ratio': 0.03, 'Smoke Estimate': 3, 'Battery Voltage': 0.02, 'WiFi Signal': 3}


def acc_of_step(s):
    t = f'{s:g}'
    return len(t.split('.')[1]) if '.' in t else 0


def fmt(v, acc, uom):
    s = f'{v:.{acc}f}'
    return f'{s} {uom}' if uom else s


def entity_json(e, full=True):
    d, n = e['domain'], e['name']
    j = {'id': f'{d}/{n}'}
    if full:
        j.update(domain=d, name=n, icon=e['icon'] or '', entity_category=CAT[e['cat'] or ''])
    v = VAL.get(n)
    if n == 'Uptime':
        v = int(time.time() - START)
    if d == 'sensor':
        j['value'] = v
        j['state'] = fmt(v, e['acc'] or 0, e['uom'])
    elif d == 'binary_sensor' or d == 'switch':
        j['value'] = bool(v)
        j['state'] = 'ON' if v else 'OFF'
        if d == 'switch' and full:
            j['assumed_state'] = False
    elif d == 'text':
        j['value'] = v
        j['state'] = '*' * len(v) if e['mode'] == 1 else v
        if full:
            j.update(min_length=0, max_length=e['mx'], pattern='', mode=e['mode'])
    elif d in ('text_sensor', 'select'):
        j['value'] = v
        j['state'] = v
        if d == 'select' and full:
            j['option'] = e['opts']
    elif d == 'number':
        a = acc_of_step(e['st'])
        j['value'] = f'{v:.{a}f}'
        j['state'] = fmt(v, a, e['uom'])
        if full:
            j.update(min_value=f"{e['mn']:.{a}f}", max_value=f"{e['mx']:.{a}f}", step=f"{e['st']:.{a}f}", mode=0)
            if e['uom']:
                j['uom'] = e['uom']
    elif d == 'light':
        j.update(value='ON', color_mode='brightness', state='ON', brightness=204, color={})
        if full:
            j['effects'] = ['None']
    if full:
        j['sorting_weight'] = e['w']
        j['sorting_group'] = GROUPS[e['grp']][0]
        if d == 'sensor' and e['uom']:
            j['uom'] = e['uom']
    return j


LOGS = [
    "\033[0;32m[I][app:100]: ESPHome version 2026.9.1 compiled on Oct 19 2026, 11:58:20\033[0m",
    f"\033[0;36m[D][sensor:131]: 'Temperature' >> {VAL['Temperature']} °C\033[0m",
    "\033[0;36m[D][sensor:131]: 'Temperature DHT22' >> 23.1 °C\033[0m",
    "\033[0;36m[D][sensor:131]: 'Humidity' >> 45 %\033[0m",
    "\033[0;36m[D][sensor:131]: 'Pressure' >> 1004.2 hPa\033[0m",
    "\033[0;36m[D][sensor:131]: 'Pressure mmHg' >> 753 mmHg\033[0m",
    "\033[0;36m[D][sensor:131]: 'MQ-2 Voltage' >> 0.41 V\033[0m",
    "\033[0;36m[D][sensor:131]: 'Smoke Estimate' >> 12 ppm\033[0m",
    "\033[0;36m[D][sensor:131]: 'Battery Voltage' >> 4.19 V\033[0m",
    "\033[0;36m[D][sensor:131]: 'Battery' >> 100 %\033[0m",
    "\033[0;36m[D][sensor:131]: 'WiFi Signal' >> -58 dBm\033[0m",
]


def sse(event, data, eid=None, retry=None):
    s = ''
    if retry:
        s += f'retry: {retry}\r\n'
    if eid is not None:
        s += f'id: {eid}\r\n'
    s += f'event: {event}\r\ndata: {data}\r\n\r\n'
    return s.encode()


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith('/events'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.end_headers()
            cfg = {'title': 'Серверная', 'comment': '', 'ota': False, 'log': True, 'lang': 'en',
                   'uptime': int(time.time() - START)}
            w = self.wfile
            try:
                w.write(sse('ping', json.dumps(cfg, ensure_ascii=False), int(time.time() * 1000) % 10**9, 30000))
                for name, wt in GROUPS.values():
                    w.write(sse('sorting_group', json.dumps({'name': name, 'sorting_weight': wt}, ensure_ascii=False)))
                for e in ENT:
                    w.write(sse('state', json.dumps(entity_json(e), ensure_ascii=False)))
                for line in LOGS:
                    w.write(sse('log', line))
                w.flush()
                # a short burst of state updates so the UI draws its small history charts
                rnd = random.Random(7)
                base = dict(VAL)
                for _ in range(14):
                    time.sleep(0.12)
                    for e in ENT:
                        n = e['name']
                        if e['domain'] == 'sensor' and n in JITTER:
                            VAL[n] = round(base[n] + rnd.uniform(-1, 1) * JITTER[n], e['acc'] or 0)
                            w.write(sse('state', json.dumps(entity_json(e, False), ensure_ascii=False)))
                    w.flush()
                VAL.update(base)
                for e in ENT:
                    if e['name'] in JITTER:
                        w.write(sse('state', json.dumps(entity_json(e, False), ensure_ascii=False)))
                w.flush()
                while True:
                    time.sleep(5)
                    w.write(sse('ping', '', int(time.time() * 1000) % 10**9))
                    w.flush()
            except (BrokenPipeError, ConnectionResetError):
                return
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(PAGE)))
            self.end_headers()
            self.wfile.write(PAGE)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8080
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
