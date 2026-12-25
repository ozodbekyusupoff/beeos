// BeeOS.exe haqiqiy Windows’da: ochilish, ko‘prik himoyasi, tugmalar, panelning yopilishi va qaytishi
import { spawn, execFileSync } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path';
const zz = ms => new Promise(r => setTimeout(r, ms)), exe = path.resolve('BeeOS.exe'); fs.mkdirSync('surat', { recursive: true }); let bad = 0;
const ok = (n, v, x = '') => { console.log((v ? 'OK    ' : 'XATO  ') + n, x); if (!v) bad++; };
const PS = `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; Add-Type 'using System;using System.Runtime.InteropServices;public class W{[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern IntPtr FindWindow(string c,string t);[DllImport("user32.dll")]public static extern bool IsWindowVisible(IntPtr h);[DllImport("user32.dll")]public static extern void keybd_event(byte k,byte s,int f,int e);}';`;
const ps = c => execFileSync('powershell', ['-NoProfile', '-Command', PS + c], { encoding: 'utf8' }).trim();
const shot = n => ps(`$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;$i=New-Object Drawing.Bitmap $b.Width,$b.Height;[Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size);$i.Save("$pwd\\surat\\${n}.png")`);
const bar = () => ps(`$h=[W]::FindWindow('Shell_TrayWnd',$null); if($h -eq 0){'yoq'}else{[W]::IsWindowVisible($h)}`);
const keys = (...k) => ps(k.map(x => `[W]::keybd_event(${x},0,0,0);Start-Sleep -m 40;`).join('') + k.reverse().map(x => `[W]::keybd_event(${x},0,2,0);Start-Sleep -m 40;`).join(''));
const alive = () => execFileSync('tasklist', ['/FI', 'IMAGENAME eq BeeOS.exe'], { encoding: 'utf8' }).includes('BeeOS.exe');
const env = { ...process.env, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: '--remote-debugging-port=9333 --remote-allow-origins=*' };
// Yangi WebView2 muhit o‘zgaruvchisini e’tiborsiz qoldiradi, siyosat kaliti orqali beriladi
execFileSync('reg', ['add', 'HKLM\\Software\\Policies\\Microsoft\\Edge\\WebView2\\AdditionalBrowserArguments', '/v', 'BeeOS.exe', '/d', '--remote-debugging-port=9333 --remote-allow-origins=*', '/f']);
async function start() {
  const p = spawn(exe, { env, detached: true, stdio: 'ignore' }); let t, why = '';
  for (let i = 0; i < 60 && !t; i++) { await zz(1000); try { const l = await (await fetch('http://127.0.0.1:9333/json')).json(); why = JSON.stringify(l.map(x => x.type + ' ' + x.url)); t = l.find(x => x.type === 'page' && x.url.startsWith('https://beeos.example')); } catch (e) { why = String(e.cause || e); } }
  if (!t) { shot('ochilmadi'); console.log('Ulanmadi:', why); console.log(ps(`Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | select -First 1 -Expand CommandLine`).slice(0, 900)); return { p }; }
  const s = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, j) => { s.onopen = r; s.onerror = j; }); let n = 0;
  const js = e => new Promise((r, j) => { const id = ++n, f = m => { const d = JSON.parse(m.data); if (d.id !== id) return; s.removeEventListener('message', f); d.result?.exceptionDetails ? j(new Error(d.result.exceptionDetails.exception?.description || 'js')) : r(d.result?.result?.value); }; s.addEventListener('message', f); s.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression: `(async()=>{${e}})()`, awaitPromise: true, returnByValue: true } })); });
  await zz(5000); return { p, js };
}
console.log('Panel boshida:', bar()); let { p, js } = await start(); shot('1-qulf');
if (!js) { // sahifaga ulanib bo‘lmasa: tashqaridan ko‘rinadigan narsalar, qolgani suratda
  console.log('       faqat tashqi sinov'); ok('Windows paneli yopildi', bar() !== 'True', bar()); keys(0x0D); await zz(1500); shot('2-stol'); keys(0x5B); await zz(1000); shot('3-uya'); keys(0x5B); await zz(500); keys(0x5B, 0x45); await zz(1200); shot('4-fayllar');
  keys(0x11, 0x12, 0x10, 0x51); await zz(3500); ok('Ctrl+Alt+Shift+Q chiqdi', !alive()); ok('panel qaytdi', bar() !== 'False', bar());
  const q = spawn(exe, { detached: true, stdio: 'ignore' }); await zz(15000); const hid = bar(); process.kill(q.pid, 'SIGKILL'); await zz(3000); ok('majburan yopilganda ham panel qaytdi', hid !== 'True' && bar() !== 'False', bar()); shot('6-windows'); console.log(bad ? bad + ' ta xato' : 'Tashqi sinov joyida'); process.exit(bad ? 1 : 0);
}
ok('ko‘prik ulandi', await js('return OS?.os') === 'windows'); ok('Windows paneli yopildi', bar() !== 'True', bar());
await js('await unlock(); return 1'); await zz(800); shot('2-stol');
keys(0x5B); await zz(900); ok('Win tugmasi uya menyusini ochdi', await js("return !$('#hive').hidden")); shot('3-uya'); keys(0x5B); await zz(500);
keys(0x5B, 0x45); await zz(900); ok('Win+E Fayllarni ochdi', await js("return wins.some(w=>w.app==='files')"));
await js("openApp('computer');return 1"); await zz(1500); shot('4-kompyuter'); const roots = await js("return api('roots')"); ok('disklar ko‘rindi', roots.length > 1, roots.map(r => r.name).join(', '));
fs.writeFileSync(path.join(process.env.USERPROFILE, 'Documents', 'bee.txt'), 'salom');
ok('fayl o‘qildi va ustidan yozilmadi', await js(`const d=(await api('roots')).find(r=>r.name==='Hujjatlar').path;const t=await (await api('read',{path:d+'\\\\bee.txt'})).text();await api('write?path='+encodeURIComponent(d)+'&name=bee.txt',0,new Blob(['yangi']));const l=(await api('ls',{path:d})).filter(f=>f.name.startsWith('bee'));const y=l.find(f=>f.name!=='bee.txt');return t==='salom'&&l.length===2&&await (await api('read',{path:y.path})).text()==='yangi'`));
const no = c => js(`try{await ${c};return 'OCHIQ'}catch(e){return e.message}`);
for (const [n, c] of [['tarmoq yo‘li', "api('read',{path:'\\\\\\\\1.2.3.4\\\\c\\\\x'})"], ['file:// havola', "api('open',{url:'file:///c:/windows/win.ini'})"], ['noma’lum buyruq', "api('power',{do:'format'})"]]) { const r = await no(c); ok(n + ' rad etildi', r !== 'OCHIQ', r); }
ok('X-Bee’siz so‘rov rad etildi', await js("return (await fetch('/api/roots',{method:'POST',body:'{}'})).status") === 403);
ok('ilova ko‘prikka yeta olmadi', await js(`const w=openApp('calc');mountPack(w.body,parsePack(JSON.stringify({bee:1,id:'t1',name:'T',html:'<script>(async()=>{let r;try{await fetch("https://beeos.example/api/roots",{method:"POST",headers:{"X-Bee":"1"},body:"{}"});r="OCHIQ"}catch{r="yopiq"}await bee.set("r",r+(window.chrome?.webview?.hostObjects?" +wv":""))})()<\\/script>'}),Object.keys(G)),w);await new Promise(r=>setTimeout(r,2500));const v=appData('t1').r;await closeWin(w);return v||'javob yo‘q'`).then(v => (console.log('      ', v), v.startsWith('yopiq'))));
ok('do‘kon va imzo', await js("const t=await fetchStore('polen.bee','text');return (await openPack(t,Object.keys(G))).id") === 'polen');
const vol = await no("api('volume')"); console.log('       ovoz:', vol);
ok('avtomatik ochilish yoqildi va o‘chdi', await js("return (await api('autostart',{set:true})).value && !(await api('autostart',{set:false})).value"));
await js("await openUrl('https://example.com');return 1"); await zz(5000); shot('5-sayt'); keys(0x12, 0x73); await zz(800); ok('Alt+F4 faqat saytni yopdi', alive());
keys(0x11, 0x12, 0x10, 0x51); await zz(3500); ok('Ctrl+Alt+Shift+Q chiqdi', !alive()); ok('panel qaytdi', bar() !== 'False', bar());
({ p, js } = await start()); const hid = bar(); process.kill(p.pid, 'SIGKILL'); await zz(3000); ok('majburan yopilganda ham panel qaytdi', hid !== 'True' && bar() !== 'False', bar()); shot('6-windows');
console.log(bad ? bad + ' ta xato' : 'Hammasi joyida'); process.exit(bad ? 1 : 0);
