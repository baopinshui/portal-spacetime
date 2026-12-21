const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/degenerate-render-profile'),{channel:'msedge',headless:false,viewport:{width:1920,height:1080},args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--no-sandbox']});
 const report={rows:[]};
 try{
  const p=b.pages()[0];await p.goto(pathToFileURL(path.resolve('portal_realtime_v3_3.html')).href);
  await p.waitForFunction(()=>portalDebug?.getState().render.ready||portalDebug?.getState().render.stopped,null,{timeout:180000});
  const initial=await p.evaluate(()=>portalDebug.getState());assert(initial.render.ready);assert(/Vulkan/.test(initial.render.renderer));report.renderer=initial.render.renderer;
  await p.bringToFront();
  for(const [name,a,h] of [['finite',.3,.12],['zero-exterior',0,.12],['collapsed-throat',.3,0]]){
   await p.evaluate(({a,h})=>{portalDebug.setParams({a,h});portalDebug.setSettings({transferEnabled:false,dynamicScale:1});const e=document.getElementById('timeScale');e.value='0';e.dispatchEvent(new Event('change'));}, {a,h});
   await p.waitForTimeout(1000);
   const timing=await p.evaluate(()=>new Promise(resolve=>{const intervals=[];let first=null,last=null,startCount=0,lastCount=0;const step=t=>{const count=portalDebug.getState().render.frameCount;if(first===null){first=last=t;startCount=lastCount=count;}else if(count>lastCount){intervals.push(t-last);last=t;lastCount=count;}if(t-first<3000)requestAnimationFrame(step);else {const sorted=intervals.slice().sort((a,b)=>a-b);resolve({fps:1000*(count-startCount)/(t-first),p95FrameEquivalentFPS:1000/sorted[Math.floor(sorted.length*.95)],frames:count-startCount});}};requestAnimationFrame(step);}));
   const state=await p.evaluate(()=>({params:portalDebug.getState().params,render:portalDebug.getState().render,segments:portalDebug.segments.length,glError:portalDebug.gl.getError()}));
   assert.equal(state.glError,0);assert.deepEqual(state.render.resolution,[1920,1080]);assert.equal(state.params.a,a);assert.equal(state.params.h,h);assert(state.segments>0);
   await p.screenshot({path:`tests/artifacts/${name}-1080.png`});report.rows.push({name,...timing,...state});console.log(JSON.stringify({name,...timing,segments:state.segments}));
  }
 }finally{fs.writeFileSync('tests/artifacts/degenerate-render.json',JSON.stringify(report,null,2));await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
