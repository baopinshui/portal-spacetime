const fs=require('fs'),path=require('path');
const {fresh,step,bPoint,basis,B,cfg,geometry,add,sub,mul,norm,unit,dot}=require('./physics.cjs');
const w=__dirname;
const start=91702, length=92961-start, release=196, freeze=658;
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=(x,a,b)=>{const u=clamp((x-a)/(b-a));return u**3*(10+u*(-15+6*u));};
const mix=(a,b,t)=>add(a,mul(sub(b,a),t));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const up=[0,1,0],A=cfg.mouths[0].center;
const incoming=fs.readFileSync(path.join(w,'../chapter-six-question-orbit/orbit.js'),'utf8');
const rig=eval('(()=>{'+incoming.slice(incoming.indexOf('  const midpoint='),incoming.indexOf('  const matte='))+'return rig;})()');
const initial=rig(start-90840), T0=initial.T, duration=Number(process.argv[2]||76.5);
const speed=.1, normal=mul(basis[2],-1);
const snapshot=c=>({state:structuredClone(c.state),U:c.U.slice(),E:c.E.map(e=>e.slice()),T:c.coordinateTime,tau:c.properTime});
function hermite(s,x,y,m0,m1){
  return x+(y-x)*s*s*(3-2*s)+m0*s*(1-s)**2+m1*s*s*(s-1);
}
function clock(k,keys) {
  const j=keys.findIndex(p=>p[0]>=k);
  if(j<=0)return keys[j===0?0:keys.length-1][1];
  const [a,x,m]=keys[j-1], [b,y,n]=keys[j];
  return hermite((k-a)/(b-a),x,y,m*(b-a),n*(b-a));
}
const speedKeys=[[0,0,.035],[93,duration*.46,duration/120],[release,duration,.027]];
const tauKeys=[[release,0,.027],[290,2.18,.023],[438,5.95,.022],[658,9.55,.020],
               [788,15.0,.066],[1258,51.0,.073]];
function track(side) {
  const x=side===0?-1.84:.465,y=side===0?.22:1.78;
  const releaseQ=bPoint(x,y,.52);
  const vEnd=mul(normal,speed), fEnd=unit(add(normal,mul(up,side===0?-.23:-.095)));
  const post=fresh(releaseQ,fEnd,T0+duration);
  const boost=post.E.map(e=>dot(e.slice(1),normal));
  post._boost(boost,Math.atanh(speed));
  const rows=[],events=[];
  let tau=0, maxSpeed=0, minGap=Infinity, lastYaw, freezePosition, rightMinDist=Infinity;
  for(let k=0;k<length;k++){
    if(side===0&&k>freeze){rows.push(rows[freeze]);continue;}
    let s;
    if(k<=release){
      const elapsed=clock(k,speedKeys),u=elapsed/duration;
      const p=initial.eye.map((q,i)=>hermite(u,q,releaseQ[i],0,duration*vEnd[i]));
      const v=initial.eye.map((q,i)=>(releaseQ[i]-q)*6*u*(1-u)/duration+vEnd[i]*(3*u*u-2*u));
      const forward=unit(mix(initial.f,fEnd,ease(u,0,.85)));
      const c=fresh(p,forward,T0+elapsed),beta=norm(v);
      if(beta)c._boost(c.E.map(e=>dot(e.slice(1),v)/beta),Math.atanh(beta));
      maxSpeed=Math.max(maxSpeed,beta);s=snapshot(c);
    }else {
      const next=clock(k,tauKeys), prev=post.state.chart;step(post,next-tau);tau=next;
      if(prev!==post.state.chart)events.push({k,tau,T:post.coordinateTime,chart:post.state.chart,
        q:post.state.q.slice(),speed:post.beta});
      if(post.tetradError()>1e-8)throw Error('Unphysical tetrad');
      s=snapshot(post);
      if(side===1&&events.length===2){
        const d=sub(A,post.state.q), target=unit(d);
        // Sky direction to the stationary centre, measured in the moving camera's tetrad.
        const ray=post.E.map(e=>e[0]+dot(target,e.slice(1)));
        let yaw=Math.atan2(ray[0],ray[2]);
        if(lastYaw!==undefined)yaw=lastYaw+Math.atan2(Math.sin(yaw-lastYaw),Math.cos(yaw-lastYaw));
        lastYaw=yaw;
        const pitch=Math.atan2(ray[1],Math.hypot(ray[0],ray[2]));
        const turn=ease(k,events[1].k+10,794);
        post.look(yaw*turn,pitch*turn);
        const adjusted=post.E.map(e=>e.slice());
        post.E=s.E;s.E=adjusted;
        if(k>=794)rightMinDist=Math.min(rightMinDist,norm(d));
      }
      if(k===freeze)freezePosition=s.state.q;
    }
    if(s.state.chart===0){
      for(const obj of cfg.objects.filter(o=>['sphere','clock','box'].includes(o.type))){
        const d=sub(s.state.q,obj.position);
        const gap=obj.type==='sphere'?norm(d)-obj.size[0]:norm(d.map((n,i)=>Math.max(0,Math.abs(n)-obj.size[i])));
        minGap=Math.min(minGap,gap);
      }
    }
    rows.push(s);
  }
  if(events.length!==2||events[0].chart!==1||events[1].chart!==0||
      norm(sub(events[1].q,A))>2.32||Math.abs(events[0].speed-speed)>1e-4)throw Error('Seam sequence '+JSON.stringify(events));
  const exit=events[1],last=rows[length-1];
  const drift=side===0?norm(sub(freezePosition,exit.q)):null;
  const endGap=norm(sub(last.state.q,A));
  if(side===0&&(drift>.085||exit.speed>.020))throw Error('Left drift '+drift);
  if(side===1&&(Math.abs(exit.speed/speed-2)>.035||endGap<8))throw Error('Right trajectory');
  if(side===1){
    let prior=0;
    for(const p of rows.slice(794)){
      const d=norm(sub(p.state.q,A));if(d<prior-1e-7)throw Error('Not receding');prior=d;
    }
  }
  return {rows,audit:{x,y,events,maxSpeed,minGap,drift,endGap,rightMinDist}};
}
const tracks=[track(0),track(1)];
const audit=tracks.map(t=>t.audit);
if(process.argv.includes('--phase-scout')){
  const s=tracks[0].rows[freeze],landmarks=[];
  for(const o of cfg.objects.filter(o=>['clock','box','sphere'].includes(o.type))){
    const d=sub(o.position,s.state.q),n=unit(d);
    const [x,y,z]=s.E.map(e=>e[0]+dot(e.slice(1),n));
    if(z>0&&Math.abs(x/z)<.65&&Math.abs(y/z)<.65)landmarks.push([o.id,+(x/z).toFixed(2),+(y/z).toFixed(2),+norm(d).toFixed(1)]);
  }
  console.log(duration,audit.map(a=>+a.minGap.toFixed(2)).join(','),JSON.stringify(landmarks));
}else console.log(JSON.stringify(audit,null,1));
if(!process.argv.includes('--audit')&&!process.argv.includes('--phase-scout')){
  if(audit.some(s=>s.minGap<.25))throw Error('Object clearance');
  fs.writeFileSync(path.join(w,'route.json'),JSON.stringify({tracks:tracks.map(t=>t.rows),audit,freeze,start,length}));
}
