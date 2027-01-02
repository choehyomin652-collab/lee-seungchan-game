// 홈 화면 앱용: 게임 파일을 기기에 저장해서 인터넷이 없어도 열려요
// 새 파일을 더하면 FILES 에도 넣어요. 캐시 이름의 dev 는 배포할 때 버전으로 바뀌어요 (.github/workflows/pages.yml)
const CACHE = "volt-dev", ids = ["crimson", "titan", "blade", "flash", "aurora", "graphite", "hound", "bolt"];
const FILES = ["./", "index.html", "style.css", "manifest.webmanifest", "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png", "lib/three.js", "data/machines.js", "data/tracks.js", "data/track-city.js", "data/track-ridge.js",
  ...["main", "ui", "sound", "view", "world", "city", "ridge", "garage", "goals", "carmodel", "carpaint", "race", "drive", "track", "items", "ai", "visit"].map((f) => `js/${f}.js`), "assets/cars.json", "assets/cars.bin", "assets/race.mp3", "assets/menu.mp3", "assets/num.png", "assets/title.webp", "assets/k-city.webp", "assets/k-ridge.webp",
  ...["gasoek", "plex-500", "plex-700", "barlow-700", "barlow-800i"].map((f) => `assets/${f}.woff2`), ...ids.flatMap((i) => [`assets/m-${i}.webp`, `assets/t-${i}.webp`])];
self.addEventListener("install", (e) => e.waitUntil((async () => { const c = await caches.open(CACHE); await c.addAll(FILES.map((u) => new Request(u, { cache: "no-cache" }))); self.skipWaiting(); })()));
self.addEventListener("activate", (e) => e.waitUntil((async () => { for (const k of await caches.keys()) if (k.startsWith("volt-") && k !== CACHE) await caches.delete(k); await self.clients.claim(); })()));
// 저장해 둔 파일을 먼저 써요. 새로 배포하면 캐시 이름이 바뀌어 통째로 다시 받아서, 옛 파일과 새 파일이 섞이지 않아요
self.addEventListener("fetch", (e) => { const q = e.request, u = new URL(q.url); if (q.method !== "GET" || u.origin !== location.origin || !u.pathname.startsWith(new URL("./", location).pathname)) return;
  e.respondWith((async () => (await (await caches.open(CACHE)).match(q, { ignoreSearch: true })) || fetch(q))()); });
