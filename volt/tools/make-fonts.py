# 게임에 나오는 글자만 담은 작은 글꼴을 만들어요 (새 글자를 쓰면 다시 돌려요)
#   npm i @fontsource/gasoek-one @fontsource/ibm-plex-sans-kr @fontsource/barlow-condensed   (아무 폴더에서)
#   pip install fonttools brotli
#   python3 volt/tools/make-fonts.py <그 폴더>/node_modules/@fontsource
import sys, glob, os, io
from fontTools import subset, merge
from fontTools.ttLib import TTFont
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = sys.argv[1]
ch = set(chr(c) for c in range(32, 127)) | set('←→↓·')
for f in glob.glob(V + '/js/*.js') + glob.glob(V + '/data/*.js') + [V + '/index.html']: ch |= {c for c in open(f, encoding='utf8').read() if '가' <= c <= '힣'}
def sub(path, need):
    f = TTFont(path); have = need & {chr(c) for c in f.getBestCmap()}
    if not have: return None, have
    o = subset.Options(); o.layout_features = ['kern', 'tnum', 'liga']; o.flavor = None; s = subset.Subsetter(o); s.populate(text=''.join(have)); s.subset(f); f.flavor = None
    for t in ('GSUB', 'GPOS', 'GDEF', 'vhea', 'vmtx', 'VORG'):
        if t in f and ('-kr-' in path or 'gasoek' in path): del f[t]  # 합칠 때 걸리는 표는 빼요
    b = io.BytesIO(); f.save(b); b.seek(0); return b, have
def make(name, pats):
    need, parts = set(ch), []
    for p in pats:
        for f in sorted(glob.glob(p)):
            b, h = sub(f, need)
            if b: parts.append(b); need -= h
    f = TTFont(parts[0]) if len(parts) == 1 else merge.Merger().merge(parts); f.flavor = 'woff2'; out = f'{V}/assets/{name}.woff2'; f.save(out); print(name, os.path.getsize(out) // 1024, 'KB', '없는 글자:', ''.join(sorted(need))[:40])
k = F + '/ibm-plex-sans-kr/files/ibm-plex-sans-kr-'; g = F + '/gasoek-one/files/gasoek-one-'; b = F + '/barlow-condensed/files/barlow-condensed-latin-'
make('plex-500', [k + 'latin-500-normal.woff2', k + 'korean-500-normal*.woff2']); make('plex-700', [k + 'latin-700-normal.woff2', k + 'korean-700-normal*.woff2']); make('gasoek', [g + 'latin-400-normal.woff2', g + 'korean-400-normal*.woff2'])
ch = {c for c in ch if ord(c) < 127}; make('barlow-700', [b + '700-normal.woff2']); make('barlow-800i', [b + '800-italic.woff2'])
