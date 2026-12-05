const fs=require('fs'),path=require('path'),assert=require('assert/strict'),{createRequire}=require('module'),root=process.cwd(),req=createRequire(path.join(root,'tests/units-elastic.cjs')),src=fs.readFileSync('tests/units-elastic.cjs','utf8').split('let base=D.getState()')[0],{c,D}=Function('require','__dirname',src+';return {c,D}')(req,path.join(root,'tests'));
const doc=JSON.parse(fs.readFileSync('examples/上下双门_四秒迎面碰撞/四秒_上下双门.json')),sh=doc.timeline.shots[0];
D.setScene(doc.scene); const g=D.geometry,C=c.PortalStudioCore,tr=D.proper.tracks[1],A=g.mouths[0].center,T0=doc.scene.camera.coordinateTime;
assert(sh.timeScale===3 && sh.duration===4); const speed=Math.hypot(...C.path(sh.camera.path,1).velocity);
let previousPitch=-Infinity;let maxSpeedError=0;let gap=[Infinity,Infinity],maxV=0,prevY=Infinity,dy=Infinity;const coords=[];
for(let i=0;i<=960;i++){const t=i/240*sh.timeScale,pt=C.path(sh.camera.path,t),T=T0+t,B=tr.centerAt(T).z.slice(1);
 const basis=C.rotation(sh.camera.orientation,t);const pitch=Math.asin(-basis[2][1]);assert(pitch>=previousPitch-1e-10 && Math.abs(basis[2][0])<1e-12 && Math.abs(basis[0][1])<1e-12);previousPitch=pitch;if(t>0 && t<12)maxSpeedError=Math.max(maxSpeedError,Math.abs(Math.hypot(...pt.velocity)-speed));assert(pt.position[1]<=prevY+1e-10);prevY=pt.position[1];maxV=Math.max(maxV,Math.hypot(...pt.velocity));const Y=tr.centerAt(T).F[2];assert(Y.every((v,i)=>Math.abs(v-[0,0,1,0][i])<1e-7));dy=Math.min(dy,B[1]-A[1]);
 const both=[0,1].map(m=>g.localEvent(m,T,pt.position));both.forEach((e,k)=>{gap[k]=Math.min(gap[k],Math.hypot(Math.max(0,Math.hypot(...e.q.slice(0,2))-g.R),e.q[2])-g.a);});
 coords.push({T,A:both[0],B:both[1]});}
console.log({speed,maxSpeedError,gap,maxV});assert(maxSpeedError<1e-4);assert(gap.every(v=>v>0)&&maxV<1&&dy>0);
fs.writeFileSync(path.join(__dirname,'coords.json'),JSON.stringify(coords));console.log({period:tr.cycleDelta[0],minClearance:gap,maxV,minVerticalSeparation:dy});
