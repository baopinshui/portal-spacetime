// Real window, normal browser presentation, and a fresh browser process.
// Keep this separate from GPU-only/offscreen throughput measurements.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const tag=process.argv[2]||'current',file=path.resolve(process.env.HTML||'portal_realtime_v3_3.html');
const profile=path.resolve(process.env.PROFILE||'tests/artifacts/desktop-vulkan-profile');
const viewport={width:+(process.env.WIDTH||1912),height:+(process.env.HEIGHT||994)};
const report={file,tag,headless:process.env.HEADLESS==='1',viewport,runs:[]};
const save=()=>fs.writeFileSync(`tests/artifacts/vulkan-desktop-${tag}.json`,JSON.stringify(report,null,2));
(async()=>{
 const stock=process.env.STOCK!=='0';report.stock=stock;
 const args=['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--enable-logging','--v=0',...JSON.parse(process.env.EXTRA_ARGS||'[]')];
 const direct=process.env.DIRECT!=='0';report.direct=direct;report.args=args.slice();
 if(stock)args.push('--remote-debugging-pipe','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check',direct?pathToFileURL(file).href:'about:blank');
 const b=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:report.headless,chromiumSandbox:stock,ignoreDefaultArgs:stock,viewport,args});
 try{
  const p=b.pages().find(p=>p.url()===pathToFileURL(file).href)||b.pages()[0]||await b.newPage();await p.bringToFront();p.on('console',m=>{if(m.type()==='error')console.log('console:',m.text());});p.on('pageerror',e=>console.log('pageerror:',e.message));
  for(let attempt=0;attempt<+(process.env.ATTEMPTS||2);attempt++){
   const run={attempt,states:[],samples:[]};report.runs.push(run);
   if(attempt)await p.reload();else if(!direct)await p.goto(pathToFileURL(file).href);
   let previous='',s;
   for(let i=0;i<180;i++){
    s=await p.evaluate(()=>window.portalDebug?.getState());
    const state=s?.render,key=JSON.stringify([state?.stage,state?.properCompileState?.kind,state?.properWarmup?.kind,state?.properWarmup?.phase]);
    if(key!==previous){run.states.push(state);console.log(attempt,key);save();previous=key;}
    if(state?.ready||state?.stopped)break;
    await p.waitForTimeout(1000);
   }
   run.initial=s;
   const infoSession=await b.browser().newBrowserCDPSession();run.gpuInfo=await infoSession.send('SystemInfo.getInfo');await infoSession.detach();
   save();if(!s?.render.ready)continue;
   assert(/Vulkan/.test(s.render.renderer));
   if(process.env.STARTUP_ONLY==='1')continue;
   for(const paused of [false,true]){
    await p.evaluate(paused=>portalDebug.setPaused(paused),paused);await p.waitForTimeout(2000);
    const sample=await p.evaluate(async paused=>{
     const d=portalDebug,start=performance.now(),a=d.getState(),intervals=[];let last=0,measuring=true;
     const raf=t=>{if(last)intervals.push(t-last);last=t;if(measuring)requestAnimationFrame(raf);};requestAnimationFrame(raf);
     await new Promise(r=>setTimeout(r,5000));measuring=false;const z=d.getState(),elapsed=performance.now()-start;intervals.sort((a,b)=>a-b);
     return {paused,animationFPS:(z.render.frameCount-a.render.frameCount)*1000/elapsed,hudFPS:z.render.fps,rafFPS:intervals.length*1000/elapsed,medianFrameInterval:intervals[Math.floor(intervals.length/2)],state:z,glError:d.gl.getError()};
    },paused);
    run.samples.push(sample);console.log({attempt,paused,animationFPS:sample.animationFPS,hudFPS:sample.hudFPS});save();
   }
   if(process.env.CPU_PROFILE==='1'){
    await p.evaluate(()=>portalDebug.setPaused(false));const cdp=await b.newCDPSession(p);await cdp.send('Profiler.enable');await cdp.send('Profiler.start');await p.waitForTimeout(5000);const {profile:cpu}=await cdp.send('Profiler.stop');fs.writeFileSync(`tests/artifacts/desktop-${tag}-${attempt}.cpuprofile`,JSON.stringify(cpu));await cdp.detach();
   }
  }
 }finally{save();await b.close();}
})().catch(e=>{console.error(e);save();process.exitCode=1;});
