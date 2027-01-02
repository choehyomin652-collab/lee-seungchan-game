import sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
def bloom(src,dst,amt=.55,th=.72,q=86,size=None,vig=.22,alpha=False):
    im=Image.open(src); a=None
    if im.mode=='RGBA': a=np.asarray(im)[...,3:].astype(np.float32)/255
    x=np.asarray(im.convert('RGB')).astype(np.float32)/255; k=x.shape[1]/1200
    hi=np.clip(x-th,0,1)/(1-th); hi=hi*hi.max(2,keepdims=True)
    b=sum(w*G(hi,(r*k,r*k,0)) for r,w in((3,.5),(10,.55),(34,.7))); y=1-(1-x)*(1-np.clip(b*amt,0,1))
    h,w=x.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; d=((xx/w-.5)**2+(yy/h-.5)**2)*2
    if a is None: y=y*(1-vig*np.clip(d,0,1))[...,None]
    o=(np.clip(y if a is None else x,0,1)*255).astype(np.uint8)
    o=Image.fromarray(o if a is None else np.dstack([o,(a*255).astype(np.uint8)]))
    if size: o=o.resize(size,Image.LANCZOS)
    if dst.endswith('webp'): o.save(dst,quality=q,method=6)
    else: o.save(dst)
if __name__=='__main__':   # 렌더링한 그림(f/) → 게임 사진: python post.py <assets 폴더>
    A=sys.argv[1]; bloom('f/title.png',f'{A}/title.webp',q=86)
    for k in ('crimson','titan','blade','flash','aurora','graphite','hound','bolt'):
        bloom(f'f/{k}.png',f'{A}/m-{k}.webp',q=84,vig=0); im=Image.open(f'{A}/m-{k}.webp'); W,H=im.size   # 랠리카는 키가 커서 조금 위를 잘라요
        y=int(H*(.065 if k=='graphite' else .135)); im.crop((int(W*.075),y,int(W*.835),y+int(W*.76*84/126))).resize((378,252),Image.LANCZOS).save(f'{A}/t-{k}.webp',quality=84,method=6)
