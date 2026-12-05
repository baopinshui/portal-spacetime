const {keys,core,clearance,g,doc}=require('./audit.cjs');
const assert=require('assert/strict');let minB=Infinity,minA=Infinity,maxVel=0,lastYaw=Infinity;
for(let i=0;i<=4720;i++){const t=i/240,p=core.path(keys,t),T=doc.scene.camera.coordinateTime+t,loc=g.localEvent(0,T,p.position).q;
minB=Math.min(minB,clearance(keys,t));minA=Math.min(minA,Math.hypot(Math.max(0,Math.hypot(...loc.slice(0,2))-g.R),loc[2])-g.a);maxVel=Math.max(maxVel,Math.hypot(...p.velocity));const B=core.rotation(doc.timeline.shots[0].camera.orientation,t),yaw=Math.atan2(-B[2][0],B[2][2]);assert(yaw<=lastYaw+1e-12);lastYaw=yaw;}
assert(minA>0&&minB>0&&maxVel<1);console.log({minA,minB,maxVel,sampledHz:240});
