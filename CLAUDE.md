# Claude 작업 규칙

## 바꿔 달라는 건 전부 PR → 머지까지 (사용자가 요청한 규칙)
사용자가 바꿔 달라고 한 것은 매번 끝까지 해요:
1. 작업 브랜치에 커밋하고 푸시해요 (작업 브랜치가 이미 머지됐으면 기본 브랜치 `claude/game-development-7um8lj` 최신에서 같은 이름으로 다시 시작해요)
2. 기본 브랜치로 가는 PR 을 만들어요 (이미 열린 PR 이 있으면 거기에 더해요)
3. 바로 머지해요 → GitHub Pages 앱이 자동으로 다시 배포돼요 (`.github/workflows/pages.yml`, 성공했는지 확인)
4. 게임 코드가 바뀌었으면 아래 규칙대로 아티팩트도 다시 올려요

## 고칠 때마다 아티팩트도 업데이트
게임 코드를 고쳐서 커밋했으면, 매번 "영토체스"(예전 이름: 씹토체스 · 우리반 오토배틀) 아티팩트도 같은 주소로 다시 올려요 (사용자가 요청한 규칙).

- 아티팩트 주소: https://claude.ai/artifact/GvQxrfNwby1qCz7pudz6CE
- 페이지 만들기: `sh tools/make-artifact-page.sh > <스크래치패드>/uri-battle.html`
- 올리기: Artifact publish 에 `url` = 위 주소, `file_path` = 만든 페이지, `files` = 이번에 바뀐 `style.css` · `js/*.js` 만 (published 경로와 저장소 경로가 같아요. 빠진 파일은 아티팩트에 있던 그대로 남아요)
- 전부 다시 올리지 않는 이유: 다른 계정이 아티팩트에서 직접 `js/photos.js` 를 고친 적이 있어요. 지금 저장소의 `photos.js` 는 아티팩트 것과 맞춰 뒀지만, 올리기 전에 아티팩트의 `photos.js` 가 또 바뀌었는지 확인하고 바뀌었으면 합친 뒤 올려요
- 미리 넣은 친구 카드 사진은 저장소의 `cards/<id>.jpg` 에 있어요 (홈 화면 앱에서도 보이게 넣었어요, 사용자가 요청). 아티팩트에도 같은 `cards/` 가 있어요. 사진을 새로 넣거나 바꾸면 `cards/` 에 넣고 `js/photos.js` 의 `BUILTIN_CARDS` · `sw.js` 의 카드 목록을 고친 뒤, 아티팩트에 올릴 때 그 사진도 `files` 에 넣어요. 새 사진은 `python3 tools/make-cardpics.py <id>...` 로 `js/cardpics.js` 에도 넣어요 (지금 넣은 id 들 + 새 id 를 모두 적어서 다시 만들어요). claude.ai 아티팩트에서 새로 올린 jpg 가 일부 기기에서 안 받아져서, 사진을 JS 안에 같이 보내요
- 올리다가 "newer version" 으로 거절되면, 다른 곳에서 바뀐 파일이 내가 이번에 올리는 파일과 겹치는지 확인하고, 겹치지 않으면 그대로 다시 올려요
- `capabilities` 는 빼고 올려요 (사진 저장 db 규칙 · 온라인 room 설정을 그대로 유지)
- 새 JS 파일을 추가했다면 `index.html` 의 `<script>` 와 `files` 목록, 그리고 `sw.js` 의 `FILES` 에도 넣어요

## 홈 화면 앱 (PWA)
- iPad · 아이폰용 홈 화면 앱은 GitHub Pages 로 배포해요: https://choehyomin652-collab.github.io/lee-seungchan-game/
- 기본 브랜치에 올라오면 `.github/workflows/pages.yml` 이 자동 배포해요. 처음 한 번 저장소 Settings → Pages → Source 를 "GitHub Actions" 로 바꿔야 해요
- 앱 설정(manifest · 아이콘 · 서비스 워커 등록)은 `index.html` 의 `<!-- PWA -->` 표시 사이에 있어요. 아티팩트 페이지를 만들 때는 이 부분이 빠져요
- 앱에서는 claude.ai 기능(친구와 같이 하기 · 게임에서 올린 공유 사진)이 없어요. 혼자 하기 · 연습장 · 미리 넣은 카드 사진 · 내 기기 사진은 돼요

