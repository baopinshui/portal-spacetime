const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const fixture=require('./multi-camera-fixture.cjs')(JSON.parse(fs.readFileSync(path.join(__dirname,'../examples/multi-camera-orbit.json'),'utf8')).scene);
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:161,height:90}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
  console.log(await page.evaluate(fixture=>{
   if(!portalDebug.getState().render.ready)throw Error(JSON.stringify(portalDebug.getState().render));
   portalDebug.setPaused(true);window.demo=fixture;portalStudio.load(demo);portalStudio.clean(true);
   return {ready:true,duration:portalStudio.total,cameras:portalStudio.seek(9).cameras.map(v=>({id:v.id,position:v.camera.state.q,fov:v.fov}))};
  },fixture));
  console.log(await page.evaluate(async()=>{
   const check=(ok,label)=>{if(!ok)throw Error(label)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),d=portalDebug,s=portalStudio,C=PortalStudioCore;
   const pixels=()=>{const frame=s.getFrame();return Array.from(frame.getContext('2d').getImageData(0,0,frame.width,frame.height).data);};
   const first=s.seek(0),start=pixels();s.seek(32);const last=s.seek(32);
   first.cameras.forEach((v,i)=>{check(C.norm(C.sub(v.camera.state.q,last.cameras[i].camera.state.q))<1e-9,'return position');check(same(v.camera.E,last.cameras[i].camera.E),'return orientation');});
   s.seek(9);const near=s.seek(9);s.seek(23);const orbit=s.seek(23);
   near.cameras.forEach((v,i)=>check(C.norm(C.sub(v.camera.state.q,orbit.cameras[i].camera.state.q))<1e-8,'complete orbit'));
   const at16=s.seek(16);check(at16.cameras.every((v,i)=>C.norm(C.sub(v.camera.state.q,near.cameras[i].camera.state.q))>6),'half orbit reaches back');
   const sample=s.seek(17.123),image=pixels();s.seek(5);s.seek(30);check(same(sample,s.seek(17.123)),'deterministic backward seek');check(same(image,pixels()),'deterministic composed pixels');
   const split=s.seek(9),splitImage=pixels(),width=161,height=90;
   const center=(Math.floor(height/2)*width+81)*4;check(splitImage[center]>235&&splitImage[center+1]>235&&splitImage[center+2]>235,'white divider');
   check(!d.gl.isEnabled(d.gl.SCISSOR_TEST)&&d.gl.getError()===d.gl.NO_ERROR,'GL state leaked');
   // At framing=0, tiled full-frame rays must match the legacy single camera.
   const old=JSON.parse(JSON.stringify(demo));old.timeline.shots=[{duration:32,camera:old.timeline.shots[0].cameras[0],diagram:{visible:false}}];
   s.load(old);s.seek(0);check(same(start,pixels()),'initial full frame differs from single camera');
   const end=pixels();s.load(demo);s.seek(0);check(same(end,pixels()),'round-trip document changed frame');
   // Check all camera definitions, including those outside the first pane.
   for(const mutate of [doc=>doc.timeline.shots[0].cameras[1].fov=0,doc=>doc.timeline.shots[0].cameras[1].id='door-a',doc=>doc.timeline.shots[0].layout.keys[0].framing=2,doc=>doc.timeline.shots[0].cameras=[]]){
    const bad=JSON.parse(JSON.stringify(demo));mutate(bad);let rejected=false;try{C.normalizeDocument(bad,demo.scene);}catch(e){rejected=true;}check(rejected,'invalid multi-camera document accepted');
   }
   // Each ID inherits its own state even when the camera order changes.
   const inherited=JSON.parse(JSON.stringify(demo));inherited.timeline.shots.push({duration:1,cameras:[{id:'door-b'},{id:'door-a'}],diagram:{visible:false}});
   s.load(inherited);const tail=s.seek(32),before=s.seek(31.999);check(C.norm(C.sub(tail.cameras[0].camera.state.q,before.cameras[1].camera.state.q))<1e-8,'ID inheritance');
   // Layout follows film time even when physical time is frozen.
   const freeze=JSON.parse(JSON.stringify(demo));freeze.timeline.shots[0].timeScale=0;s.load(freeze);
   const frozenA=s.seek(0),frozenB=s.seek(9);check(same(frozenA.cameras,frozenB.cameras)&&frozenB.layout.framing===1,'frozen scene layout timing');
   // Three stacked views, independent FOV, and a frozen diagram insert.
   const stacked=JSON.parse(JSON.stringify(demo));const shot=stacked.timeline.shots[0];shot.cameras.push({...shot.cameras[0],id:'third',fov:60});shot.layout={axis:'vertical'};shot.diagram={keys:[{t:0,expand:0},{t:1,expand:0},{t:2,expand:1},{t:3,expand:1},{t:4,expand:0}]};
   shot.cameras[2].fovKeys=[{t:0,value:60},{t:4,value:80}];
   s.load(stacked);const a=s.seek(2.2);const bg=pixels();const b=s.seek(2.8);check(same(a.cameras,b.cameras),'diagram does not freeze all cameras');check(same(bg,pixels()),'diagram frozen compositor');
   s.seek(5);check(s.seek(5).cameras.length===3&&s.seek(5).cameras[2].fov===70,'third camera / independent FOV interpolation');
   // Each physical camera has its own observer clock, also in hidden panes.
   const physical=JSON.parse(JSON.stringify(demo));physical.timeline.shots=[{duration:1,cameras:[{id:'rest',mode:'physical',controls:[{t:0,acceleration:[0,0,0]}]},{id:'boost',mode:'physical',controls:[{t:0,acceleration:[.1,0,0]}]}],diagram:{visible:false}}];
   s.load(physical);const observers=s.seek(1).cameras;check(Math.abs(observers[0].camera.U[0]-1)<1e-9&&observers[1].camera.U[0]>1.004,'independent physical observers');check(observers[1].camera.coordinateTime>observers[0].camera.coordinateTime,'independent observer clocks');
   const transition=JSON.parse(JSON.stringify(demo));transition.timeline.shots[0].kind='transition';transition.timeline.shots[0].duration=1;transition.timeline.shots[0].sceneKeys=[{t:0},{t:1,params:{h:.13}}];transition.timeline.shots[0].cameras[0].fovKeys=[{t:0,value:60},{t:1,value:80}];transition.timeline.shots.push({duration:1,diagram:{visible:false}});s.load(transition);check(s.seek(.5).cameras.length===2,'multi-camera scene transition');check(s.seek(1.5).cameras[0].fov===80,'transition FOV inheritance into a single camera');
   // Export a split frame at a different resolution; preview must be restored.
   s.load(demo);s.seek(9);const blob=await s.exportVideo({start:9,end:9+2/60,width:160,height:90,fps:60,download:false});check(blob.size>100,'empty export');
   const encoded=URL.createObjectURL(blob),video=document.createElement('video');video.src=encoded;video.muted=true;
   await new Promise((resolve,reject)=>{video.onloadeddata=resolve;video.onerror=()=>reject(Error('cannot decode export'));});
   await new Promise((resolve,reject)=>{video.requestVideoFrameCallback(resolve);video.play().catch(reject);});video.pause();
   const cv=document.createElement('canvas');cv.width=160;cv.height=90;const ctx=cv.getContext('2d');ctx.drawImage(video,0,0);const line=ctx.getImageData(80,45,1,1).data;check(line[0]>175&&line[1]>175&&line[2]>175,'export lost divider: '+Array.from(line));URL.revokeObjectURL(encoded);
   check(s.time===9&&s.getFrame().width===161,'export preview restoration');
   s.clear();check(!s.timeline&&!d.gl.isEnabled(d.gl.SCISSOR_TEST),'exit cleanup');
   return {deterministic:true,seamlessSplit:true,completeOrbit:true,threeCameras:true,exportBytes:blob.size,decodedVideo:true};
  }));
  assert.deepStrictEqual(errors,[]);console.log('PASS: multi-camera timeline, compositor, inheritance, validation and encoded video');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
