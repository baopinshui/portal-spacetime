// Read-only A/B diagnosis. Never builds or changes the application or saved scene.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const backend=process.env.AUDIT_BACKEND||'vulkan',width=+(process.env.AUDIT_WIDTH||1912),height=Math.round(width*994/1912);
const versions={old:'tests/artifacts/common-flat-before/portal_realtime_v3_3.html',new:'tests/artifacts/scene7-before/portal_realtime_v3_3.html'};
const saved=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
const output=`tests/artifacts/metric-regression-${backend}-${width}${process.env.AUDIT_SUFFIX||''}.json`;
const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)];
(async()=>{
 const browser=await chromium.launchPersistentContext(path.resolve(`tests/artifacts/unified-${backend}-profile`),{channel:'msedge',headless:true,args:[`--use-angle=${backend}`,'--enable-gpu','--disable-software-rasterizer']});
 const report={backend,width,height,versions,rows:[],live:[]},pages={};
 const save=()=>fs.writeFileSync(output,JSON.stringify(report,null,2));
 try{
  for(const [version,source] of Object.entries(versions)){
   const page=await browser.newPage();await page.setViewportSize({width,height});pages[version]=page;
   page.on('pageerror',e=>{throw e;});
   await page.addInitScript(()=>{
    const raf=requestAnimationFrame.bind(window);window.auditLoop=false;
    window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready||window.auditLoop)cb(t);else window.auditPending=cb;});
   });
   // Expose existing functions for timing without editing the application.
   const html=fs.readFileSync(source,'utf8').replace('window.portalDebug={getState','window.portalDebug={audit:{advanceSceneTime,updateHUD},getState');
   const copy=path.resolve(`tests/artifacts/metric-audit-${backend}-${version}.html`);fs.writeFileSync(copy,html);
   console.log('LOAD',version,backend);
   await page.goto(pathToFileURL(copy).href);
   await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:600000,polling:100});
   const initial=await page.evaluate(()=>{const s=portalDebug.getState();if(!s.render.ready)throw Error(JSON.stringify(s.render));portalDebug.setPaused(true);return s;});
   assert(!/SwiftShader/i.test(initial.render.renderer));report[version]={renderer:initial.render.renderer};
   console.log('READY',version,initial.render.renderer);
  }
  const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0}];
  const cases=[{name:'saved',scene:saved},...['spin','acceleration'].map(name=>({name,scene:{...saved,params:{R:2,a:.3,h:.12},mouths:[mouths[0],{...mouths[1],motion:{keys:name==='spin'?[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}]:[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}]}}],objects:[],camera:{mode:'static',state:{chart:0,q:[7,.1,5]},forward:[0,0,-1],up:[0,1,0],coordinateTime:12,properTime:0}}}))];
  for(const test of cases){
   if(process.env.AUDIT_CASE&&!test.name.includes(process.env.AUDIT_CASE))continue;
   for(const shape of test.name==='saved'?['original']:['original','matched']){
    const scene=structuredClone(test.scene);scene.settings={...scene.settings,debug:0,dynamicScale:1,transferEnabled:false};if(shape==='matched')scene.params.h=2*scene.params.a/Math.PI;
    for(const [round,version] of ['old','new','new','old'].entries()){
     const page=pages[version];await page.bringToFront();
     const result=await page.evaluate(async({scene})=>{
      const d=portalDebug;d.setScene(scene);d.setPaused(true);const gl=d.gl,ext=gl.getExtension('EXT_disjoint_timer_query_webgl2');if(!ext)throw Error('GPU timer unavailable');
      const samples=[],cpu=[];for(let i=0;i<16;i++){
       const q=gl.createQuery();gl.beginQuery(ext.TIME_ELAPSED_EXT,q);const t=performance.now();d.renderOnce();const c=performance.now()-t;gl.endQuery(ext.TIME_ELAPSED_EXT);gl.flush();
       while(!gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE))await new Promise(r=>setTimeout(r,1));
       if(gl.getParameter(ext.GPU_DISJOINT_EXT))throw Error('Disjoint GPU timer');
       if(i>=6){samples.push(gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6);cpu.push(c);}gl.deleteQuery(q);
      }
      const state=d.getState(),proper=d.proper;
      const measure=f=>{const a=[];for(let i=0;i<25;i++){const t=performance.now();f();if(i>=5)a.push(performance.now()-t);}return a;};
      const overlay=measure(()=>portalStudio.live()),physics=measure(()=>d.audit.advanceSceneTime(1/60,{thrust:[0,0,0],roll:0}));
      return {samples,cpu,overlay,physics,params:state.params,properPairs:Array.from(proper.packed.pairs),segments:d.segments.length,resolution:state.render.resolution,glError:gl.getError()};
     },{scene});
     const row={case:test.name,shape,round,version,gpuFPS:1000/median(result.samples),...result};report.rows.push(row);console.log(JSON.stringify({case:row.case,shape,round,version,gpuFPS:row.gpuFPS,params:row.params,properPairs:row.properPairs}));save();
    }
   }
  }
  if(process.env.AUDIT_LIVE==='1')for(const [version,page] of Object.entries(pages)){
   await page.bringToFront();
   for(const paused of [true,false]){
    const live=await page.evaluate(async({scene,paused})=>{
     portalDebug.setScene(scene);portalDebug.setPaused(paused);window.auditLoop=true;if(window.auditPending){const cb=window.auditPending;window.auditPending=null;requestAnimationFrame(cb);}
     await new Promise(r=>setTimeout(r,1500));const before=portalDebug.getState(),t=performance.now();await new Promise(r=>setTimeout(r,4000));const elapsed=performance.now()-t,after=portalDebug.getState();window.auditLoop=false;
     await new Promise(r=>setTimeout(r,100));return {elapsed,frames:after.render.frameCount-before.render.frameCount,fps:1000*(after.render.frameCount-before.render.frameCount)/elapsed,hudFPS:after.render.fps,time:after.camera.coordinateTime,params:after.params,settings:after.settings};
    },{scene:saved,paused});report.live.push({version,paused,...live});console.log('LIVE',version,paused,live.fps,live.hudFPS);save();
   }
  }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