## 개인 계정 (js/account.js)
- 아이디·비밀번호 로그인, 프로필(닉네임·대표 캐릭터), 레벨·칭호, 전적, 계정별 설정(소리·화질·카드 사진)
- 계정마다 나뉘어야 하는 localStorage 키는 `pkey("uri-...")` 로 감싸요. 서버에 같이 올릴 키는 `SYNC_KEYS` 에 넣어요
- 티어(아이언 ~ 챌린저)·영토 점수·티어 문장 그림은 `js/tiers.js` (`TIERS` · `tierOf` · `placeDelta` · `tierEmblem`). 점수 배율은 `GAIN_K` · `LOSS_K`
- 실시간 랭킹은 `js/ranking.js` (서버가 없을 때): 로그인한 계정이 닉네임 · 티어 점수 · 레벨을 공개 MQTT 서버(approom.js 와 같은 서버)에 retain 메시지로 올리고, 랭킹 창은 모두의 메시지를 받아 점수 순으로 보여 줘요. `pushServer()` 가 불릴 때마다 같이 올라가요
- 계정 서버(Firebase 프로젝트 `yeongto-chess`)가 켜져 있어요 (`FIREBASE_CONFIG`, 규칙은 `firestore.rules`). 서버가 생기기 전 기기 계정은 로그인(또는 카드의 "계정을 서버로 옮기기")할 때 비밀번호가 맞으면 서버로 옮겨져요. 랭킹은 서버가 있으면 Firestore `users` 를 `pts` 순으로 실시간(onSnapshot), 서버가 안 되는 곳(아티팩트 등)에서는 공개 MQTT 로

## 화면 확인 도구 (tools/preview)
진짜 three.js 대신 간이 렌더러(`tools/preview/mini-three.js`, WebGL2)를 끼워 Playwright 로 화면을 찍어요. 외곽선·빛번짐은 안 나와요. 인자의 `.` 은 저장소 루트예요.
- `node tools/preview/combat.js .` — 전투 몇 판 돌리고 오류 확인
- `node tools/preview/view.js . out game` — 게임 화면 캡처 (`out-game.png`)
- `node tools/preview/hero.js . out.png 진성욱,이현` — 영웅 앞·옆·뒤 (끝에 `cull` 을 붙이면 면 방향 검사)
- `node tools/preview/anim.js . out.png "이현,최효민"` — 공격 동작 6장
- `node tools/preview/skillanim.js . out "이현,최효민"` — 스킬 동작 6장 (`weapons.js` 의 `SKILL_POSE`, `out.png` 로 저장)
- `node tools/preview/balance.js . 12000` — 무작위 팀끼리 전투를 많이 돌려 친구별·특성별 승률 (밸런스 조정할 때, `js/friends.js` 의 `TUNE` 을 고치고 다시 재요)
- `node tools/preview/ai.js . 200 old new 1` — 컴퓨터 반 실력 재기: 지금 AI(`game.js` 의 `aiPlan` 등) 1반 + 예전 브론즈 AI(`tools/preview/ai-old.js`) 7반으로 끝까지 돌려 평균 등수 (에메랄드 기준: 평균 2등 안팎 · 1등 60% 이상). AI 를 고치면 다시 재요
- `node tools/preview/aitier.js . 40` — 티어별 컴퓨터 반 실력 재기: 정석 AI 1반 vs 그 티어 컴퓨터 7반 평균 등수 (`game.js` 의 `AI_TIER_SKILL` · `AI_TIER_BONUS` 를 고치면 다시 재요)
- `node tools/preview/prac.js . pr` · `node tools/preview/rend2.js . rr team` — 연습장, 김예균 궁 연출

## 게임 코드 규칙
- 전투 결과는 온라인에서 모두에게 같아야 해요: 전투 계산(`battle.js`, `skills.js` 의 run/step)은 정해진 순서·전투용 난수만 쓰고, 보이는 것만 바꿀 땐 데이터 필드만 추가해요. 그림·이펙트는 `render3d.js` · `hero.js` 에서.
- 디자인은 롤/롤토체스나 다른 작품의 캐릭터·맵을 그대로 베끼지 않고, 느낌만 참고한 새 디자인으로 만들어요.

