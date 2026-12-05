const fs=require('fs'), path=require('path'), os=require('os'),vm=require('vm');
const w=__dirname,root=path.resolve(w,'../..'),cache=process.env.PORTAL_RETURN_CACHE||path.join(os.tmpdir(),'portal-ch6-embedded-return');
fs.mkdirSync(cache,{recursive:true});
const cfg=JSON.parse(fs.readFileSync(path.join(root,'tmp/chapter-six-intuition/delivery/scene.json'),'utf8'));
const html=fs.readFileSync(path.join(root,'tmp/chapter-six-axis-flight/scene.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],mod);
const g=new mod.PortalGeometry({...cfg.params,mouths:cfg.mouths}),P=mod.ProperPortal;
P.setup(g);
const {add,sub,mul,dot,norm}=P;
const phase=.38,rad=1.58,v=Number(process.argv[2]||.067),lead=4.65;
const playbackRate=Number(process.argv[3]||1),frameCount=670;
if(!Number.isFinite(playbackRate)||playbackRate<=0)throw Error('Expected a positive playback rate');
const seam=(8*Math.PI+phase)/.16,n=g.worldFour(0,[0,0,0,1],seam).slice(1);
const hit=g.worldEvent(0,seam,[-rad,.12,cfg.params.a]).q;
const start=add(hit,mul(n,-v*lead));
const axis=cfg.mouths[0].center;
const f=sub(axis,add(hit,mul(n,-v*3.5)));f[1]=0;
const heading=add(mul(f,1/norm(f)),mul(n,-.42));
const cam=new mod.PortalCamera(g,{chart:0,pair:0,q:start},{forward:heading,up:[0,1,0]});
cam.coordinateTime=seam-lead;cam.setMode('free');
cam._boost(cam.E.map(e=>dot(e.slice(1),n)),Math.atanh(v));
const h=1/120,events=[];
function snap(){return {state:structuredClone(cam.state),U:[...cam.U],E:cam.E.map(e=>[...e]),T:cam.coordinateTime,tau:cam.properTime};}
const samples=[snap()];let enter,turn,exit;
const lastFrameTime=samples[0].T+(frameCount-1)*playbackRate/60;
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
  if(exit&&p.T>lastFrameTime)break;
}
if(!exit||!turn||norm(sub(samples[Math.round(exit/h)].state.q,axis))>2.5)throw Error(JSON.stringify({v,enter,turn,exit,events}));
// The native integrator advances observer proper time. Interpolate within each recorded
// integration step to sample both views at equal scene-coordinate time intervals.
const frames=[];let ix=0;
if(samples.at(-1).T<=lastFrameTime)throw Error('Trajectory ends before the requested final frame');
for(let k=0;k<frameCount;k++){
  const target=samples[0].T+k*playbackRate/60;
  while(samples[ix+1].T<=target)ix++;
  const s=samples[ix],fraction=(target-s.T)/(samples[ix+1].T-s.T);
  cam.state=structuredClone(s.state);cam.U=s.U.slice();cam.E=s.E.map(e=>e.slice());cam.coordinateTime=s.T;cam.properTime=s.tau;
  if(fraction>1e-10)cam.update(fraction*h,{thrust:[0,0,0]});
  const p=snap(),inside=p.state.chart!==0;
  if(Math.abs(p.T-target)>1.e-5)throw Error('Uniform clock sample missed: '+k);
  const loc=inside?p.state.q:g.localEvent(0,p.T,p.state.q).q;
  const sp=inside?p.state.q[2]:null;
  const look=inside?P.metric(g,p.state,p.T).toCoord(p.E[2]):g.localFour(0,p.E[2],p.T);
  frames.push({...p,loc,sp,forward:[look[1],look[3]],phi:.16*p.T-8*Math.PI});
}
const audit={events,enter,turn,exit,atTurn:samples[Math.round(turn/h)],out:samples[Math.round(exit/h)],v,normal:n,start,hit,playbackRate};
fs.writeFileSync(path.join(cache,'route.json'),JSON.stringify({frames,audit}));
console.log(JSON.stringify({events,turn,depth:audit.atTurn.state.q[2],U:audit.atTurn.U,out:audit.out.U},null,1));
