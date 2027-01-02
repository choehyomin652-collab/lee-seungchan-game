// 접속한 기기 보는 곳 (devices.html#열쇠). 로그인 화면 없이 비밀 링크로만 열려요: 열쇠가 맞으면 서버 규칙(firestore.rules 의 owner)에 적힌 보기 전용 계정으로 저절로 들어가요
// 열쇠는 저장소에 적지 않고 지문(HASH)만 둬요. 링크를 잃어버리면 새 열쇠를 뽑아 HASH 와 VIEW(계정 이름) · 규칙의 owner 를 같이 바꿔요
import { KEY, DOCS, API } from './visit.js';
const box = document.getElementById('app'), VIEW = 'volt-view@yeongto-chess.app', HASH = 'd921d2299b4e456c3a49e986750029be04bc22f6a77339198403caea21036d88', DAY = 864e5;
const el = (tag, o = {}, ...kids) => { const e = Object.assign(document.createElement(tag), o); e.append(...kids.filter((x) => x != null)); return e; }; // 글자는 모두 글자로만 넣어요 (기록에 이상한 게 섞여도 실행되지 않게)
// ── 기기 이름
// 아이폰은 기종을 알려 주지 않아서 화면 크기로 짐작해요
const PHONE = { '320x568': '아이폰 SE 1세대', '375x667': '아이폰 SE · 8 · 7', '414x736': '아이폰 플러스 (8 이전)', '375x812': '아이폰 X · 11 프로 · 미니', '414x896': '아이폰 XR · 11', '390x844': '아이폰 12 · 13 · 14', '428x926': '아이폰 12 · 13 프로 맥스 · 14 플러스', '393x852': '아이폰 14 프로 · 15 · 16', '430x932': '아이폰 14 · 15 프로 맥스 · 16 플러스', '402x874': '아이폰 16 프로 · 17', '440x956': '아이폰 16 · 17 프로 맥스', '420x912': '아이폰 에어' };
const PAD = { '744x1133': '아이패드 미니', '768x1024': '아이패드 9.7인치 · 미니', '810x1080': '아이패드 10.2인치', '820x1180': '아이패드 10.9인치 · 에어', '834x1112': '아이패드 10.5인치', '834x1194': '아이패드 프로 11인치', '834x1210': '아이패드 프로 11인치', '1024x1366': '아이패드 12.9 · 13인치', '1032x1376': '아이패드 프로 13인치' };
export function nameOf(d) {
  const u = d.ua || '', s = `${d.w}x${d.h}`, m = d.model || (/Android [^;)]*; ([^;)]+?)(?: Build|[;)])/.exec(u) || [])[1] || '';
  if (/iPhone|iPod/.test(u)) return PHONE[s] || '아이폰'; if (/iPad/.test(u) || /Macintosh/.test(u) && d.tp > 1) return PAD[s] || '아이패드';
  if (/Android/.test(u)) { const k = m.length > 1 ? ` (${m})` : ''; return (/^SM-[XTP]/.test(m) ? '갤럭시 탭' : /^SM-/.test(m) ? '갤럭시 폰' : d.w >= 600 ? '안드로이드 태블릿' : '안드로이드 폰') + k; }
  return /CrOS/.test(u) ? '크롬북' : /Windows/.test(u) ? '윈도우 컴퓨터' : /Macintosh/.test(u) ? '맥 컴퓨터' : /Linux/.test(u) ? '리눅스 컴퓨터' : '알 수 없는 기기';
}
export function viaOf(d) {
  const u = d.ua || '', v = (r) => (r.exec(u) || [])[1], ios = /iPhone|iPod|iPad/.test(u) || /Macintosh/.test(u) && d.tp > 1;
  const os = ios ? `${/iPhone|iPod/.test(u) ? 'iOS' : 'iPadOS'} ${v(/Version\/(\d+(?:\.\d+)?)/) || (v(/OS (\d+_\d+)/) || '').replace('_', '.')}`.trim() : /Android/.test(u) ? `안드로이드 ${parseInt(d.osv) || v(/Android (\d+)/) || ''}`.trim() : '';
  const br = d.app ? '홈 화면 앱' : /KAKAOTALK/i.test(u) ? '카카오톡' : /NAVER/.test(u) ? '네이버 앱' : /Instagram/.test(u) ? '인스타그램' : /SamsungBrowser/.test(u) ? '삼성 인터넷' : /Whale/.test(u) ? '웨일' : /Edg/.test(u) ? '엣지' : /FxiOS|Firefox/.test(u) ? '파이어폭스' : /CriOS|Chrome/.test(u) ? '크롬' : /Safari/.test(u) ? '사파리' : '다른 앱';
  return [br, os].filter(Boolean).join(' · ');
}
const CAR = { 0: ['차가 잘 보여요', ''], 1: ['차를 단순하게 보여 줘요', 'w'], 2: ['차를 가장 단순하게 보여 줘요', 'w'], [-1]: ['3D가 안 열렸어요', 'x'] };
const day = (t) => new Date(t).setHours(0, 0, 0, 0), hm = (t) => new Date(t).toLocaleTimeString('ko-KR', { hour: 'numeric', minute: '2-digit' }), md = (t) => { const d = new Date(t); return `${d.getMonth() + 1}월 ${d.getDate()}일`; };
export const ago = (t, now = Date.now()) => { const m = Math.floor((now - t) / 6e4); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : day(t) === day(now) ? `오늘 ${hm(t)}` : day(t) === day(day(now) - 1) ? `어제 ${hm(t)}` : `${md(t)} ${hm(t)}`; };
// ── 서버
let token = '';
async function ask(url, o) { let r; try { r = await fetch(url, o); } catch { throw new Error('net'); } const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error?.message || String(r.status), { cause: r.status }); return j; }
const post = (url, b) => ask(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) });
async function enter(k) { const b = { email: VIEW, password: k, returnSecureToken: true }, go = (w) => post(`https://identitytoolkit.googleapis.com/v1/accounts:${w}?key=${KEY}`, b); try { token = (await go('signInWithPassword')).idToken; } catch (e) { if (!/INVALID|NOT_FOUND/.test(e.message)) throw e; token = (await go('signUp')).idToken; } } // 맨 처음 열 때 보기 전용 계정이 만들어져요
const plain = (f = {}) => Object.fromEntries(Object.entries(f).map(([k, v]) => [k, 'integerValue' in v ? +v.integerValue : Object.values(v)[0]]));
async function list() {
  const L = []; let p = ''; do { const j = await ask(`${API}${DOCS}/volt_devices?pageSize=300&key=${KEY}${p && '&pageToken=' + encodeURIComponent(p)}`, { headers: { authorization: 'Bearer ' + token } }); for (const d of j.documents || []) L.push({ no: d.name.split('/').pop().slice(0, 4), first: Date.parse(d.createTime), last: Date.parse(d.updateTime), ...plain(d.fields) }); p = j.nextPageToken || ''; } while (p);
  return L.sort((a, b) => b.last - a.last);
}
// ── 화면
const why = (e) => e.message === 'net' ? '인터넷 연결을 확인해 주세요' : e.cause === 403 ? '아직 서버 규칙이 안 바뀌었어요.\nFirebase 콘솔의 Firestore 규칙에 새 규칙을 붙여 넣고 게시해 주세요.' : /EMAIL_EXISTS/.test(e.message) ? '이 링크의 열쇠가 서버와 안 맞아요. 새 링크를 만들어야 해요.' : '서버가 답하지 않아요. 잠시 뒤에 다시 해 주세요';
const sha = async (t) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))].map((b) => b.toString(16).padStart(2, '0')).join('');
function row(d) {
  const [c, k] = CAR[d.car] || ['3D를 켜기 전에 나갔어요', 'q'], dl = el('dl'); for (const [a, b] of [['처음 접속', `${md(d.first)} ${hm(d.first)}`], ['화면 크기', `${d.w} x ${d.h}`], ['화질', { 3: '높음', 2: '보통', 1: '낮음' }[d.q]], ['그래픽', d.gpu], ['오류', d.err], ['게임 버전', d.ver], ['기기 정보', d.ua]]) if (b) dl.append(el('dt', { textContent: a }), el('dd', { textContent: b }));
  return el('li', {}, el('details', {}, el('summary', {}, el('span', { className: 'no', textContent: d.no }), el('span', { className: 'nm', textContent: nameOf(d) }), el('span', { className: 'wh', textContent: ago(d.last) }), el('span', { className: 'sb', textContent: `${viaOf(d)} · ${d.n}번 접속` }), el('span', { className: 'car ' + k, textContent: c })), dl));
}
async function show() {
  const k = location.hash.slice(1), re = el('button', { textContent: '새로 고침', onclick: () => { re.disabled = true; show(); } }), head = (b) => el('header', {}, el('h1', { textContent: '접속한 기기' }), b);
  if (await sha(k) !== HASH) return box.replaceChildren(head(null), el('p', { className: 'msg', textContent: '주인만 볼 수 있어요. 비밀 링크로 열어 주세요.' }));
  let L; try { await enter(k); L = await list(); } catch (e) { return box.replaceChildren(head(re), el('p', { className: 'msg', role: 'alert', textContent: why(e) })); }
  const now = Date.now(), cnt = (f) => L.filter(f).length, sum = el('dl', { className: 'sum' }, ...[['오늘', cnt((d) => day(d.last) === day(now))], ['최근 7일', cnt((d) => now - d.last < 7 * DAY)], ['모두', L.length]].map(([a, b]) => el('div', {}, el('dt', { textContent: a }), el('dd', { textContent: b }))));
  box.replaceChildren(head(re), ...(L.length ? [sum, el('ul', {}, ...L.map(row))] : [el('p', { className: 'nt', textContent: '아직 접속한 기기가 없어요. 폰으로 게임을 한 번 열고 새로 고침을 눌러 보세요.' })]), el('p', { className: 'nt', textContent: '기기를 누르면 더 자세히 나와요. 번호는 그 기기의 게임 첫 화면 오른쪽 아래에도 보여요. 한 기기라도 사파리와 홈 화면 앱은 따로 세요. 아이폰과 아이패드 기종은 화면 크기로 짐작한 거예요.' }));
}
if (box) { show(); addEventListener('hashchange', show); }
