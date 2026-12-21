// Offline example authoring only. The player contains no scene-specific code.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.join(__dirname,'..'),file=path.join(root,'examples/multi-camera-orbit.json');
const scene=JSON.parse(fs.readFileSync(file,'utf8')).scene;
scene.mouths.forEach((m,i)=>{if(i%2===0)m.gluing={twist:0,handedness:'preserve'};});
Object.assign(scene.settings,{tint:false,doppler:false,colorShift:false,brightnessMin:.5,brightnessMax:2,fov:90,timeScale:1});
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8'),context=vm.createContext({console,Blob,TextEncoder});
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);for(const script of scripts.slice(0,-1))vm.runInContext(script,context);
const C=context.PortalStudioCore,g=new context.PortalGeometry({...scene.params,mouths:scene.mouths});
const look=(p,q)=>{const d=C.sub(p,q);return [Math.atan2(d[0],d[2])*180/Math.PI,-Math.atan2(d[1],Math.hypot(d[0],d[2]))*180/Math.PI,0];};
const angles=s=>{const b=s.E.map(e=>e.slice(1));b[2]=C.mul(b[2],-1);const pitch=Math.asin(C.clamp(-b[2][1],-1,1));return [Math.atan2(b[2][0],b[2][2]),pitch,Math.atan2(b[0][1],b[1][1])].map(x=>x*180/Math.PI);};
const origin=[-11.392,10.167,14.007],target=[-.5,0,-4],overview=look(origin,target),B=C.basis(C.quat(overview));
scene.camera={mode:'static',state:{chart:0,pair:0,q:origin},U:[1,0,0,0],E:[B[0],B[1],C.mul(B[2],-1)].map(v=>[0,...v]),coordinateTime:0,properTime:0};
let states=[C.clone(scene.camera),C.clone(scene.camera)],elapsed=0;
const shots=[],checks=[],S=scene.params.R/2,radius=3.3*S,height=1.8*S;
const mouthPoint=(m,z)=>g.worldPoint(m,[.5*S,.65*S,z],0);
const aim=m=>C.add(scene.mouths[m].center,[0,1.1*S,0]);
const phase=m=>Math.atan2(scene.mouths[m].basis[2][0],scene.mouths[m].basis[2][2]);
const point=(m,a)=>C.add(scene.mouths[m].center,[radius*Math.sin(a),height,radius*Math.cos(a)]);
const near=[point(0,phase(0)-.35),point(1,phase(1)+Math.PI-.35)];
const cameraSpec=(i,path)=>({id:i?'door-b':'door-a',mode:'static',chart:0,fov:90,path});
const startKey=i=>({t:0,position:states[i].state.q.slice(),angles:angles(states[i])});
const layout=(keys)=>({axis:'horizontal',dividerColor:'#ffffff',dividerWidth:4,keys:keys||[{t:0,framing:1,dividerOpacity:1}]});
function add(id,duration,cameras,keys){
 const shot={id,kind:'physics',duration,cameras,layout:layout(keys),diagram:{visible:false}};
 cameras.forEach((spec,i)=>{
  const track=C.cameraTrack(states[i],spec,g,duration),begin=track.sample(0);
  assert(C.norm(C.sub(states[i].state.q,begin.state.q))<1e-7,'position discontinuity '+id);
  assert(Math.max(...states[i].E.flatMap((v,j)=>v.map((x,k)=>Math.abs(x-begin.E[j][k]))))<1e-6,'view discontinuity '+id);
  const transitions=[];let old=begin;
  for(let f=1;f<=duration*120;f++){
   const s=track.sample(f/120);if(s.state.chart!==old.state.chart)transitions.push({t:elapsed+f/120,from:old.state.chart,to:s.state.chart,position:s.state.q});
   assert(s.state.q.every(Number.isFinite)&&s.E.flat().every(Number.isFinite),'nonfinite camera');old=s;
  }
  if(spec.controls){assert.equal(transitions.length,2);assert([1,2].includes(transitions[0].to)&&transitions[1].to===0);checks.push({shot:id,camera:spec.id,transitions});}
  states[i]=track.end();
 });
 shots.push(shot);elapsed+=duration;
}
function hold(id,duration,keys){add(id,duration,[0,1].map(i=>cameraSpec(i,[startKey(i)])),keys);}
function move(id,duration,positions,targets,keys){add(id,duration,[0,1].map(i=>cameraSpec(i,[startKey(i),{t:duration,position:positions[i],angles:look(positions[i],targets[i])}])),keys);}
hold('全景与白线',3,[{t:0,framing:0,dividerOpacity:0},{t:2,framing:0,dividerOpacity:0},{t:3,framing:0,dividerOpacity:1}]);
move('分别靠近门',5,near,[aim(0),aim(1)],[{t:0,framing:0,dividerOpacity:1},{t:5,framing:1,dividerOpacity:1}]);
hold('门前停留',2);
// The two opposite sides of the paired mouths are used symmetrically.
let entries=[mouthPoint(0,radius),mouthPoint(1,-radius)];
const aligned=(m,sign)=>look(mouthPoint(m,sign*radius),g.worldPoint(m,[.5*S,.65*S,0],0));
function arcToEntry(id,duration,mouths,turn){
 const cameras=[0,1].map(i=>{
  const m=mouths[i],offset=C.sub(states[i].state.q,scene.mouths[m].center),from=Math.atan2(offset[0],offset[2]),to=from+turn[i],path=[startKey(i)];
  for(let j=1;j<=48;j++){const t=(duration-2)*j/48,a=from+turn[i]*C.ease(j/48),blend=C.ease(Math.min(1,t/1.5)),r=C.mix(Math.hypot(offset[0],offset[2]),radius,blend),p=C.add(scene.mouths[m].center,[r*Math.sin(a),C.mix(offset[1],height,blend),r*Math.cos(a)]),b=C.basis(C.slerp(C.quat(path[0].angles),C.quat(look(p,aim(m))),blend));path.push({t,position:p,angles:angles({E:[b[0],b[1],C.mul(b[2],-1)].map(v=>[0,...v])}),ease:'linear'});}
  path[0].ease='linear';path.at(-1).ease='smooth';
  const local=g.localPoint(m,entries[i],0),sign=Math.sign(local[2]);
  path.push({t:duration,position:entries[i],angles:aligned(m,sign)});return cameraSpec(i,path);
 });add(id,duration,cameras);
}
arcToEntry('绕向第一次穿门入口',4,[0,1],[.35,.35]);
function cross(id,mouths,signs){
 const distance=2*(radius-scene.params.a)+Math.PI*scene.params.h,speed=distance/5;
 add(id,6,[0,1].map(i=>({id:i?'door-b':'door-a',mode:'static',fov:90,
  controls:[{t:0,velocity:[0,0,0]},{t:1,velocity:[0,0,speed]},{t:5,velocity:[0,0,speed]},{t:6,velocity:[0,0,0]}],
  viewRotation:[{t:0,angles:[0,0,0]},{t:2.65,angles:[0,0,0]},{t:4.35,angles:[180,0,0]},{t:6,angles:[180,0,0]}]
 })));
 states.forEach((s,i)=>{assert.equal(s.state.chart,0);const dest=1-mouths[i],p=g.localPoint(dest,s.state.q,s.coordinateTime);assert(Math.abs(Math.abs(p[2])-radius)<1e-5,'exit distance');});
}
cross('第一次穿门并回头',[0,1],[1,-1]);
entries=[mouthPoint(1,-radius),mouthPoint(0,radius)];
// Follow a half circle at the destination, approaching the opposite face.
const secondMouths=[1,0];
const turns=states.map((s,i)=>{const off=C.sub(s.state.q,scene.mouths[secondMouths[i]].center),a=Math.atan2(off[0],off[2]),b=phase(secondMouths[i])+(i===0?Math.PI:0);return ((b-a)%(2*Math.PI)+2*Math.PI)%(2*Math.PI);});
arcToEntry('绕至另一面',10,secondMouths,turns);
cross('第二次穿门并回头',secondMouths,[-1,1]);
const finalCameras=[0,1].map(i=>{
 const off=C.sub(states[i].state.q,scene.mouths[i].center),from=Math.atan2(off[0],off[2]),to=phase(i)+(i===0?0:Math.PI)-.35,turn=((to-from)%(2*Math.PI)+2*Math.PI)%(2*Math.PI),path=[startKey(i)];
 for(let j=1;j<=64;j++){const t=10*j/64,a=from+turn*C.ease(j/64),blend=C.ease(Math.min(1,t/1.5)),r=C.mix(Math.hypot(off[0],off[2]),radius,blend),p=C.add(scene.mouths[i].center,[r*Math.sin(a),C.mix(off[1],height,blend),r*Math.cos(a)]),b=C.basis(C.slerp(C.quat(path[0].angles),C.quat(look(p,aim(i))),blend));path.push({t,position:p,angles:angles({E:[b[0],b[1],C.mul(b[2],-1)].map(v=>[0,...v])}),ease:'linear'});}path[0].ease='linear';return cameraSpec(i,path);
});add('完成环绕回到门前',10,finalCameras);hold('环绕后停留',2);
move('回到全景出发位置',6,[origin,origin],[target,target],[{t:0,framing:1,dividerOpacity:1},{t:6,framing:0,dividerOpacity:1}]);
hold('白线消失合回全景',2,[{t:0,framing:0,dividerOpacity:1},{t:1,framing:0,dividerOpacity:0},{t:2,framing:0,dividerOpacity:0}]);
const doc={version:'portal-studio-1',scene,timeline:{fps:60,width:1920,height:1080,shots}};C.normalizeDocument(doc,scene);
fs.writeFileSync(file,JSON.stringify(doc,null,2)+'\n');fs.writeFileSync(path.join(root,'examples/multi-camera-crossing-checks.json'),JSON.stringify({duration:elapsed,crossings:checks},null,2)+'\n');
console.log('Wrote',file,elapsed+' seconds, two traversals per camera');