## 볼트 그랑프리 (volt/)
영토체스와 상관없는 새 게임이에요: 차종이 다른 차 8대가 밤 도시나 노을 산길을 3바퀴 달리는 3D 레이싱 (경기 방식만 마리오 카트처럼, 차·트랙·아이템은 모두 새 디자인).
- 주소: https://choehyomin652-collab.github.io/lee-seungchan-game/volt/ (같은 Pages 배포에 들어가요). 영토체스 아티팩트 규칙은 여기에 해당하지 않아요
- 계획서: https://claude.ai/artifact/Fj2J7jdKkuvCooWb8CQsZF · 화면 디자인: https://claude.ai/artifact/5cqRhgfcwXkkQuVqr6sgcU
- 빌드 없이 ES 모듈로 바로 돌아가요. `lib/three.js` 는 three 0.188 에서 쓰는 것만 esbuild 로 묶은 파일이에요 (새 클래스가 필요하면 다시 묶어요)
- `data/` 머신 8대 · 서킷 숫자(`tracks.js` 목록), `js/track.js` 길, `js/drive.js` 운전, `js/items.js`, `js/ai.js` 컴퓨터와 난이도, `js/race.js` 경기, `js/goals.js` 메달 · 미션 · 꾸미기 (여기까지 화면 없이 돌아가요), `js/view.js` 3D 화면, `js/world.js` 배경 공통 부품(도로 · 벽 · 간판 · 조명), `js/city.js` 밤 도시, `js/ridge.js` 노을 산길, `js/garage.js` 전시장, `js/carmodel.js` · `carpaint.js` 차, `js/ui.js`, `js/sound.js`, `js/main.js`
- 새 서킷을 넣으려면: `data/track-<id>.js` → `data/tracks.js` 목록 → 배경 `js/<id>.js` 를 `js/view.js` 의 `WORLDS` 에 → 사진 `assets/k-<id>.webp` → `sw.js`. 너무 못 이기는 차는 서킷의 `tune` 으로 맞춰요
- 목표: 메달(서킷마다 난이도 3단계, 금 3 · 은 2 · 동 1점)과 미션(2점)을 모으면 색 · 휠 · 조명이 열려요. 숫자는 `js/goals.js` 의 `MISSIONS` · `LOOKS`. 꾸미기는 보이는 것만 바꿔요. 저장은 `volt-save` 한 곳이고, 예전 저장은 `fix()` 가 이어받아요
- 난이도: 쉬움 · 보통은 직접 운전하는 동안만 길을 따라가게 도와주고, 2초 넘게 손을 놓으면 꺼져요 (`LEVELS` 의 `help`). 아무것도 안 하는 사람이 초보를 이기면 안 돼요
- 번쩍임 막기 (사용자가 불편하다고 했어요): 빛나는 물체가 카메라 가까이 오면 어두워지거나 사라져야 해요 (`world.js` 의 `NEAR`, `view.js` 의 `uNear`). 셰이더에서 `exp` · `pow` 에 넣는 값은 먼저 `clamp` 해요. 안 그러면 점 하나가 빛 번짐을 타고 화면 전체를 하얗게 만들어요
- 화면을 일부러 찢거나 흔들어 고장 난 것처럼 보이게 하지 않아요 (사용자가 "화면이 깨진다"고 했어요). 방해 효과는 가장자리 색과 글자로 알려 줘요
- 지름길이 큰길과 겹치는 곳은 바닥 높이 · 달린 거리가 큰길과 똑같아야 해요 (`track.js` 가 맞춰요: `alley.y` · `b` · `m`, `T.gap` 은 벽이 열린 곳). 안 그러면 떠 있는 바닥이 차와 화면을 덮어요. 쉬움 · 보통에서는 지름길 쪽으로 잠깐만 꺾어도 도우미가 데려다줘요 (`drive.js` 의 `c.cut`)
- 경기 계산에는 `Math.random` 을 쓰지 않고 `rng` 만 써요 (같은 시드면 같은 결과)
- 차 8대는 서로 다른 차종이에요 (사용자가 "같은 차체에 색깔만 바꾸지 말고"라고 했어요): 크림슨 프로토타입, 타이탄 머슬카, 블레이드 쐐기형, 섬광 오픈 스피드스터, 오로라 유선형, 그래파이트 랠리카, 하운드 클래식 GT, 번개 포뮬러. 실제 자동차 회사 차를 닮지 않게 (그릴 · 등 모양) 새로 디자인했어요
- 차 모양은 `volt/tools/cars/` 에서 만들어요: `shape.py` 몸통 · 칠 · 구멍, `build.py` 바퀴와 부품, `cars.py` 번호와 색 → `PY=<bpy 있는 파이썬> sh volt/tools/cars/make.sh` 가 `assets/cars.bin` · `cars.json` · `num.png` · `js/carpaint.js` 를 다시 써요 (손으로 고치지 않아요). 칠 계산식은 `carpaint.js` 로 번역돼서 픽셀마다 정해져요. 첫 화면과 머신 사진은 `photos.sh`. 모양이나 색을 고치면 사진도 다시 만들어요
- 차에 비친 빛은 `carmodel.js` 에서 밝기를 눌러요 (평평한 창문이 통째로 하얗게 번쩍이지 않게)
- 기기마다 차가 꼭 보여야 해요 (다른 기기에서 차가 안 보인다는 말을 들었어요): `carmodel.js` 의 `checkCars` 가 시작할 때 차를 작은 그림에 그려 보고, 안 보이면 단순한 방식(`TIER` 0 → 1 → 2)으로 바꿔요. 차 셰이더를 고치면 세 방식 모두 확인해요. 그래픽이 꺼졌다 켜지면 `view.js` 의 `revive` 가 주변 빛을 다시 만들어요. 안 보인다는 기기가 있으면 주소 끝에 `?info` 를 붙인 화면을 찍어 달라고 해요
- 차끼리 부딪힐 때 겹친 만큼 한 번에 옮기지 않아요 (순간이동처럼 보인다고 했어요): `drive.js` 의 `collide` 는 한 걸음에 `MOVE` 까지만 옮기고 나머지는 미는 속도(`PUSH` 까지)로 풀어요. 고치면 `node volt/tools/auto-hit.js 8 city` (그리고 `ridge`) 로 재요. 0.5m 넘게 튀는 것이 0번이어야 해요
- 비스듬히 닿은 차는 `collide` 가 조금씩 나란하게 돌려요 (`TURN`). 안 그러면 미는 힘보다 빨리 파고들어서 1초쯤 겹쳐 보여요
- 벽에 닿으면 계산에서는 방향이 한 번에 꺾이지만, 화면의 차와 카메라는 `view.js` 의 `TURN` 빠르기까지만 돌아요 (`k.va`). 떨어졌다가 다시 나올 때('back')는 `c.o` · 자국 · 카메라를 새 자리에서 바로 시작해요. 이어 그리면 카메라가 땅속에서 올라와요
- 카메라에 가까운 차는 점무늬가 아니라 유리처럼 비쳐 보이게 해요 (`carmodel.js` 의 `see` · `SEE`, 사용자에게 망사처럼 보인다고 알려 드리고 고쳤어요)
- 첫 경기 안내(`ui.js` 의 `guide`): 터치에서만 방향 → 드리프트 → 아이템 말풍선이 뜨고, 해 보면 사라져요 (`S.guide`, 세 판까지만). 경기를 막지 않아요
- 일시정지를 풀면 3, 2, 1 을 세고 달려요 (`main.js` 의 `BACK`). 소리는 모두 켜기 · 효과음만 · 끄기 (`S.sound` · `S.music`). 자동으로 낮춘 화질은 부드러웠으면 다음 판에 한 단계 올려 보고, 또 느려지면 사흘 쉬어요
- 폰 화면의 옆 · 아래 여백은 `style.css` 의 `--L` · `--R` · `--B` 를 써요 (노치와 아래 막대를 피해요). 48px 같은 숫자를 바로 적지 않아요
- 접속한 기기 보기 (사용자가 요청): 게임을 열면 `js/visit.js` 가 계정 서버 Firestore 의 `volt_devices` 에 기기 종류 · 화면 크기 · 접속 횟수 · 차 그리는 방식을 남기고, 비밀 링크 `devices.html#열쇠` (`js/devices.js`) 로 연 주인만 봐요 (사용자가 로그인 화면은 넣지 말라고 했어요). 열쇠는 저장소 · 커밋 · PR 어디에도 적지 않고 지문만 `HASH` 에 둬요. 잃어버리면 새로 뽑아 `HASH` · `VIEW` · 규칙의 `owner` 를 같이 바꿔요. 이름 · 위치는 남기지 않고, 첫 화면에 기록한다는 글과 기기 번호를 보여 줘요. 남기는 칸을 더하면 `firestore.rules` 의 `device()` 도 고치고, 사용자에게 콘솔에 다시 붙여 넣어 달라고 해요
- 화면 글자를 바꾸면 `tools/make-fonts.py` 로 글꼴을 다시 만들어요 (쓰는 글자만 들어 있어요)
- 새 파일을 더하면 `volt/sw.js` 의 `FILES` 에도 넣어요
- 효과음은 `js/sound.js` 가 코드로 만들고, 배경음악은 `assets/race.mp3` · `menu.mp3` 예요. 곡은 `python volt/tools/make-music.py` 로 다시 만들어요 (numpy scipy numba pyloudnorm · ffmpeg). 길이를 바꾸면 `js/sound.js` 의 `SONGS` 도 고쳐요. 경기 곡은 3.6초 도입부가 출발 신호와 딱 맞게 끝나야 해요
- 숫자를 고치면 다시 재요: `node volt/tools/auto-race.js 100 1` (컴퓨터끼리 100판 · 차마다 1등 5~20번, 멈춘 차 0), `node volt/tools/auto-drive.js 16` (실력이 다른 가상의 사람 5명). 둘 다 끝에 `ridge` 를 붙이면 노을 산길을 재요
- 화면 확인은 주소 끝에 `?test` 를 붙이면 `window.volt` 로 시간을 직접 넘길 수 있어요 (`volt.act.race()`, `volt.go(초)`)
