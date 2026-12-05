let model=defaults(),mode='position',selected={position:0,orientation:0},part='node';
let time=0,playing=false,lastStamp=null,rafId=0,pending=null,hist=[],future=[],drag=null;
let notice='拖动绿色轨迹点，或在下方选取朝向关键点。';
const current=()=>model[mode][selected[mode]],copy=x=>JSON.parse(JSON.stringify(x));
function say(s){notice=s;$('msg').textContent=s}
function invalidated(){curveCache=null;guide=null}
function remember(){pending=JSON.stringify(model)}
function commit(){
  if(pending&&pending!==JSON.stringify(model)){hist.push(pending);if(hist.length>80)hist.shift();future=[]}
  pending=null;$('undo').disabled=!hist.length;$('redo').disabled=!future.length;
}
function historyAction(reverse){
  stop();const from=reverse?future:hist,to=reverse?hist:future;if(!from.length)return;
  to.push(JSON.stringify(model));model=JSON.parse(from.pop());invalidated();
  for(const name of ['position','orientation'])selected[name]=Math.min(selected[name],model[name].length-1);
  part='node';refresh();say(reverse?'已重做':'已撤销');
}
function stop(){playing=false;lastStamp=null;$('play').textContent='▶ 播放'}
function selectKey(name,i,seek=true){
  stop();mode=name;selected[name]=i;part='node';if(seek)time=model[name][i].time;
  refresh();
}
function render(){
  const state=pose(model,time);drawExternal(state);drawFilm(state);drawTime();
  $('time').textContent=time.toFixed(3);$('msg').textContent=state.error||notice;
  $('msg').classList.toggle('warning',!!state.error);
}
function renderSoon(){if(!rafId)rafId=requestAnimationFrame(tick)}
function tick(stamp){
  rafId=0;
  if(playing){
    if(lastStamp!==null)time+=(stamp-lastStamp)/1000/($('pace').value==='model'?UNIT:1);
    lastStamp=stamp;
    if(time>=T){if($('loop').checked)time%=T;else{time=T;stop()}}
  }
  render();if(playing)renderSoon();
}
function allowedTime(name,i){
  const keys=model[name],g=.0001;
  if(name==='position'&&(i===0||i===keys.length-1))return [keys[i].time,keys[i].time];
  return [i?keys[i-1].time+g:0,i<keys.length-1?keys[i+1].time-g:T];
}
function setKeyTime(t){
  const i=selected[mode],[a,b]=allowedTime(mode,i);if(a>b)return;
  current().time=clamp(t,a,b);time=current().time;
}
function setGeometry(key,i,which,point){
  if(which==='node')key.offset=sub(point,base(key.u));
  else{
    const other=model.position[i+(which==='in'?-1:1)];if(!other)return;
    key.tangent=sub(mul(sub(point,knotPoint(key)),3/(other.u-key.u)),baseD(key.u));
  }
  invalidated();
}
function showFields(){
  const i=selected[mode],key=current(),keys=model[mode],pos=mode==='position';
  [...$('modes').children].forEach(b=>b.classList.toggle('active',b.dataset.mode===mode));
  $('keyname').textContent=(pos?'P':'R')+(i+1)+' / '+keys.length;
  const kt=$('keytime'),[lo,hi]=allowedTime(mode,i);kt.value=Number(key.time.toFixed(6));kt.disabled=hi-lo<1e-8;
  kt.min=lo;kt.max=hi;
  $('remove').disabled=i===0||i===keys.length-1;
  const selector=$('part');selector.hidden=!pos;$('aimSpace').hidden=pos;$('aimSpace').value=model.aimSpace;
  if(pos){
    const choices=[['node','轨迹点'],...(i>0?[['in','入切线控制柄']]:[]),...(i<keys.length-1?[['out','出切线控制柄']]:[])];
    if(!choices.some(x=>x[0]===part))part='node';
    selector.replaceChildren(...choices.map(([value,text])=>new Option(text,value)));selector.value=part;
  }
  const values=pos?(part==='node'?knotPoint(key):handlePoint(keys,i,part)):[key.yaw,key.pitch,key.roll,key.fov];
  const names=pos?['X','Y','Z']:['偏航 °','俯仰 °','滚转 °','视角偏移 °'];
  const fields=$('fields');fields.replaceChildren();fields.style.gridTemplateColumns='repeat('+values.length+',minmax(0,1fr))';
  values.forEach((v,j)=>{
    const label=document.createElement('label'),input=document.createElement('input');
    label.textContent=names[j];input.type='number';input.step=pos?'.02':'1';input.value=Number(v.toFixed(5));input.dataset.axis=j;input.setAttribute('aria-label',names[j]);label.append(input);fields.append(label);
    input.onchange=()=>{
      const val=input.valueAsNumber;if(!Number.isFinite(val)){showFields();return}stop();remember();
      if(pos){const point=part==='node'?knotPoint(key):handlePoint(keys,i,part);point[j]=val;setGeometry(key,i,part,point)}
      else key[['yaw','pitch','roll','fov'][j]]=val;
      time=key.time;commit();refresh();
    };
  });
  $('fieldhint').textContent=pos?'相对静止方块中心的坐标；两侧切线联动。':'相对原取景的角度。拖动取景画面调偏航、俯仰，按住 Shift 拖动调滚转。';
}
function refresh(){showFields();$('undo').disabled=!hist.length;$('redo').disabled=!future.length;renderSoon()}
function togglePlay(){
  if(playing)stop();
  else{if(time>=T-1e-8)time=0;playing=true;lastStamp=performance.now();$('play').textContent='Ⅱ 暂停'}
  renderSoon();
}
function addKey(){
  stop();const keys=model[mode],near=keys.findIndex(k=>Math.abs(k.time-time)<.00011);
  if(near>=0){selectKey(mode,near);say('该时刻已有关键点');return}
  if(time<=keys[0].time||time>=keys.at(-1).time){say('请在两个关键点之间选择插入时间');return}
  remember();const src=channel(keys,time,'source',true)[0],i=segment(keys,time,'time')+1;
  let key={time,source:src};
  if(mode==='position'){
    const u=sourceU(src),g=pathGeometry(keys,u);Object.assign(key,{u,offset:sub(g.p,base(u)),tangent:sub(g.d,baseD(u))});
  }else for(const f of ['yaw','pitch','roll','fov'])key[f]=channel(keys,time,f)[0];
  keys.splice(i,0,key);invalidated();commit();selectKey(mode,i);say('已在当前时刻加入'+(mode==='position'?'轨迹点':'朝向关键点'));
}
$('add').onclick=addKey;
$('remove').onclick=()=>{
  const i=selected[mode],keys=model[mode];if(i<=0||i>=keys.length-1)return;
  stop();remember();keys.splice(i,1);invalidated();commit();selectKey(mode,i-1);say('已移除关键点，可撤销');
};
$('undo').onclick=()=>historyAction(false);$('redo').onclick=()=>historyAction(true);
$('play').onclick=togglePlay;$('rewind').onclick=()=>{stop();time=0;renderSoon()};
$('pace').onchange=()=>{lastStamp=performance.now();say($('pace').value==='dial'?'按方块钟面原速播放':'每秒推进一个模拟时间单位')};
$('modes').onclick=e=>{const name=e.target.dataset.mode;if(!name)return;
  const keys=model[name],i=keys.reduce((best,k,j)=>Math.abs(k.time-time)<Math.abs(keys[best].time-time)?j:best,0);
  selectKey(name,i)};
