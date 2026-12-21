const assert=require('assert'),{c,D,base,el,handlers}=require('./units-elastic.cjs');
const clone=x=>JSON.parse(JSON.stringify(x));
const near=(a,b,tol=2e-10)=>assert(Math.abs(a-b)<tol,`${a} != ${b}`);
const plain=clone(base);plain.objects=[];plain.mouths=[-20,20].map(x=>({center:[x,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0}));
c.hostEval('gl=new Proxy({getParameter:()=>16384,getError:()=>0,NO_ERROR:0},{get:(t,k)=>k in t?t[k]:()=>({})});draw=()=>{};drawInsetCamera=()=>{};PortalDiagram.draw=()=>null;ensureProperProgram=()=>true;studio.live=()=>{};ready=false;stopped=false;');
function setup(C,rate,mode='static'){
 c.testUnsetLock();D.setScene(plain);D.setLightSpeed(C,false);
 D.setCamera({state:{chart:0,q:[0,0,8]},mode,coordinateTime:3*C,properTime:2*C,speed:2.4});
 D.setSettings({timeScale:rate});D.setPaused(false);
}
// Frozen navigation has the same speed, diagonal normalization and roll as 1x
// in a flat region, independently of c. It never enters the timelike solver.
for(const C of [1,299792458,1e12]){
 setup(C,1);for(let i=0;i<20;i++)c.hostEval('advanceSceneTime(.05,{thrust:[1,1,1],roll:.3})');
 const expected=clone(D.camera.state.q),frame=clone(D.camera.E);
 setup(C,0);const advance=D.geometry.advance4;D.geometry.advance4=()=>{throw Error('physical integration during frozen navigation');};
 const mouths=JSON.stringify(D.getState().mouths);
 for(let i=0;i<20;i++)c.hostEval('advanceSceneTime(.05,{thrust:[1,1,1],roll:.3})');
 D.camera.state.q.forEach((v,i)=>near(v,expected[i]));D.camera.E.flat().forEach((v,i)=>near(v,frame.flat()[i]));
 assert.equal(D.camera.coordinateTime,3*C);assert.equal(D.camera.properTime,2*C);
 assert.equal(JSON.stringify(D.getState().mouths),mouths);D.geometry.advance4=advance;
 setup(C,0,'free');const old=clone(D.getState().camera);
 c.hostEval('advanceSceneTime(.05,{thrust:[1,1,1],roll:.3})');assert.deepEqual(clone(D.getState().camera),old);
}
// A frozen pose uses the current event, not the initial mouth location.
setup(1,0);const moving=clone(plain);moving.mouths[0].velocity=[0,.2,0];moving.mouths[1].motion={mode:'loop',keys:[{tau:0,omega:[0,.1,0]},{tau:10,omega:[0,.1,0]}]};
D.setScene(moving);D.setCamera({state:{chart:0,q:[0,0,8]},mode:'static',coordinateTime:4,properTime:2});D.setSettings({timeScale:0});
const g=c.hostEval('frozenNavigationGeometry()');near(g.mouths[0].center[1],.8);near(g.mouths[1].basis[0][2],-Math.sin(.4));
assert.strictEqual(g,c.hostEval('frozenNavigationGeometry()'),'reuse frozen spatial geometry');
// A complete through-door traversal remains possible with both clocks frozen,
// including the strictly zero-thickness limit.
for(const zero of [false,true]){
 const scene=clone(plain);if(zero)scene.params.a=scene.params.h=0;
 D.setScene(scene);D.setCamera({state:{chart:0,q:[-20,0,1]},forward:[0,0,-1],mode:'static',coordinateTime:4,properTime:2,speed:2});D.setSettings({timeScale:0});
 for(let i=0;i<40;i++)c.hostEval('advanceSceneTime(.05,{thrust:[0,0,1]})');
 assert(!D.camera.frozen,D.camera.lastError);assert.equal(D.camera.state.chart,0);near(D.camera.state.q[0],20);assert(D.camera.transitions>=2);
 assert.equal(D.camera.coordinateTime,4);assert.equal(D.camera.properTime,2);
}
// The existing Space pause wins over frozen keyboard navigation.
setup(1,0);const key=code=>(handlers.get('keydown')||[]).forEach(fn=>fn({code,repeat:false,target:{tagName:'CANVAS'},preventDefault(){}}));
key('Space');key('KeyW');const before=clone(D.camera.state);c.hostEval('tick(1000);tick(1050)');assert.deepEqual(clone(D.camera.state),before);
key('Space');key('KeyW');c.hostEval('tick(1100);tick(1150)');assert.notDeepEqual(clone(D.camera.state),before);assert.equal(D.camera.coordinateTime,3);
(async()=>{
 await D.loadDocument(plain);const initial=clone(D.getState());
 D.setSettings({timeScale:3});D.camera.update(.05,{thrust:[1,0,0]});
 D.setCamera({state:{chart:0,q:[0,0,9]},mode:'free',coordinateTime:55,properTime:22});
 await D.returnToSceneInitial();const restored=D.getState();
 for(const k of ['state','U','E','coordinateTime','properTime','mode'])assert.deepEqual(clone(restored.camera[k]),initial.camera[k]);
 assert.equal(restored.settings.timeScale,initial.settings.timeScale);assert(restored.render.paused);
 // Repeated rewind keeps the loaded baseline, and export cannot mutate it.
 D.camera.update(.05,{});await D.returnToSceneInitial();assert.equal(D.camera.coordinateTime,initial.camera.coordinateTime);
 c.hostEval('studio.exporting=true');await assert.rejects(D.returnToSceneInitial(),/导出/);c.hostEval('studio.exporting=false');
 const film={version:'portal-studio-1',scene:plain,shots:[{duration:1,camera:{mode:'static',controls:[{t:0,velocity:[0,0,0]}]}}]};
 await D.loadDocument(film);const first=clone(c.PortalStudioCore.snapshot(D.camera));c.portalStudio.seek(.5);
 await D.returnToSceneInitial();assert.equal(c.portalStudio.time,0);assert(!c.portalStudio.playing);
 assert.deepEqual(clone(c.PortalStudioCore.snapshot(D.camera)),first);
 console.log('PASS frozen static navigation at c=1/SI/1e12, frozen clocks, free-flight pause, finite/zero door traversal, current moving poses, Space, ordinary/storyboard rewind and export guard');
})().catch(e=>{console.error(e);process.exitCode=1;});
