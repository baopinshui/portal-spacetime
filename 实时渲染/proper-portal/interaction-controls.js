let motionShapeTransition=null,resumeTimeScale=1;
function cancelMotionShapeTransition(){
 if(motionShapeTransition)ProperPortal.release(motionShapeTransition.target.proper);
 motionShapeTransition=null;
}
function commitMouthConfiguration(target,built){
 const old=geometry;
 geometry=target;params.h=target.h;mouthConfigs=JSON.parse(JSON.stringify(target.mouths));camera.geometry=geometry;
 bodySegments=built.segments;sceneSummary=built.summary;packScene();
 ProperPortal.release(old.proper);frozenNavigation=null;
 syncParameters();insetLastGeometryKey='';resizePending=true;updateHUD();
}
function applyMouthConfiguration(next){
 const target=new PortalGeometry({...params,mouths:next});
 target.singularFactor=geometry.singularFactor;target.displayEps=geometry.displayEps;
 const previous=geometry;let built;
 try{
  geometry=target;
  if(camera.state.chart===0)for(let j=0;j<next.length;j++){
   const p=target.localPoint(j,camera.state.q,camera.coordinateTime);
   if(Math.hypot(Math.max(0,Math.hypot(p[0],p[1])-params.R),p[2])<params.a-target.eps)throw Error('新门位置覆盖当前外部相机；请先移动相机。');
  }
  built=compileScene(sceneObjects);
  if(built.segments.length>12000)throw Error('运动历史超过 12000 段，请缩短片段或增大采样间隔。');
 }catch(e){ProperPortal.release(target.proper);throw e;}
 finally{geometry=previous;}
 if(ProperPortal.movingMouths(next)&&Math.abs(target.h-params.h)>1e-12*Math.max(params.a,params.h,target.h)){
  motionShapeTransition={start:performance.now(),from:params.h,target,built};
  setEditorMessage('正在用 0.5 秒调整至 h = 2a/π，随后开始运动。');
  return false;
 }
 commitMouthConfiguration(target,built);return true;
}
function advanceMotionShape(now){
 const transition=motionShapeTransition;if(!transition)return;
 const u=Math.min(1,Math.max(0,(now-transition.start)/500)),f=u*u*u*(10+u*(-15+6*u));
 const time=camera.coordinateTime,properTime=camera.properTime;
 try{
  // Only geometry changes during the transition. The requested worldline is
  // installed once, after the last frame reaches its admissible aspect ratio.
  setParameters({h:transition.from+(transition.target.h-transition.from)*f},true,true);
  camera.coordinateTime=time;camera.properTime=properTime;
  if(u===1){motionShapeTransition=null;commitMouthConfiguration(transition.target,transition.built);setEditorMessage('已应用；h = 2a/π，门运动已开始。');}
 }catch(e){camera.coordinateTime=time;camera.properTime=properTime;cancelMotionShapeTransition();setEditorMessage(e.message,true);}
}
function geometrySliderValue(k,t){return k==='R'?logScale(t,...ranges[k]):t===0?0:logScale((t-1)*1000/999,...ranges[k]);}
function geometrySliderPosition(k,value){return k==='R'?logPosition(value,...ranges[k]):value===0?0:1+logPosition(value,...ranges[k])*999/1000;}
function currentTimeScale(){return studio?.timeline?Number($('timeScale').value):settings.timeScale;}
function toggleTimeScale(){const rate=currentTimeScale();changeTimeScale(rate===0?resumeTimeScale:0);}
function changeTimeScale(value){
 const previous=currentTimeScale();
 try{
  const rate=PortalStudioCore.timeScale(value);
  if(studio?.timeline){const playing=studio.playing;studio.setTimeScale(rate);if(playing)studio.play();}
  else{settings.timeScale=rate;paused=false;lastFrame=0;resetInput(false);syncTimeScaleUI();}
  if(rate>0)resumeTimeScale=rate;else if(previous>0)resumeTimeScale=previous;
  updateHUD();
 }catch(e){syncTimeScaleUI(previous,!!studio?.timeline);toast(e.message);}
}
