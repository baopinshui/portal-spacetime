const fs=require('fs'),path=require('path'),vm=require('vm');
const dir=__dirname,root=path.resolve(dir,'../..'),hist=require(path.join(root,'proper-portal/scene4-repro.json')),options=require('./candidates.json');
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(s=>!/x-shader/.test(s[1])).slice(0,-1))vm.runInContext(s[2],mod);
const g=new mod.PortalGeometry({R:2,a:0,h:0,mouths:hist.mouths.slice(0,2)}),P=mod.ProperPortal;P.setup(g);
const {add,sub,dot,norm,mul}=P,unit=v=>mul(v,1/norm(v));
const phi=.16*(hist.camera.coordinateTime-hist.mouths[0].motion.reference);
const cam=hist.camera,eye=cam.state.q.slice(),off=options.off,tang=options.tang;
eye[0]+=off*Math.sin(phi)+tang*Math.cos(phi);eye[2]+=off*Math.cos(phi)-tang*Math.sin(phi);
function trace(px,py){
  const tan=Math.tan(hist.settings.fov*Math.PI/360),n=unit([(2*px+1-960)*tan/960,(1080-2*py-1)*tan/960,1]);
  let K=cam.U.map((v,j)=>-v+n.reduce((sum,d,i)=>sum+d*cam.E[i][j],0)),T=cam.coordinateTime,x=eye.slice();
  const pts=[[T,...x]],events=[];
  for(let j=0;j<32;j++){
    const ground=(-3.5-x[1])/K[2],limit=ground>1e-8?ground:Infinity;
    const hits=g.mouths.map((_,i)=>g.intersectMouth4(i,x,T,K,Math.min(limit,180/Math.abs(K[0])))).filter(Boolean).sort((a,b)=>a.t-b.t);
    if(!hits.length){
      if(!Number.isFinite(limit))return null;
      pts.push([T+K[0]*limit,...add(x,mul(K.slice(1),limit))]);pts.reverse();
      for(let i=1;i<pts.length;i++){
        const a=pts[i-1],b=pts[i],dt=b[0]-a[0];
        if(!(dt>0)||Math.abs(norm(sub(b.slice(1),a.slice(1)))-dt)>1e-6)throw Error('Non-null external segment');
      }
      return {pixel:[px,py],pts,events:events.reverse(),arrival:cam.coordinateTime};
    }
    const h=hits[0];if(h.i!==0)return null;
    const t=T+K[0]*h.t,pos=add(x,mul(K.slice(1),h.t));
    const sc=P.crossThin(g,h,K,[]);
    if(!sc.reflected)return null;
    if(Math.abs(sc.time-t)>1e-7||norm(sub(sc.state.q,pos))>1e-6)throw Error('Jump at thin reflection');
    const local=g.localEvent(0,t,pos).q;if(Math.abs(local[2])>1e-6||Math.hypot(...local.slice(0,2))>2.000001)throw Error('Reflection off surface');
    pts.push([t,...pos]);events.push({start:t,end:t});x=sc.state.q;T=sc.time;K=sc.k;
  }
  return null;
}
const rays=[];
for(let n=1;n<=options.candidates.length;n++){
  let ray=null;
  for(const p of options.candidates[n-1]){
    const test=trace(...p);
    if(test?.events.length!==n)continue;
    ray=test;break;
  }
  if(!ray)throw Error('No verified representative for '+n);
  console.log(n,ray.pixel,'reflection intervals before reception',ray.events.map(e=>[+(e.start-cam.coordinateTime).toFixed(3),+(e.end-cam.coordinateTime).toFixed(3)]));
  rays.push(ray);
}
fs.writeFileSync(path.join(dir,'rays.json'),JSON.stringify({eye,T:cam.coordinateTime,phi,rays}));
