// Optional camera bookmarks and playback interval. Scene documents store times
// in seconds here; the camera API uses ct. All views use the normal camera.
const defaultMarker={side:.22,top:.35,radius:.095,label:[.19,.25,.05]};
function markerStyle(m){
 const x=m.marker;
 if(!x)return defaultMarker;
 if(!Array.isArray(x.label)||x.label.length!==3||![x.side,x.top,x.radius,...x.label].every(v=>Number.isFinite(v)&&v>0)||
    x.side<=x.radius||x.top<=x.label[1]||!/^#[0-9a-f]{6}$/i.test(x.color))throw Error('门标记尺寸或颜色无效');
 return x;
}
function installSceneViews(){
 const block=document.createElement('div');
 block.innerHTML='<div id="sceneViews" hidden><div id="sceneAngles"></div><div id="tourHint" class="hint"></div>'+
  '<div class="row"><output id="sceneSeconds"></output><output id="scenePosition"></output></div>'+
  '<input type="range" id="sceneTime" step="0.01" aria-label="场景时间（秒）">'+
  '<div class="buttonRow"><button id="playFromStart">从头播放</button><button id="seekZero">定位到零时刻</button></div></div>';
 $('scene').prepend(block);
 $('sceneTime').oninput=e=>seekSceneTime(e.target.valueAsNumber);
 $('seekZero').onclick=()=>seekSceneTime(0);
 $('playFromStart').onclick=()=>seekSceneTime(settings.tour.start,true);
 for(const id of ['showBalls','showSigns'])$(id).onchange=()=>{
  try{setMarkerVisibility(id,$(id).checked);}catch(e){toast(e.message);syncSceneViews()}
 };
}
function setMarkerVisibility(key,visible){
 const old=settings[key];
 settings[key]=visible;
 try{rebuildObjects();}catch(e){settings[key]=old;throw e;}
 syncSceneViews();
}
function syncSceneViews(){
 if(!$('sceneViews'))return;
 const t=settings.tour;
 for(const id of ['showBalls','showSigns'])$(id).checked=settings[id]!==false;
 $('sceneViews').hidden=!t;
 const box=$('sceneAngles');box.replaceChildren();
 if(!t)return;
 $('tourHint').textContent=t.hint||'';
 if(!Array.isArray(t.views)||!t.views.length||!Number.isFinite(t.start)||!Number.isFinite(t.end)||t.start>=t.end)throw Error('场景机位或时间范围无效');
 $('sceneTime').min=t.start;$('sceneTime').max=t.end;
 $('seekZero').textContent=t.zeroLabel||'定位到零时刻';
 $('seekZero').hidden=t.start>0||t.end<0;
 t.views.forEach((v,i)=>{
  if(!Array.isArray(v.camera?.state?.q)||!Number.isFinite(v.fov)||v.fov<45||v.fov>150)throw Error('无效的场景机位');
  const b=document.createElement('button');b.id='sceneView'+i;b.textContent=v.name;
  b.onclick=()=>selectSceneView(i);box.append(b);
 });
 updateSceneTime();
}
function updateSceneTime(){
 const t=settings.tour;
 if(!t||!$('sceneTime'))return;
 const free=t.duration&&camera.mode==='free';
 const time=(free?camera.properTime:camera.coordinateTime)/lightC();
 $('sceneTime').value=time;
 $('sceneSeconds').textContent=(free?'τ = ':'t = ')+time.toFixed(3)+' s';
 const i=t.track,track=geometry.proper?.tracks?.[i],mouth=geometry.mouths[i];
 $('scenePosition').textContent=free?'已过门 '+Math.floor(camera.transitions/2)+' 次':track&&camera.state.chart===0?'z'+(1+(i>>1))+(i%2?'B':'A')+' = '+(track.active?track.centerAt(camera.coordinateTime).z[3]:mouth.center[2]+(mouth.velocity?.[2]||0)*camera.coordinateTime).toFixed(3)+' m':'';
}
function selectSceneView(i,seconds){
 const v=settings.tour.views[i],c=lightC();
 try{
  setCamera({mode:'static',...v.camera,coordinateTime:(seconds??v.time??camera.coordinateTime/c)*c,properTime:0});
  settings.fov=v.fov;$('fov').value=v.fov;$('fovValue').value=v.fov;
  if(v.play)changeTimeScale(settings.tour.rate||1);
  else if(v.time!=null)changeTimeScale(0);
  if($('objectSelect').value==='camera')readEditor();
  updateSceneTime();
  return true;
 }catch(err){toast(err.message);return false;}
}
function seekSceneTime(seconds,play=false){
 const t=settings.tour;
 if(!t||!Number.isFinite(seconds))return;
 const i=t.views.findIndex(v=>v.time==null&&v.camera.state.q.every((x,j)=>x===camera.state.q[j])&&camera.state.chart===0);
 const index=t.duration&&!play?t.views.length-1:Math.max(i,0);
 if(!selectSceneView(index,seconds))return;
 changeTimeScale(play?(t.rate||1):0);
}

