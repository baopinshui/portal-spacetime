// Real D3D11 startup and first frames; do not disable the GPU watchdog.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),finite=process.argv.includes('--finite'),kind=finite?'finite':'thin';
(async()=>{
 const browser=await chromium.launchPersistentContext(path.join(root,finite?'proper-portal/cache-test-profile':'proper-portal/context-fix-profile'),{channel:'msedge',headless:true,viewport:{width:1912,height:994},args:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']});
 try{
  const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.text().startsWith('FRAME'))console.log(m.text());});
  // The unchanged inertial shaders are not under test. Suppress animation so
  // every dynamic draw and its GPU completion is explicitly accounted for.
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  const productionSource=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
  let html=productionSource.replace(/(<script id="inertialFragmentShader"[^>]*>)[\s\S]*?(<\/script>)/,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.,0.,0.,1.);}$2').replace('if(gl.getParameter(gl.STENCIL_BITS)>0){','if(false){');
  await page.goto('about:blank');await page.setContent(html);await page.waitForFunction(()=>window.portalDebug?.getState().render.ready);
  const scene=finite?require('../proper-portal/finite-startup-repro.json'):require('../proper-portal/scene4-repro.json');if(!finite)scene.params={R:2,a:0,h:0};
  await page.evaluate(scene=>{portalDebug.setScene(scene);portalDebug.setPaused(true);portalDebug.setSettings({dynamicScale:1,transferEnabled:true});},scene);
  const monitor=setInterval(()=>page.evaluate(()=>portalDebug.getState().render).then(r=>console.log(JSON.stringify({compile:r.properCompileState,warmup:r.properWarmup,firstFrame:r.properFirstFrame,lost:r.contextLost}))).catch(e=>console.log(e.message)),45000);
  let report;
  try{
   await page.evaluate(()=>portalDebug.prepareRenderer());console.log('LINK READY');
   report=await page.evaluate(async()=>{
    const d=portalDebug,g=d.gl,wait=async()=>{const f=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);g.flush();let r;while((r=g.clientWaitSync(f,0,0))===g.TIMEOUT_EXPIRED){if(g.isContextLost())throw Error('Context lost waiting for frame');await new Promise(resolve=>setTimeout(resolve,10));}if(r===g.WAIT_FAILED)throw Error('GPU fence failed');g.deleteSync(f);};
    const times=[],base=d.getState().camera;
    for(let i=0;i<12;i++){d.setCamera({...base,coordinateTime:base.coordinateTime+i*.1});const t=performance.now();d.renderOnce();await wait();times.push(performance.now()-t);console.log('FRAME',i,times[i]);}
    // Read immediately after a draw; the default buffer is not preserved.
    d.renderOnce();const pixel=new Uint8Array(4);g.readPixels(956,497,1,1,g.RGBA,g.UNSIGNED_BYTE,pixel);
    return {render:d.getState().render,pixel:[...pixel],frameCompletionMS:times,error:g.getError(),lost:g.isContextLost()};
   });
  }finally{clearInterval(monitor);}
  report.sourceSHA256=require('crypto').createHash('sha256').update(productionSource).digest('hex');
  fs.writeFileSync(path.join(root,'proper-portal/'+kind+'-startup-hardware-attempt.json'),JSON.stringify({...report,pageErrors:errors},null,2));
  assert(!errors.length,errors.join('\n'));assert(!report.lost);assert.equal(report.error,0);assert.equal(report.pixel[3],255);
  assert.equal(report.render[kind+'CompileCount'],1);assert(!report.render.mapThinCompileCount);assert.equal(report.render.resolveCompileCount||0,finite?1:0);assert.equal(report.render.properWarmupHistory.length,finite?3:1);assert.equal(report.render.properFirstFrame.phase,'gpu-complete');
  fs.writeFileSync(path.join(root,'proper-portal/'+kind+'-startup-hardware.json'),JSON.stringify(report,null,2));
  await page.screenshot({path:path.join(root,'proper-portal/'+kind+'-startup-hardware.png')});
  console.log('PASS D3D11 '+kind+' preparation and full-resolution first frames',JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
