const fs=require('fs'), path=require('path'), {spawn}=require('child_process'), {pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const w=__dirname,root=path.resolve(w,'../..'),official=path.join(root,'portal_realtime_v3_3.html');
const read=s=>JSON.parse(fs.readFileSync(s,'utf8')),delay=ms=>new Promise(r=>setTimeout(r,ms));
const baseScene=read(path.join(root,'tmp/chapter-five-orbit/delivery/audit.json')).landing.scene;
const scenes={};
for(const tag of ['fifth','fourth']){
 const snap=read(path.join(w,'check-'+tag+'.json'));scenes[tag]={params:baseScene.params,objects:baseScene.objects,
   mouths:snap.mouths,camera:snap.camera,settings:{...snap.settings,budget:512,transferEnabled:false,debug:0,dynamicScale:1}};
}
const moving=structuredClone(scenes.fifth);
moving.params={R:2,a:.3,h:2*.3/Math.PI};
moving.mouths[0].motion={keys:[{tau:0},{tau:2,a:[.013,0,0],omega:[0,.035,0]},{tau:4}]};
moving.camera.coordinateTime=2;moving.camera.properTime=2;moving.settings.rayMode=moving.settings.rayMix=0;
scenes.accelerating=moving;
const singular=structuredClone(scenes.fifth);singular.params={R:2,a:.3,h:.33};scenes.singular=singular;
const median=v=>v.slice().sort((a,b)=>a-b)[Math.floor(v.length/2)];
(async()=>{
 const profile=fs.mkdtempSync(path.join(w,'edge-')), edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
 const start=Date.now(),proc=spawn(edge,['--no-sandbox','--use-angle=vulkan','--enable-webgl-draft-extensions',
   '--disable-software-rasterizer','--no-first-run','--no-default-browser-check','--disable-extensions','--disable-background-timer-throttling',
   '--remote-debugging-port=0','--user-data-dir='+profile,'--window-size=1100,720',pathToFileURL(official).href],{stdio:'ignore'});
 let browser;
 try{
  const portFile=path.join(profile,'DevToolsActivePort');for(let i=0;i<200&&!fs.existsSync(portFile);i++)await delay(100);
  const port=fs.readFileSync(portFile,'utf8').split(/\r?\n/)[0];
  browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
  const ctx=browser.contexts()[0];let page=ctx.pages().find(p=>p.url().includes('portal_realtime_v3_3'))??ctx.pages()[0];
  async function ready(p){
   await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,{}, {polling:200,timeout:210000});
   const result=await p.evaluate(()=>{const d=portalDebug,g=d.gl,s=d.getState();window.requestAnimationFrame=()=>0;d.setPaused(true);
    return {renderer:s.render.renderer,ready:s.render.ready,reason:s.render.errors,hardwareTimer:!!g.getExtension('EXT_disjoint_timer_query_webgl2'),visibility:document.visibilityState};});
   if(!result.ready||!result.renderer.includes('Vulkan')||/SwiftShader/i.test(result.renderer))throw Error(JSON.stringify(result));
   return result;
  }
  const cold=await ready(page);console.log('Production cold open',Date.now()-start,cold);
  const pages={after:page,before:await ctx.newPage()};await pages.before.goto(pathToFileURL(path.join(w,'before.html')).href,{waitUntil:'commit'});await ready(pages.before);
  for(const p of Object.values(pages)){
   const cdp=await ctx.newCDPSession(p);await cdp.send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
   await p.evaluate(()=>document.body.classList.add('hideAll'));
  }
  const report={cold,headless:false,sandbox:false,cases:[],browser:browser.version(),pids:[]};
  const system=await browser.newBrowserCDPSession();report.pids=(await system.send('SystemInfo.getProcessInfo')).processInfo.map(({type,id})=>({type,id}));await system.detach();
  for(const [name,scene] of Object.entries(scenes)){
   for(const p of Object.values(pages)){await p.evaluate(async s=>{portalDebug.setScene(s);portalDebug.setPaused(true);await portalDebug.prepareRenderer();portalDebug.renderOnce();},scene);}
   for(const [index,build] of ['before','after','after','before','after','before','before','after'].entries()){
    const p=pages[build];await p.bringToFront();
    const result=await p.evaluate(async()=>{
     const d=portalDebug,g=d.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2');
     const state=d.getState(), resolution=[g.drawingBufferWidth,g.drawingBufferHeight];
     if(resolution[0]!==1920||resolution[1]!==1080||state.settings.transferEnabled||state.settings.debug||document.hidden)throw Error('Run state '+JSON.stringify(resolution));
     const wait=ms=>new Promise(r=>setTimeout(r,ms));
     const pixel=new Uint8Array(4),drain=()=>g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,pixel);
     for(let i=0;i<64;i++)d.renderOnce();drain();
     const elapsed=[],wall=[],wallPerFrame=[];
     for(let batch=0;batch<8;batch++){
      const queries=[],start=performance.now();
      for(let i=0;i<32;i++){
       const q=e?g.createQuery():null;if(q)g.beginQuery(e.TIME_ELAPSED_EXT,q);
       const ts=performance.now();d.renderOnce();if(q){g.endQuery(e.TIME_ELAPSED_EXT);queries.push(q);}
       if(!e){drain();wallPerFrame.push(performance.now()-ts);}
      }
      drain();wall.push((performance.now()-start)/32);
      if(e){for(const q of queries){
       while(!g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE))await wait(1);
       const t=g.getQueryParameter(q,g.QUERY_RESULT)/1e6;g.deleteQuery(q);
       if(!(t>0))throw Error('Invalid query '+t);elapsed.push(t);
      }if(g.getParameter(e.GPU_DISJOINT_EXT))throw Error('GPU clock disjoint');}
     }
     const drawn=d.getState().render.frameCount-state.render.frameCount;if(drawn!==320||g.getError()||g.isContextLost())throw Error('WebGL error or frames skipped '+drawn);return {elapsed,wall,wallPerFrame,resolution,drawn,params:state.params,program:state.render.properDrawStage};
    });
    console.log(name,index,build,'GPU',result.elapsed.length?median(result.elapsed).toFixed(3):'n/a','complete',median(result.wall).toFixed(3));
    report.cases.push({name,index,build,...result});fs.writeFileSync(path.join(w,'performance-full.json'),JSON.stringify(report));
   }
  }
 }finally{if(browser)await browser.close();proc.kill();}
})().catch(e=>{console.error(e);process.exitCode=1;});
