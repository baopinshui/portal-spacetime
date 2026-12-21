const path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:128,height:72}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);else window.testTick=cb;});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.testTick,null,{timeout:120000});
 console.log(await page.evaluate(async()=>{
  const d=portalDebug,check=(x,m)=>{if(!x)throw Error(m)},select=document.querySelector('#diagramPair');check(d.getState().render.ready,'Not ready');d.setPaused(true);
  let captures=0;const drawImage=CanvasRenderingContext2D.prototype.drawImage;
  CanvasRenderingContext2D.prototype.drawImage=function(source,...args){if(source.id==='view')captures++;return drawImage.call(this,source,...args);};
  const draw=d.gl.drawArrays;d.gl.drawArrays=()=>{};
  testTick(1000);let time=1000;for(let i=0;i<40;i++){time+=i%2?10:40;testTick(time);}
  d.gl.drawArrays=draw;check(Math.abs(d.getState().render.fps-40)<2,'Alternating frame intervals must report 40 fps: '+d.getState().render.fps);check(captures===0,'Live rendering copied the WebGL canvas');
  select.value='1';select.dispatchEvent(new Event('change'));const scene=d.getState();check(scene.settings.diagramPair===1,'Pair picker not saved');d.setScene(scene);check(select.value==='1','Pair picker not restored');
  portalStudio.load({scene,timeline:{fps:60,width:128,height:72,shots:[{duration:2,diagram:{pair:0,keys:[{t:0,expand:0},{t:.2,expand:0},{t:.4,expand:1},{t:1.4,expand:1},{t:1.6,expand:0}]}}]}});
  check(select.value==='0','Shot pair not shown');select.value='nearest';select.dispatchEvent(new Event('change'));check(portalStudio.document().timeline.shots[0].diagram.pair==='nearest','Film picker not persisted');
  const before=captures;portalStudio.seek(.7);const frozenTime=d.camera.coordinateTime,firstCaptures=captures;
  const pixel=()=>Array.from(portalStudio.getFrame().getContext('2d').getImageData(2,2,1,1).data);
  const a=pixel();portalStudio.seek(1.2);const b=pixel();check(JSON.stringify(a)===JSON.stringify(b),'Frozen backdrop changed');check(a.slice(0,3).some(x=>x>0),'Frozen backdrop missing');check(Math.abs(d.camera.coordinateTime-frozenTime)<1e-9,'Expanded main view moved');check(firstCaptures>before&&captures===firstCaptures,'Frozen frame copied repeatedly');
  portalStudio.seek(1.8);check(d.camera.coordinateTime>frozenTime,'Main view did not resume');
  const frame=portalStudio.getFrame();check(frame.width===128&&frame.height===72,'Wrong composed dimensions');
  let videoBytes=null;if(typeof VideoEncoder!=='undefined'){const blob=await portalStudio.exportVideo({start:0,end:2/60,width:128,height:72,fps:60,download:false});videoBytes=blob.size;check(videoBytes>100,'Empty export');}
  CanvasRenderingContext2D.prototype.drawImage=drawImage;return {alternatingFrameRate:'38–42 fps',liveCaptures:0,frozenBackdrop:a,videoBytes};
 }));assert.deepStrictEqual(errors,[]);console.log('PASS: honest FPS, live zero-copy, pair picker/JSON, freeze/resume, getFrame and video export');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});



