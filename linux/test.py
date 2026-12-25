"""python3 linux/test.py — xizmat himoyasi: begona so‘rov, papkadan chiqib ketish, ustidan yozish."""
import http.client, json, os, sys, tempfile, threading
from http.server import ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(__file__)); import beeosd as B
def disk(*m, **k): return dict(path='/dev/sda', fstype='iso9660', rm=True, mountpoints=[None], children=[dict(path='/dev/sda1', fstype='vfat', mountpoints=list(m))], **k)
sh = B.sh; B.sh = lambda *a, **k: json.dumps(dict(blockdevices=[disk('/run/live/medium')])); assert B.usb() == []
B.sh = lambda *a, **k: json.dumps(dict(blockdevices=[disk(None)])); assert [d['path'] for d in B.usb()] == ['/dev/sda', '/dev/sda1']; B.sh = sh
t = tempfile.mkdtemp(); B.HOME = os.path.join(t, 'Fayllar'); os.makedirs(B.HOME); B.usb = lambda: []; B.WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
open(os.path.join(t, 'sir.txt'), 'w').write('sir'); open(os.path.join(B.HOME, 'a.txt'), 'w').write('salom'); os.symlink(os.path.join(t, 'sir.txt'), os.path.join(B.HOME, 'link'))
s = ThreadingHTTPServer(('127.0.0.1', 0), B.H); B.PORT = s.server_port; B.ORIGIN = f'http://127.0.0.1:{B.PORT}'; threading.Thread(target=s.serve_forever, daemon=True).start()
def q(path, body='{}', method='POST', **h):
    c = http.client.HTTPConnection('127.0.0.1', B.PORT); c.request(method, path, body if isinstance(body, (str, bytes)) else json.dumps(body), {'Origin': B.ORIGIN, 'X-Bee': '1', **{k.replace('_', '-'): v for k, v in h.items()}}); r = c.getresponse(); return r.status, r.read(), r
assert q('/api/info')[0] == 200
assert q('/api/info', Origin='https://yomon.example')[0] == 403 and q('/api/info', X_Bee='0')[0] == 403 and q('/api/info', Host='yomon.example')[0] == 403
assert q('/api/info', method='OPTIONS')[0] == 501
assert [f['name'] for f in json.loads(q('/api/ls', {'path': B.HOME})[1])] == ['a.txt']
assert q('/api/read', {'path': B.HOME + '/a.txt'})[1] == b'salom'
for p in (t + '/sir.txt', B.HOME + '/../sir.txt', B.HOME + '/link', '/etc/passwd', B.HOME + 'x'): assert q('/api/read', {'path': p})[0] == 400, p
w = f'/api/write?path={B.HOME}&name='
assert q(w + 'a.txt', b'yangi')[0] == 200 and open(B.HOME + '/a.txt').read() == 'salom' and open(B.HOME + '/a (2).txt').read() == 'yangi'
assert q(w + '..%2Fb', b'x')[0] == 400 and q(w + '.yashirin', b'x')[0] == 400 and q(f'/api/write?path={t}&name=b', b'x')[0] == 400
assert q('/api/power', {'do': 'rm'})[0] == 400 and q('/api/open', {'url': 'file:///etc/passwd'})[0] == 400 and q('/api/volume', {'set': 900})[0] == 400
r = q('/live/index.html', method='GET')[2]; assert r.status == 200 and "script-src 'self'" in r.headers['Content-Security-Policy']
assert "'unsafe-inline'" in q('/live/app.html', method='GET')[2].headers['Content-Security-Policy'].split('style')[0] and q('/live/', method='GET', Host='x')[0] == 403 and q('/live/js/', method='GET')[0] == 404
print('xizmat joyida')
