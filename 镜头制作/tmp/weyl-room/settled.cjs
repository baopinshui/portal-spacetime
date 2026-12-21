const assert=require('node:assert/strict');
module.exports=async(page,shot)=>{
 const r=await page.evaluate(()=>{
   const W=WeylRoom;
   function hold(){ W.begin(0,{c:299792458,pillar:false}); W.action('equip'); W.step(.51);W.action('grab');return W.step(1.61); }
   let base=hold(); const saved=W.renderFrame(0,480,base).image;
   let end={};
   for(const a of ['right','left','drop','throw']){
     hold();W.action(a);for(let i=0;i<780;++i)W.step();let v=W.state();
     if(![...v.chair.pos,...v.chair.v,v.chair.scale].every(Number.isFinite))throw Error('invalid');
     end[a]=[v.chair.scale,v.chair.phase,v.chair.v];
   }
   let held=hold();const same=W.renderFrame(0,480,held).image===saved;
   let lap=[];
   for(const s of [1,-1]){hold();W.circle(s);let state=W.step(4);
     const theta=Math.atan2(state.chair.pos[1],state.chair.pos[0]);
     const diff=Math.atan2(Math.sin(theta-deskBearing),Math.cos(theta-deskBearing));
     if(Math.abs(state.chair.scale-state.scale*Math.exp(-K*diff))>1e-11)throw Error('transport during lag');
     state=W.step(1);
     lap.push([state.scale,state.chair.scale]);}
   return {held,same,lap,end};
 });
 assert(r.same);
 for(const a of Object.values(r.end))assert(a[1]==='rest'&&Math.hypot(...a[2])===0);
 for(const [x,y] of r.lap)assert(Math.abs(x-y)<1e-12);
 console.log(r.end,r.lap,'repeat',r.same);
 await shot('传送枪抓椅_原帧',1920,r.held);await shot('传送枪抓椅_类空',960,{...r.held,spacelike:true});
}