const fs=require('fs'),path=require('path'),w=__dirname;
const {snap,old,A,aRight}=require('./fly.cjs');
const {fresh,geometry,cfg,bPoint,B,basis,unit,add,sub,mul,dot,norm}=require('./physics.cjs');
const clocks=JSON.parse(fs.readFileSync(path.join(w,'times.json'),'utf8'));
const forward=unit(sub(old.point,old.pos)),dir=unit(sub(bPoint(1.67,.55,-.3),old.pos)),c=fresh(old.pos,forward,old.T);
const axes=c.E.map(e=>dot(e.slice(1),dir)),clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=clamp(x);return x**3*(10+x*(-15+6*x))};
const yaw0=Math.atan2(axes[0],axes[2]),pitch0=Math.atan2(axes[1],Math.hypot(axes[0],axes[2]));
let u=0,maxErr=0,lastYaw,exit,entry,events=[],rows=[],closest=Infinity;
for(let k=-1;k<702;k++){
 const n=clocks[k+1];
 while(u<n-1e-12){
  const dt=Math.min(1/300,n-u),a=u+dt/2-2.4;
  c.acceleration=(a>0&&a<2.7)?Math.atanh(.78)/2.7*(1-Math.cos(2*Math.PI*a/2.7)):0;
  const ch=c.state.chart, before=c.state.q.slice();
  c.update(dt,{thrust:c.acceleration?axes:[0,0,0]});u+=dt;
  if(c.frozen||c.lastError||c.beta>=1||!Number.isFinite(c.coordinateTime))throw Error('Unphysical route '+[k,c.lastError]);
  maxErr=Math.max(maxErr,c.tetradError());
  if(ch!==c.state.chart){const s=snap(c);events.push({k,u,before,...s,speed:c.beta});if(ch===0)entry=s;else if(c.state.chart===0)exit=s;}
  if(c.state.chart===0)for(const o of cfg.objects.filter(o=>['clock','sphere','box'].includes(o.type))){
    const d=sub(c.state.q,o.position);const gap=o.type==='sphere'?norm(d)-o.size[0]:norm(d.map((s,i)=>Math.max(0,Math.abs(s)-o.size[i])));
    closest=Math.min(closest,gap);
  }
 }
 const s=snap(c);
 const turn=ease((k-14)/125);let yaw=yaw0*turn,pitch=pitch0*turn;
 if(exit){
  const sky=unit(sub(A,c.state.q));
  const ray=c.E.map(e=>e[0]+dot(e.slice(1),sky));
  let to=Math.atan2(ray[0],ray[2]);if(lastYaw!==undefined)to=lastYaw+Math.atan2(Math.sin(to-lastYaw),Math.cos(to-lastYaw));lastYaw=to;
  const blend=ease((k-444)/175);
  yaw+=(to-yaw)*blend;pitch+=(Math.atan2(ray[1],Math.hypot(ray[0],ray[2]))-pitch)*blend;
 }
 c.look(yaw,pitch);const display=c.E.map(e=>e.slice());c.E=s.E;s.E=display;rows.push(s);
}
const bX=dot(sub(events[0].before,B),basis[0]),aX=dot(sub(exit.state.q,A),aRight);
const final=rows.at(-1),audit={events,closest,maxErr,bX,aX,endDist:norm(sub(final.state.q,A)),vOut:events[1].speed};
if(events.length!==2||entry.state.chart!==2||exit.state.chart!==0||norm(sub(exit.state.q,A))>2.31||bX<1.6||aX<1||closest<.45||maxErr>1e-8)throw Error('Trajectory '+JSON.stringify(audit));
fs.writeFileSync(path.join(w,'route.json'),JSON.stringify({rows,audit}));
console.log(JSON.stringify({bX,aX,charts:events.map(e=>[e.k,e.state.chart,e.speed]),endDist:audit.endDist,closest,maxErr}));
