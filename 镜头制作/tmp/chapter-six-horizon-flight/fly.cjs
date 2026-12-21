const fs=require('fs'),path=require('path');
const {cfg,geometry,fresh,bPoint,B,basis,add,sub,mul,norm,unit,dot}=require('./physics.cjs');
const A=cfg.mouths[0].center,old=JSON.parse(fs.readFileSync(path.join(__dirname,'../chapter-six-rim-split/full/scene.json'),'utf8')).last;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const aRight=unit(cross(unit(sub(A,old.eye)),[0,1,0]));
const snap=c=>({T:c.coordinateTime,tau:c.properTime,state:structuredClone(c.state),E:c.E.map(e=>e.slice()),U:c.U.slice()});
function simulate(x,y,v,ramp,coast,dt=.0125,hold=0){
 const c=fresh(old.pos,unit(sub(old.point,old.pos)),old.T+hold);
 const dest=bPoint(x,y,-.3),dir=unit(sub(dest,old.pos)),thrust=c.E.map(e=>dot(e.slice(1),dir)),eta=Math.atanh(v);
 const events=[],frames=[snap(c)];let closest=Infinity,exit=Infinity,maxErr=0,minY=Infinity;
 for(let j=0;j*dt<50;j++){
   const t=j*dt;if(t>=exit+coast)break;
   const ch=c.state.chart,before=snap(c),alpha=t+.5*dt<ramp?eta/ramp*(1-Math.cos(2*Math.PI*(t+.5*dt)/ramp)):0;
   c.acceleration=alpha;c.update(dt,{thrust:alpha?thrust:[0,0,0]});
   if(c.frozen||c.lastError||!Number.isFinite(c.coordinateTime)||norm(c.state.q)>1000||c.beta>.99999)return {valid:false,err:c.lastError};
   const now=snap(c);frames.push(now);maxErr=Math.max(maxErr,c.tetradError());minY=Math.min(minY,ch===0?c.state.q[1]:Infinity);
   if(ch!==c.state.chart){
    events.push({t:(j+1)*dt,T:now.T,ch:now.state.chart,q:now.state.q,v:c.beta, screenX:dot(sub(now.state.q,A),aRight),was:before.state.q});
    if(c.state.chart===0&&exit===Infinity)exit=(j+1)*dt;
    if(events.length>2)return {valid:false,events};
   }
   if(c.state.chart===0){
    for(const o of cfg.objects.filter(o=>['box','clock','sphere'].includes(o.type))){
      const d=sub(c.state.q,o.position);const gap=o.type==='sphere'?norm(d)-o.size[0]:norm(d.map((s,i)=>Math.max(0,Math.abs(s)-o.size[i])));
      closest=Math.min(closest,gap);
    }
   }
 }
 return {valid:events.length===2&&events[0].ch===2&&events[1].ch===0&&norm(sub(events[1].q,A))<2.31,events,frames,maxErr,closest,minY,end:norm(sub(c.state.q,A)),final:c};
}
if(require.main===module){
 for(const v of [.70,.81,.88,.92])for(const ramp of [2.4,3.8,5])for(const x of [1.10,1.45,1.68]){
   let r=simulate(x,0.58,v,ramp,6,.016);
   if(r.valid&&r.closest>.2&&r.minY>-2.8){let e=r.events[1];console.log(x,v,ramp,'entry/exit',...r.events.map(s=>s.t.toFixed(2)), 'exitX',e.screenX.toFixed(2),'end',r.end.toFixed(2),'clearance',r.closest.toFixed(2),'minY',r.minY.toFixed(2),'vout',e.v.toFixed(2));}
 }
}
module.exports={simulate,A,B,old,snap,aRight};
