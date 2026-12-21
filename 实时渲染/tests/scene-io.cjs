const fs=require('fs'),path=require('path'),assert=require('assert'),{c,D,base,el}=require('./units-elastic.cjs');
const folder=path.join(__dirname,'../examples/elastic-results'),scene=JSON.parse(fs.readFileSync(path.join(folder,'hard_center.scene.json')));
const jsonFile=(name,doc)=>({name,text:async()=>JSON.stringify(doc)});
c.hostEval('gl=new Proxy({getParameter:()=>16384,getError:()=>0,NO_ERROR:0},{get:(t,k)=>k in t?t[k]:()=>({})});');
(async()=>{
 const folderJSON=fs.readdirSync(folder).filter(name=>name.endsWith('.json')).map(name=>({name,text:async()=>fs.readFileSync(path.join(folder,name),'utf8')}));
 await D.importSceneFiles(folderJSON);assert.equal(el('sceneDocuments').options.length,9,'group and standalone scene copies appear once');
 const before=D.getState().camera.coordinateTime;
 assert.equal(await D.importSceneFiles([jsonFile('saved.json',scene)]),false,'missing assets defer loading');
 assert(c.hostEval('scenePendingDocument'));assert(!D.elastic.dataset);assert.equal(D.getState().camera.coordinateTime,before);
 assert(/载入场景文件夹/.test(el('studioStatus').textContent));
 // Explicitly selecting a different JSON supersedes a pending missing-asset scene.
 await D.importSceneFiles([jsonFile('ordinary.json',base)]);assert.equal(c.hostEval('scenePendingDocument'),null);
 assert(!el('ordinaryObjectFields').hidden);assert(el('elasticProperties').hidden);
 // The normal collection UI accepts old files and never allocates a second clock.
 const legacy={version:'portal-elastic-scenes-1',scenes:[{name:'旧结果',asset:scene.elasticResult.asset,scene:{...scene,elasticResult:undefined}},{name:'普通场景',scene:base}]};
 await D.importSceneFiles([jsonFile('group.scenes.json',legacy)]);
 assert.equal(el('sceneDocuments').options.length,2);assert(!el('sceneDocuments').hidden);
 const pending=c.hostEval('scenePendingDocument');assert.equal(pending.elasticResult.asset,scene.elasticResult.asset);
 // Selecting the data folder resumes that exact pending JSON, rather than its
 // first unrelated scene. Stub only expensive decoding/GL upload for this branch.
 c.hostEval('elasticLoadAsset=async()=>({meta:{c:299792458}});elasticLoadScene=async(s,d)=>{setScene(s);elasticState.dataset=d;elasticState.asset=s.elasticResult.asset;};');
 await D.importSceneFiles([{name:scene.elasticResult.asset},jsonFile('unrelated.json',base)]);
 assert.equal(D.getState().settings.lightSpeed,299792458);assert(D.elastic.dataset);
 assert.equal(c.hostEval('scenePendingDocument'),null);assert.equal(el('objectSelect').value,'elasticResult');
 await D.loadDocument(base);assert(!D.elastic.dataset);assert(!el('ordinaryObjectFields').hidden);
 const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
 for(const id of ['elasticPanel','elasticFolder','elasticFiles','elasticCases','elasticPlay','elasticTime'])assert(!html.includes('id="'+id+'"'),id+' must not exist');
 console.log('PASS unified scene/storyboard resource entry / missing-asset resume / explicit replacement / legacy collection / normal object inspector / no separate elastic loader or timeline');
})().catch(e=>{console.error(e);process.exitCode=1;});
