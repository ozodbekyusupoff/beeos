#!/usr/bin/python3
"""BeeOS tizim xizmati: sahifani beradi va /api/ buyruqlarini bajaradi. Faqat shu kompyuterdan, oddiy foydalanuvchi huquqi bilan."""
import glob, json, os, re, shutil, subprocess, sys, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

PORT = 4711
ORIGIN = f'http://127.0.0.1:{PORT}'
WEB = os.environ.get('BEEOS_WEB', '/usr/share/beeos')
HOME = os.path.join(os.path.expanduser('~'), 'Fayllar')
MAIN = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src blob:; connect-src 'self' https://beeos.web.app; frame-src 'self' https:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
APP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:; form-action 'none'; base-uri 'none'; frame-ancestors 'self'"

def sh(*a, t=15, inp=None):
    try: r = subprocess.run(a, capture_output=True, text=True, timeout=t, input=inp, env={**os.environ, 'LC_ALL': 'C.UTF-8'})
    except FileNotFoundError: raise ValueError('Tizimda kerakli dastur yo‘q: ' + a[0])
    except subprocess.TimeoutExpired: raise ValueError('Qurilma javob bermadi')
    if r.returncode: raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1][:180] if (r.stderr or r.stdout).strip() else 'Buyruq bajarilmadi')
    return r.stdout

def system(d): return bool(set(d.get('mountpoints') or []) & {'/', '/boot', '/boot/efi', '/run/live/medium'}) or any(system(c) for c in d.get('children') or [])
def usb():
    out = []
    def walk(d, hot):
        if system(d): return  # BeeOS yonib turgan diskni uzib yoki yozib bo‘lmasin
        hot = hot or d.get('hotplug') or d.get('rm') or d.get('tran') == 'usb'
        if hot and d.get('fstype') and d['fstype'] not in ('crypto_LUKS', 'swap', 'LVM2_member'): out.append(d)
        for c in d.get('children') or []: walk(c, hot)
    for d in json.loads(sh('lsblk', '-J', '-b', '-o', 'PATH,LABEL,SIZE,FSTYPE,MOUNTPOINTS,HOTPLUG,RM,TRAN'))['blockdevices']: walk(d, False)
    return out
def mp(d): return next((m for m in d.get('mountpoints') or [] if m), None)

def roots(_=None):
    os.makedirs(HOME, exist_ok=True); s = shutil.disk_usage(HOME)
    out = [dict(name='Shu kompyuter', path=HOME, disk=True, free=s.free, total=s.total)]
    for d in usb():
        m = mp(d); u = shutil.disk_usage(m) if m else None
        out.append(dict(name=d.get('label') or 'Fleshka', path=m or d['path'], usb=True, mounted=bool(m), free=u and u.free, total=u.total if u else d['size']))
    return out
def inside(p):
    p = os.path.realpath(p)
    for r in [HOME] + [mp(d) for d in usb() if mp(d)]:
        r = os.path.realpath(r)
        if p == r or p.startswith(r + os.sep): return p
    raise ValueError('Bu joyga ruxsat yo‘q')
def device(p):
    for d in usb():
        if p in (d['path'], mp(d)): return d
    raise ValueError('Qurilma topilmadi')

def ls(b):
    out = []
    with os.scandir(inside(b['path'])) as it:
        for e in it:
            if e.name.startswith('.') or e.is_symlink(): continue
            try: s = e.stat(); out.append(dict(name=e.name, path=e.path, dir=e.is_dir(), size=s.st_size, mtime=int(s.st_mtime * 1000)))
            except OSError: pass
            if len(out) >= 5000: break
    return out
def mount(b):
    d = device(b['path'])
    if not mp(d): sh('udisksctl', 'mount', '--no-user-interaction', '-b', d['path'], '-o', 'nosuid,nodev,noexec')
    return dict(path=mp(device(d['path'])))
def eject(b):
    d = device(b['path']); sh('udisksctl', 'unmount', '--no-user-interaction', '-b', d['path'], t=60)
    return {}

