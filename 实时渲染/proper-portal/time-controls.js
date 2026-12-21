// A frozen static camera is a spatial navigation tool, not a timelike observer.
// Freeze mouth poses for navigation only; the renderer still evaluates the full
// spacetime at the unchanged observer event. No physical update is run and undone.
let frozenNavigation=null,sceneInitialDocument=null,initialGeometry=null;
function frozenNavigationGeometry(){
 const T=camera.coordinateTime;
 if(frozenNavigation?.source===geometry&&frozenNavigation.time===T)return frozenNavigation.geometry;
 const tracks=ProperPortal.setup(geometry).tracks;
 const mouths=geometry.mouths.map((m,i)=>{
  const s=tracks[i].centerAt(T),v=s.F[0].slice(1).map(x=>x/s.F[0][0]);
  return {...m,center:s.z.slice(1),basis:s.F.slice(1).map(e=>PortalMotion.inverseBoost(e,v).slice(1)),velocity:[0,0,0],clock:0,motion:null};
 });
 const g=new PortalGeometry({R:geometry.R,a:geometry.a,h:geometry.h,mouths});
 g.singularFactor=geometry.singularFactor;g.displayEps=geometry.displayEps;
 frozenNavigation={source:geometry,time:T,geometry:g};return g;
}
function navigateFrozenScene(dt,input={}){
 if(camera.mode!=='static'||camera.frozen||!Number.isFinite(dt)||!(dt>0))return;
 const steps=Math.ceil(Math.min(dt,.08)*120),h=Math.min(dt,.08)/steps;
 let thrust=(input.thrust||[0,0,0]).map(x=>Number.isFinite(x)?x:0),n=Math.hypot(...thrust);
 if(n>1)thrust=thrust.map(x=>x/n);
 for(let j=0;j<steps&&!camera.frozen;j++){
  if(input.roll)camera.look(0,0,input.roll*h);
  const axes=camera._restDirections(),v=[0,1,2].map(k=>thrust.reduce((s,x,i)=>s+x*axes[i][k],0)),speed=Math.hypot(...v);
  if(!(speed>0&&camera.speed>0))continue;
  const r=frozenNavigationGeometry().advance4(camera.state,0,[0,...v.map(x=>x/speed)],camera.speed*h*speed,axes.map(e=>[0,...e]));
  camera.lastAdvance=r;
  if(r.state)camera.state={...r.state,q:r.state.q.slice()};
  if(r.vectors?.length===3)camera.E=r.vectors.map(e=>[0,...e.slice(1)]);
  camera.transitions+=r.transitions||0;camera.U=[1,0,0,0];camera.orthonormalize();
  if(!r.ok){camera.lastError=r.reason||'冻结视角移动未完成';camera.frozen=true;}
 }
}
function rememberSceneInitial(doc){
 // Do not retain transient diagnostics, GPU resources or a second playback clock.
 const copy=JSON.parse(JSON.stringify(doc));delete copy.render;
 sceneInitialDocument=copy;initialGeometry=copy.timeline||copy.shots?null:geometry;
}
async function returnToSceneInitial(){
 if(studio?.exporting||sceneDocumentBusy)throw Error('请等待导出或场景载入完成');
 if(!sceneInitialDocument)return false;
 const doc=JSON.parse(JSON.stringify(sceneInitialDocument)),film=!!(doc.timeline||doc.shots),base=film?doc.scene:doc;
 lightTransition=null;liveRayTransition=null;resetInput();
 // Reuse a loaded simulation, including its GPU buffers and light-speed lock.
 if(base.elasticResult?.asset&&(!elasticState.dataset||base.elasticResult.asset!==elasticState.asset))return sceneLoadDocument(doc);
 sceneDocumentBusy=true;
 try{
  studio.clear({replacingScene:true});
  if(!base.elasticResult)elasticRelease();
  setScene(base,initialGeometry);if(!film)initialGeometry=geometry;
  if(base.elasticResult)await elasticApplyDisplay(base.elasticResult);
  if(film)studio.load(doc);
  if(film)paused=true;else changeTimeScale(0);
  lastFrame=0;resetInput();frozenNavigation=null;
  refreshObjectList();readEditor();updateHUD();
  const message=film?'已回到分镜初态；点击播放分镜。':'已回到场景初态；空格恢复时间倍率。';sceneIOStatus(message);toast(message);return true;
 }finally{sceneDocumentBusy=false;}
}
function installTimeNavigation(){
 rememberSceneInitial(getState());
 const button=document.createElement('button');button.id='sceneInitial';button.className='wide';button.textContent='回到场景初态';
 button.title='恢复载入时的场景、相机和时间，并暂停；弹性体数据无需重新读取。';
 $('timeScaleLabel').parentElement.after(button);
 button.onclick=()=>returnToSceneInitial().catch(e=>toast(e.message));
 const help=document.createElement('p');help.className='hint';help.textContent='倍率 0：冻结时刻，静态模式仍可移动视角。空格切换 0 与上次非零倍率。';button.after(help);
}
