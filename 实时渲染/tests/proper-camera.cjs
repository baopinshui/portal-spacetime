const assert=require('assert'),{c,g,P}=require('./proper-core.cjs');
const motion=c.PortalMotion,rows=[];
for(const entering of [1,0]){
 const tau=5,event=g.worldEvent(entering,tau,[.2,.1,g.a+.5]),u=motion.boost([1,0,0,0],[0,0,-.55]),basis=[[-1,0,0],[0,1,0],[0,0,-1]],E=basis.map(v=>g.worldFour(entering,motion.boost([0,...v],[0,0,-.55]),tau)),U=g.worldFour(entering,u,tau),state={chart:0,q:event.q},initial={state,time:event.time,U,E},duration=2.5;
 const camera=new c.PortalCamera(g,state);camera.U=U.slice();camera.E=E.map(e=>e.slice());camera.coordinateTime=event.time;camera.properTime=0;camera.mode='free';camera.orthonormalize();
 const reference=g.advance4(state,event.time,U,duration,E);assert(reference.ok,reference.reason);let maxFrame=0,inside=false;
 for(let j=0;j<600;j++){camera.update(duration/600,{thrust:[0,0,0]});assert(!camera.frozen,camera.lastError);maxFrame=Math.max(maxFrame,camera.tetradError());inside ||= camera.state.chart!==0;}
 assert(inside,'Camera never entered throat');assert.equal(camera.state.chart,0);assert(camera.transitions>=2);const exit=1-entering,local=g.localEvent(exit,camera.coordinateTime,camera.state.q);assert(P.norm(local.q)<4,'Camera did not leave the other mouth');
 const positionError=P.norm(P.sub(camera.state.q,reference.state.q)),velocityError=P.norm(P.sub(camera.U,reference.k)),frameError=Math.max(...camera.E.map((e,i)=>P.norm(P.sub(e,reference.vectors[i]))));assert(positionError<1e-5);assert(velocityError<1e-5);assert(frameError<1e-5);assert(maxFrame<1e-10);assert(Math.abs(camera.properTime-duration)<1e-10);
 // Camera rays are formed from the transported tetrad at the actual exit event.
 assert(Math.abs(P.md(camera.ray([.1,.2,1]).k,camera.ray([.1,.2,1]).k))<1e-10);
 assert(Math.abs(P.md(camera.ray([.1,.2,1],true).k,camera.U))<1e-10);
 rows.push({entering,exiting:exit,transitions:camera.transitions,positionError,velocityError,frameError,maxFrame});
}
console.log('PASS bidirectional camera event / four-velocity / parallel-transported viewing frame / proper clock / exit rays',rows);
