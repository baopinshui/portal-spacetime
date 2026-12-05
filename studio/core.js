/* Embedded in the offline HTML by build.cjs. No external runtime dependencies. */
(function(root){
'use strict';
const clone=x=>JSON.parse(JSON.stringify(x));
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const norm=a=>Math.hypot(...a),unit=a=>mul(a,1/(norm(a)||1));
function ease(x,kind='smooth'){x=clamp(x);if(kind==='linear')return x;if(kind==='cubic')return x*x*(3-2*x);if(kind==='hold')return x<1?0:1;return x*x*x*(10+x*(-15+6*x));}
function derivative(x,kind='smooth'){x=clamp(x);return kind==='linear'?1:kind==='hold'?0:30*x*x*(1-x)*(1-x);}
function mix(a,b,t){if(Array.isArray(a))return a.map((v,i)=>mix(v,b[i],t));if(typeof a==='number')return a+(b-a)*t;return t<1?a:b;}
function span(keys,t){if(!keys?.length)return null;if(t<=keys[0].t)return [keys[0],keys[0],0];for(let i=1;i<keys.length;i++)if(t<=keys[i].t)return [keys[i-1],keys[i],(t-keys[i-1].t)/(keys[i].t-keys[i-1].t)];return [keys.at(-1),keys.at(-1),0];}
function field(keys,k,name,fallback){for(let i=keys.indexOf(k);i>=0;i--)if(keys[i][name]!==undefined)return keys[i][name];return fallback;}
function value(keys,t,name,fallback){const s=span(keys,t);if(!s)return clone(fallback);let [a,b,u]=s;return mix(field(keys,a,name,fallback),field(keys,b,name,fallback),ease(u,a.ease));}
// Rotation quaternions use the same Y, X, Z convention as the scene editor.
function quat(angles){const [y,p,r]=angles.map(v=>v*Math.PI/360),cy=Math.cos(y),sy=Math.sin(y),cp=Math.cos(p),sp=Math.sin(p),cr=Math.cos(r),sr=Math.sin(r);return [cy*sp*cr+sy*cp*sr,sy*cp*cr-cy*sp*sr,cy*cp*sr-sy*sp*cr,cy*cp*cr+sy*sp*sr];}
function slerp(a,b,t){let d=dot(a,b);if(d<0){b=mul(b,-1);d=-d;}if(d>.9995)return unit(mix(a,b,t));const angle=Math.acos(clamp(d,-1,1));return add(mul(a,Math.sin((1-t)*angle)/Math.sin(angle)),mul(b,Math.sin(t*angle)/Math.sin(angle)));}
function basis(q){const [x,y,z,w]=q;return [[1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w)],[2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)],[2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y)]];}
function angles(B){const p=Math.asin(clamp(-B[2][1],-1,1)),cp=Math.cos(p);return [Math.abs(cp)>1e-8?Math.atan2(B[2][0],B[2][2]):Math.atan2(-B[0][2],B[0][0]),p,Math.abs(cp)>1e-8?Math.atan2(B[0][1],B[1][1]):0].map(x=>x*180/Math.PI);}
function rotation(keys,t,fallback=[0,0,0]){const s=span(keys,t);if(!s)return basis(quat(fallback));const [a,b,u]=s;return basis(slerp(quat(field(keys,a,'angles',fallback)),quat(field(keys,b,'angles',fallback)),ease(u,a.ease)));}
function path(keys,t){const [a,b,u0]=span(keys,t),u=ease(u0,a.ease),dt=b.t-a.t;
  const p0=a.position,p3=b.position;
  if(a===b)return {position:p0.slice(),velocity:[0,0,0]};
  const p1=a.out||mix(p0,p3,1/3),p2=b.in||mix(p0,p3,2/3),v=1-u;
  const position=p0.map((x,i)=>v*v*v*x+3*v*v*u*p1[i]+3*v*u*u*p2[i]+u*u*u*p3[i]);
  const velocity=p0.map((x,i)=>(3*v*v*(p1[i]-x)+6*v*u*(p2[i]-p1[i])+3*u*u*(p3[i]-p2[i]))*derivative(u0,a.ease)/dt);
  return {position,velocity};
}
function keysCheck(keys,label,fields=[]){if(!Array.isArray(keys)||!keys.length)throw Error(label+' 缺少关键帧');let last=-Infinity;for(const k of keys){if(!Number.isFinite(k.t)||k.t<0||k.t<=last)throw Error(label+' 的 t 必须非负且严格递增');last=k.t;if(k.ease&&!['smooth','cubic','linear','hold'].includes(k.ease))throw Error(label+' 的 ease 无效');for(const field of fields)if(k[field]!==undefined&&(!Array.isArray(k[field])||k[field].length!==3||!k[field].every(Number.isFinite)))throw Error(label+' 的 '+field+' 必须是三个有限数');}}
function checkPath(keys,physical,label){keysCheck(keys,label,['position','in','out','angles']);if(keys.some(k=>!k.position))throw Error(label+' 每帧需要 position');if(physical)for(let i=1;i<keys.length;i++){
  const a=keys[i-1],b=keys[i],dt=b.t-a.t,p=[a.position,a.out||mix(a.position,b.position,1/3),b.in||mix(a.position,b.position,2/3),b.position];
  if(a.ease==='hold'&&norm(sub(a.position,b.position))>1e-12)throw Error(label+' 物理位置不允许跳切');
  const speedBound=Math.max(...[0,1,2].map(j=>norm(sub(p[j+1],p[j]))*3/dt))*(a.ease==='linear'?1:1.875);
  if(speedBound>=.9999)throw Error(label+' 轨迹速度上界达到光速，请延长时间或缩短控制点距离');
}}
function timeScale(value=1){if(!Number.isFinite(value)||value<0||value>100)throw Error('时间倍率必须为 0–100 的有限数');return value;}
function rayVisual(progress){const p=clamp(progress);return {blend:p,radiometry:1-p};}
function fogDistance(value=0){if(!Number.isFinite(value)||value<0||value>1000)throw Error('远景雾距离须为 0–1000（0 为关闭）');return value;}
function brightnessRange(value={}){const brightnessMin=value.brightnessMin??.5,brightnessMax=value.brightnessMax??2;
  if(!Number.isFinite(brightnessMin)||!Number.isFinite(brightnessMax)||brightnessMin<0||brightnessMax<brightnessMin||brightnessMax>1e6)throw Error('亮度倍率须满足 0 ≤ 下限 ≤ 上限 ≤ 1000000');
  return {brightnessMin,brightnessMax};
}
function normalizeDocument(input,base){const document=clone(input),timeline=document.timeline||document;
  if(document.scene){document.scene.settings={...document.scene.settings,...brightnessRange(document.scene.settings),fogDistance:fogDistance(document.scene.settings?.fogDistance),tint:false};}
  timeScale((document.scene||base)?.settings?.timeScale);
  brightnessRange((document.scene||base)?.settings);
  if(!Array.isArray(timeline.shots)||!timeline.shots.length)throw Error('timeline.shots 不能为空');
  timeline.fps=timeline.fps??60;if(!Number.isInteger(timeline.fps)||timeline.fps<1||timeline.fps>120)throw Error('fps 必须为 1–120 的整数');
  timeline.width=timeline.width??1920;timeline.height=timeline.height??1080;
  for(const key of ['width','height'])if(!Number.isInteger(timeline[key])||timeline[key]<64||timeline[key]>4096)throw Error(key+' 必须为 64–4096 的整数');
  let duration=0;for(const [i,shot] of timeline.shots.entries()){
    shot.id=shot.id||'shot'+(i+1);shot.kind=shot.kind||'physics';if(!['physics','transition'].includes(shot.kind))throw Error('镜头 kind 应为 physics 或 transition');
    if(!(Number.isFinite(shot.duration)&&shot.duration>0))throw Error('镜头 duration 必须为正');duration+=shot.duration;
    timeScale(shot.timeScale);timeScale(shot.scene?.settings?.timeScale);
    if(shot.scene?.settings)shot.scene.settings.tint=false;
    if(shot.rayModeKeys){keysCheck(shot.rayModeKeys,'测地线切换');if(shot.rayModeKeys[0].t!==0)throw Error('rayModeKeys 必须从 t=0 开始');for(const k of shot.rayModeKeys)if(!Number.isFinite(k.value)||k.value<0||k.value>1||k.ease==='hold')throw Error('测地线 value 应在 0–1 内，使用 cubic、smooth 或 linear 连续切换');}
    if(shot.sceneKeys&&shot.kind!=='transition')throw Error('只有 transition 镜头允许连续改变门或几何参数');
    if(shot.sceneKeys){keysCheck(shot.sceneKeys,'布景过渡');for(const k of shot.sceneKeys){if(k.params&&Object.values(k.params).some(x=>!(Number.isFinite(x)&&x>=.001&&x<=1000)))throw Error('过渡几何参数必须在 .001–1000 内');if(k.mouths&&(k.mouths.length<2||k.mouths.length%2||k.mouths.length>16))throw Error('过渡须成对提供门，最多 8 对');}}
    if(shot.camera&&shot.cameras)throw Error('同一镜头请选择 camera 或 cameras');
    if(shot.cameras&&(!Array.isArray(shot.cameras)||shot.cameras.length<2||shot.cameras.length>8))throw Error('cameras 需要 2–8 台相机');
    const ids=new Set();
    for(const [j,c] of (shot.cameras||(shot.camera?[shot.camera]:[])).entries()){
      if(!c||typeof c!=='object'||Array.isArray(c))throw Error('相机必须是对象');
      if(shot.cameras){c.id=c.id||'camera'+(j+1);if(typeof c.id!=='string'||ids.has(c.id))throw Error('相机 id 必须是不同的字符串');ids.add(c.id);}
      c.mode=c.mode||'static';if(!['static','physical'].includes(c.mode))throw Error('camera.mode 应为 static 或 physical');
      if(c.path)checkPath(c.path,c.mode==='physical'&&shot.kind==='physics','相机路径');
      if(c.controls)keysCheck(c.controls,'相机控制',['acceleration','velocity']);
      if(c.orientation)keysCheck(c.orientation,'相机朝向',['angles']);
      if(c.viewRotation)keysCheck(c.viewRotation,'独立取景转头',['angles']);
      if(c.path&&c.controls)throw Error('一个镜头的相机只能选择 path 或 controls');
      const checkFov=f=>{if(!Number.isFinite(f)||f<10||f>150)throw Error('相机 fov 必须在 10–150 度内');};
      if(c.fov!==undefined)checkFov(c.fov);
      if(c.fovKeys){keysCheck(c.fovKeys,'相机视野');for(const k of c.fovKeys)checkFov(k.value);}
    }
    if(shot.layout){
      if(!shot.cameras)throw Error('layout 需要 cameras');
      if(shot.layout.axis&&!['horizontal','vertical'].includes(shot.layout.axis))throw Error('layout.axis 应为 horizontal 或 vertical');
      if(shot.layout.keys){keysCheck(shot.layout.keys,'分屏布局');for(const k of shot.layout.keys)for(const f of ['framing','dividerOpacity'])if(k[f]!==undefined&&(!Number.isFinite(k[f])||k[f]<0||k[f]>1))throw Error(f+' 必须在 0–1 内');}
      if(shot.layout.dividerColor&&!/^#[0-9a-f]{6}$/i.test(shot.layout.dividerColor))throw Error('分隔线颜色使用 #RRGGBB');
      if(shot.layout.dividerWidth!==undefined&&(!Number.isFinite(shot.layout.dividerWidth)||shot.layout.dividerWidth<0||shot.layout.dividerWidth>30))throw Error('分隔线宽度必须在 0–30 内');
    }
    if(shot.diagram?.pair!==undefined&&shot.diagram.pair!=='nearest'&&!(Number.isInteger(shot.diagram.pair)&&shot.diagram.pair>=0&&shot.diagram.pair<8))throw Error('小地图 pair 应为 nearest 或从 0 开始的门对编号');
    if(shot.diagram?.keys){keysCheck(shot.diagram.keys,'几何图',['marker','angles','eye','target']);let expand=0;for(const k of shot.diagram.keys){if(k.expand!==undefined&&(!Number.isFinite(k.expand)||k.expand<0||k.expand>1))throw Error('expand 必须在 0–1 内');expand=k.expand??expand;k.expand=expand;for(const field of ['zoom','focusRadius','R','a','h'])if(k[field]!==undefined&&!(Number.isFinite(k[field])&&k[field]>0))throw Error('几何图 '+field+' 必须为正数');if(k.eye&&norm(k.eye)<1e-9)throw Error('几何图 eye 不能是零向量');}}
    if(shot.diagram?.fullSurface!==undefined&&typeof shot.diagram.fullSurface!=='boolean')throw Error('fullSurface 必须为布尔值');
    for(const flag of ['freezeBackground','dimBackground'])if(shot.diagram?.[flag]!==undefined&&typeof shot.diagram[flag]!=='boolean')throw Error(flag+' 必须为布尔值');
    for(const rect of [shot.diagram?.rect,...(shot.diagram?.keys||[]).map(k=>k.rect)])if(rect!==undefined&&(!Array.isArray(rect)||rect.length!==4||!rect.every(Number.isFinite)||rect[0]<0||rect[1]<0||rect[2]<=0||rect[3]<=0||rect[0]+rect[2]>1.000001||rect[1]+rect[3]>1.000001))throw Error('几何图 rect 应为画面内的 [左,上,宽,高]，使用 0–1 坐标');
    for(const k of shot.diagram?.keys||[])if(k.dim!==undefined&&(!Number.isFinite(k.dim)||k.dim<0||k.dim>1))throw Error('dim 必须在 0–1 内');
    for(const k of shot.diagram?.keys||[])if(k.unfold!==undefined&&(!Number.isFinite(k.unfold)||k.unfold<0||k.unfold>1))throw Error('unfold 必须在 0–1 内');
    for(const a of shot.diagram?.annotations||[])validateAnnotation(a);
  }
  if(duration>3600)throw Error('单份分镜最长一小时');
  return {scene:clone(document.scene||base),timeline,duration};
}
function validateAnnotation(a){if(!Array.isArray(a.points)||a.points.length<2||a.points.some(p=>!Array.isArray(p)||![2,3].includes(p.length)||!p.every(Number.isFinite)))throw Error('标注 points 需要至少两个二维或三维点');
  if(a.space!==undefined&&!['screen','surface'].includes(a.space))throw Error('标注 space 应为 screen 或 surface');
  if(a.coordinates!==undefined&&a.coordinates!=='uv')throw Error('标注 coordinates 应为 uv，或省略以使用嵌入坐标');
  if(a.coordinates==='uv'){
    if(a.space!=='surface'||!['throat','a','b'].includes(a.patch))throw Error('曲面 UV 标注需要 space: surface 和 patch: throat / a / b');
    if(a.points.some(p=>p.length!==2||Math.abs(p[0])>16||p[1]<0||p[1]>1))throw Error('曲面 UV 点须为 [u,v]，u 在 -16–16 内，v 在 0–1 内');
  }else if(a.space==='surface'&&a.points.some(p=>p.length!==3))throw Error('surface 嵌入标注必须为三维坐标');
  if(a.color&&!/^#[0-9a-f]{6}$/i.test(a.color))throw Error('标注颜色使用 #RRGGBB');
}
function holdIntervals(keys){const out=[];if(!keys?.length)return out;let start=null;
  if((keys[0].expand||0)>0)start=0;
  for(let i=1;i<keys.length;i++){const a=keys[i-1],b=keys[i];if(start===null&&((a.expand||0)>0||(b.expand||0)>0))start=a.t;if(start!==null&&(b.expand||0)===0){out.push([start,b.t]);start=null;}}
  if(start!==null)out.push([start,Infinity]);return out;
}
function mainTime(t,diagram,rate=1){let stopped=0;if(diagram?.freezeBackground!==false)for(const [a,b] of holdIntervals(diagram?.keys))if(t>a)stopped+=Math.min(t,b)-a;return Math.max(0,t-stopped)*timeScale(rate);}
function snapshot(c){return {state:clone(c.state),U:c.U.slice(),E:c.E.map(e=>e.slice()),coordinateTime:c.coordinateTime,properTime:c.properTime,mode:c.mode};}
function install(c,s){c.state=clone(s.state);c.U=s.U.slice();c.E=s.E.map(e=>e.slice());c.coordinateTime=s.coordinateTime;c.properTime=s.properTime;c.mode=s.mode;c.frozen=false;c.lastError='';}
function orient(c,B){const v=c.U.slice(1).map(x=>x/c.U[0]);c.E=[B[0],B[1],mul(B[2],-1)].map(e=>root.PortalMotion.boost([0,...e],v));}
function stepCamera(c,spec,t,dt){
  if(spec.orientation)orient(c,rotation(spec.orientation,t));
  if(spec.mode==='physical'){
    const accel=value(spec.controls,t+dt/2,'acceleration',[0,0,0]),a=norm(accel),n=a>0?mul(accel,1/a):[0,0,0];
    if(a*dt>1||c.U[0]>10000)throw Error('相机加速度或洛伦兹因子超出数值范围');
    if(a)c._boost(n,a*dt/2);const moved=c._drift(dt);c.properTime+=moved;if(a)c._boost(n,a*moved/2);
  }else{
    const v=value(spec.controls,t+dt/2,'velocity',[0,0,0]),speed=norm(v);c.speed=speed||1;c.mode='static';c.update(dt,{thrust:speed?mul(v,1/speed):[0,0,0]});
  }
  if(c.frozen)throw Error('镜头推进失败：'+c.lastError);if(spec.orientation)orient(c,rotation(spec.orientation,t+dt));
}
function cameraTrack(initial,spec,g,duration){const C=root.PortalCamera,c=new C(g,initial.state);install(c,initial);c.mode=spec.mode==='physical'?'free':'static';
  if(spec.initial){const s=spec.initial;c.reset(s.state||initial.state,s.forward||[0,0,-1],s.up||[0,1,0]);c.coordinateTime=s.coordinateTime??initial.coordinateTime;c.properTime=s.properTime??initial.properTime;
    const U=s.U||(s.velocity?root.PortalMotion.boost([1,0,0,0],s.velocity):initial.U);c.U=U.slice();orient(c,root.ClockWorldlines.rotation(s.angles||[0,0,0]));}
  if(spec.mode!=='physical')c.stop();
  const origin=snapshot(c),rest=c._restDirections(),fallbackAngles=angles([rest[0],rest[1],mul(rest[2],-1)]),step=1/120,frames=[origin],proper=[0];
  function viewed(t){
    // Sampling rotates the view only; the transport cache and movement frame
    // stay independent, allowing a look back during forward portal traversal.
    if(spec.viewRotation){const B=rotation(spec.viewRotation,t),base=[c.E[0],c.E[1],mul(c.E[2],-1)];
      c.E=B.map((axis,i)=>base[0].map((_,j)=>axis.reduce((sum,x,k)=>sum+x*base[k][j],0)*(i===2?-1:1)));
    }
    return snapshot(c);
  }
  if(spec.path){for(let i=1;i<=Math.ceil(duration/step);i++){const t=(i-.5)*step,v=path(spec.path,Math.min(t,duration)).velocity;proper.push(proper[i-1]+step*Math.sqrt(Math.max(0,1-dot(v,v))));}}
  if(!spec.path){for(let i=1;i<=Math.ceil(duration/step);i++){stepCamera(c,spec,(i-1)*step,step);frames.push(snapshot(c));}}
  function sample(t){t=clamp(t,0,duration);if(spec.path){const z=path(spec.path,t),chart=spec.chart??origin.state.chart;if(![0,1,2].includes(chart))throw Error('关键帧路径使用外部或平直通道坐标；曲率区请使用 controls');
      const result=clone(origin);result.state={pair:spec.pair??origin.state.pair??0,chart,q:z.position};result.coordinateTime=origin.coordinateTime+t;result.mode=spec.mode==='physical'?'free':'static';result.U=spec.mode==='physical'?root.PortalMotion.boost([1,0,0,0],z.velocity):[1,0,0,0];
      const i=Math.floor(t/step),r=t-i*step,vm=path(spec.path,i*step+r/2).velocity;
      result.properTime=origin.properTime+(spec.mode==='physical'?(proper[i]||0)+r*Math.sqrt(Math.max(0,1-dot(vm,vm))):t);
      install(c,result);orient(c,rotation(spec.orientation||spec.path,t,fallbackAngles));return viewed(t);
    }
    const index=Math.min(Math.floor(t/step),frames.length-1);install(c,frames[index]);const remainder=t-index*step;if(remainder>1e-12)stepCamera(c,spec,index*step,remainder);return viewed(t);
  }
  return {sample,end:()=>sample(duration),frames};
}
function buildMotion(o,g){const m=o.motion,C=root.ClockWorldlines;
  if(o.fixed||o.type==='plane')throw Error('固定物体和背景平面不能指定加速轨迹');
  const dt=m.step??1/60;if(!(Number.isFinite(dt)&&dt>=1/240&&dt<=.5))throw Error('motion.step 必须在 1/240–0.5 秒内');
  const segments=[],events=[];const push=(obj,range)=>{const r=C.build(obj,g,{properRange:range,maxSegments:128});for(const s of r.segments)segments.push({...s,size:obj.size,color:obj.color});events.push(...r.events);return r;};
  if(m.path){checkPath(m.path,true,'物体 '+o.id);if(m.path[0].t!==0)throw Error('物体路径必须从 t=0 开始');const duration=m.path.at(-1).t;if(duration>120)throw Error('单条加速路径最长 120 秒，请拆分镜头');let proper=o.proper;
    const first=path(m.path,0);const base={...o,position:first.position,velocity:first.velocity};delete base.motion;
    push(base,[-Infinity,0]);
    const n=Math.ceil(duration/dt);for(let i=0;i<n;i++){const t=i*duration/n,end=(i+1)*duration/n,p0=path(m.path,t).position,p1=path(m.path,end).position,v=mul(sub(p1,p0),1/(end-t)),gamma=1/Math.sqrt(1-dot(v,v));const elapsed=(end-t)/gamma;
      const obj={...base,position:p0,velocity:v,time:o.time+t,proper};const r=push(obj,[0,elapsed]);if(r.events.length)throw Error('位置路径不能跨越坐标接缝；跨门加速请使用 motion.controls（固有加速度）');proper+=elapsed;
    }
    const end=path(m.path,duration);push({...base,position:end.position,velocity:end.velocity,time:o.time+duration,proper},[0,Infinity]);
  }else if(m.controls){keysCheck(m.controls,'物体加速度',['acceleration']);const duration=m.duration??m.controls.at(-1).t;if(!(duration>0&&duration<=120))throw Error('运动 duration 应在 0–120 秒内');
    const f=C.makeInitial(o),actor=new root.PortalCamera(g,{pair:f.pair||0,chart:f.chart,q:f.O.slice(1)});actor.U=f.U;actor.E=f.E;actor.coordinateTime=f.O[0];actor.properTime=o.proper;
    const make=()=>({...o,pair:actor.state.pair||0,chart:actor.state.chart,position:actor.state.q.slice(),time:actor.coordinateTime,proper:actor.properTime,velocity:actor.U.slice(1).map(x=>x/actor.U[0]),basis:actor._restDirections(),motion:undefined});
    push(make(),[-Infinity,0]);const n=Math.ceil(duration/dt),step=duration/n;
    for(let i=0;i<n;i++){const a=value(m.controls,(i+.5)*step,'acceleration',[0,0,0]),size=norm(a),axis=size?mul(a,1/size):[0,0,0];if(size*step>1||actor.U[0]>10000)throw Error('物体加速度或洛伦兹因子超出数值范围，请减小 step');if(size)actor._boost(axis,size*step/2);
      if(actor.state.chart>2)throw Error('有限加速物体进入曲率门框，无法保持当前刚体模型；请缩小物体或调整轨迹');
      push(make(),[0,step]);const moved=actor._drift(step);actor.properTime+=moved;if(actor.frozen)throw Error('物体推进失败：'+actor.lastError);if(size)actor._boost(axis,size*step/2);
    }
    push(make(),[0,Infinity]);
  }else throw Error('motion 需要 path 或 controls');
  return {segments,events,complete:true,object:o,approximationStep:dt};
}
root.PortalStudioCore={clone,clamp,add,sub,mul,dot,norm,unit,ease,mix,span,value,quat,slerp,basis,rotation,path,keysCheck,checkPath,normalizeDocument,validateAnnotation,holdIntervals,mainTime,timeScale,rayVisual,brightnessRange,fogDistance,snapshot,install,orient,stepCamera,cameraTrack,buildMotion};
if(typeof module!=='undefined')module.exports=root.PortalStudioCore;
})(typeof globalThis!=='undefined'?globalThis:window);