$('aimSpace').onchange=()=>{stop();remember();model.aimSpace=$('aimSpace').value;commit();refresh();say(model.aimSpace==='independent'?'相机朝向只由朝向时间轨驱动':'相机跟随方块，朝向关键点控制取景与翻滚')};
$('part').onchange=()=>{part=$('part').value;refresh()};
$('keytime').onchange=()=>{const t=$('keytime').valueAsNumber;if(Number.isFinite(t)){stop();remember();setKeyTime(t);commit()}refresh()};
function localPoint(e,c){const b=c.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]}
function capture(canvas,e,state){canvas.setPointerCapture(e.pointerId);drag={...state,canvas,id:e.pointerId,start:localPoint(e,canvas)}}
function finish(e){
  if(!drag||drag.id!==e.pointerId)return;const c=drag.canvas;drag=null;
  if(c.hasPointerCapture(e.pointerId))c.releasePointerCapture(e.pointerId);commit();refresh();
}
for(const c of [stage,rail,film]){c.addEventListener('pointerup',finish);c.addEventListener('pointercancel',finish)}
stage.onpointerdown=e=>{
  if(e.button!==0&&e.button!==1&&e.button!==2)return;
  const [x,y]=localPoint(e,stage),hit=e.button===0?pick.filter(v=>Math.hypot(v.point[0]-x,v.point[1]-y)<12).sort((a,b)=>Math.hypot(a.point[0]-x,a.point[1]-y)-Math.hypot(b.point[0]-x,b.point[1]-y))[0]:null;
  if(hit){
    selectKey('position',hit.i);part=hit.kind;showFields();remember();
    capture(stage,e,{type:'space',world:hit.world,factor:(external.ortho?1:hit.point[2]/external.dist)/external.scale,
      r:external.r,y:external.y});return;
  }
  if(e.button!==0||e.shiftKey){capture(stage,e,{type:'pan',focus:cameraView.focus.slice(),r:external.r,y:external.y});return}
  if(cameraView.kind==='orbit')capture(stage,e,{type:'orbit',yaw:cameraView.yaw,pitch:cameraView.pitch});
};
stage.onpointermove=e=>{
  if(!drag||drag.canvas!==stage||drag.id!==e.pointerId){const [x,y]=localPoint(e,stage);stage.style.cursor=pick.some(h=>Math.hypot(h.point[0]-x,h.point[1]-y)<12)?'grab':'crosshair';return}
  const [x,y]=localPoint(e,stage),dx=x-drag.start[0],dy=y-drag.start[1];
  if(drag.type==='space'){
    setGeometry(current(),selected.position,part,add(drag.world,add(mul(drag.r,dx*drag.factor),mul(drag.y,-dy*drag.factor))));
    showFields();stage.style.cursor='grabbing';
  }else if(drag.type==='orbit'){
    cameraView.yaw=drag.yaw-dx*.008;cameraView.pitch=clamp(drag.pitch+dy*.007,-1.48,1.48);
  }else cameraView.focus=add(drag.focus,add(mul(drag.r,-dx/external.scale),mul(drag.y,dy/external.scale)));
  renderSoon();
};
stage.oncontextmenu=e=>e.preventDefault();
stage.addEventListener('wheel',e=>{e.preventDefault();cameraView.zoom=clamp(cameraView.zoom*Math.exp(-e.deltaY*.0014),.15,14);renderSoon()},{passive:false});
$('views').onclick=e=>{
  if(!e.target.dataset.view)return;cameraView.kind=e.target.dataset.view;
  [...$('views').children].forEach(b=>b.classList.toggle('active',b===e.target));renderSoon();
};
$('fit').onclick=()=>{
  const points=[[-.54,-.54,-.54],[.54,.54,.54],...model.position.map(k=>knotPoint(k)),...Array.from({length:61},(_,i)=>pathGeometry(model.position,i/60).p)];
  const lo=[0,1,2].map(i=>Math.min(...points.map(p=>p[i]))),hi=[0,1,2].map(i=>Math.max(...points.map(p=>p[i])));
  cameraView.focus=mix(lo,hi,.5);cameraView.size=Math.max(2,length(sub(hi,lo))*1.13);cameraView.zoom=1;renderSoon();
};
rail.onpointerdown=e=>{
  if(e.button!==0)return;stop();const [x,y]=localPoint(e,rail),hit=marks.find(m=>Math.hypot(m.x-x,m.y-y)<10);
  if(hit){selectKey(hit.name,hit.i);remember();capture(rail,e,{type:'key',base:current().time})}
  else{time=railMap.seconds(x);capture(rail,e,{type:'scrub'});renderSoon()}
};
rail.onpointermove=e=>{
  if(!drag||drag.canvas!==rail||drag.id!==e.pointerId)return;
  const [x]=localPoint(e,rail);
  if(drag.type==='key'){setKeyTime(drag.base+(x-drag.start[0])*T/(railMap.right-railMap.left));showFields()}
  else time=railMap.seconds(x);renderSoon();
};
film.onpointerdown=e=>{
  if(e.button!==0)return;
  let index=selected.orientation;if(mode!=='orientation')index=model.orientation.reduce((best,k,i)=>Math.abs(k.time-time)<Math.abs(model.orientation[best].time-time)?i:best,0);
  selectKey('orientation',index);remember();const k=current();
  capture(film,e,{type:'aim',yaw:k.yaw,pitch:k.pitch,roll:k.roll,rollOnly:e.shiftKey});
};
film.onpointermove=e=>{
  if(!drag||drag.canvas!==film||drag.id!==e.pointerId)return;
  const [x,y]=localPoint(e,film),dx=x-drag.start[0],dy=y-drag.start[1],key=current();
  if(drag.rollOnly)key.roll=drag.roll+dx*.35;
  else{key.yaw=drag.yaw-dx*.16;key.pitch=drag.pitch+dy*.16}
  showFields();renderSoon();
};
$('export').onclick=()=>{
  try{
    const data=saveData(model),str=JSON.stringify(data);
    const url=URL.createObjectURL(new Blob([str],{type:'application/json'})),a=document.createElement('a');
    a.href=url;a.download='过顶翻转_相机轨迹.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
    const n=data.samples.filter(s=>s.error).length;say(n?'已导出；其中 '+n+' 帧需调整相机参数后渲染':'已导出位置、朝向和 411 帧剪辑映射');
  }catch(e){say('导出失败：'+e.message)}
};
$('import').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{const next=validate(JSON.parse((await file.text()).replace(/^\uFEFF/,'')));stop();remember();model=next;invalidated();commit();
    selected={position:0,orientation:0};time=0;part='node';refresh();say('已载入 '+file.name)}
  catch(e){say('无法载入：'+e.message)}finally{$('file').value=''}
};
document.addEventListener('keydown',e=>{
  if(e.target.matches('input,select,textarea,button'))return;
  if(e.code==='Space'){e.preventDefault();togglePlay()}
  else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();historyAction(e.shiftKey)}
  else if(e.key==='Home'){e.preventDefault();stop();time=0;renderSoon()}
  else if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();stop();time=clamp(time+(e.key==='ArrowRight'?1:-1)*.001,0,T);renderSoon()}
});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing){stop();renderSoon()}});
$('length').textContent='/ '+T.toFixed(3)+' s';
new ResizeObserver(renderSoon).observe(document.querySelector('main'));
refresh();
