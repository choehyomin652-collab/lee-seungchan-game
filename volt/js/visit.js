// 어떤 기기로 접속했는지 계정 서버(Firestore 의 volt_devices)에 남겨요. 보는 곳은 devices.html (js/devices.js), 누가 볼 수 있는지는 저장소의 firestore.rules
// 남기는 것: 기기 종류 · 화면 크기 · 접속 횟수 · 차가 잘 그려졌는지. 접속 시간은 서버가 적어요. 이름 · 위치 · 인터넷 주소는 남기지 않아요
export const KEY = 'AIzaSyDJFgW85OSisfVvubgEDvEsAl96I7YQCQE', DOCS = 'projects/yeongto-chess/databases/(default)/documents', API = 'https://firestore.googleapis.com/v1/';
const AB = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
// 기기마다 아무렇게나 뽑은 번호. 앞 네 글자만 화면에 보여 줘요 (전부 알면 그 기기 기록을 고칠 수 있어서)
const id = (() => { try { let v = localStorage.getItem('volt-dev-id') || ''; if (!/^[A-Z2-9]{20}$/.test(v)) { v = [...crypto.getRandomValues(new Uint8Array(20))].map((b) => AB[b % 32]).join(''); localStorage.setItem('volt-dev-id', v); } return v; } catch { return ''; } })();
// 진짜 주소에서 사람이 열었을 때만 남겨요 (컴퓨터로 시험할 때는 안 남겨요)
const on = !!id && location.hostname.endsWith('.github.io') && !navigator.webdriver && !new URLSearchParams(location.search).has('test');
export const num = on ? id.slice(0, 4) : '';
const val = (v) => typeof v === 'boolean' ? { booleanValue: v } : typeof v === 'number' ? { integerValue: String(Math.round(v)) } : { stringValue: v };
async function put(o, add) {
  const f = Object.entries(o).filter(([, v]) => v !== undefined), r = await fetch(`${API}${DOCS}:commit?key=${KEY}`, { method: 'POST', keepalive: true, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ writes: [{ update: { name: `${DOCS}/volt_devices/${id}`, fields: Object.fromEntries(f.map(([k, v]) => [k, val(v)])) }, updateMask: { fieldPaths: f.map(([k]) => k) }, ...(add ? { updateTransforms: [{ fieldPath: 'n', increment: { integerValue: '1' } }] } : {}) }] }) });
  if (!r.ok) throw new Error(r.status);
}
let first = null;
// 게임을 열었을 때. 새로 고침처럼 10분 안에 다시 연 것은 한 번으로 세요
export function visit() {
  if (on) first ||= (async () => { const h = await navigator.userAgentData?.getHighEntropyValues?.(['model', 'platformVersion']).catch(() => null), a = screen.width, b = screen.height; let t = 0; try { t = +sessionStorage.getItem('volt-in') || 0; } catch {}
    await put({ ua: navigator.userAgent.slice(0, 300), model: (h?.model || '').slice(0, 40), osv: (h?.platformVersion || '').slice(0, 20), w: Math.min(a, b), h: Math.max(a, b), tp: navigator.maxTouchPoints || 0, app: navigator.standalone === true || matchMedia('(display-mode: standalone), (display-mode: fullscreen)').matches }, Date.now() - t > 6e5); try { sessionStorage.setItem('volt-in', Date.now()); } catch {} return true; })().catch(() => false);
}
// 3D 를 불러온 뒤. car: 차 그리는 방식 0 · 1 · 2 (carmodel.js 의 TIER), -1 은 3D 가 안 열림
export async function visitCar(o) {
  if (!await first) return; const ver = (await globalThis.caches?.keys().catch(() => []))?.find((k) => k.startsWith('volt-')) || '';
  put({ q: o.q, car: o.car, gpu: (o.gpu || '').slice(0, 120), err: (o.err || '').slice(0, 200), ver: ver.slice(0, 20) }).catch(() => {});
}
