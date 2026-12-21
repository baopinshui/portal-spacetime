const assert=require('node:assert/strict');
module.exports=async(page,shot)=>{
 const data=await page.evaluate(()=>{
 const W=WeylRoom,output=[];
 const ready=(m={})=>{W.begin(0,{c:299792458,pillar:false,...m});W.action("grab");return W.step(1.8)};
 const error=()=>Math.atan2(Math.hypot(...cross(sim[4],grip.dir)),dot(sim[4],grip.dir))*180/Math.PI;
 const radius=()=>Math.hypot(...add(add(seat.pos,sim[0],-1),axisZ,-.135*scaleOf(sim)))/scaleOf(sim);
 for(const fps of [30,60,120,165]){
    ready();for(let i=0;i<fps;i++) W.step(1/fps,[0,0,0],[60/fps,0,0]);
    const response=[error(),radius()];W.step(.1);response.push(error());W.step(.25);response.push(error());
    output.push({fps,response});
 }
 const step=[];
 for(const a of [1,-1]){
   ready({pillar:true});W.circle(a);const s=W.step(5);
   step.push([s.scale,s.chair.scale]);
 }
 ready();const move=W.step(.04,[0,0,-1]); const dist=radius();
 look(-.6,.3);const before=error(),after=[];
 for(let i=0;i<30;i++){W.step();after.push(error());}
 const full=ready();look(Math.PI,0);W.step(.45);
 const seam=[error(),...seat.pos];
 return {output,step,dist,before,after,seam};
 }); console.log(data.output,data.step,data.dist,data.before,data.after.slice(-2),data.seam);
 for(const {response:[d,r,x,y]} of data.output)assert(d>3&&d<4&&Math.abs(r-2.22)<1e-10&&y<.002&&x<.65);
 for(const [x,y] of data.step)assert(Math.abs(x-y)<1e-10);
 assert(Math.abs(data.dist-2.22)<1e-9&&data.seam.every(Number.isFinite));
 assert(data.after.every((x,i)=>x<(i?data.after[i-1]:data.before)));
};