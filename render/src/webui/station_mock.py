"""Mock of the station's web_server v3 with the custom page (esphome/web/): index built like
esphome/components/web_server build_index_html (css_include + js_include, js_url ""),
SSE /events like web_server.cpp, and the POST REST API changing the mock state."""
import json, queue, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mock as M  # entity list, values and JSON builders of the first mock

UI = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else Path(__file__).resolve().parents[3] / "esphome" / "web"
INDEX = ('<!DOCTYPE html><html><head><meta charset=UTF-8><link rel=icon href=data:>'
         '<link rel=stylesheet href=/0.css></head><body><script type=module src=/0.js></script>'
         '<esp-app></esp-app></body></html>').encode()
CLIENTS, LOCK = [], threading.Lock()
BY_ID = {f"{e['domain']}/{e['name']}": e for e in M.ENT}
if '--alarm' in sys.argv:
    M.VAL.update({'Temperature': 32.6, 'Overheat Warning': True, 'Overheat Critical': True, 'Any Alarm': True,
                  'Mains Power': False, 'Battery': 81, 'Battery Voltage': 3.98})
if '--charge' in sys.argv:
    M.VAL.update({'Battery': 62, 'Battery Voltage': 3.97, 'Battery Charging': True})
if '--solar' in sys.argv:   # no mains, the panel charges the cells
    M.VAL.update({'Mains Power': False, 'Solar Power': True, 'Solar Charging': True, 'Battery Charging': True,
                  'Battery': 48, 'Battery Voltage': 4.02})
if '--warn' in sys.argv:
    M.VAL.update({'Temperature': 28.4, 'Overheat Warning': True})
if '--nocable' in sys.argv:
    M.VAL.update({'Ethernet': False, 'Ethernet IP': '', 'Ethernet Link': 'нет связи'})
if '--static' in sys.argv:
    M.VAL.update({'Ethernet IP Mode': 'Static', 'Static IP': '192.168.1.50', 'Static Gateway': '192.168.1.1',
                  'Network Settings Status': 'Ethernet: свой IP 192.168.1.50'})


def ip4(s):
    p = s.strip().split('.')
    if len(p) != 4 or not all(x.isdigit() and int(x) <= 255 for x in p):
        return None
    return int.from_bytes(bytes(map(int, p)), 'big')


def apply_net():
    # та же проверка, что у кнопки Apply Network Settings в прошивке
    V = M.VAL
    if V['Ethernet IP Mode'] == 'DHCP':
        return 'Сохранено: DHCP. Перезагрузка...'
    ip, mask, gw = ip4(V['Static IP']), ip4(V['Static Subnet']), ip4(V['Static Gateway'])
    if not ip or ip >> 24 == 127 or ip >> 28 >= 14:
        return 'Ошибка: неверный IP-адрес'
    inv = (~mask & 0xFFFFFFFF) if mask is not None else 1
    if mask is None or inv & (inv + 1) or mask < 0xFF000000 or inv < 3:
        return 'Ошибка: неверная маска (например 255.255.255.0)'
    if ip & inv in (0, inv):
        return 'Ошибка: этот IP — адрес самой подсети, возьмите другой'
    if gw is None or gw == ip or gw & mask != ip & mask:
        return 'Ошибка: шлюз должен быть в той же подсети, что и IP'
    if V['Static DNS'].strip() and not ip4(V['Static DNS']):
        return 'Ошибка: неверный DNS (можно оставить пустым)'
    return f"Сохранено: свой IP {V['Static IP']}. Перезагрузка..."


def broadcast(e):
    msg = M.sse('state', json.dumps(M.entity_json(e, False), ensure_ascii=False))
    with LOCK:
        for q in CLIENTS:
            q.put(msg)


_orig = M.entity_json


def entity_json(e, full=True):
    j = _orig(e, full)
    if e['domain'] == 'light':  # backlight state follows the POSTs
        on = M.VAL.get('_bl_on', True)
        j.update(state='ON' if on else 'OFF', value='ON' if on else 'OFF', brightness=M.VAL.get('_bl', 204))
    return j


M.entity_json = entity_json


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def reply(self, code, body=b'', ctype='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        u = urlsplit(self.path)
        parts = unquote(u.path).strip('/').split('/')
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if len(parts) != 3 or f'{parts[0]}/{parts[1]}' not in BY_ID:
            return self.reply(404)
        dom, name, act = parts
        e = BY_ID[f'{dom}/{name}']
        if dom == 'number' and act == 'set':
            M.VAL[name] = float(q['value'])
        elif dom == 'select' and act == 'set':
            M.VAL[name] = q['option']
        elif dom == 'switch':
            M.VAL[name] = {'turn_on': True, 'turn_off': False, 'toggle': not M.VAL.get(name)}[act]
        elif dom == 'light':
            M.VAL['_bl_on'] = act == 'turn_on' or (act == 'toggle' and not M.VAL.get('_bl_on', True))
            if 'brightness' in q:
                M.VAL['_bl'] = int(q['brightness'])
        elif dom == 'text' and act == 'set':
            M.VAL[name] = q.get('value', '')
        elif dom == 'button' and act == 'press':
            status = None
            if name == 'Apply Network Settings':
                status = apply_net()
            elif name == 'Connect WiFi':
                status = f"Wi-Fi: подключён к {M.VAL['WiFi Network']}, сохранено" if M.VAL['WiFi Network'] else 'Ошибка: впишите имя сети Wi-Fi'
                M.VAL['WiFi Password'] = ''
                broadcast(BY_ID['text/WiFi Password'])
            if status:
                M.VAL['Network Settings Status'] = status
                broadcast(BY_ID['text_sensor/Network Settings Status'])
        else:
            return self.reply(404)
        broadcast(e)
        self.reply(200)

    def do_GET(self):
        if self.path == '/0.js':
            return self.reply(200, (UI / 'station.js').read_bytes(), 'text/javascript')
        if self.path == '/0.css':
            return self.reply(200, (UI / 'station.css').read_bytes(), 'text/css')
        if not self.path.startswith('/events'):
            return self.reply(200, INDEX, 'text/html')
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        q = queue.Queue()
        w = self.wfile
        cfg = {'title': 'Серверная', 'comment': '', 'ota': False, 'log': True, 'lang': 'en',
               'uptime': int(time.time() - M.START)}
        try:
            w.write(M.sse('ping', json.dumps(cfg, ensure_ascii=False), 1, 30000))
            for n, wt in M.GROUPS.values():
                w.write(M.sse('sorting_group', json.dumps({'name': n, 'sorting_weight': wt}, ensure_ascii=False)))
            for e in M.ENT:
                w.write(M.sse('state', json.dumps(M.entity_json(e), ensure_ascii=False)))
            for line in M.LOGS:
                w.write(M.sse('log', line))
            w.flush()
            with LOCK:
                CLIENTS.append(q)
            last = time.time()
            while True:
                try:
                    w.write(q.get(timeout=1))
                except queue.Empty:
                    pass
                if time.time() - last > 10:
                    last = time.time()
                    w.write(M.sse('ping', json.dumps({'uptime': int(time.time() - M.START)})))
                w.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with LOCK:
                if q in CLIENTS:
                    CLIENTS.remove(q)


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
