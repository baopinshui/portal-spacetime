let editSide=0,sceneKey='',initialView=null,undoGeometry=null;
const drafts=new Map(),presets=new Map();
const shapeKeys=['R','a','h'];
const selectedPair=()=>Number($('objectSelect').value.slice(5))/2;
function activeObjectId(){
 const id=$('objectSelect').value;
 return id.startsWith('mouth')?'mouth'+(+id.slice(5)+editSide):id;
}
function rememberCamera(){
 initialView={camera:structuredClone(getState().camera),fov:settings.fov};
}
function resetCameraOnly(){
 if(!initialView||sceneDocumentBusy||properVideoJob||studio?.timeline)return;
 const old=getState().camera;
 try{
  const data=structuredClone(initialView.camera);
  data.coordinateTime=old.coordinateTime;
  resetInput();cancelBrake();frozenNavigation=null;
  setCamera(data);
  $('fov').value=$('fovValue').value=settings.fov=initialView.fov;
  if(activeObjectId()==='camera')readEditor();
  updateHUD();toast('相机已复位，场景时间保持不变');
 }catch(e){setCamera(old);toast('原机位当前不可用。'+e.message);}
}
function viewPrefs(){
 const result={};
 for(const k of ['showBalls','showSigns','dynamicScale','step','budget','debug','singularFactor','keySmoothing','mouseSmoothing','brakeDuration','rayTransition'])result[k]=settings[k];
 return result;
}
function saveDraft(){
 if(!sceneKey||!presets.has(sceneKey)||studio?.timeline||elasticState.dataset)return;
 const snap=getState();delete snap.render;
 // Unedited presets get their baseline back when the draft is loaded.
 // Keep sampled data only when the draft has a different moving baseline.
 const baseline=initialGeometry?.proper?.moving&&initialGeometry.proper.key!==geometry.proper.key?initialGeometry:null;
 drafts.set(sceneKey,{snap,view:initialView,initial:sceneInitialDocument,baseline,selected:activeObjectId()});
}
function selectImported(name){
 const menu=$('scenePreset');
 let entry=menu.querySelector('[value="imported"]');
 if(!entry){entry=new Option('','imported');menu.add(entry);}
 entry.textContent=name||'载入的场景';
 const doc=sceneInitialDocument;
 presets.set('imported',()=>doc);
 drafts.delete('imported');
 menu.value=sceneKey='imported';undoGeometry=null;
}
function switchPreset(key){
 if(!presets.has(key))return;
 const last=sceneKey;
 try{
  if(studio?.exporting||properVideoJob||sceneDocumentBusy)throw Error('请等待导出或载入完成。');
  if(key==='imported'&&!drafts.has(key)){
   sceneLoadDocument(presets.get(key)()).catch(e=>{$('scenePreset').value=last;toast(e.message);});
   return;
  }
  saveDraft();
  const draft=drafts.get(key),doc=structuredClone(draft?.snap||presets.get(key)());
  doc.settings={...doc.settings,...viewPrefs()};
  studio.clear({replacingScene:true});elasticRelease();lightTransition=null;liveRayTransition=null;
  setScene(doc);rememberSceneInitial(doc);
  if(draft){initialView=draft.view;sceneInitialDocument=draft.initial;initialGeometry=draft.baseline||geometry;}
  sceneKey=key;$('scenePreset').value=key;undoGeometry=null;
  refreshObjectList(draft?.selected||'mouth0');readEditor();setEditorMessage('');
  lastFrame=0;paused=false;
 }catch(e){$('scenePreset').value=last;toast(e.message);}
}
// A draft can differ from the preset it resets to. Match all normalized
// mouths (including unitC and motion keys) before reusing sampled tracks.
function restoredGeometry(next,cached){
 if(!cached?.proper||cached.proper.key!==ProperPortal.geometryKey(next))return next;
 cached.singularFactor=next.singularFactor;
 cached.displayEps=next.displayEps;
 return cached;
}
function pairDimensions(index){
 const p=geometry.shapes[index];
 return [0,1].map(side=>shapeKeys.map(k=>p[k]*geometry.scales[2*index+side].b));
}
function field(name,v){
 const item=$(name),x=Number(v.toPrecision(8));
 if(document.activeElement!==item&&item.valueAsNumber!==x)item.value=x;
}
function updateScaleFields(){
 if(!$('size00')||!geometry||!$('objectSelect').value.startsWith('mouth'))return;
 const i=selectedPair();if(!geometry.shapes[i])return;
 const pair=geometry.mouths.slice(2*i,2*i+2),flat=!!geometry.proper.cuts?.[2*i],bound=flat||ProperPortal.movingMouths(pair),locked=unitsLocked();
 const values=pairDimensions(i),m=pair[editSide];
 const cover=pair[1].development;
 $('developmentSettings').hidden=!cover;
 if(cover){
  $('developed').checked=cover.enabled!==false;
  field('growthStart',cover.growth);field('growthSpan',cover.duration);field('liftPeriod',cover.delay);
 }
 const clock=sceneObjects.find(o=>o.loopPair===i);
 $('loopEnabled').parentElement.hidden=!clock;
 $('loopEnabled').checked=!clock?.suspended;
 $('loopEnabled').disabled=locked;
 values.forEach((row,end)=>row.forEach((x,col)=>{
  const id='size'+end+col;field(id,x);
  $(id).readOnly=col===2&&bound;$(id).disabled=locked;
 }));
 $('scaleRatio').textContent='B / A  × '+Number((values[1][0]/values[0][0]).toPrecision(7));
 $('scaleHint').textContent=locked?'数值材料已锁定几何':bound?(flat?'互穿背景门':'非惯性门')+' · h = 2a/π，随 a 联动':'两端保持相同的 a/R 和 h/R';
 $('equalize').textContent='以 '+(editSide?'B':'A')+' 端为准等大';
 $('equalize').disabled=locked||values[0][0]===values[1][0];
 $('passageShape').disabled=locked||bound;
 $('undoPair').disabled=locked||undoGeometry?.after!==geometry||undoGeometry?.pair!==i;
 for(const [side,b] of [...$('ends').children].entries())b.setAttribute('aria-pressed',side===editSide);
 field('pulseAmp',100*(m.pulse?.amplitude??0));field('pulsePeriod',m.pulse?.period??10);field('pulsePhase',m.pulse?.phase??-90);
 for(const input of $('pulseSettings').querySelectorAll('input'))input.disabled=locked;
 $('applyObject').disabled=locked;
}
function writeShape(mouths,base,index,shape){
 const {R,a,h}=shape;
 if(index===0)Object.assign(base,{R,a,h});
 else mouths[2*index].pairShape={R,a,h};
}
function editGeometry(side,kind,value){
 const index=selectedPair(),start=2*index,rows=pairDimensions(index),dims=rows[side].slice();
 const prev={mouths:structuredClone(geometry.mouths),params:{...params},pair:index};
 const mouths=structuredClone(prev.mouths),base={...params};
 try{
  if(unitsLocked())throw Error('数值材料已锁定几何。');
  if(kind==='pulse'){
   const amplitude=$('pulseAmp').valueAsNumber/100,period=$('pulsePeriod').valueAsNumber,phase=$('pulsePhase').valueAsNumber;
   if(!(amplitude>=0&&amplitude<1&&period>0&&Number.isFinite(phase)))throw Error('振幅须在 [0, 100%)，周期须为正数。');
   mouths[start+side].pulse={amplitude,period,phase};
  }else if(kind==='equal')rows[1-side][0]=dims[0];
  else if(kind==='flat')dims[2]=2*dims[1]/Math.PI;
  else{
   if(!Number.isFinite(value)||value<0||kind===0&&value===0)throw Error('R 须为正数，a 和 h 须为非负数。');
   dims[kind]=value;
   if(kind===1&&geometry.proper.cuts?.[start])dims[2]=2*value/Math.PI;
   if(kind===0)rows[side][0]=value;
  }
  // Fix both exterior radii first. The edited end supplies the two
  // dimensionless ratios. Keep a legacy reference scale where possible.
  const [r,a,h]=dims,R=rows[0][0],ratio=R/r;
  for(let j=1;j<geometry.shapes.length;j++)writeShape(mouths,base,j,geometry.shapes[j]);
  writeShape(mouths,base,index,{R,a:a*ratio,h:h*ratio});
  for(let k=0;k<2;k++){
   const scale=rows[k][0]/R;
   if(scale===1)delete mouths[start+k].weylScale;
   else mouths[start+k].weylScale=scale;
  }
  cancelMotionShapeTransition();
  if(!applyMouthConfiguration(mouths,base,kind==='pulse'))return;
  undoGeometry={...prev,after:geometry};
  updateScaleFields();setEditorMessage('');
  const next=pairDimensions(index);
  next.forEach((row,j)=>row.forEach((v,k)=>{
   if((j!==side||k!==kind)&&Math.abs(v-rows[j][k])>1e-12*Math.abs(v)){
    const el=$('size'+j+k);el.classList.add('linked');
    clearTimeout(el.highlight);el.highlight=setTimeout(()=>el.classList.remove('linked'),700);
   }
  }));
 }catch(e){
  if(typeof kind==='number')$('size'+side+kind).value=Number(pairDimensions(index)[side][kind].toPrecision(8));
  updateScaleFields();$('scaleHint').textContent=e.message;
 }
}
// Treat a drag as one edit. Click or tab into the field for precise input.
function enableDimensionDrag(input,side,col){
 input.title='单击输入，左右拖动调整，按住 Shift 微调';
 input.onpointerdown=e=>{
  if(e.button!==0||input.readOnly||document.activeElement===input)return;
  const pair=selectedPair(),start=pairDimensions(pair)[side][col];
  const step=(start||pairDimensions(pair)[side][0]*.01)*(e.shiftKey?.0002:.002);
  const before={mouths:structuredClone(geometry.mouths),params:{...params},pair};
  let active=false,frame=0,value;
  const apply=()=>{
   frame=0;
   if(pair!==selectedPair())return;
   const old=geometry;
   editGeometry(side,col,value);
   if(geometry!==old)undoGeometry={...before,after:geometry};
   input.value=Number(pairDimensions(pair)[side][col].toPrecision(8));
  };
  input.setPointerCapture(e.pointerId);
  input.onpointermove=move=>{
   const dx=move.clientX-e.clientX;
   if(!active&&Math.abs(dx)<4)return;
   if(!active){active=true;input.blur();}
   value=Number((start+dx*step).toPrecision(12));
   if(!frame)frame=requestAnimationFrame(apply);
  };
  input.onlostpointercapture=()=>{
   input.onpointermove=null;
   if(frame){cancelAnimationFrame(frame);apply();}
  };
 };
}
function removePair(){
 const i=selectedPair(),next=structuredClone(geometry.mouths);
 if(next.length<=2||unitsLocked())return;
 try{
  if(camera.state.chart||sceneObjects.some(o=>o.chart))throw Error('请先将相机和通道内物体移至外部。');
  if(sceneObjects.some(o=>o.loopPair===i))throw Error('请先删除依赖此门对的循环时钟。');
  const base={...params};next.splice(2*i,2);
  if(!i&&next[0].pairShape){Object.assign(base,next[0].pairShape);delete next[0].pairShape;}
  const previous=sceneObjects;
  sceneObjects=sceneObjects.map(o=>o.loopPair>i?{...o,loopPair:o.loopPair-1}:o);
  try{cancelMotionShapeTransition();applyMouthConfiguration(next,base,false);}
  catch(e){sceneObjects=previous;throw e;}
  refreshObjectList('mouth'+Math.min(2*i,next.length-2));readEditor();setEditorMessage('');
 }catch(e){setEditorMessage(e.message,true);}
}
function copySelection(){
 const id=activeObjectId();
 try{
  if(id.startsWith('mouth')){
   const i=selectedPair(),next=structuredClone(geometry.mouths),k=next.length;
   if(k===16)throw Error('最多支持 8 对传送门。');
   const pair=structuredClone(next.slice(2*i,2*i+2));
   const gap=Math.max(...geometry.shapes.map(d=>d.R+d.a))*5;
   const dx=Math.max(...next.map(m=>m.center[0]))+gap-Math.min(...pair.map(m=>m.center[0]));
   for(const m of pair)m.center[0]+=dx;
   next.push(...pair);writeShape(next,{},k/2,geometry.shapes[i]);
   applyMouthConfiguration(next,params,false);refreshObjectList('mouth'+k);
  }else{
   const src=sceneObjects.find(o=>o.id===id);if(!src)return;
   let n=1;while(sceneObjects.some(o=>o.id===id+'Copy'+n))n++;
   pendingObject={...structuredClone(src),id:id+'Copy'+n,name:src.name+' 副本 '+n};
   refreshObjectList(pendingObject.id);
  }
  readEditor();setEditorMessage(pendingObject?'调整副本后按“应用数值”。':'已复制门对。');
 }catch(e){setEditorMessage(e.message,true);}
}
function motionPreset(synchronized){
 const doc=JSON.parse($('motionScene').textContent);
 Object.assign(doc.settings,defaultView);
 if(synchronized){
  const a=doc.mouths[1],b=structuredClone(a);
  // Preserving handedness reverses local x in the gluing and z on
  // unfolding the face. J = diag(-1,1,-1) is a proper rotation, so
  // both polar acceleration and axial angular velocity transform by J.
  // Rotate the basis too: in world coordinates B is a translation of A.
  const paired=([x,y,z])=>[-x,y,-z];
  b.basis=b.basis.map((axis,i)=>i===1?axis:axis.map(v=>-v));
  for(const key of b.motion.keys){
   key.a=paired(key.a);
   key.omega=paired(key.omega);
  }
  // Leave room for both full-size swept envelopes.
  b.center[0]=1.8*doc.params.R;
  a.center[0]=-b.center[0];
  doc.mouths=[a,b];
  doc.camera.state.q=[0,0,3.6*doc.params.R];
 }
 return doc;
}
function installWorkspace(){
 const original=structuredClone(sceneInitialDocument);
 function register(key,label,get){presets.set(key,get);$('scenePreset').add(new Option(label,key));}
 register('classic','默认',()=>original);
 register('fixed','惯性 Weyl 门',scaleScene);
 register('coaxial','Weyl 门自穿',coaxialScene);
 register('motion-wave','门的最一般情况',()=>motionPreset(false));
 register('sync','同步运动',()=>motionPreset(true));
 register('probe','等大探入',()=>passagePreset('probe'));
 register('pairs','Weyl 门互穿',()=>passagePreset('pairs'));
 register('machine','时间机器',()=>filmScene('machine'));
 register('flip','单门翻转',()=>filmScene('flip'));
 register('horizon','超光速翻转',()=>filmScene('horizon'));
 register('equal-wave','等大波',()=>developedScene(0));
 register('train','无限反传送门列',()=>developedScene(18));
 register('fall','无限下落',fallingScene);
 $('scenePreset').onchange=e=>switchPreset(e.target.value);
 $('cameraInitial').onclick=resetCameraOnly;
 $('sceneFiles').append($('loadState').parentElement,$('loadSceneFolder').parentElement,$('studioDocumentType'));
 $('pairJoint').append($('editGluingWrap'));
 $('copyObject').onclick=copySelection;
 for(const input of $('developmentSettings').querySelectorAll('input'))input.onchange=()=>{
  const mouths=structuredClone(geometry.mouths);
  try{
   if(camera.state.chart)throw Error('请先离开通道。');
   const spec=mouths[2*selectedPair()+1].development;
   if(input.id==='developed')spec.enabled=input.checked;
   else{
    if(!Number.isFinite(input.valueAsNumber))throw Error('请输入有限秒数。');
    spec[({growthStart:'growth',growthSpan:'duration',liftPeriod:'delay'})[input.id]]=input.valueAsNumber;
   }
   applyMouthConfiguration(mouths,params,false);
   delete camera.state.lift;
   readEditor();setEditorMessage('');
  }catch(e){input.blur();updateScaleFields();$('scaleHint').textContent=e.message;}
 };
 $('loopEnabled').onchange=e=>{
  const pair=selectedPair();
  try{
   rebuildObjects(sceneObjects.map(o=>o.loopPair===pair?{...o,suspended:!e.target.checked}:o));
   setEditorMessage('');updateScaleFields();
  }catch(err){updateScaleFields();$('scaleHint').textContent=err.message;}
 };
 for(const [k,name] of ['半径','半厚度','连接半径'].entries()){
  const label=document.createElement('span');label.innerHTML='<i>'+shapeKeys[k]+'</i> '+name;$('dimensions').append(label);
  for(const j of [0,1]){
   const input=document.createElement('input');input.type='number';input.step='any';input.id='size'+j+k;
   input.setAttribute('aria-label','门 '+(j?'B':'A')+' '+name+' / m');
   input.onchange=()=>editGeometry(j,k,input.valueAsNumber);
   enableDimensionDrag(input,j,k);
   input.onkeydown=e=>{if(e.key==='Enter')input.blur();if(e.key==='Escape'){input.value=pairDimensions(selectedPair())[j][k];input.blur();}};
   $('dimensions').append(input);
  }
 }
 for(const [i,b] of [...$('ends').children].entries())b.onclick=()=>{editSide=i;readEditor();};
 $('objectSelect').onchange=()=>{editSide=0;readEditor();setEditorMessage('');};
 $('passageShape').onclick=()=>editGeometry(editSide,'flat');
 $('equalize').onclick=()=>editGeometry(editSide,'equal');
 $('undoPair').onclick=()=>{
  if(undoGeometry?.after!==geometry)return;
  try{applyMouthConfiguration(undoGeometry.mouths,undoGeometry.params,false);undoGeometry=null;readEditor();setEditorMessage('已撤销尺寸修改。');}
  catch(e){setEditorMessage(e.message,true);}
 };
 for(const input of $('pulseSettings').querySelectorAll('input'))input.onchange=()=>editGeometry(editSide,'pulse');
 const tabs=[...$('tabs').children];
 for(const b of tabs)b.onclick=()=>{
  for(const other of tabs){other.setAttribute('aria-pressed',other===b);$(other.dataset.page).hidden=b!==other;}
  $('pages').scrollTop=0;
 };
 tabs[0].click();installSceneViews();
 switchPreset(presets.has(startModel)?startModel:'classic');
}
