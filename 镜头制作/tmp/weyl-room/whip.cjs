const assert=require('node:assert/strict'),fs=require('fs'),path=require('path')
module.exports=async(page,shot)=>{
 const data=await page.evaluate(()=>{
 const W=WeylRoom;
 const result={};
 for(const action of ['right','left','throw']){
   W.begin(0,{c:299792458,pillar:false});W.action('grab');const start=W.step(2);
   const states=[];
   W.action(action);
   let prev=seat.pos;
   for(let i=0;i<=54;i++){
     const s=W.state(),f=s.basis.slice(6);
     const d=add(seat.pos,s.eye,-1),a=Math.atan2(dot(f,start.basis.slice(0,3)),dot(f,start.basis.slice(-3)))*180/Math.PI;
     const h=Math.atan2(dot(d,s.basis.slice(0,3)),dot(d,f))*180/Math.PI;
     const vert=Math.atan2(dot(d,s.basis.slice(3,6)),dot(d,f))*180/Math.PI;
     const v=mul(add(seat.pos,prev,-1),60);
     states.push({s,a,h,vert,vel:Math.hypot(...v)});
     prev=seat.pos;W.step();
   }
   result[action]={states,end:W.step(13)};
 }
 return result;
 });
 for(const [a,{states,end}] of Object.entries(data)){
   console.log(a,'release',states.findIndex(r=>r.s.chair.phase==='air'),end.chair.phase,end.chair.scale);
   if(a!=='left')console.log(states.map(({a,h,vert,vel},i)=>[i,a,h,vert,vel].map(x=>Math.round(x))).filter((r,i)=>i<25||i%5===0).map(r=>r.join(' ')).join('\n'));
   const pics=[0,6,10,13,15,17,18,19,20,22,24,26,30,35,42,54];
   for(const i of pics){
     const w=448,body=await page.evaluate(({w,s})=>WeylRoom.renderFrame(0,w,{...s,ss:2}).image,{w,s:states[i].s});
     fs.writeFileSync(path.join(__dirname,'whip-'+a+'-'+i+'.png'),Buffer.from(body,'base64'))
   }
 }
};