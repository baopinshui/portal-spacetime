const assert=require('node:assert/strict');
module.exports=async(page,shot)=>{
 const r=await page.evaluate(()=>{
   const W=WeylRoom;
   const result={};
   function prep(index=0,mode={}){W.begin(index,{c:299792458,...mode});W.action('grab');W.step(1.9);}
   function stats(action,view=0,mode={}){
     prep(view,mode);const start=seat.pos.slice();
     let last=seat.pos.slice(),maxJump=0,states=[],maxE=0,angles=0,maxWall=0,maxGround=0,maxDV=0,s0=seat.scale,t0=sim[5][1];
     W.action(action);const init=seat.v.slice();let oldSpeed=Math.sqrt(rr(init)),i;
     for(i=0;i<1400;i++){
        const k=W.step(),p=seat.pos,speed=Math.sqrt(rr(seat.v));
        maxDV=Math.max(maxDV,speed-oldSpeed);oldSpeed=speed;
        maxJump=Math.max(maxJump,Math.hypot(...add(p,last,-1)));
        maxWall=Math.max(maxWall,Math.sqrt(rr(p))+seatUnit()*chairShape.radius-R);
        maxGround=Math.max(maxGround,seatUnit()*chairShape.half-p[2]);
        angles+=Math.atan2(last[0]*p[1]-last[1]*p[0],last[0]*p[0]+last[1]*p[1]);
        if(i<20&&action!=='throw'){
           const t=k.time-t0;
           maxE=Math.max(maxE,Math.hypot(...add(add(add(start,init,t),axisZ,-.5*9.81*t*t),p,-1)));
        }
        if(states[states.length-1]?.[1]!==seat.phase)states.push([i,seat.phase]);
        last=p.slice();if(seat.phase==='rest')break;
     }
     return {states,s0,scale:seat.scale,scaleErr:seat.scale/s0-Math.exp(-K*angles),end:seat.pos,angle:angles*180/Math.PI,maxJump,maxE,maxWall,maxGround,maxDV};
   }
   for(const a of ['left','right','drop','throw'])result[a]=stats(a);
   for(const s of [1,-1]){
     prep();W.circle(s);let changes=[],prev=seat.pos.slice(),maxJump=0,maxdiff=0;
     for(let i=0;orbit&&i<400;i++){
        const v=W.step(),p=seat.pos;
        const d=Math.hypot(...add(p,prev,-1));
        if(d>.25)changes.push(i);
        maxJump=Math.max(maxJump,d);prev=p.slice();
        maxdiff=Math.max(maxdiff,Math.abs(seat.scale-v.scale));
     }
     const held=W.state(); W.action('drop');W.step(2);
     result['circle'+s]={scale:held.scale,chair:held.chair.scale,maxJump,maxdiff,changes,rest:seat.phase,end:seat.pos};
   }
   for(let idx=0;idx<6;idx++){
     W.begin(idx);W.action('grab');let max=0,frame=0,prev=seat.pos.slice();
     for(let i=0;i<120;i++){
       W.step();const dist=Math.hypot(...add(seat.pos,prev,-1));if(dist>max){max=dist;frame=i;}prev=seat.pos.slice();
     }
     result['pull'+idx]={max,frame,s:seat.scale,centre:seat.pos};
   }
   for(const k of ['left','right']){
     prep();W.action(k);W.step(14);W.action('grab');let max=0,prev=seat.pos.slice();
     for(let i=0;i<140;i++){W.step();max=Math.max(max,Math.hypot(...add(seat.pos,prev,-1)));prev=seat.pos.slice();}
     result['return'+k]={max,phase:seat.phase,scale:seat.scale,centre:seat.pos};
   }
   return result;
 });for(const [key,v] of Object.entries(r))if(v.states)console.log(key,v.states,v.scale,v.angle,v.maxWall,v.maxDV,v.maxE);else if(v.chair)console.log(key,v.chair,v.maxdiff,v.rest);else console.log(key,v.max,v.frame);
};