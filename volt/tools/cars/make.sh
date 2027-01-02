#!/bin/sh
# 차 8대의 모양을 다시 만들어 게임에 넣어요 (블렌더를 파이썬으로 돌려요, 코어 4개에서 40초쯤)
#   준비: python3.13 -m venv .v && .v/bin/pip install bpy numpy scipy scikit-image pillow   (bpy 는 https://download.blender.org/pypi/ 에도 있어요)
#   차 모양 · 칠 · 구멍: shape.py   바퀴와 부품: build.py   번호와 색: cars.py
#   쓰기: PY=.v/bin/python sh make.sh          (한 대만: $PY export.py blade && $PY export.py merge ../../assets)
#   모양을 고치면 확인: $PY thick.py (바퀴 자리가 몸통을 뚫는지), $PY prev.py f34,rear blade (미리 보기 그림)
cd "$(dirname "$0")" && PY=${PY:-python3} && mkdir -p cache
for k in "crimson titan" "blade flash" "aurora graphite" "hound bolt"; do $PY export.py $k & done; wait
$PY export.py merge ../../assets && $PY export.py glsl ../../js
