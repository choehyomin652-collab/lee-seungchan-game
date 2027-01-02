#!/bin/sh
# 첫 화면(title.webp)과 머신 사진(m-*.webp, t-*.webp)을 다시 만들어요 (코어 4개에서 10분쯤)
#   쓰기: PY=.v/bin/python sh photos.sh       서킷 고르기 사진(k-*.webp)은 게임 화면을 찍은 거예요
cd "$(dirname "$0")" && PY=${PY:-python3} && mkdir -p f cache
{ echo "title 1652 1148 22 .012 1 f/title.png"; for c in crimson titan blade flash aurora graphite hound bolt; do echo "$c 1416 984 18 .012 1 f/$c.png"; done; } | xargs -P 3 -L 1 $PY scenes.py
$PY post.py ../../assets
