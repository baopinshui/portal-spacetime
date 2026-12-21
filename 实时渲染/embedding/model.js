(function(root){
'use strict';
const C=root.PortalStudioCore,D=root.PortalDiagram;
const kinds=['requirements','construction','regions','paper','paperFilm','metric','time','energy','revolve','parameters','bridge'];
function validate(input){const doc=C.clone(input);if(doc.version!=='portal-embedding-1')throw Error('需要 portal-embedding-1 格式的嵌入分镜');
  if(doc.fps!==60)throw Error('本工作区输出统一为 60 fps');
  if(!Number.isInteger(doc.width)||!Number.isInteger(doc.height)||doc.width<160||doc.height<90||doc.width>4096||doc.height>4096)throw Error('画面尺寸应为 160×90 至 4096×4096');
  if(!Array.isArray(doc.shots)||!doc.shots.length)throw Error('分镜 shots 不能为空');let total=0;
  for(const shot of doc.shots){if(!kinds.includes(shot.kind))throw Error('未知演示类型：'+shot.kind);if(!Number.isFinite(shot.duration)||shot.duration<=0)throw Error('镜头 duration 必须为正数');
    for(const key of ['R','a','h']){const value=({...doc.params,...shot.params})[key];if(!Number.isFinite(value)||value<=0)throw Error('R、a、h 必须为正数');}
    if(shot.keys){C.keysCheck(shot.keys,'嵌入演示',['eye','angles','target']);for(const k of shot.keys){
      for(const name of ['cut','join','fold','sweep','overlay','paint','connectSweep','dimensionOpacity','planeOpacity'])if(k[name]!==undefined&&(!Number.isFinite(k[name])||k[name]<0||k[name]>1))throw Error(name+' 应在 0–1 内');
      for(const name of ['R','a','h','zoom'])if(k[name]!==undefined&&(!Number.isFinite(k[name])||k[name]<=0))throw Error(name+' 必须为正数');
      if(k.projection4D!==undefined&&(!Number.isFinite(k.projection4D)||Math.abs(k.projection4D)>180))throw Error('projection4D 应在 -180–180 度内');
    }}
    // Reuse the existing diagram validator, including UV lines and layouts.
    if(shot.diagram)C.normalizeDocument({scene:{settings:{}},timeline:{fps:60,width:doc.width,height:doc.height,shots:[{duration:shot.duration,diagram:shot.diagram}]}},{settings:{}});
    for(const g of shot.geodesicLines||[])geodesicUV(g);
    if(shot.geodesicLines?.length||shot.kind==='paperFilm'){let {a,h}={...doc.params,...shot.params};for(const k of [{},...(shot.keys||[])]){a=k.a??a;h=k.h??h;if(a<=h)throw Error('此镜头需要 a > h，以保留畅通的喉部');}}
    total+=shot.duration;
  }
  if(total>3600)throw Error('单份演示最长一小时');doc.duration=total;return doc;
}
function sample(doc,time){time=C.clamp(Number(time)||0,0,doc.duration);let start=0,index=0;for(;index<doc.shots.length-1;index++){if(time<start+doc.shots[index].duration)break;start+=doc.shots[index].duration;}
  const shot=doc.shots[index],local=C.clamp(time-start,0,shot.duration),params={...doc.params,...shot.params};for(const k of ['R','a','h'])params[k]=C.value(shot.keys,local,k,params[k]);
  const defaults={eye:[3,-6,3.2],angles:[0,0,0],zoom:1,cut:1,join:1,fold:1,sweep:1,projection4D:55,overlay:1,paint:1,connectSweep:1,dimensionOpacity:0,planeOpacity:1};
  const f={doc,shot,index,start,time,local,params};for(const [k,v] of Object.entries(defaults))f[k]=C.value(shot.keys,local,k,v);return f;
}
function paperPoint(x,s,fold,h,a){const k=fold/h;return [x,-(a-h+(Math.abs(k)<1e-8?0:(1-Math.cos(k*s))/k)),Math.abs(k)<1e-8?s:Math.sin(k*s)/k];}
function lift(point,phi){const [rho,z,w]=point;return [rho*Math.cos(phi),rho*Math.sin(phi),z,w];}
function projection4(point,degrees){const a=degrees*Math.PI/180;return [point[0],point[1],point[2]*Math.cos(a)+point[3]*Math.sin(a)];}
function sweepU(progress,{R,a}){const straight=2*R,arc=Math.PI*a,total=2*(straight+arc),length=straight+arc/2+progress*total,turn=Math.floor(length/total),q=length-turn*total;return turn+(q<straight?q/straight*.25:q<straight+arc?.25+(q-straight)/arc*.25:q<2*straight+arc?.5+(q-straight-arc)/straight*.25:.75+(q-2*straight-arc)/arc*.25);}
function dimensions(params){const {R,a,h}=params;return {R:[[0,-a,-h],[R,-a,-h]],a:[[R,-a,-h],[R,a,-h]],h:[[R,a,-h],[R,a,h]]};}
function geodesicUV(g){let first,last;
  if(g.type==='meridian'){if(!Number.isFinite(g.u))throw Error('meridian 测地线需要有限 u');first=[g.u,0];last=[g.u,1];}
  else if(g.type==='neck'){first=[g.u??0,.5];last=[(g.u??0)+1,.5];}
  else if(g.type==='cylinder'){
    first=g.from;last=g.to;if(![first,last].every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&p[1]>=0&&p[1]<=1))throw Error('cylinder 测地线 from/to 需要 [u,v]');
    if(![[0,.25],[.5,.75]].some(([a,b])=>[first,last].every(p=>p[0]>=a&&p[0]<=b)))throw Error('cylinder 测地线必须留在同一段直边对应的柱面上');
  }else throw Error('测地线 type 应为 meridian、cylinder 或 neck');
  if(!first.every(Number.isFinite)||!last.every(Number.isFinite))throw Error('测地线坐标无效');
  if(g.start!==undefined&&(!Number.isFinite(g.start)||g.start<0)||g.drawDuration!==undefined&&(!Number.isFinite(g.drawDuration)||g.drawDuration<0))throw Error('测地线时间必须非负');
  return Array.from({length:257},(_,i)=>C.mix(first,last,i/256));
}
root.PortalEmbeddingModel={validate,sample,paperPoint,lift,projection4,dimensions,geodesicUV,sweepU,kinds};
})(typeof globalThis!=='undefined'?globalThis:window);
