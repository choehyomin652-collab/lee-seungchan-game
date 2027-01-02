// 여러 실력의 가상 운전자로 난이도를 재요: 손놓기, 아이템만, 초보(방향만, 늦게 반응), 익숙(드리프트 1단계), 고수(컴퓨터만큼)
//   node volt/tools/auto-drive.js 16              모두
//   node volt/tools/auto-drive.js 16 초보 0       초보를 쉬움(0)에서만. 끝에 ridge 를 붙이면 노을 산길
// 좋은 상태: 쉬움에서 초보 3등 안팎, 손놓기는 초보보다 3등 넘게 뒤. 보통에서 초보 5등 안팎, 익숙 2등 안팎, 손놓기는 꼴찌. 어려움에서 익숙 5~6등, 고수 3~5등
import { buildTrack } from '../js/track.js'; import { TRACKS } from '../data/tracks.js'; import { MACHINES } from '../data/machines.js'; import { Race, rng } from '../js/race.js'; import { level } from '../js/drive.js'; import { think, newBrain } from '../js/ai.js';
const A = process.argv, T = buildTrack(TRACKS.find((t) => A.includes(t.id)) || TRACKS[0]), cl = (v, a, b) => v < a ? a : v > b ? b : v, av = (a) => a.reduce((x, y) => x + y, 0) / a.length, n = +A[2] || 16, KINDS = ['손놓기', '아이템만', '초보', '익숙', '고수'], KIND = KINDS.find((k) => A.includes(k)), LVS = KIND && /^[012]$/.test(A[4] || '') ? [+A[4]] : [0, 1, 2];
for (const kind of KIND ? [KIND] : KINDS) for (const lv of LVS) {
const rk=[],tm=[],pass=[],lone=[],gap=[],lead=[],top3=[],bo=[],hit=[],wall=[],mid=[],lastChange=[];
for(let k=0;k<n;k++){ const rnd=rng(k+5), m=MACHINES[k%8], o=MACHINES.filter(x=>x!==m); for(let i=6;i>0;i--){const j=Math.floor(rnd()*(i+1));[o[i],o[j]]=[o[j],o[i]];} o.splice(5,0,m);
 const R=new Race({T,grid:o,me:5,level:lv,seed:k+70}), c=R.cars[5], q=[], d=kind==='초보'?15:10; let g=0,dr=false,it=0,pr=6,ps=0,al=0,tot=0,ld=0,bt=0,h=0,w=0,lc=0; const B=newBrain(c,2,rng(k+9));
 while(!R.done&&g++<60*300){ let I={steer:0,drift:false,brake:false,use:false};
  if(kind==='손놓기'){} else if(kind==='아이템만'){ it=c.item?it+1:0; I.use=it>60; }
  else if(kind==='고수'){ const t=think(R,c,B); I={steer:t.steer,drift:t.drift,brake:t.brake,use:t.use}; if(R.t>-.1&&R.t<.1)I.drift=true; }
  else { const P=T.paths[c.path],s=c.s+9+c.v*.42,p=T.at(P,s,(rnd()-.5)*.4),a=Math.atan2(p.z-c.z,p.x-c.x)-c.a,e=Math.atan2(Math.sin(a),Math.cos(a)); q.push(e); const x=q.length>d?q.shift():0; let st=Math.abs(x)<.035?0:cl(x*7,-1,1);
   if(kind==='초보')st=Math.sign(st)*(Math.abs(st)>.3?1:0); else if(kind==='익숙'){ const k1=P.k[(c.hint+Math.round(c.v*.5))%P.n]||0; if(!dr&&Math.abs(k1)>.009&&c.v>32&&Math.abs(st)>.3&&Math.sign(st)===Math.sign(k1))dr=true; if(dr&&(level(c)>=1&&Math.abs(k1)<.006||!c.drift&&R.t>1&&Math.abs(k1)<.006||level(c)>=2))dr=false; if(c.drift){const k2=2*Math.sin(x)/(9+c.v*.42),f=k2*c.v*c.v/(c.sp.lat*1.42)*c.drift;st=cl((f-.6)/.52,-1,1)*c.drift;} }
   it=c.item?it+1:0; I={steer:st,drift:dr,brake:false,use:it>90}; }
  R.step(I); for(const z of R.take()) if(z.i===5){ if(z.k==='hit')h++; if(z.k==='wall')w++; } if(R.t>3&&!c.fin){ tot++; let nd=1e9; for(const o2 of R.cars)if(o2!==c)nd=Math.min(nd,Math.abs(o2.prog-c.prog)); if(nd>30)al++; if(c.rank===1)ld++; if(c.boost>0)bt++; if(c.rank!==pr){ps+=Math.abs(c.rank-pr); if(c.prog>T.len*2)lc++; pr=c.rank;} } else pr=c.rank; }
 const r=R.result(); rk.push(r.findIndex(x=>x.c===c)+1); tm.push(c.fin||999); pass.push(ps); lone.push(al/tot*100); lead.push(ld/tot*100); bo.push(bt/tot*100); hit.push(h); wall.push(w); lastChange.push(lc); }
console.log(kind.padEnd(4,'　'),['쉬움','보통','어려움'][lv],'등수',av(rk).toFixed(1),'1등',rk.filter(x=>x===1).length+'/'+n,'기록',av(tm).toFixed(1),'| 순위 바뀜',av(pass).toFixed(0),'(마지막 바퀴',av(lastChange).toFixed(1)+')','| 30m 안에 아무도 없는 시간',av(lone).toFixed(0)+'%','| 1위로 달린 시간',av(lead).toFixed(0)+'%','| 부스터',av(bo).toFixed(0)+'%','| 맞음',av(hit).toFixed(1),'벽',av(wall).toFixed(1));
}