def power(b):
    c = {'off': 'poweroff', 'restart': 'reboot', 'sleep': 'suspend'}.get(b.get('do'))
    if not c: raise ValueError('Noma’lum buyruq')
    sh('systemctl', c); return {}
def pct(b):
    v = b.get('set')
    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100): raise ValueError('Qiymat noto‘g‘ri')
    return v
def volume(b):
    v = pct(b)
    if v is not None: sh('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', f'{v / 100:.2f}'); return dict(value=v)
    return dict(value=round(float(sh('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@').split()[1]) * 100))
def bright(b):
    v = pct(b)
    if v is not None: sh('brightnessctl', '-c', 'backlight', 'set', f'{max(5, int(v))}%'); return dict(value=v)
    return dict(value=int(sh('brightnessctl', '-c', 'backlight', '-m').split(',')[3].rstrip('%')))

def known(): return set(re.sub(r'\\(.)', r'\1', x) for x in sh('nmcli', '-t', '-f', 'NAME', 'connection', 'show').splitlines())
def wifi(_):
    k, best = known(), {}
    for l in sh('nmcli', '-t', '-f', 'ACTIVE,SIGNAL,SECURITY,SSID', 'device', 'wifi', 'list', '--rescan', 'auto', t=30).splitlines():
        a, s, sec, ssid = (re.sub(r'\\(.)', r'\1', x) for x in re.split(r'(?<!\\):', l, maxsplit=3))
        n = dict(ssid=ssid, signal=int(s or 0), secure=sec not in ('', '--'), active=a == 'yes', known=ssid in k)
        if ssid and (ssid not in best or (n['active'], n['signal']) > (best[ssid]['active'], best[ssid]['signal'])): best[ssid] = n
    return sorted(best.values(), key=lambda n: (-n['active'], -n['signal']))
def wifi_connect(b):
    ssid, pw = str(b.get('ssid', '')), str(b.get('pass') or '')
    if not ssid or ssid.startswith('-'): raise ValueError('Tarmoq nomi noto‘g‘ri')
    if not pw and ssid in known(): sh('nmcli', 'connection', 'up', 'id', ssid, t=45); return {}
    try: sh('nmcli', *(['--ask'] if pw else []), 'device', 'wifi', 'connect', ssid, t=45, inp=pw + '\n' if pw else None)  # parol jarayonlar ro‘yxatida ko‘rinmasin
    except ValueError:
        if pw: subprocess.run(['nmcli', 'connection', 'delete', 'id', ssid], capture_output=True)
        raise ValueError('Ulanib bo‘lmadi. Parolni tekshiring.')
    return {}

MAC = re.compile(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}')
def btlist(*a): return {m[0]: l.split(m[0], 1)[1].strip() for l in sh('bluetoothctl', 'devices', *a).splitlines() if (m := MAC.search(l))}
def bt(_):
    sh('bluetoothctl', 'power', 'on')
    subprocess.run(['bluetoothctl', '--timeout', '8', 'scan', 'on'], capture_output=True, timeout=20)
    p, c = btlist('Paired'), btlist('Connected')
    return [dict(mac=m, name=n, paired=m in p, connected=m in c) for m, n in btlist().items() if n and n.replace('-', ':') != m]
def bt_connect(b):
    m = str(b.get('mac', ''))
    if not MAC.fullmatch(m): raise ValueError('Manzil noto‘g‘ri')
    if m not in btlist('Paired'): sh('bluetoothctl', '--agent', 'NoInputNoOutput', 'pair', m, t=40)
    sh('bluetoothctl', 'trust', m); sh('bluetoothctl', 'connect', m, t=30); return {}

