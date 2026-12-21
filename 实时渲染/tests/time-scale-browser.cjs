const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:128,height:72}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);else window.testTick=cb;});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});
 await page.waitForFunction(()=>window.testTick,null,{timeout:120000});
 console.log(await page.evaluate(()=>{
  const check=(x,m)=>{if(!x)throw Error(m)},near=(a,b)=>Math.abs(a-b)<1e-8,d=portalDebug;
  const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[100,100,0],basis:I,velocity:[.1,0,0]},{center:[200,200,0],basis:I,velocity:[0,0,0]}];
  d.setScene({mouths,objects:[{id:'body',type:'sphere',chart:0,position:[40,0,-20],velocity:[.2,0,0],size:[1,1,1],color:[1,0,0],angles:[0,0,0],time:0,proper:0}],camera:{state:{chart:0,q:[0,0,0]},mode:'static',coordinateTime:0,properTime:0},settings:{timeScale:4}});
  d.setPaused(false);testTick(1000);testTick(1080);check(near(d.camera.coordinateTime,.32),'live 4x');
  const input=document.querySelector('#timeScale');input.value='0';input.dispatchEvent(new Event('change'));testTick(1160);testTick(1240);check(near(d.camera.coordinateTime,.32),'live 0x');
  input.value='100';input.dispatchEvent(new Event('change'));testTick(1320);testTick(1400);check(near(d.camera.coordinateTime,8.32),'high rate was timestep-clamped');
  check(d.objects[0].velocity[0]===.2&&d.geometry.mouths[0].velocity[0]===.1,'physical velocities changed');
  const saved=d.getState();d.setScene({...saved,settings:{}});check(d.getState().settings.timeScale===1,'legacy default');d.setScene(saved);check(input.value==='100','round trip');
  d.camera.mode='free';d.camera._boost([0,0,1],Math.atanh(.6));d.setSettings({timeScale:2});d.setPaused(false);
  const tau=d.camera.properTime,coord=d.camera.coordinateTime;testTick(1500);testTick(1580);
  check(near(d.camera.properTime-tau,.16),'manual free-flight multiplier must scale proper time');
  check(near(d.camera.coordinateTime-coord,.2),'coordinate time must follow gamma');d.setScene(saved);
  const scene=d.getState();scene.settings.timeScale=2;scene.camera.coordinateTime=0;scene.camera.properTime=0;
  const doc={scene,timeline:{fps:60,width:128,height:72,shots:[
   {id:'double',duration:2,camera:{mode:'static',controls:[{t:0,velocity:[0,0,0]}]}},
   {id:'zero',duration:1,timeScale:0},
   {id:'half-and-diagram',duration:4,timeScale:.5,diagram:{keys:[{t:0,expand:0},{t:1,expand:0},{t:1.5,expand:1},{t:2,expand:0}]}}
  ]}};
  portalStudio.load(doc);let r=portalStudio.seek(1);check(near(r.camera.coordinateTime,2)&&r.time===1,'timeline double');
  r=portalStudio.seek(2.5);check(near(r.camera.coordinateTime,4),'shot freeze or continuity');
  r=portalStudio.seek(4.7);check(near(r.mainTime,.5)&&near(r.camera.coordinateTime,4.5),'diagram hold');
  r=portalStudio.seek(7);check(near(r.camera.coordinateTime,5.5)&&portalStudio.getStatus().total===7,'film duration');
  const end=JSON.stringify(r.camera);portalStudio.seek(.2);check(JSON.stringify(portalStudio.seek(7).camera)===end,'deterministic seek');
  portalStudio.seek(1);portalStudio.setTimeScale(3);check(portalStudio.document().timeline.shots[0].timeScale===3,'UI save');check(near(portalStudio.seek(1).camera.coordinateTime,3),'UI recompile');
  return 'PASS: live 0/4/100x, unchanged source velocities, legacy defaults, round-trip, per-shot rate, holds, continuity, seek and UI edit';
 }));
 // Export timestamps follow film time, regardless of scene rate.
 const exportResult=await page.evaluate(async()=>{const blob=await portalStudio.exportVideo({start:0,end:.1,width:64,height:64,fps:60,download:false});return {bytes:blob.size,status:document.querySelector('#studioStatus').textContent};});
 assert(exportResult.bytes>0);assert(exportResult.status.includes('6 帧'));console.log('PASS: 60 fps export has six frames for 0.1 film seconds');
 assert.deepStrictEqual(errors,[]);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
