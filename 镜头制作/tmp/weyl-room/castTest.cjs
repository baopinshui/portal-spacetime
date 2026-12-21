const assert=require('node:assert/strict');
module.exports=async page=>{
 const data=await page.evaluate(()=>{
 const W=WeylRoom,out=[];
 const prepare=()=>{W.begin(0,{c:299792458,pillar:false});W.action('grab');W.step(1.55);};
 const az=d=>Math.atan2(d[1],d[0]);
 const attr=s=>s.basis.slice(6);
 const expect=(x,key)=>{if(!x)throw Error(key)};
 for(const a of ['left','right','throw']){
   prepare();const start=W.state(),size=placed.unit;
   W.action(a);let min=1,max=0,at=0;
   let last=start.chair.pos,peak=0,zero,angles=[],frames=[];
   for(let i=0;i<=70;i++){
     const s=W.state(),pos=s.chair.pos,t=attr(s);
     if(i<18)expect(s.chair.phase==='held','early');
     if(i===18)expect(s.chair.phase==='air','late');
     const angle=wrap(az(t)-az(attr(start)))*180/Math.PI;
     angles.push(angle);
     if(i)peak=Math.max(peak,Math.abs(angle-angles[i-1]));
     if(i===18)zero=Math.hypot(...add(pos,start.chair.pos,-1));
     for(const x of [-1,1])for(const q of [[3.7*x,-5.15,-8.84],[3.29*x,-11.55,-8.84],[3.2*x,-11.25,1.49]]){
       const p=add(pos,rot(add(q,chairShape.pivot,-1),s.chair.yaw),size*s.chair.scale);
       const d=add(p,s.eye,-1),sy=.5-.5*16/9/Math.tan(s.hfov*Math.PI/360)*dot(d,s.basis.slice(3,6))/dot(d,t);
       if(sy>max){at=i;max=sy;}min=Math.min(min,sy);
     }
     frames.push(s);W.step();
   }
   expect(zero<1e-10&&peak>3,'no stroke');
   prepare();W.action(a);
   for(const i of [6,9,15,18,21,24,40]){
     const s=W.step((i-(i===6?0:({9:6,15:9,18:15,21:18,24:21,40:24})[i]))/60);
     expect(Math.hypot(...add(s.basis,frames[i].basis,-1))<1e-9,'different pose'+i);
     expect(Math.hypot(...add(s.chair.pos,frames[i].chair.pos,-1))<1e-8,'different path'+i);
   }
   out.push([a,min,max,at,peak,zero]);
 }
 prepare();W.action('right');W.step(.35);W.action('grab');expect(W.step(1.7).chair.phase==='held','regrab');
 prepare();W.action('left');W.step(.15);W.action('drop');expect(W.step(1).chair.phase==='rest','abort');
 prepare();W.action('throw');W.step(.08);W.action('stow');expect(!W.step(1).tool.on&&!cast,'stow');
 prepare();const b=W.state();W.action('drop');expect(Math.hypot(...add(W.step(.8).basis,b.basis,-1))===0,'drop pose');
 W.begin();W.action('grab');W.step(.21);W.action('right');expect(W.step(1.1).chair.phase==='air','queued');
 return out;
 });console.log(data);
};