def open_url(b):
    u = str(b.get('url', ''))
    if urlsplit(u).scheme not in ('http', 'https'): raise ValueError('Faqat http va https ochiladi')
    subprocess.Popen(['chromium', '--user-data-dir=' + os.path.expanduser('~/.bee-brauzer'), '--ozone-platform=wayland', '--no-first-run', '--password-store=basic', '--new-window', u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {}
def info(_):
    c = ['wifi', 'bt', 'volume', 'eject', 'sleep']
    if glob.glob('/sys/class/backlight/*'): c.append('bright')
    return dict(os='linux', name='BeeOS', can=c, live=os.path.exists('/run/live/medium'))

API = dict(info=info, roots=roots, ls=ls, mount=mount, eject=eject, power=power, volume=volume, bright=bright, wifi=wifi, wifi_connect=wifi_connect, bt=bt, bt_connect=bt_connect, open=open_url)

class H(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def __init__(s, *a): super().__init__(*a, directory=WEB)
    def log_message(s, *a): pass
    def end_headers(s):
        s.send_header('Content-Security-Policy', APP if urlsplit(s.path).path == '/live/app.html' else MAIN)
        s.send_header('X-Content-Type-Options', 'nosniff'); s.send_header('Referrer-Policy', 'no-referrer'); s.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def list_directory(s, p): s.send_error(404)
    def do_GET(s):
        if s.headers.get('Host') != f'127.0.0.1:{PORT}': return s.send_error(403)
        super().do_GET()
    def out(s, code, body, kind):
        s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body))); s.end_headers(); s.wfile.write(body)
    def do_POST(s):
        # Begona sayt so‘rovi: Origin boshqa yoki X-Bee yo‘q. Host tekshiruvi DNS almashtirishdan saqlaydi.
        if s.headers.get('Host') != f'127.0.0.1:{PORT}' or s.headers.get('Origin') != ORIGIN or s.headers.get('X-Bee') != '1':
            s.close_connection = True; return s.out(403, b'Ruxsat yo\xe2\x80\x98q', 'text/plain; charset=utf-8')
        u, n = urlsplit(s.path), int(s.headers.get('Content-Length') or 0); name = u.path.removeprefix('/api/')
        try:
            if name == 'write': return s.write_file({k: v[0] for k, v in parse_qs(u.query).items()}, n)
            if n > 65536: s.close_connection = True; raise ValueError('So‘rov juda katta')
            b = json.loads(s.rfile.read(n) or b'{}')
            if name == 'read':
                p = inside(b['path'])
                if not os.path.isfile(p): raise ValueError('Bu fayl emas')
                with open(p, 'rb') as f:
                    s.send_response(200); s.send_header('Content-Type', 'application/octet-stream'); s.send_header('Content-Length', str(os.fstat(f.fileno()).st_size)); s.end_headers(); shutil.copyfileobj(f, s.wfile)
                return
            if name not in API: return s.out(404, b'?', 'text/plain')
            s.out(200, json.dumps(API[name](b)).encode(), 'application/json')
        except BrokenPipeError: pass
        except PermissionError: s.out(400, 'Bu joyga ruxsat yo‘q'.encode(), 'text/plain; charset=utf-8')
        except (ValueError, KeyError, OSError, TypeError, IndexError, AttributeError) as e: s.out(400, str(e).encode()[:400], 'text/plain; charset=utf-8')
    def write_file(s, q, n):
        s.close_connection = True; d, name = inside(q['path']), q['name']
        if not name or '/' in name or '\0' in name or name.startswith('.') or not os.path.isdir(d): raise ValueError('Fayl nomi noto‘g‘ri')
        base, ext = os.path.splitext(name); i = 1; p = os.path.join(d, name)
        while True:
            try: f = open(p, 'xb'); break  # mavjud fayl ustiga hech qachon yozilmaydi
            except FileExistsError: i += 1; p = os.path.join(d, f'{base} ({i}){ext}')
        try:
            with f:
                while n > 0:
                    c = s.rfile.read(min(n, 1 << 20))
                    if not c: raise ValueError('Fayl to‘liq kelmadi')
                    f.write(c); n -= len(c)
                f.flush(); os.fsync(f.fileno())
        except BaseException: os.unlink(p); raise
        s.out(200, b'{}', 'application/json')

if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
