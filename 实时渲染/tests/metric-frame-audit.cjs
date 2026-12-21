// Diagnostic ablations are confined to a generated copy under tests/artifacts.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const saved=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
const source='tests/artifacts/scene7-before/portal_realtime_v3_3.html',output='tests/artifacts/metric-frame-audit.json';
let html=fs.readFileSync(source,'utf8');
const rep=(a,b)=>{assert(html.includes(a),a);html=html.replace(a,()=>b);};
rep('if(!view&&!explicit&&!properPollFirstFrame())return;','if(!window.auditSkipFence&&!view&&!explicit&&!properPollFirstFrame())return;');
rep('draw();if(studio)studio.live();','draw();if(studio&&!window.auditSkipOverlay)studio.live();');
rep('window.portalDebug={getState','window.portalDebug={audit:{getFrameCount:()=>frameCount},getState');
const copy=path.resolve('tests/artifacts/metric-frame-audit.html');fs.writeFileSync(copy,html);
(async()=>{
 const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});
 try{
  const p=await b.newPage();await p.setViewportSize({width:1912,height:994});
  await p.addInitScript(()=>{
   const raf=requestAnimationFrame.bind(window);window.auditLoop=false;window.auditReady=false;window.auditRecords=[];
   window.requestAnimationFrame=cb=>raf(t=>{
    if(!window.auditReady||window.auditLoop){
     const track=window.auditReady&&cb.name==='tick',count=track?portalDebug.audit.getFrameCount():0,start=performance.now();cb(t);
     if(track)window.auditRecords.push({t,cpu:performance.now()-start,submitted:portalDebug.audit.getFrameCount()-count});
    }else window.auditPending=cb;
   });
  });
  await p.goto(pathToFileURL(copy).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:300000,polling:100});
  const renderer=await p.evaluate(()=>{
   window.auditReady=true;window.auditGPU=[];const g=portalDebug.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2'),draw=g.drawArrays.bind(g);
   g.drawArrays=function(...args){if(!window.auditRecording)return draw(...args);const q=g.createQuery();g.beginQuery(e.TIME_ELAPSED_EXT,q);draw(...args);g.endQuery(e.TIME_ELAPSED_EXT);window.auditGPU.push(q);};
   return portalDebug.getState().render.renderer;
  });console.log('READY',renderer);
  const report={renderer,source,resolution:[1912,994],rows:[]};
  for(const [name,skipFence,skipOverlay] of [['baseline',false,false],['no-overlay',false,true],['no-fence',true,false],['neither',true,true],['baseline-repeat',false,false]]){
   const r=await p.evaluate(async({saved,skipFence,skipOverlay})=>{
    const d=portalDebug;d.setScene(saved);d.setPaused(true);window.auditSkipFence=skipFence;window.auditSkipOverlay=skipOverlay;window.auditLoop=true;
    if(window.auditPending){const cb=window.auditPending;window.auditPending=null;requestAnimationFrame(cb);}
    await new Promise(r=>setTimeout(r,1500));window.auditRecords=[];window.auditGPU=[];window.auditRecording=true;
    const start=performance.now(),count=d.audit.getFrameCount();await new Promise(r=>setTimeout(r,5000));const elapsed=performance.now()-start,frames=d.audit.getFrameCount()-count,records=window.auditRecords.slice(),hud=d.getState().render.fps;
    window.auditRecording=false;const g=d.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2'),queries=window.auditGPU.slice(),complete=queries.filter(q=>g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE)),gpu=complete.map(q=>g.getQueryParameter(q,g.QUERY_RESULT)/1e6);if(g.getParameter(e.GPU_DISJOINT_EXT))throw Error('Disjoint');
    window.auditLoop=false;await new Promise(r=>setTimeout(r,150));for(const q of queries)g.deleteQuery(q);
    const gaps=records.slice(1).map((r,i)=>r.t-records[i].t),cpu=records.map(r=>r.cpu),median=a=>a.slice().sort((a,b)=>a-b)[a.length>>1];
    return {frames,elapsed,fps:frames*1000/elapsed,completedFrames:complete.length,pendingFrames:queries.length-complete.length,completedFPS:complete.length*1000/elapsed,gpuFPS:1000/median(gpu),hudFPS:hud,ticks:records.length,skipped:records.filter(r=>!r.submitted).length,callbackFPS:1000/median(gaps),cpuMedian:median(cpu),cpuMax:Math.max(...cpu),records};
   },{saved,skipFence,skipOverlay});report.rows.push({name,skipFence,skipOverlay,...r});fs.writeFileSync(output,JSON.stringify(report,null,2));console.log(JSON.stringify({name,...r,records:undefined}));
  }
 }finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
