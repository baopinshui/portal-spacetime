const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),out=process.argv[3]||'tests/artifacts/gpu-profile.json',width=+(process.argv[4]||960),height=Math.round(width*9/16);
const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)];
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const p=await b.newPage({viewport:{width,height}});await p.setViewportSize({width,height});
 await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 p.on('pageerror',e=>console.log('ERROR',e.message));
 if(process.env.PROFILE_NO_MARKERS){await p.goto('about:blank');await p.setContent(fs.readFileSync(file,'utf8').replaceAll('void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){','void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){return;'));}
 else if(process.env.PROFILE_PLAIN){await p.goto('about:blank');await p.setContent(fs.readFileSync(file,'utf8').replace(/(<script id="resolveFragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,a,s,b)=>a+s.replace('uniform bool uElasticEnabled;','const bool uElasticEnabled=false;')+b));}else await p.goto(pathToFileURL(file).href);
 await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const base=await p.evaluate(()=>{const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);return d.getState();});
 const report={file,width,height,renderer:base.render.renderer,settings:base.settings,rows:[]};console.log('READY',report.renderer,base.render.rendererPrepareMS);
 assert(/Vulkan/.test(report.renderer)&&!/SwiftShader/i.test(report.renderer));
 const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0}];
 const cases=[{name:'default',scene:base},{name:'inertial',scene:{...base,mouths:mouths.map(m=>({...m,velocity:[.2,0,0]})),objects:[],camera:{mode:'static',state:{chart:0,q:[7,.1,5]},forward:[0,0,-1],up:[0,1,0],coordinateTime:0,properTime:0}}},...['spin','acceleration'].map(name=>({name,scene:{...base,mouths:[mouths[0],{...mouths[1],motion:{keys:name==='spin'?[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}]:[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}]}}],objects:[],camera:{mode:'static',state:{chart:0,q:[7,.1,5]},forward:[0,0,-1],up:[0,1,0],coordinateTime:12,properTime:0}}}))];
 for(const test of cases)for(const mapped of [true,false]){
  if(process.env.PROFILE_CASE&&!test.name.includes(process.env.PROFILE_CASE))continue;
  if(process.env.PROFILE_MAPPED==='1'&&!mapped)continue;
  await p.evaluate(({scene,mapped})=>{portalDebug.setScene({...scene,settings:{...scene.settings,debug:0,dynamicScale:1,transferEnabled:mapped}});portalDebug.setPaused(true);},{scene:test.scene,mapped});
  const result=await p.evaluate(async({total,compare,mapped})=>{
   const d=portalDebug,g=d.gl,ext=g.getExtension('EXT_disjoint_timer_query_webgl2');if(!ext)throw Error('GPU timers unavailable');
   const draw=g.drawArrays.bind(g),queries=[],frames=[],cpu=[];let frame=0;
   if(!total)g.drawArrays=function(...args){const q=g.createQuery();g.beginQuery(ext.TIME_ELAPSED_EXT,q);draw(...args);g.endQuery(ext.TIME_ELAPSED_EXT);queries.push({q,frame,kind:args[0]===g.POINTS?'map':'fragment'});};
   try{for(frame=0;frame<15;frame++){const q=total?g.createQuery():null;if(total)g.beginQuery(ext.TIME_ELAPSED_EXT,q);const start=performance.now();d.renderOnce();cpu.push(performance.now()-start);if(total){g.endQuery(ext.TIME_ELAPSED_EXT);queries.push({q,frame,kind:'whole-frame'});}g.flush();const last=queries.at(-1).q;while(!g.getQueryParameter(last,g.QUERY_RESULT_AVAILABLE))await new Promise(r=>setTimeout(r,1));if(g.getParameter(ext.GPU_DISJOINT_EXT))throw Error('Disjoint GPU timer');}
    for(const x of queries){(frames[x.frame]??=[]).push({kind:x.kind,ms:g.getQueryParameter(x.q,g.QUERY_RESULT)/1e6});g.deleteQuery(x.q);}
   }finally{g.drawArrays=draw;}
   let comparison=null;if(compare&&mapped){const read=()=>{const p=new Uint8Array(g.drawingBufferWidth*g.drawingBufferHeight*4);d.renderOnce();g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,p);return p;},sampled=read();d.setSettings({transferEnabled:false});const full=read();d.setSettings({transferEnabled:true});let sum=0,changed=0,max=0;for(let j=0;j<full.length;j+=4){let delta=0;for(let c=0;c<3;c++)delta=Math.max(delta,Math.abs(full[j+c]-sampled[j+c]));sum+=delta;max=Math.max(max,delta);if(delta>20)changed++;}comparison={meanMaxChannelDelta:sum/(full.length/4),changedFraction:changed/(full.length/4),max};}
   const state=d.getState().render;return {frames:frames.slice(5),cpu:cpu.slice(5),resolution:state.resolution,transferResolution:state.transferResolution,error:g.getError(),comparison};
  },{total:!!process.env.PROFILE_TOTAL,compare:!!process.env.PROFILE_COMPARE,mapped});
  const stages=result.frames[0].map((x,i)=>({kind:x.kind,ms:median(result.frames.map(f=>f[i].ms))}));const row={name:test.name,mapped,gpuMS:median(result.frames.map(f=>f.reduce((s,x)=>s+x.ms,0))),cpuMS:median(result.cpu),stages,resolution:result.resolution,transferResolution:result.transferResolution,error:result.error};
  if(result.comparison)row.comparison=result.comparison;report.rows.push(row);console.log(JSON.stringify(row));fs.writeFileSync(out,JSON.stringify(report,null,2));
 }
 }finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
