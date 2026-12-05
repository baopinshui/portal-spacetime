const fs=require('fs'),path=require('path'),vm=require('vm');
const dir=__dirname,root=path.resolve(dir,'../..'),hist=require(path.join(root,'proper-portal/scene4-repro.json')),options=require('./candidates.json');
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(s=>!/x-shader/.test(s[1])).slice(0,-1))vm.runInContext(s[2],mod);
const g=new mod.PortalGeometry({R:2,a:.01,h:.02/Math.PI,mouths:hist.mouths.slice(0,2)}),P=mod.ProperPortal;P.setup(g);
const {add,sub,dot,norm,mul}=P,unit=v=>mul(v,1/norm(v));
const phi=.16*(hist.camera.coordinateTime-hist.mouths[0].motion.reference);
const cam=hist.camera,eye=cam.state.q.slice(),off=options.off,tang=options.tang;
eye[0]+=off*Math.sin(phi)+tang*Math.cos(phi);eye[2]+=off*Math.cos(phi)-tang*Math.sin(phi);
const oldExit=g._exit4;
const stop='recorded exit';
function trace(px,py,fine){
  const tan=Math.tan(hist.settings.fov*Math.PI/360),n=unit([(2*px+1-960)*tan/960,(1080-2*py-1)*tan/960,1]);
  let K=cam.U.map((v,j)=>-v+n.reduce((s,x,i)=>s+x*cam.E[i][j],0)),T=cam.coordinateTime,x=eye.slice();
  const pts=[[T,...x]],events=[];
  for(let j=0;j<16;j++){
    const ground=(-3.5-x[1])/K[2],lim=ground>1e-8?ground:Infinity;
    const hit=g.intersectMouth4(0,x,T,K,Math.min(lim,180/Math.abs(K[0])));
    if(!hit){
      if(!Number.isFinite(lim))return null;
      pts.push([T+K[0]*lim,...add(x,mul(K.slice(1),lim))]);
      return {pixel:[px,py],pts:pts.reverse(),events:events.reverse(),arrival:cam.coordinateTime};
    }
    if(!hit.face){console.log('rim',j);return null}
    const entry=g._enter4(hit,K,[]),boundary=add(x,mul(K.slice(1),hit.t));
    const start=T+K[0]*hit.t;pts.push([start,...boundary]);
    let result=null,side=null,st=entry.state,tt=entry.time,k=entry.k;
    g._exit4=function(q,t,v,vs,s){result=oldExit.call(this,q,t,v,vs,s);side=s;throw Error(stop);};
    try{
      for(let i=0;i<(fine?7000:1)&&!result;i++){
        const h=fine?.004/Math.abs(k[0]):100;
        const a=g.advance4(st,tt,k,h);
        if(result)break;
        if(!a.ok||a.state.chart!==entry.state.chart){console.log('fail',j,a.reason,a.state.chart);return null;}
        st=a.state;tt=a.time;k=a.k;
        if(fine){
          const q=g.worldEvent(0,tt,[st.q[0],st.q[1],-hit.face*st.q[2]]);
          pts.push([q.time,...q.q]);
        }
      }
    }finally{g._exit4=oldExit;}
    if(!result||side!==-1){console.log('exit',j,side);return null;}
    x=result.state.q;T=result.time;K=result.k;
    pts.push([T,...x]);events.push({start:T,end:start});
  }
  return null;
}
const rays=[];
if(process.argv.includes('--diagnose')){
  for(const p of options.candidates[5].slice(0,3)){
    const a=trace(...p,false),b=trace(...p,true);
    console.log(p,a?.events.length,b?.events.length);
  }
  process.exit();
}
for(let n=1;n<=options.candidates.length;n++){
  let ray=null;
  for(const p of options.candidates[n-1]){
    const test=trace(...p,false);
    if(test?.events.length!==n)continue;
    const full=trace(...p,true);
    if(full?.events.length!==n)continue;
    if(!full.pts.every((a,i)=>!i||a[0]>=full.pts[i-1][0]-1e-8))throw Error('Time ordering');
    ray=full;break;
  }
  if(!ray)throw Error('No verified representative for '+n);
  console.log(n,ray.pixel,'reflection intervals before reception',ray.events.map(e=>[+(e.start-cam.coordinateTime).toFixed(3),+(e.end-cam.coordinateTime).toFixed(3)]));
  rays.push(ray);
}
fs.writeFileSync(path.join(dir,'rays.json'),JSON.stringify({eye,T:cam.coordinateTime,phi,rays}));
