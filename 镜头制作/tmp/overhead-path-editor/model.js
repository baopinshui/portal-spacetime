const REF = __REFERENCE__;
const FPS = 60, END = 320, D = 12.8, UNIT = 24;
const clamp = (x,a,b)=>Math.max(a,Math.min(b,x)), lerp=(a,b,t)=>a+(b-a)*t;
const add=(a,b)=>a.map((n,i)=>n+b[i]), sub=(a,b)=>a.map((n,i)=>n-b[i]), mul=(a,s)=>a.map(n=>n*s);
const dot=(a,b)=>a.reduce((s,n,i)=>s+n*b[i],0), length=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{const l=length(a);return l>0?mul(a,1/l):[0,0,0]};
const mix=(a,b,t)=>a.map((n,i)=>lerp(n,b[i],t)), zero=()=>[0,0,0];
const ease=u=>{u=clamp(u,0,1);return u*u*u*(10+u*(-15+6*u))}, ramp=(k,a,b)=>ease((k-a)/(b-a));
const integral=u=>u**4*(2.5+u*(-3+u)), rad=x=>x*Math.PI/180, deg=x=>x*180/Math.PI;
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
function originalSeconds(u){
  const t=(u-.21)/.42;
  return D/UNIT*(u+.65*(t<=0?0:t<1?.42*integral(t):u-.42));
}
const T=originalSeconds(1),dt=REF.rate[3],cruise=(D-dt*33)/(END-33);
const secondsPerU=u=>D/UNIT*(1+.65*ramp(u,.21,.63));
function invertIncreasing(fn,y,hi){
  let lo=0;if(y<=fn(0))return 0;if(y>=fn(hi))return hi;
  for(let i=0;i<39;i++){const m=(lo+hi)/2;if(fn(m)<y)lo=m;else hi=m}return (lo+hi)/2;
}
function sourceU(seconds){
  const q=clamp(seconds,0,T)*UNIT/D;
  if(q<=.21)return q;if(q>=.63+.65*.21)return (q+.65*.42)/1.65;
  return invertIncreasing(originalSeconds,seconds,1);
}
const atFrameU=k=>clamp((k<66?dt*k+(cruise-dt)*66*integral(k/66):cruise*k-(cruise-dt)*33)/D,0,1);
const frameAtU=u=>u>=atFrameU(66)?Math.min(END,(D*u+(cruise-dt)*33)/cruise):invertIncreasing(atFrameU,u,66);
function bezier(points,u){
  let row=points;while(row.length>1)row=row.slice(1).map((p,i)=>mix(row[i],p,u));return row[0];
}
const baseDerivative=REF.path.slice(1).map((p,i)=>mul(sub(p,REF.path[i]),8));
const base=u=>bezier(REF.path,u),baseD=u=>bezier(baseDerivative,u);
function segment(keys,t,field){
  let i=0;while(i<keys.length-2 && t>keys[i+1][field])i++;return i;
}
function cubic(a,b,da,db,h,x){
  const x2=x*x,x3=x2*x;
  return [a*(2*x3-3*x2+1)+b*(3*x2-2*x3)+h*(da*(x3-2*x2+x)+db*(x3-x2)),
    (a-b)*(6*x2-6*x)/h+da*(3*x2-4*x+1)+db*(3*x2-2*x)];
}
// Source-time warps and orientation channels are interpolated independently of position.
function channel(keys,t,field,warp=false){
  const n=keys.length;
  if(t<keys[0].time)return [keys[0][field],0];
  if(t>keys[n-1].time)return [keys[n-1][field],0];
  const secant=i=>(keys[i+1][field]-keys[i][field])/(keys[i+1].time-keys[i].time);
  function slope(i){
    if(i===0)return warp&&keys[0].time===0?secant(0):0;
    if(i===n-1)return warp&&keys[i].time===T?secant(i-1):0;
    const a=secant(i-1),b=secant(i);
    return a*b>0?2*a*b/(a+b):0;
  }
  const i=segment(keys,t,'time'),a=keys[i],b=keys[i+1],h=b.time-a.time;
  return cubic(a[field],b[field],slope(i),slope(i+1),h,(t-a.time)/h);
}
function defaults(){
  return {
    aimSpace:'independent',
    position:[0,.22,.48,.73,1].map(u=>({u,time:originalSeconds(u),source:originalSeconds(u),offset:zero(),tangent:zero()})),
    orientation:[0,56,119,189,251,320].map(k=>{const t=originalSeconds(atFrameU(k));return {time:t,source:t,yaw:0,pitch:0,roll:0,fov:0}})
  };
}
function pathGeometry(track,u){
  const i=segment(track,u,'u'),a=track[i],b=track[i+1],h=b.u-a.u,x=(u-a.u)/h;
  const off=a.offset.map((n,j)=>cubic(n,b.offset[j],a.tangent[j],b.tangent[j],h,x));
  return {p:add(base(u),off.map(v=>v[0])),d:add(baseD(u),off.map(v=>v[1]))};
}
function positionAt(model,t){
  const [s,ds]=channel(model.position,t,'source',true),u=sourceU(s);
  const {p,d}=pathGeometry(model.position,u);
  return {p,u,v:mul(d,ds/(secondsPerU(u)*UNIT))};
}
const reject=(v,n)=>sub(v,mul(n,dot(v,n)));
function boosted(t,x,v){
  const g=1/Math.sqrt(1-dot(v,v));return add(x,mul(v,g*t+g*g/(g+1)*dot(v,x)));
}
const aberrate=(n,v)=>norm(mul(boosted(1,mul(n,-1),mul(v,-1)),-1));
function transport(a,b,v){
  const c=dot(a,b);
  if(c<-.9999999)return norm(reject(v,b));
  return norm(reject(sub(v,mul(add(a,b),dot(v,b)/(1+c))),b));
}
const sampleCount=160;
let guide=null,baseGuide=null;
function buildGuide(pointAt,firstUp){
  const list=[];let prev,up=firstUp;
  for(let i=0;i<=sampleCount;i++){
    const n=norm(mul(pointAt(i/sampleCount),-1));
    if(prev)up=transport(prev,n,up);
    list.push({n,up});prev=n;
  }
  return list;
}
function directionGuide(model,u,n){
  if(!baseGuide){const n0=norm(mul(base(0),-1));baseGuide=buildGuide(base,norm(reject([0,1,0],n0)));}
  if(!guide||guide.track!==model.position){
    const first=baseGuide[0],n0=norm(mul(pathGeometry(model.position,0).p,-1));
    guide={track:model.position,list:buildGuide(v=>pathGeometry(model.position,v).p,transport(first.n,n0,first.up))};
  }
  const i=Math.min(sampleCount,Math.floor(u*sampleCount)),ref=baseGuide[i],cur=guide.list[i];
  const orig=norm(mul(base(u),-1)),a=transport(ref.n,orig,ref.up),b=transport(cur.n,n,cur.up);
  const y=norm(reject([0,1,0],orig));
  return add(mul(b,dot(a,y)),mul(cross(n,b),dot(cross(orig,a),y)));
}
function cubeFrame(model,u,p,v){
  const n=norm(mul(p,-1)),axis=aberrate(n,v),up=directionGuide(model,u,n);
  return {axis,up:reject(mul(boosted(0,mul(up,-1),mul(v,-1)),-1),axis)};
}
function turn(k){
  const rise=72,fall=123,area=END-(rise+fall)/2;
  if(k<rise)return rise*integral(k/rise)/area;
  if(k<END-fall)return (k-rise/2)/area;
  return k>=END?1:1-fall*integral((END-k)/fall)/area;
}
function carry(k,n,i){
  if(k>=n)return 0;const u=k/n;
  return (REF.rate[i]*k*(1+3*u)+.5*REF.accel[i]*k*k)*(1-u)**3;
}
function framing(k,fov){
  const c=1-ramp(k,0,115),s=Math.tan(rad(fov)/2);
  const x=(REF.now[0]*c+carry(k,115,0))*s,y=(REF.now[1]*c+carry(k,115,1))*s;
  const a=REF.now[2]+wrap(-Math.PI/2-REF.now[2])*turn(k)+carry(k,72,2);
  const axis=norm([x,y,1]),up=norm(reject([Math.cos(a),-Math.sin(a),0],axis));
  return [cross(up,axis),up,axis];
}
function pose(model,t){
  const {p,u,v}=positionAt(model,t),o=model.orientation;
  const k=frameAtU(sourceU(channel(o,t,'source',true)[0]));
  const fov=85-37*ramp(k,0,158)+13*ramp(k,158,277)+channel(o,t,'fov')[0];
  const yaw=channel(o,t,'yaw')[0],pitch=channel(o,t,'pitch')[0],roll=channel(o,t,'roll')[0];
  const state={p,v,u,k,fov,yaw,pitch,roll,axes:null};
  if(dot(v,v)>=1)return {...state,error:'相机速度达到光速'};
  if(length(p)<1e-9)return {...state,error:'相机与方块中心重合'};
  if(fov<=1||fov>=179)return {...state,error:'水平视角超出可投影范围'};
  let frame;
  if(model.aimSpace==='independent'){
    // Evaluate all three reference axes at the orientation-track time. Changing
    // the position track or its timing cannot turn the camera in this mode.
    const q=atFrameU(k),eye=base(q),vel=mul(baseD(q),1/(secondsPerU(q)*UNIT));
    const n=norm(mul(eye,-1)),axis=aberrate(n,vel);
    frame={axis,up:reject(mul(boosted(0,mul(reject([0,1,0],n),-1),mul(vel,-1)),-1),axis)};
  }else frame=cubeFrame(model,u,p,v);
  const {axis,up}=frame;
  if(length(up)<1e-10)return {...state,error:'视线与方块竖轴重合，朝向参考退化'};
  const vertical=norm(up),world=[mul(cross(vertical,axis),-1),vertical,axis],screen=framing(k,fov);
  let [r,y,f]=[0,1,2].map(i=>add(add(mul(world[0],screen[0][i]),mul(world[1],screen[1][i])),mul(world[2],screen[2][i])));
  function pair(a,b,angle){const c=Math.cos(rad(angle)),s=Math.sin(rad(angle));return [add(mul(a,c),mul(b,s)),add(mul(b,c),mul(a,-s))]}
  [f,r]=pair(f,r,yaw);[f,y]=pair(f,y,pitch);[r,y]=pair(r,y,roll);
  return {...state,axes:[r,y,f]};
}
const frameSource=k=>k<=END?originalSeconds(atFrameU(k)):REF.tail[k-END-1]/UNIT;
function bake(model){
  const frames=[];
  for(let k=0;k<411;k++){
    const time=frameSource(k),s=pose(model,time);
    frames.push({frame:55409+k,sourceSeconds:time,coordinateTime:REF.t0+time*UNIT,
      eye:add(REF.waiting,s.p),velocity:s.v,restAxes:s.axes,horizontalFov:s.fov,...(s.error?{error:s.error}:{})});
  }
  return frames;
}
function saveData(model){
  return {format:'portal-overhead-camera',version:1,coordinates:'lab XYZ; +Y up; local origin at waiting cube; c=1',
    source:{sequence:'传送门',fps:60,startFrame:55409,cutFrame:55659,settledFrame:55729,replayFrame:55820,
      modelUnitsPerDialSecond:UNIT,durationSeconds:T,coordinateTimeAtStart:REF.t0,cubeOrigin:REF.waiting,
      baseBezier:REF.path,sourceSecondsAtSequenceFrames:Array.from({length:411},(_,k)=>frameSource(k))},
    tracks:structuredClone(model),samples:bake(model)};
}
function validate(data){
  if(data?.format!=='portal-overhead-camera'||data.version!==1)throw Error('请选择本镜头导出的 JSON 存档');
  const tracks=data.tracks;
  if(!['independent','followCube'].includes(tracks?.aimSpace))throw Error('存档的朝向模式无效');
  const number=x=>typeof x==='number'&&Number.isFinite(x);
  for(const name of ['position','orientation']){
    const keys=tracks?.[name];
    if(!Array.isArray(keys)||keys.length<2||keys.length>512)throw Error('关键点数量无效');
    for(const [i,key] of keys.entries()){
      if(!key||!number(key.time)||!number(key.source)||key.time<0||key.time>T||key.source<0||key.source>T||
        (i&&(key.time-keys[i-1].time<1e-7||key.source<=keys[i-1].source)))throw Error('关键点时间顺序无效');
      if(name==='position'){
        if(!number(key.u)||key.u<0||key.u>1||Math.abs(key.source-originalSeconds(key.u))>1e-8||
           ![key.offset,key.tangent].every(v=>Array.isArray(v)&&v.length===3&&v.every(number)))throw Error('轨迹坐标无效');
      }else if(!['yaw','pitch','roll','fov'].every(k=>number(key[k])))throw Error('朝向数值无效');
    }
    if(keys[0].source!==0||Math.abs(keys.at(-1).source-T)>1e-9)throw Error('存档与当前镜头的时间范围不符');
    if(name==='position'&&(keys[0].time!==0||keys.at(-1).time!==T))throw Error('轨迹起止时间无效');
  }
  return structuredClone(tracks);
}
