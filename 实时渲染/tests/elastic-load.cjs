// Exercise the real offline loader, ordinary scene JSON and shared clock.
const fs=require('fs'),path=require('path'),assert=require('assert'),{c,D,el}=require('./units-elastic.cjs');
const folder=path.join(__dirname,'../examples/elastic-results');let texture=0;
c.Response=Response;c.DecompressionStream=DecompressionStream;
c.loaderGL=new Proxy({MAX_TEXTURE_SIZE:3379,NO_ERROR:0,getParameter:()=>16384,getError:()=>0,createTexture:()=>++texture},{get:(t,k)=>k in t?t[k]:()=>{}});
c.hostEval('gl=loaderGL;prepareProperRenderer=async()=>{};');
for(const name of ['hard_center.psolid.gz','hard_center.lod.gz','hard_center.bvh.gz'])if(fs.existsSync(path.join(folder,name))){
 const b=new Blob([fs.readFileSync(path.join(folder,name))]);c.loaderFile={name,stream:()=>b.stream()};c.hostEval('sceneAssets.set(loaderFile.name,loaderFile)');
}
c.loaderScene=JSON.parse(fs.readFileSync(path.join(folder,'hard_center.scene.json')));
(async()=>{
 // Use the same ordinary JSON file handler as the user, with previously selected assets.
 await el('stateFile').onchange({target:{files:[{name:'test.scene.json',text:async()=>JSON.stringify(c.loaderScene)}]}});
 const d=D.elastic.dataset;assert(d,'loader success');assert.equal(d.meta.c,299792458);assert(d.timeNodes>0);
 assert.equal(D.elastic.asset,'hard_center.psolid.gz');assert.throws(()=>D.setLightSpeed(1,false),/锁定/);assert.throws(()=>D.setScene({}),/锁定/);
 assert(!('time' in D.elastic));assert(!('playing' in D.elastic));
 c.hostEval('camera.coordinateTime=8*lightC();camera.properTime=3.5*lightC();');
 c.hostEval("elasticView('entry')");assert.equal(D.getState().camera.properTime/299792458,3.5,'quick view preserves observer proper clock');
 c.hostEval('advanceSceneTime(.05,{})');
 assert(Math.abs(D.camera.coordinateTime/299792458-8.05)<1e-10);
 assert(Math.abs(D.camera.properTime/299792458-3.55)<1e-10);
 c.hostEval('elasticState.color=2;elasticState.axis=1;elasticState.side=-1;elasticState.opacity=.35;');
 const saved=D.getState();c.savedElastic=saved;c.hostEval('elasticCheckScene(savedElastic,299792458)');
 const bad=structuredClone(saved);bad.settings.lightSpeed=1;c.badElastic=bad;assert.throws(()=>c.hostEval('elasticCheckScene(badElastic,299792458)'),/光速/);
 assert.equal(saved.elasticResult.asset,D.elastic.asset);assert(saved.lightSpeedLocked);
 await el('stateFile').onchange({target:{files:[{name:'saved.scene.json',text:async()=>JSON.stringify(saved)}]}});
 assert(D.elastic.dataset);assert.equal(D.camera.coordinateTime,saved.camera.coordinateTime);assert.equal(D.camera.properTime,saved.camera.properTime);
 assert.equal(D.elastic.color,2);assert.equal(D.elastic.axis,1);assert.equal(D.elastic.side,-1);assert.equal(D.elastic.opacity,.35);
 assert.equal(el('objectSelect').value,'elasticResult');assert(el('ordinaryObjectFields').hidden);assert(!el('elasticProperties').hidden);
 const retained=D.elastic.dataset,textures=D.elastic.textures.slice(),allocated=texture;
 c.hostEval('camera.coordinateTime+=lightC();camera.properTime+=lightC();elasticState.color=0;');
 await D.returnToSceneInitial();
 assert.strictEqual(D.elastic.dataset,retained,'rewind reuses decoded simulation');
 assert.deepEqual(D.elastic.textures,textures);assert.equal(texture,allocated,'rewind does not upload simulation again');
 assert.equal(D.camera.coordinateTime,saved.camera.coordinateTime);assert.equal(D.camera.properTime,saved.camera.properTime);
 assert.equal(D.elastic.color,2);assert(D.getState().render.paused);assert.throws(()=>D.setLightSpeed(1,false),/锁定/);
 // The same scene can be the base of an ordinary storyboard; its existing
 // timeline controls the observer, and its saved document keeps the data reference.
 c.hostEval('draw=()=>{};ensureProperProgram=()=>true;PortalDiagram.draw=()=>null;');
 const film={version:'portal-studio-1',scene:saved,shots:[{duration:.1,camera:{mode:'static',controls:[{t:0,velocity:[0,0,0]}]}}]};
 c.portalStudio.load(film);c.portalStudio.seek(.05);
 assert(Math.abs(D.camera.coordinateTime/299792458-8.1)<1e-9);
 assert.equal(c.portalStudio.document().scene.elasticResult.asset,saved.elasticResult.asset);
 c.portalStudio.clear();
 el('objectSelect').value='elasticResult';el('deleteObject').onclick();assert(!D.elastic.dataset);assert(!el('ordinaryObjectFields').hidden);D.setLightSpeed(1,false);assert.equal(D.getState().settings.lightSpeed,1);
 console.log('PASS actual gzip/BVH loader / ordinary scene JSON import and round trip / shared coordinate and proper clocks / material settings / light-speed lock / release');
})().catch(e=>{console.error(e);process.exitCode=1;});


