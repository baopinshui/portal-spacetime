// Controlled profiling only: original HTML and user JSON are read, never edited.
const fs=require('fs'),path=require('path'),os=require('os'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const scenePath=process.argv[2]||'C:/Users/bcy00/Downloads/portal_scene (1).json';
const saved=JSON.parse(fs.readFileSync(scenePath,'utf8')),base=path.join(__dirname,'..');
const stats=a=>{a.sort((x,y)=>x-y);return {median:a[Math.floor(a.length/2)],mean:a.reduce((x,y)=>x+y,0)/a.length,min:a[0],max:a.at(-1)};};
(async()=>{const options={channel:'msedge',headless:true,args:process.env.PORTAL_SOFTWARE?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']};
 const browser=process.env.PORTAL_GPU_PROFILE?await chromium.launchPersistentContext(process.env.PORTAL_GPU_PROFILE,options):await chromium.launch(options);try{
 const probe=await browser.newPage();await probe.setContent('<canvas></canvas>');console.log('GPU',await probe.evaluate(()=>{const gl=document.querySelector('canvas').getContext('webgl2');if(!gl)return null;const x=gl.getExtension('WEBGL_debug_renderer_info');return {renderer:gl.getParameter(x.UNMASKED_RENDERER_WEBGL),timer:!!gl.getExtension('EXT_disjoint_timer_query_webgl2')};}));await probe.close();
 const report={scenePath,resolution:process.env.PORTAL_SOFTWARE?[192,100]:saved.render.resolution,versions:[]};
 for(const version of (process.env.PORTAL_PROFILE_VERSION||'old,current').split(',')){
  const backup={old:'portal-before-multipair.html',multipair:'portal-before-gluing.html',preopt:'portal-before-performance.html',beforegpu:'portal-before-gpu-optimization.html',beforeanalytic:'portal-before-analytic-optimization.html',nojump:'portal-analytic-nojump.html'};
  const source=backup[version]?path.join(os.tmpdir(),backup[version]):path.join(base,'portal_realtime_v3_3.html');
  let html=fs.readFileSync(source,'utf8').replace('window.portalDebug={getState','window.portalDebug={profile:{advanceSceneTime,locations,fastLocations:typeof fastLocations==="undefined"?null:fastLocations},getState');
  const file=path.join(os.tmpdir(),'portal-profile-'+version+'.html');fs.writeFileSync(file,html);
  const page=await browser.newPage({viewport:{width:report.resolution[0],height:report.resolution[1]}}),errors=[];
  await page.setViewportSize({width:report.resolution[0],height:report.resolution[1]});
  page.on('pageerror',e=>{errors.push(e.message);console.log('PAGE ERROR',e.message)});page.on('console',m=>{if(m.text().startsWith('PROFILE'))console.log(m.text());});
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  console.log('LOAD',version);await page.goto(pathToFileURL(file).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:600000,polling:100});
  console.log('READY',version);const result=await page.evaluate(async({saved,version,caseNames,capturePixels})=>{
   const d=portalDebug,gl=d.gl,ext=gl.getExtension('EXT_disjoint_timer_query_webgl2');if(d.setAnalyticPass)d.setAnalyticPass(version!=='current-reference');if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));
   const stats=a=>{a.sort((x,y)=>x-y);return {median:a[Math.floor(a.length/2)],mean:a.reduce((x,y)=>x+y,0)/a.length,min:a[0],max:a.at(-1)};};
   const measure=(f,n=30)=>{const values=[];for(let i=0;i<n+5;i++){const t=performance.now();f();if(i>=5)values.push(performance.now()-t);}return stats(values);};
   const pixel=new Uint8Array(4),sync=()=>gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
   const gpu=async()=>{const values=[],wall=[];for(let i=0;i<22;i++){let query;if(ext){query=gl.createQuery();gl.beginQuery(ext.TIME_ELAPSED_EXT,query);}const t=performance.now();d.renderOnce();if(ext)gl.endQuery(ext.TIME_ELAPSED_EXT);sync();wall.push(performance.now()-t);
    if(query){const deadline=performance.now()+1000;while(!gl.getQueryParameter(query,gl.QUERY_RESULT_AVAILABLE)&&performance.now()<deadline)await new Promise(r=>setTimeout(r,5));if(gl.getQueryParameter(query,gl.QUERY_RESULT_AVAILABLE)&&!gl.getParameter(ext.GPU_DISJOINT_EXT)&&i>=7)values.push(gl.getQueryParameter(query,gl.QUERY_RESULT)/1e6);gl.deleteQuery(query);}else if(i>=7)values.push(wall.at(-1));
   }return {gpuMS:stats(values),syncWallMS:stats(wall.slice(7)),timer:!!ext};};
   const cases=caseNames||(version==='old'?['common']:version==='current'?['common','one-pair-preserve','four-no-loop','full','full-no-twist','full-common-glue']:['common','full-common-glue']);const rows=[];
   for(const name of cases){const s=JSON.parse(JSON.stringify(saved));
    if(['common','common-no-objects','far-mouths'].includes(name)){s.mouths=s.mouths.slice(0,2);s.objects=s.objects.filter(o=>o.loopPair===undefined);s.mouths.forEach(m=>m.gluing={twist:0,handedness:'flip'});}
    if(name==='far-mouths')s.mouths.forEach((m,i)=>m.center=[1000+i*1000,1000,1000]);
    if(name==='one-pair-preserve'){s.mouths=s.mouths.slice(0,2);s.objects=s.objects.filter(o=>o.loopPair===undefined);}
    if(name==='full-common-glue')s.mouths.forEach(m=>m.gluing={twist:0,handedness:'flip'});
    if(name==='four-no-loop')s.objects=s.objects.filter(o=>o.loopPair===undefined);
    if(name==='full-no-twist')s.mouths.forEach(m=>{if(m.gluing)m.gluing.twist=0;});
    if(name.startsWith('loop-')){
     const axis=name==='loop-axis',oblique=name==='loop-oblique',back=name==='loop-back';
     s.camera={mode:'static',state:{chart:0,q:axis?[0,0,0]:[.9,.5,0]},forward:back?[0,0,-1]:oblique?[.35,0,1]:[0,0,1],up:[0,1,0],coordinateTime:s.camera.coordinateTime,properTime:s.camera.properTime};
     s.settings.fov=70;if(name==='loop-empty')s.objects=s.objects.filter(o=>o.loopPair===undefined);
    }
    console.log('PROFILE SET '+name);d.setScene(s);console.log('PROFILE GPU '+name);d.setPaused(true);d.renderOnce();sync();
    const uniform1i=gl.uniform1i,objectCount=d.profile.locations.uObjectCount;
    if(name==='common-no-objects')gl.uniform1i=function(location,value){return uniform1i.call(this,location,(location===objectCount||location===d.profile.fastLocations?.uObjectCount)?0:value);};
    const rendering=await gpu(),physics={};let pixels;if(capturePixels){d.renderOnce();const p=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,p);let binary='';for(let i=0;i<p.length;i+=32768)binary+=String.fromCharCode(...p.subarray(i,i+32768));pixels=btoa(binary);}if(name==='common-no-objects'&&gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),objectCount)!==0)throw Error('Object ablation did not apply');
    for(const rate of [1,100]){d.setSettings({timeScale:rate});const original=d.camera.coordinateTime;physics[rate]=measure(()=>d.profile.advanceSceneTime(1/60,{thrust:[0,0,0],roll:0}),60);d.camera.coordinateTime=original;d.camera.properTime=original;}
    d.setCamera(s.camera);d.setSettings(s.settings);
    const overlay=measure(()=>portalStudio.live(),25);
    gl.uniform1i=uniform1i;const row={name,pixels,segments:d.segments.length,mouths:d.getState().mouths.length,rendering,physics,overlay};rows.push(row);console.log('PROFILE '+version+' '+JSON.stringify({...row,pixels:undefined}));
   }return {version,renderer:d.getState().render.renderer,rows};
  },{saved,version,caseNames:process.env.PORTAL_PROFILE_CASES?.split(','),capturePixels:!!process.env.PORTAL_PROFILE_PIXELS});for(const row of result.rows){if(!row.pixels)continue;const raw=Buffer.from(row.pixels,'base64');delete row.pixels;const file=path.join(os.tmpdir(),'portal-gpu-reference-'+row.name+'.rgba');
    if(version===(process.env.PORTAL_PROFILE_REFERENCE||'beforegpu'))fs.writeFileSync(file,raw);else if(fs.existsSync(file)){const ref=fs.readFileSync(file);if(ref.length!==raw.length)throw Error('Image size mismatch');let changed=0,above3=0,max=0;for(let i=0;i<raw.length;i++){const d=Math.abs(raw[i]-ref[i]);if(d)changed++;if(d>3)above3++;max=Math.max(max,d);}row.imageDifference={changedChannels:changed,channelsAbove3:above3,max};if(above3>raw.length*.001)throw Error('Image regression '+JSON.stringify(row.imageDifference));}}
  report.versions.push(result);await page.close();if(errors.length)throw Error(errors.join('\n'));
  fs.writeFileSync(path.join(base,'tests',process.env.PORTAL_PROFILE_OUTPUT||('profile-scene-results-'+(process.env.PORTAL_PROFILE_CASES?'ablation':process.env.PORTAL_PROFILE_VERSION||'all')+'.json')),JSON.stringify(report,null,2));
 }
 console.log(JSON.stringify(report,null,2));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});




