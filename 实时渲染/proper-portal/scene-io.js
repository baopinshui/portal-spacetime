// One document/resource loader for ordinary scenes, collections and storyboards.
// Local files are selected once; JSON contains references, never a second clock.
const sceneAssets=new Map();
let sceneDocuments=[],scenePendingDocument=null,sceneDocumentBusy=false;
function sceneIOStatus(message){$('studioStatus').textContent=message;}
function sceneAsset(name){return sceneAssets.get(name)||sceneAssets.get(name.split('/').at(-1));}
function sceneDocumentEntries(doc,name='场景'){
 if(Array.isArray(doc.scenes)&&['portal-scene-collection-1','portal-elastic-scenes-1'].includes(doc.version)){
  return doc.scenes.map((entry,i)=>({name:entry.name||name+' '+(i+1),document:entry.asset&&!entry.scene.elasticResult?{...entry.scene,elasticResult:{asset:entry.asset}}:entry.scene}));
 }
 if(doc.timeline||doc.shots||doc.params&&doc.mouths)return [{name,document:doc}];
 return [];
}
function sceneSetChoices(entries){
 const seen=new Set();sceneDocuments=entries.filter(e=>{const key=JSON.stringify(e.document);if(seen.has(key))return false;seen.add(key);return true;});
 $('sceneDocuments').replaceChildren(...sceneDocuments.map((e,i)=>{const o=document.createElement('option');o.value=i;o.textContent=e.name;return o;}));
 $('sceneDocuments').hidden=sceneDocuments.length<2;
}
async function sceneLoadDocument(doc){
 if(studio?.exporting)throw Error('导出期间不能载入另一场景');
 if(sceneDocumentBusy)throw Error('正在载入场景，请稍候');
 if(doc.scenes){sceneSetChoices(sceneDocumentEntries(doc));if(!sceneDocuments.length)throw Error('场景集合为空');doc=sceneDocuments[0].document;}
 const film=!!(doc.timeline||doc.shots),base=film?(doc.scene||getState()):doc;
 const asset=base.elasticResult?.asset;
 if(asset&&!sceneAsset(asset)){
  scenePendingDocument=doc;
  sceneIOStatus('场景引用 '+asset+'。请在本栏点“载入场景文件夹”，选择 JSON 与数据所在文件夹；选完会继续载入这份 JSON。');
  return false;
 }
 sceneDocumentBusy=true;
 try{
  sceneIOStatus(asset?'正在读取场景引用的数据…':'正在载入场景 / 分镜…');
  // Read and validate external data before replacing the current scene.
  const data=asset?await elasticLoadAsset(sceneAsset(asset)):null;
  if(data)elasticCheckScene(base,data.meta.c,data.meta);
  studio.clear({replacingScene:true});elasticRelease();
  if(data)await elasticLoadScene(base,data);else setScene(base);
  const initial=getState();
  if(film)studio.load(doc);
  rememberSceneInitial(film?{...doc,scene:initial}:initial);
  if(film)paused=true;else changeTimeScale(0);
  lastFrame=0;resetInput();scenePendingDocument=null;
  const key=JSON.stringify(doc);let index=sceneDocuments.findIndex(e=>JSON.stringify(e.document)===key);
  if(index<0){sceneSetChoices([...sceneDocuments,{name:film?'当前分镜':'当前场景',document:doc}]);index=sceneDocuments.length-1;}
  $('sceneDocuments').value=String(index);
  refreshObjectList(data?'elasticResult':'camera');readEditor();updateHUD();
  sceneIOStatus(film?'分镜已载入；使用原有分镜播放与时间轴。':'场景已载入；空格暂停 / 继续，使用原有相机控制和时间倍率。');
  return true;
 }finally{sceneDocumentBusy=false;}
}
async function sceneImportFiles(files){
 const selected=Array.from(files||[]);if(!selected.length)return false;
 for(const f of selected){sceneAssets.set(f.name,f);if(f.webkitRelativePath)sceneAssets.set(f.webkitRelativePath,f);}
 const entries=[];
 // Collections supply descriptive names; standalone copies are deduplicated.
 const json=selected.filter(f=>f.name.endsWith('.json')).sort((a,b)=>Number(b.name.endsWith('.scenes.json'))-Number(a.name.endsWith('.scenes.json')));
 for(const f of json){const doc=JSON.parse(await f.text());entries.push(...sceneDocumentEntries(doc,f.name));}
 if(entries.length)sceneSetChoices(entries);
 const pending=scenePendingDocument,pendingBase=pending?.scene||pending,pendingAsset=pendingBase?.elasticResult?.asset;
 if(pendingAsset&&selected.some(f=>f.name===pendingAsset.split('/').at(-1)))return sceneLoadDocument(pending);
 if(entries.length)scenePendingDocument=null;
 else if(scenePendingDocument)return sceneLoadDocument(scenePendingDocument);
 if(sceneDocuments.length)return sceneLoadDocument(sceneDocuments[0].document);
 sceneIOStatus('场景资源已读取，请载入场景或分镜 JSON。');return false;
}
function installSceneIO(){
 const box=document.createElement('div');box.innerHTML='<button id="loadSceneFolder" class="wide" style="margin-top:8px">载入场景文件夹</button><input id="sceneFolderFiles" type="file" webkitdirectory multiple hidden><select id="sceneDocuments" aria-label="选择场景或分镜" style="width:100%;margin-top:8px" hidden></select>';
 $('studioDocumentType').after(box);
 const fail=e=>{sceneIOStatus('载入失败：'+e.message);toast(e.message);};
 const input=$('stateFile');input.multiple=true;input.accept='.json,.gz,application/json';
 input.onchange=async e=>{try{if(await sceneImportFiles(e.target.files))toast('场景 / 分镜已载入。');}catch(err){fail(err);}finally{e.target.value='';}};
 $('loadSceneFolder').onclick=()=>$('sceneFolderFiles').click();
 $('sceneFolderFiles').onchange=input.onchange;
 $('sceneDocuments').onchange=()=>sceneLoadDocument(sceneDocuments[Number($('sceneDocuments').value)].document).catch(fail);
}
