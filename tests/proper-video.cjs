// Real host continuation, rendering dimensions and muxer; GPU/WebCodecs are
// deterministic test doubles here, not a claim of browser encoding validation.
const assert=require('assert'),{c,D,base,el,handlers}=require('./units-elastic.cjs');
c.setTimeout=(fn,ms)=>setTimeout(fn,Math.min(ms,1));c.clearTimeout=clearTimeout;
c.hostEval('ready=true;stopped=false;gl=new Proxy({isContextLost:()=>false,getParameter:()=>16384,getError:()=>0,NO_ERROR:0},{get:(t,k)=>k in t?t[k]:()=>{}});ensureProperProgram=()=>true;draw=()=>{if(resizePending)resize();frameCount++;};');
let frames=[],closed=0,encodeHook=null,failEncoding=false,supported=true,config;
c.VideoFrame=class{
 constructor(output,init){Object.assign(this,init);this.event=JSON.parse(JSON.stringify(D.getState().camera));this.output=[output.width,output.height];this.compute=[el('view').width,el('view').height];frames.push(this);}
 close(){closed++;}
};
c.VideoEncoder=class{
 static async isConfigSupported(){return {supported};}
 constructor(callbacks){this.callbacks=callbacks;this.state='unconfigured';this.pending=[];}
 configure(value){config=value;this.state='configured';}
 get encodeQueueSize(){return this.pending.length;}
 encode(frame,{keyFrame}){if(failEncoding)throw Error('test encoder failure');this.pending.push({timestamp:frame.timestamp,key:keyFrame});encodeHook?.(frame);}
 async flush(){for(const p of this.pending)this.callbacks.output({timestamp:p.timestamp,type:p.key?'key':'delta',byteLength:4,copyTo:a=>a.set([1,2,3,4])});this.pending=[];}
 close(){this.state='closed';}
};
const plain=JSON.parse(JSON.stringify(base));plain.objects=[];plain.mouths=[-20,20].map(x=>({center:[x,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0}));
function setup(C,mode='free'){
 c.testUnsetLock();D.setScene(plain);D.setLightSpeed(C,false);const eta=1/C;
 D.setCamera({state:{chart:0,q:[0,0,8]},mode,coordinateTime:.7*C,properTime:.2*C,U:[Math.cosh(eta),0,0,Math.sinh(eta)],E:[[0,1,0,0],[0,0,1,0],[Math.sinh(eta),0,0,Math.cosh(eta)]]});
 D.setSettings({timeScale:0,dynamicScale:.75,brakeDuration:1});D.setPaused(true);frames=[];closed=0;encodeHook=null;failEncoding=false;supported=true;
}
const near=(a,b,eps=2e-10)=>assert(Math.abs(a-b)<eps,`${a} != ${b}`);
const eventState=()=>JSON.stringify({camera:D.getState().camera,settings:D.getState().settings,paused:D.getState().render.paused});
const controls=[el('modeFree'),el('studioRecord'),el('properVideoStart')];controls.forEach((e,i)=>e.disabled=i===1);
c.document.querySelectorAll=()=>controls;
function key(code){for(const fn of handlers.get('keydown')||[])fn({code,repeat:false,target:{tagName:'CANVAS'},preventDefault(){}});}
(async()=>{
 assert(c.portalStudio.exportProperVideo);assert.equal(c.hostEval('properVideoOptions({duration:.101}).properDuration'),.1);
 for(const C of [1,299792458])for(const mode of ['free','static']){
  setup(C,mode);const saved=eventState(),original=D.camera,eta=mode==='free'?1/C:0;
  const properDuration=mode==='free'?.217:.009;
  encodeHook=()=>{assert(controls.every(e=>e.disabled));key('KeyW');key('Space');c.hostEval('tick(12345);resetInput();');};
  const blob=await D.exportProperVideo({properDuration,videoDuration:.101,width:640,height:360,scale:.5,download:false});
  assert.equal(blob.type,'video/webm');assert.equal(Buffer.from(await blob.arrayBuffer()).subarray(0,4).toString('hex'),'1a45dfa3');
  assert.equal(D.camera,original);assert.equal(eventState(),saved);assert.equal(frames.length,6);assert.equal(closed,6);
  assert.equal(config.framerate,60);assert.deepEqual([config.width,config.height],[640,360]);
  for(let i=0;i<frames.length;i++){
   const f=frames[i],elapsed=properDuration*i/6;near(f.event.properTime/C,.2+elapsed);near(f.event.coordinateTime/C,.7+Math.cosh(eta)*elapsed);
   near(f.event.state.q[2],8+C*Math.sinh(eta)*elapsed);assert.deepEqual(f.output,[640,360]);assert.deepEqual(f.compute,[320,180]);
   assert.equal(f.timestamp,Math.round(i*1e6/60));
   assert.equal(f.timestamp+f.duration,Math.round((i+1)*1e6/60));
  }
  const report=D.getState().render.properVideoExport;assert.equal(report.state,'complete');near(report.end.properTime/C,.2+properDuration);near(report.videoDuration,.1);near(report.properDuration,properDuration);
  assert.equal(c.hostEval('studioExportSize'),null);assert(!c.portalStudio.exporting);assert(!c.hostEval('properVideoJob'));
  assert.deepEqual(controls.map(e=>e.disabled),[false,true,false]);
 }
 setup(299792458);c.testSetLock();const dataset=D.elastic.dataset;
 await D.exportProperVideo({duration:.05,width:64,height:64,download:false});
 assert.equal(D.elastic.dataset,dataset);assert(D.getState().lightSpeedLocked);c.testUnsetLock();
 // The current brake continues in the temporary camera, then resumes unchanged
 // in the live scene. Zero input does not stop an existing free-flight velocity.
 setup(299792458);el('smoothBrake').onclick();const saved=eventState(),brake=c.hostEval('braking');
 await D.exportProperVideo({duration:.5,width:64,height:64,download:false});
 near(Math.asinh(Math.hypot(...D.getState().render.properVideoExport.end.U.slice(1)))*299792458,.5,1e-8);
 assert.equal(c.hostEval('braking'),brake);assert.equal(brake.elapsed,0);assert.equal(eventState(),saved);
 // Cancellation, native encoding failure and unsupported configurations restore
 // the exact original camera object, clocks, settings and pause state.
 for(const reason of ['cancel','encoder','unsupported']){
  setup(1);D.setPaused(false);const original=D.camera,before=eventState();
  if(reason==='cancel')encodeHook=()=>key('Escape');
  if(reason==='encoder')failEncoding=true;
  if(reason==='unsupported')supported=false;
  await assert.rejects(D.exportProperVideo({duration:.1,width:64,height:64,download:false}),/取消|encoder failure|不支持/);
  assert.equal(D.camera,original);assert.equal(eventState(),before);assert(!c.portalStudio.exporting);assert(!c.hostEval('properVideoJob'));
 }
 setup(1);const original=D.camera;c.hostEval('ensureProperProgram=()=>false;');
 setTimeout(()=>key('Escape'),4);
 await assert.rejects(D.exportProperVideo({duration:.1,width:64,height:64,download:false}),/取消/);
 assert.equal(D.camera,original);assert.equal(frames.length,0);assert(!c.hostEval('properVideoJob'));c.hostEval('ensureProperProgram=()=>true;');
 // Invalid options cannot mutate state; a storyboard stays loaded at its event.
 setup(1);const before=eventState();await assert.rejects(D.exportProperVideo({width:3}),/宽高/);assert.equal(eventState(),before);
 for(const [options,reason] of [[{properDuration:0,videoDuration:1},/固有时长/],[{properDuration:3,videoDuration:.001},/视频时长/]]){
  await assert.rejects(D.exportProperVideo(options),reason);assert.equal(eventState(),before);
 }
 const marker={shots:[{id:'preserved'}]};c.portalStudio.timeline=marker;c.portalStudio.playing=true;c.portalStudio.time=3.2;
 await D.exportProperVideo({duration:.05,width:64,height:64,download:false});
 assert.equal(c.portalStudio.timeline,marker);assert.equal(c.portalStudio.time,3.2);assert(c.portalStudio.playing);
 console.log('PASS proper-time video at c=1/SI, free/static continuation, no input/time-scale interference, braking, output/compute sizes, 60-fps timestamps, cancellation/errors and exact scene/storyboard restoration (mock WebCodecs/GPU)');
})().catch(e=>{console.error(e);process.exitCode=1;});

