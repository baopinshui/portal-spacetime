// Visible, stock Edge/Vulkan, explicitly authorized no-sandbox configuration.
// CPU/RAF cadence and asynchronous GPU queries; these are not display-present timestamps.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const tag=process.argv[2]||'current',file=path.resolve(process.env.HTML||'portal_realtime_v3_3.html');
const out=`tests/artifacts/thickness-pacing-${tag}.json`,copy=path.resolve(`tests/artifacts/thickness-pacing-${tag}.html`);
let html=fs.readFileSync(file,'utf8');if(process.env.QUEUE)html=html.replace('properFrameQueue.length<2','properFrameQueue.length<'+Number(process.env.QUEUE));
const timedPacing=html.includes('let properFrameTimer');
if(timedPacing)html=html.replace('const milliseconds=gl.getQueryParameter(frame.query,gl.QUERY_RESULT)/1e6;',`const milliseconds=gl.getQueryParameter(frame.query,gl.QUERY_RESULT)/1e6;if(window.frameProbe?.active)window.frameProbe.gpu.push(milliseconds);`);
html=html.replace('function draw(view=null,explicit=false){',`function draw(view=null,explicit=false){
 const probe=window.frameProbe;
 if(!probe?.active)return drawMeasured(view,explicit);
 const cpu=performance.now(),ext=probe.ext||(probe.ext=gl.getExtension('EXT_disjoint_timer_query_webgl2'));
 const query=${timedPacing?'null':'gl.createQuery()'};if(query)gl.beginQuery(ext.TIME_ELAPSED_EXT,query);
 const before=frameCount;drawMeasured(view,explicit);if(query)gl.endQuery(ext.TIME_ELAPSED_EXT);
 if(frameCount!==before){const s={query,time:camera.coordinateTime,at:performance.now(),cpu:performance.now()-cpu};if(query)probe.pending.push(s);else probe.draws.push(s);}else if(query)gl.deleteQuery(query);
 while(probe.pending.length&&gl.getQueryParameter(probe.pending[0].query,gl.QUERY_RESULT_AVAILABLE)){
  const s=probe.pending.shift();s.gpu=gl.getQueryParameter(s.query,gl.QUERY_RESULT)/1e6;gl.deleteQuery(s.query);delete s.query;probe.draws.push(s);
 }
}
function drawMeasured(view=null,explicit=false){`);
fs.writeFileSync(copy,html);
const stats=a=>{const s=a.slice().sort((a,b)=>a-b),q=p=>s[Math.min(s.length-1,Math.floor(s.length*p))];return {n:a.length,mean:a.reduce((a,b)=>a+b,0)/a.length,p50:q(.5),p95:q(.95),p99:q(.99),max:s.at(-1)};};
const report={file,tag,viewport:[1920,1080],backend:'Vulkan',sandbox:false,headless:false,rows:[]};
const save=()=>fs.writeFileSync(out,JSON.stringify(report,null,2));
(async()=>{
 const profile=path.resolve('tests/artifacts/thickness-pacing-profile');
 const b=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:false,chromiumSandbox:true,ignoreDefaultArgs:true,viewport:{width:1920,height:1080},args:['--use-angle=vulkan','--no-sandbox','--disable-extensions','--remote-debugging-pipe','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check',pathToFileURL(copy).href]});
 try{
  const p=b.pages()[0];await p.bringToFront();p.on('pageerror',e=>console.log('PAGE',e.message));
  await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:200});
  const initial=await p.evaluate(()=>{portalDebug.setPaused(true);return portalDebug.getState();});assert(initial.render.ready,JSON.stringify(initial.render));assert(/Vulkan/.test(initial.render.renderer));report.renderer=initial.render.renderer;
  const dual=structuredClone(initial),period=2*Math.PI/.16;
  dual.camera.coordinateTime=0;dual.camera.properTime=0;
  for(let i=0;i<2;i++){const omega=i?[0,0,.16]:[0,.16,0];dual.mouths[i].motion={mode:'loop',keys:[{tau:0,omega},{tau:period,omega}]};}
  dual.params.h=dual.params.a*2/Math.PI;
  if(process.env.MODE!=='sweep'){
   await p.evaluate(s=>{portalDebug.setScene(s);portalDebug.setSettings({transferEnabled:false,dynamicScale:1});portalDebug.setPaused(false);},dual);await p.waitForTimeout(2500);
   const cdp=await b.newCDPSession(p);await cdp.send('Profiler.enable');await cdp.send('Profiler.setSamplingInterval',{interval:1000});await cdp.send('Profiler.start');
   const sample=await p.evaluate(async seconds=>{
    const d=portalDebug,probe=window.frameProbe={active:true,draws:[],pending:[],gpu:[]},raf=[],cpu=[];let last=0,active=true;
    const cb=t=>{if(last)raf.push([t,t-last,d.camera.coordinateTime]);last=t;if(active)requestAnimationFrame(cb);};requestAnimationFrame(cb);
    const observer=new PerformanceObserver(list=>cpu.push(...list.getEntries().map(e=>({start:e.startTime,duration:e.duration}))));observer.observe({entryTypes:['longtask']});
    const start=performance.now(),first=d.getState().render.frameCount;await new Promise(r=>setTimeout(r,seconds*1000));
    active=false;probe.active=false;observer.disconnect();const state=d.getState();d.setPaused(true);
    return {elapsed:performance.now()-start,frames:state.render.frameCount-first,raf,draws:probe.draws,gpuSamples:probe.gpu,longTasks:cpu,state,glError:d.gl.getError(),disjoint:d.gl.getParameter(probe.ext.GPU_DISJOINT_EXT)};
   },+(process.env.SECONDS||42));
   const {profile:cpu}=await cdp.send('Profiler.stop');fs.writeFileSync(`tests/artifacts/thickness-pacing-${tag}.cpuprofile`,JSON.stringify(cpu));await cdp.detach();
   sample.fps=sample.frames*1000/sample.elapsed;sample.cadence=stats(sample.raf.map(r=>r[1]));sample.submissionCadence=stats(sample.draws.slice(1).map((r,i)=>1000*(r.time-sample.draws[i].time)));sample.gpu=stats(sample.gpuSamples.length?sample.gpuSamples:sample.draws.map(r=>r.gpu));sample.cpu=stats(sample.draws.map(r=>r.cpu));report.live=sample;
   console.log('LIVE',JSON.stringify({fps:sample.fps,cadence:sample.cadence,submissionCadence:sample.submissionCadence,gpu:sample.gpu,cpu:sample.cpu,glError:sample.glError,longTasks:sample.longTasks}));save();
  }
  if(process.env.MODE!=='live'){
   // Stop ordinary RAF, preserving the browser's presentation path for explicit samples.
   await p.evaluate(()=>{window.requestAnimationFrame=()=>0;});await p.waitForTimeout(100);
   const cases=[];
   for(const motion of ['inertial','dual'])for(const h of [.19,.06,.021,.019,.006,.002]){
    const scene=structuredClone(motion==='dual'?dual:initial);scene.camera.coordinateTime=12;scene.params.h=h;scene.params.a=motion==='dual'?h*Math.PI/2:.3;
    cases.push({name:motion+'-'+h,scene});
   }
   if(process.env.PHASES==='1')for(const t of [0,5,10,15,20,25,30,35]){const scene=structuredClone(dual);scene.camera.coordinateTime=t;cases.push({name:'phase-'+t,scene});}
   for(const {name,scene} of cases){
    if(process.env.CASE&&!name.includes(process.env.CASE))continue;
    const row=await p.evaluate(async({scene,count})=>{
     const d=portalDebug;d.setScene(scene);d.setPaused(true);d.setSettings({transferEnabled:false,debug:0,dynamicScale:1});
     const g=d.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2'),pending=[],times=[];let submitted=0,complete=0,start=0,warm=30;const warmStart=performance.now();
     while(complete<warm+count){while(pending.length<3&&submitted<warm+count){const q=g.createQuery();g.beginQuery(e.TIME_ELAPSED_EXT,q);d.renderOnce();g.endQuery(e.TIME_ELAPSED_EXT);pending.push(q);submitted++;}g.flush();
      while(!g.getQueryParameter(pending[0],g.QUERY_RESULT_AVAILABLE))await new Promise(r=>setTimeout(r,1));const q=pending.shift();if(complete===warm&&performance.now()-warmStart<2000)warm++;if(complete===warm)start=performance.now();if(complete>=warm)times.push(g.getQueryParameter(q,g.QUERY_RESULT)/1e6);g.deleteQuery(q);complete++;
     }
     return {times,fps:(count-1)*1000/(performance.now()-start),params:d.getState().params,glError:g.getError(),disjoint:g.getParameter(e.GPU_DISJOINT_EXT)};
    },{scene,count:100});row.name=name;row.gpu=stats(row.times);row.gpuFPS=1000/row.gpu.p50;report.rows.push(row);console.log(JSON.stringify({...row,times:undefined}));save();
   }
  }
  const snapshot=structuredClone(dual);snapshot.camera.coordinateTime=12;
  await p.evaluate(s=>{portalDebug.setScene(s);portalDebug.setPaused(true);portalDebug.renderOnce();},snapshot);
  await p.waitForTimeout(100);await p.screenshot({path:`tests/artifacts/thickness-pacing-${tag}.png`});
 }finally{save();await b.close();}
})().catch(e=>{console.error(e);save();process.exitCode=1;});
