const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url'),{execFileSync}=require('child_process');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),tag=process.argv[3]||'current';
const saved=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8')),width=1920,height=1080;
const median=a=>a.slice().sort((a,b)=>a-b)[a.length>>1];
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const p=await b.newPage();await p.setViewportSize({width,height});p.on('pageerror',e=>console.log('PAGE ERROR',e.message));
 await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});});
 await p.goto(pathToFileURL(file).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const initial=await p.evaluate(()=>portalDebug.getState());assert(initial.render.ready,JSON.stringify(initial.render));assert(/Vulkan/.test(initial.render.renderer));console.log('READY',tag);
 const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0}];
 const cases=[{name:'saved',scene:saved},{name:'default',scene:initial},...['spin','acceleration'].map(name=>({name,scene:{...saved,params:{R:2,a:.3,h:2*.3/Math.PI},mouths:[mouths[0],{...mouths[1],motion:{keys:name==='spin'?[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}]:[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}]}}],objects:[],camera:{mode:'static',state:{chart:0,q:[7,.1,5]},forward:[0,0,-1],up:[0,1,0],coordinateTime:12,properTime:0}}}))];
 const report={file,tag,renderer:initial.render.renderer,width,height,rows:[]};
 for(const {name,scene} of cases){if(process.env.PERF_CASE&&!name.includes(process.env.PERF_CASE))continue;
  if(process.env.PERF_STEP)scene.settings.step=+process.env.PERF_STEP;
  const row=await p.evaluate(async({scene,warm,count})=>{const d=portalDebug;d.setScene(scene);d.setPaused(true);d.setSettings({transferEnabled:false,debug:0,dynamicScale:1});const g=d.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2'),pending=[],samples=[];let submitted=0,completed=0,start=0;const warmStart=performance.now();
   const submit=()=>{const q=g.createQuery();g.beginQuery(e.TIME_ELAPSED_EXT,q);d.renderOnce();g.endQuery(e.TIME_ELAPSED_EXT);pending.push(q);submitted++;};
   while(completed<warm+count){while(pending.length<4&&submitted<warm+count)submit();g.flush();while(!g.getQueryParameter(pending[0],g.QUERY_RESULT_AVAILABLE))await new Promise(r=>setTimeout(r,1));const q=pending.shift();if(completed===warm&&performance.now()-warmStart<2000)warm++;if(completed===warm)start=performance.now();if(completed>=warm)samples.push(g.getQueryParameter(q,g.QUERY_RESULT)/1e6);g.deleteQuery(q);completed++;}
   const elapsed=performance.now()-start;if(g.getParameter(e.GPU_DISJOINT_EXT))throw Error('Disjoint');d.renderOnce();const state=d.getState();return {samples,completedFPS:(count-1)*1000/elapsed,params:state.params,resolution:state.render.resolution,canvas:g.canvas.toDataURL(),glError:g.getError()};
  },{scene,warm:40,count:240});
  fs.writeFileSync(`tests/artifacts/realtime-${tag}-${name}.png`,Buffer.from(row.canvas.split(',')[1],'base64'));delete row.canvas;
  row.gpuFPS=1000/median(row.samples);row.name=name;row.gpu=execFileSync('nvidia-smi',['--query-gpu=clocks.sm,clocks.mem,pstate,power.draw,utilization.gpu','--format=csv,noheader'],{encoding:'utf8'}).trim();report.rows.push(row);fs.writeFileSync(`tests/artifacts/realtime-${tag}.json`,JSON.stringify(report,null,2));console.log(JSON.stringify({...row,samples:undefined}));
 }
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
