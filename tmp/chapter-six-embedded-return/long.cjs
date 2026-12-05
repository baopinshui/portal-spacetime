const fs=require('fs'), path=require('path'), os=require('os'),vm=require('vm');
const w=__dirname,root=path.resolve(w,'../..'),cache=path.join(os.tmpdir(),'portal-ch6-embedded-return');
fs.mkdirSync(cache,{recursive:true});
const cfg=JSON.parse(fs.readFileSync(path.join(root,'tmp/chapter-six-intuition/delivery/scene.json'),'utf8'));
const html=fs.readFileSync(path.join(root,'tmp/chapter-six-axis-flight/scene.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],mod);
const g=new mod.PortalGeometry({...cfg.params,mouths:cfg.mouths}),P=mod.ProperPortal;
P.setup(g);
const {add,sub,mul,dot,norm}=P;
const phase=.38,rad=1.58,v=Number(process.argv[2]||.067),lead=3.5;
const seam=(8*Math.PI+phase)/.16,n=g.worldFour(0,[0,0,0,1],seam).slice(1);
const hit=g.worldEvent(0,seam,[-rad,.12,cfg.params.a]).q;
const start=add(hit,mul(n,-v*lead));
const axis=cfg.mouths[0].center;
const f=sub(axis,start);f[1]=0;
const heading=add(mul(f,1/norm(f)),mul(n,-.42));
const cam=new mod.PortalCamera(g,{chart:0,pair:0,q:start},{forward:heading,up:[0,1,0]});
cam.coordinateTime=seam-lead;cam.setMode('free');
cam._boost(cam.E.map(e=>dot(e.slice(1),n)),Math.atanh(v));
const h=1/120,events=[];
function snap(){return {state:structuredClone(cam.state),U:[...cam.U],E:cam.E.map(e=>[...e]),T:cam.coordinateTime,tau:cam.properTime};}
const samples=[snap()];let enter,turn,exit;
for(let j=1;j<6000;j++){
  const was=cam.state.chart,before=cam.state.q[2];
  cam.update(h,{thrust:[0,0,0]});
  if(cam.frozen||cam.tetradError()>1e-7)throw Error(cam.lastError||'observer');
  const p=snap();samples.push(p);
  if(p.state.chart!==was){
    events.push([j*h,p.state.chart,p.state.q]);
    if(!enter)enter=j*h;else if(!exit)exit=j*h;
  }
  if(enter&&!exit&&!turn&&was===1&&p.state.chart===1&&p.state.q[2]<before)turn=(j-.5)*h;
  if(exit&&j*h>exit+5.2)break;
}
if(!exit||!turn||norm(sub(samples[Math.round(exit/h)].state.q,axis))>2.5)throw Error(JSON.stringify({v,enter,turn,exit,events}));
// A monotone cubic maps the measured seam and turning times to the spoken cues.
const xs=[0,193,422,581,669],ys=[0,enter,turn,exit,exit+2.20];
const slopes=xs.slice(1).map((x,i)=>(ys[i+1]-ys[i])/(x-xs[i]));
const tangent=xs.map((_,i)=>i===0?slopes[0]:i===4?slopes[3]:2/(1/slopes[i-1]+1/slopes[i]));
function frameTime(k){let i=xs.findIndex(x=>x>k)-1;if(i<0)i=3;
  const span=xs[i+1]-xs[i],u=(k-xs[i])/span,b=1-u;
  return b*b*(1+2*u)*ys[i]+u*u*(3-2*u)*ys[i+1]+span*u*b*(b*tangent[i]-u*tangent[i+1]);
}
const frames=[];
for(let k=0;k<670;k++){
  const u=Math.max(0,(k-581)/88);const t=frameTime(k)+2.8*u*u*(2-u),ix=Math.floor(t/h),s=samples[ix];
  cam.state=structuredClone(s.state);cam.U=s.U.slice();cam.E=s.E.map(e=>e.slice());cam.coordinateTime=s.T;cam.properTime=s.tau;
  if(t-ix*h>1e-10)cam.update(t-ix*h,{thrust:[0,0,0]});
  const p=snap(),inside=p.state.chart!==0;
  const loc=inside?p.state.q:g.localEvent(0,p.T,p.state.q).q;
  const sp=inside?p.state.q[2]:null;
  const look=inside?P.metric(g,p.state,p.T).toCoord(p.E[2]):g.localFour(0,p.E[2],p.T);
  frames.push({...p,loc,sp,forward:[look[1],look[3]],phi:.16*p.T-8*Math.PI});
}
const audit={events,enter,turn,exit,atTurn:samples[Math.round(turn/h)],out:samples[Math.round(exit/h)],v,normal:n,start,hit};
fs.writeFileSync(path.join(cache,'route-long.json'),JSON.stringify({frames,audit}));
console.log(JSON.stringify({events,turn,depth:audit.atTurn.state.q[2],U:audit.atTurn.U,out:audit.out.U},null,1));
