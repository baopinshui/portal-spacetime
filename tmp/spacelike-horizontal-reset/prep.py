from pathlib import Path
import os
d=Path('tmp/spacelike-horizontal-reset');prev=Path('tmp/spacelike-default-rendezvous')
p=(prev/'shot.js').read_text('utf-8-sig')
a=p.index(' const outPaths=');b=p.index(" let loaded=",a)
p=p[:a]+""" // Lanes are (screen side, depth angle in the horizontal plane, start-frame offset).
 // A positive depth angle heads towards the far side of the floor.
 const exits={
   m0:[1,22,4],m1:[1,-39,0],'ground-clock-left':[-1,15,3],
   'ground-clock-right':[-1,-34,0],'incoming-lab-clock':[-1,39,7],returning:[1,-23,6]
 };
 const entries={
   m0:[1,19,2],m1:[-1,30,4],m2:[1,-23,0],m3:[-1,-20,3],
   loopClock:[-1,36,6],clock1:[1,38,4],sphere1:[-1,18,2],sphere2:[1,-33,7],
   sphere3:[-1,-41,5],box1:[1,9,1],box2:[-1,39,3],platformB:[-1,5,0],
   axisx:[1,-37,3],axisz:[-1,-19,5]
 };
 const wideF=unit(sub(wideAim,wide)),depthAxis=unit([wideF[0],0,wideF[2]]);
 const sideAxis=[-depthAxis[2],0,depthAxis[0]],tanHalf=Math.tan(66*Math.PI/360);
 const lanes=new Map();
 function shift(layout,outgoing,k,key){
   if(key==='ground')return zero;
   const id=(outgoing?'out:':'in:')+key;
   const [side,deg,stagger]=(outgoing?exits:entries)[key];
   if(!lanes.has(id)){
     const mouth=/^m(\\d)$/.exec(key),object=layout.objects.find(o=>o.id===key);
     let q=mouth?layout.mouths[Number(mouth[1])].center:object?object.position:at(incoming.t);
     if(outgoing&&key==='m1'){
       // The moving B mouth is seen at its retarded event.
       const eyeTime=incoming.t+.181135123954*135;
       const rel=sub(add(B,mul(vel,eyeTime)),wide),rv=dot(rel,vel);
       const delay=dot(rel,rel)/(Math.sqrt(rv*rv+(1-dot(vel,vel))*dot(rel,rel))+rv);
       q=add(B,mul(vel,eyeTime-delay));
     }
     const angle=deg*Math.PI/180;
     const dir=add(mul(sideAxis,side*Math.cos(angle)),mul(depthAxis,Math.sin(angle)));
     const rel=sub(q,wide),radius=mouth?3.6:object?Math.hypot(...object.size):1.25;
     const margin=(radius+1.5)*Math.sqrt(1+tanHalf*tanHalf);
     const length=Math.max(6,(dot(rel,wideF)*tanHalf+margin-side*dot(rel,sideAxis))/
                                  (side*dot(dir,sideAxis)-tanHalf*dot(dir,wideF)));
     lanes.set(id,mul(dir,length));
   }
   const start=outgoing?155+stagger:225+stagger;
   const stop=outgoing?224:296+stagger;
   const u=outgoing?limit((k-start)/(stop-start)):1-limit((k-start)/(stop-start));
   return mul(lanes.get(id),u*u*(2.5-1.5*u));
 }
"""+p[b:]
p=p.replace('const old=k<235;stage(k,old);','const old=k<225;stage(k,old);')
a=p.index(' return {frames:N,period:')
p=p[:a]+""" window.auditLanes=()=>{
   let dy=0;
   for(const [layout,outgoing,table] of [[oldLayout,true,exits],[newLayout,false,entries]]){
     for(const key of Object.keys(table))for(let k=105;k<=392;++k)
       dy=Math.max(dy,Math.abs(shift(layout,outgoing,k,key)[1]));
   }
   if(dy!==0)throw Error('vertical displacement '+dy);
   return {vertical:dy,depart:Object.keys(exits).length,arrive:Object.keys(entries).length};
 };
"""+p[a:]
(d/'shot.js').write_text(p,'utf8')
r=(prev/'render.cjs').read_text('utf8')
i=r.index('const native=process.argv.includes');j=r.index(';\nfor(const i',i)
r=r[:i]+"""const native=process.argv.includes('--native');const frames=(process.argv.includes('--check')?[106,154,171,188,207,220,224,225,232,246,260,275,289,304,390]:Array.from({length:288},(_,i)=>i+105)).filter(i=>native?i>=225:i<225)"""+r[j:]
r=r.replace('console.log(info);',"console.log(await ev('auditLanes()'));")
(d/'render.cjs').write_text(r,'utf8')
dest=d/'delivery';dest.mkdir(exist_ok=True)
for i in range(1180):
 if 105<=i<=392:continue
 f='f%04d.jpg'%i;os.link(prev/'delivery'/f,dest/f)
