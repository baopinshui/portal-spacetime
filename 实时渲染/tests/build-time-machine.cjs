const fs=require('fs'),vm=require('vm'),assert=require('assert');const h=fs.readFileSync('portal_realtime_v3_3.html','utf8'),c=vm.createContext({console,Blob,TextEncoder});for(const m of [...h.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
const params={R:2,a:.3,h:.12},speed=Math.sqrt(.96),A=[[0,0,-1],[0,1,0],[1,0,0]],B=[[0,0,1],[0,1,0],[-1,0,0]],duration=.8,step=.02,cruise=[.8/5,0,-speed],cruiseSpeed=Math.hypot(...cruise),eta=Math.atanh(cruiseSpeed),axis=cruise.map(x=>x/cruiseSpeed),start=[params.a+.25,0,1],controls=[];
for(let i=0;i<duration/step;i++){const t=(i+.5)*step;controls.push({t,acceleration:axis.map(x=>x*2*eta/duration*Math.sin(Math.PI*t/duration)**2)});}controls.unshift({t:0,acceleration:[0,0,0]});controls.push({t:duration,acceleration:[0,0,0]});
const dummy=new c.PortalGeometry({...params,mouths:[{center:[100,100,100],basis:A},{center:[200,100,100],basis:B}]}),actor=new c.PortalCamera(dummy,{chart:0,q:start.slice()});actor.coordinateTime=10;actor.properTime=10;actor.E=[[0,1,0,0],[0,0,1,0],[0,0,0,1]];
for(let i=0;i<duration/step;i++){const a=Math.hypot(...controls[i+1].acceleration);actor._boost(axis,a*step/2);actor.properTime+=actor._drift(step);actor._boost(axis,a*step/2);}
assert(actor.coordinateTime<15);
const entryPosition=actor.state.q.map((x,i)=>x+cruise[i]*(15-actor.coordinateTime)),distance=entryPosition[0]+params.a,bInitialZ=entryPosition[2]+15*speed;
const mouths=[{center:[0,0,0],basis:A,velocity:[0,0,0],clock:0,gluing:{twist:0,handedness:'preserve'}},{center:[distance,0,bInitialZ],basis:B,velocity:[0,0,-speed],clock:0}];
const g=new c.PortalGeometry({...params,mouths});console.log('COLLISION',c.PortalCollision.validate(mouths,params.R,params.a));
const obj=(id,name,type,position,size,color)=>({id,name,type,chart:0,position,velocity:[0,0,0],angles:[0,0,0],size:[size,size,size],time:0,proper:0,color,style:0});
const traveler={...obj('traveler','旅行钟 · t=10 出发 / t=15 入 B / 返回过去','clock',start.slice(),.12,[1,.8,.18]),time:10,proper:10,motion:{duration,step,controls}};
const clockA=obj('clockA','A 参考钟 · 外部坐标时 t','clock',[0,-2.7,0],.28,[.2,.85,1]);
const clockB={...obj('clockB','B 参考钟 · t/5','clock',[distance,-2.7,bInitialZ],.28,[1,.38,.12]),velocity:[0,0,-speed]};
const ground={...obj('ground','四象限地板','plane',[0,-3.2,0],1,[1,1,1]),size:[.75,1,1]};
const objects=[traveler,clockA,clockB,ground];
for(const o of objects.filter(x=>x.type!=='plane')){const built=o.motion?c.PortalStudioCore.buildMotion(o,g):c.ClockWorldlines.build(o,g);console.log(o.id,{segments:built.segments.length,events:built.events});}
const scene={version:'disc-portal-studio-3.4.0',params,settings:{fov:85,scale:1,timeScale:1,keySmoothing:.18,mouseSmoothing:.12,rayMode:1,rayMix:1,rayTransition:1,brakeDuration:1,diagramPair:0,step:.1,budget:512,tint:false,doppler:false,colorShift:false,debug:0,exposure:1.5},camera:{mode:'static',state:{chart:0,q:[12,7,7]},forward:[-10,-7,0],up:[0,1,0],coordinateTime:0,properTime:0,speed:4,acceleration:.7},mouths,objects};
const built=c.PortalStudioCore.buildMotion(traveler,g),entry=built.events.find(e=>e.from===0&&e.mouth===1),exit=built.events.find(e=>e.from===1&&e.mouth===0),last=built.segments.at(-1);
const returned=last.O.map((x,i)=>x+last.U[i]*(exit.proper-last.clock));
assert(Math.abs(entry.event[0]-15)<1e-9);assert(Math.abs(exit.event[0]-(3+Math.PI*params.h/.8))<1e-8);
assert(returned[0]<10);assert(Math.abs(returned[1]-params.a)<1e-9);
assert(Math.abs(g.localEvent(1,10,mouths[1].center.map((x,i)=>x+mouths[1].velocity[i]*10)).time-2)<1e-10);
function visibleCenters(t){return built.segments.filter(s=>s.chart===0).map(s=>{const tau=(t-s.O[0])/s.U[0],X=s.O.map((x,i)=>x+s.U[i]*tau);return {s,tau,X};}).filter(({s,tau,X})=>tau>s.properMin+1e-8&&tau<s.properMax-1e-8&&s.clipPlanes.every(p=>p.n.reduce((sum,x,i)=>sum+x*X[i],p.c)>=-1e-8));}
for(const [t,count] of [[0,1],[3.5,2],[10.5,2],[15.5,1]])assert.equal(visibleCenters(t).length,count,'Incorrect number of traveler ages at t='+t);
console.log('VERIFIED',JSON.stringify({Bspeed:speed,Bgamma:5,departure:10,entry:entry.event[0],returnTime:returned[0],travelerClockAtReturn:exit.proper,returnPosition:returned.slice(1),segments:built.segments.length}));

fs.writeFileSync('examples/time-machine.json',JSON.stringify(scene,null,2)+'\n');
