const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const artifacts=process.argv.includes('--artifacts'),root=path.join(__dirname,'..'),doc=JSON.parse(fs.readFileSync(path.join(root,'examples/multi-camera-orbit.json'),'utf8'));
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:161,height:90}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
  if(process.argv.includes('--ui')){
   await page.setViewportSize({width:800,height:600});await page.evaluate(doc=>{portalDebug.setScene(doc.scene);portalDebug.setSettings({doppler:true});portalDebug.renderOnce();},doc);
   await page.screenshot({path:path.join(root,'examples/multi-camera-crossing-verification/controls.png')});return;
  }
  console.log(await page.evaluate(doc=>{
   const d=portalDebug,s=portalStudio,C=PortalStudioCore,check=(ok,label)=>{if(!ok)throw Error(label)};check(d.getState().render.ready,'WebGL not ready');d.setPaused(true);
   check(!document.getElementById('rimTint')&&!document.getElementById('studioMultiDemo')&&!s.multiCameraExample,'dedicated UI still present');
   check(document.querySelector('#panel').firstElementChild.id==='lightControls','light controls not first');
   check(d.getState().mouths.filter((m,i)=>i%2===0).every(m=>m.gluing.twist===0&&m.gluing.handedness==='preserve'),'default gluing');
   check(d.getState().settings.brightnessMin===.5&&d.getState().settings.brightnessMax===2,'brightness defaults');
   document.getElementById('doppler').click();check(!document.getElementById('brightnessRange').hidden,'enabled bounds missing');
   for(const [id,v] of [['brightnessMin','.8'],['brightnessMax','1.5']]){const x=document.getElementById(id);x.value=v;x.dispatchEvent(new Event('change'));}
   let saved=d.getState();check(saved.settings.brightnessMin===.8&&saved.settings.brightnessMax===1.5,'bounds not saved');
   document.getElementById('colorShift').click();check(d.getState().settings.doppler&&d.getState().settings.colorShift,'independent controls');
   const input=document.getElementById('brightnessMin');input.value='3';input.dispatchEvent(new Event('change'));check(d.getState().settings.brightnessMin===.8,'reversed limits accepted');
   d.setScene({...saved,settings:{...saved.settings,tint:true}});check(!d.getState().settings.tint,'legacy tint reenabled');
   for(const range of [{brightnessMin:-1},{brightnessMax:NaN},{brightnessMin:3,brightnessMax:2}]){let rejected=false;try{C.brightnessRange(range)}catch{rejected=true}check(rejected,'invalid brightness range accepted');}
   s.load(doc);check(s.total===56,'wrong example duration');
   const original=s.seek(0),end=s.seek(56);original.cameras.forEach((v,i)=>check(C.norm(C.sub(v.camera.state.q,end.cameras[i].camera.state.q))<1e-7,'did not return to original position'));
   for(const [t,charts] of [[17,[1,2]],[33,[2,1]]]){const cameras=s.seek(t).cameras;check(cameras.every((v,i)=>v.camera.state.chart===charts[i]),'missing actual throat traversal at '+t);}
   for(const t of [18.4,34.4]){const cameras=s.seek(t).cameras;for(const [i,v] of cameras.entries()){
    check(v.camera.state.chart===0,'did not exit portal');const mouth=t<30?1-i:i,to=C.unit(C.sub(d.geometry.mouths[mouth].center,v.camera.state.q)),forward=v.camera.E[2].slice(1);check(C.dot(to,forward)>.9,'camera did not turn back toward exit');
   }}
   const a=JSON.stringify(s.seek(17.123));s.seek(50);s.seek(4);check(JSON.stringify(s.seek(17.123))===a,'seek not deterministic through portal');
   s.seek(33);document.getElementById('doppler').click();check(s.document().timeline.shots[6].scene.settings.doppler===true,'timeline brightness toggle not saved');
   s.load(doc);s.seek(9);return {duration:56,actualCrossings:4,independentTurn:true,boundsRoundTrip:true,defaultPreserve:true};
  },doc));
  if(artifacts){
   const dir=path.join(root,'examples/multi-camera-crossing-verification');fs.mkdirSync(dir,{recursive:true});
   await page.setViewportSize({width:800,height:600});
   await page.evaluate(()=>{portalStudio.clear();document.getElementById('doppler').click();document.getElementById('toast').classList.remove('on');});await page.screenshot({path:path.join(dir,'controls.png')});
   await page.setViewportSize({width:800,height:450});await page.evaluate(doc=>{portalStudio.load(doc);portalStudio.clean(true);},doc);
   for(const t of [0,9,16.7,17,18.4,25,33,34.4,46,56]){
    const data=await page.evaluate(t=>{portalStudio.seek(t,true);const v=document.getElementById('view'),o=document.getElementById('studioCanvas'),c=document.createElement('canvas');c.width=v.width;c.height=v.height;const ctx=c.getContext('2d');ctx.drawImage(v,0,0);ctx.drawImage(o,0,0);return c.toDataURL().split(',')[1];},t);
    fs.writeFileSync(path.join(dir,t+'.png'),Buffer.from(data,'base64'));console.log('frame',t);
   }
  }else{
   console.log(await page.evaluate(async()=>{const blob=await portalStudio.exportVideo({start:17,end:17+2/60,width:160,height:90,fps:60,download:false});if(blob.size<100)throw Error('empty crossing export');return {crossingExportBytes:blob.size};}));
  }
  assert.deepStrictEqual(errors,[]);console.log('PASS: front display UI, bounds, default gluing, external JSON, four crossings and look-back');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
