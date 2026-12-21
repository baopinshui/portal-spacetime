/* The original finite rigid worldtube solver is exact only on inertial flat
 * sheets. Keep that solver for unaffected bodies, and certify that accelerated
 * mouths do not sweep across them. Deformable crossings are in the v4 lab. */
(function(root){'use strict';const P=root.ProperPortal,C=root.ClockWorldlines,{add,sub,mul,dot,norm,md}=P;
function tailMouth(tr,T){const s=tr.centerAt(T),v=mul(s.F[0].slice(1),1/s.F[0][0]);return {center:sub(s.z.slice(1),mul(v,T)),velocity:v,basis:s.F.slice(1).map(e=>root.PortalMotion.inverseBoost(e,v).slice(1)),clock:s.tau-T/s.F[0][0]};}
function boxDistance(y,h){const d=y.map((v,j)=>Math.abs(v)-h[j]);return norm(d.map(v=>Math.max(0,v)))+Math.min(0,Math.max(...d));}
function periodicMayTouch(tr,g,s){const box=P.bounds(tr,(g.R+g.a)/(1-tr.accelSupport)),c=box.lo.slice(1).map((x,i)=>(x+box.hi[i+1])/2),h=box.lo.slice(1).map((x,i)=>(box.hi[i+1]-x)/2),X=sub([0,...c],s.O),K=[1,...tr.drift];let lo=-Infinity,hi=Infinity;const clip=(p,k,a,b)=>{if(Math.abs(k)<1e-14)return p>=a&&p<=b;let x=(a-p)/k,y=(b-p)/k;lo=Math.max(lo,Math.min(x,y));hi=Math.min(hi,Math.max(x,y));return lo<=hi;};for(let j=0;j<3;j++){const e=s.E[j],r=s.half[j]+dot(e.slice(1).map(Math.abs),h);if(!clip(md(e,X),md(e,K),-r,r))return false;}const pad=dot(s.U.slice(1).map(Math.abs),h);return clip(-md(s.U,X),-md(s.U,K),(s.properMin??-Infinity)-pad,(s.properMax??Infinity)+pad);}
function checkBody(g,o,result){const data=P.setup(g);if(!data.active||o.type==='plane')return;
 if(result.segments.some(s=>s.chart!==0&&data.pairs[s.pair||0]))throw Error(o.name+'：此刚体世界管进入了含时通道；v3 的刚体模型不支持这种穿越。如需查看弹性立方体与潮汐演示，可打开《动态传送门 · 四种早期构造》。');
 let segments=result.segments.filter(s=>s.chart===0);
 if(o.loopPair!==undefined){const A=g.mouths[2*o.loopPair].center,B=g.mouths[2*o.loopPair+1].center;segments=[{...C.makeInitial({...o,type:'box',position:mul(add(A,B),.5),velocity:[0,0,0],angles:[0,0,0],size:sub(A,B).map(x=>Math.abs(x)*.5+norm(o.size))}),clipPlanes:[]}];}
 for(const tr of data.tracks.filter(t=>t.active))for(const raw of segments){const s={...raw,half:raw.half||o.size},box=P.bounds(tr,g.R+g.a),rr=(g.R+g.a)/(1-tr.accelSupport),pad=rr*s.U[0],speed=Math.max(1e-20,s.U[0]*P.speedBound(tr)+norm(s.U.slice(1)));let lo=box.lo[0],hi=box.hi[0];const spread=s.E.reduce((v,e,j)=>v+Math.abs(e[0])*s.half[j],0);
  lo=Math.max(lo,s.O[0]+s.U[0]*(s.properMin??-1e30)-spread);hi=Math.min(hi,s.O[0]+s.U[0]*(s.properMax??1e30)+spread);
  const message=o.name+'：无法保证运动门避开此有限物体。v3 保留惯性刚体模型；含时通道中的弹性穿越请使用 v4。';
  if(tr.loop){if(periodicMayTouch(tr,g,s))throw Error(message);continue;}
  let t=lo,count=0;while(t<hi&&count++<20000){const X=sub(tr.centerAt(t).z,s.O),y=s.E.map(e=>md(e,X)),gap=(o.type==='sphere'&&o.loopPair===undefined?norm(y)-s.half[0]:boxDistance(y,s.half))-pad;if(gap<=1e-7)throw Error(message);t+=Math.min(hi-t,.4*gap/speed);}if(t<hi)throw Error(message);
  for(const sign of [-1,1]){const T=sign<0?box.lo[0]:box.hi[0],m=tailMouth(tr,T),f={...s,clipPlanes:[...(s.clipPlanes||[]),{n:[sign,0,0,0],c:-sign*T}]};if(C._touchesMouth(f,m,g))throw Error(message);}
 }
}
P.checkBody=checkBody;
})(globalThis);
