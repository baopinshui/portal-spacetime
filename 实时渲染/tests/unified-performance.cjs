const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});
 try{
  const results=[];
  for(const [version,file] of [['before','artifacts/unified-before/portal_realtime_v3_3.html'],['after','../portal_realtime_v3_3.html']]){
   const page=await browser.newPage({viewport:{width:480,height:270}});
   await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});});
   await page.goto(pathToFileURL(path.resolve(__dirname,file)).href);
   await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:180000,polling:100});
   const rows=await page.evaluate(async()=>{
    const d=portalDebug,g=d.gl;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);
    const rows=[];
    for(const transferEnabled of [false,true]){
     const pixel=new Uint8Array(4),sync=()=>g.readPixels(240,135,1,1,g.RGBA,g.UNSIGNED_BYTE,pixel);
     d.setSettings({transferEnabled});d.renderOnce();sync();const times=[];
     for(let i=0;i<8;i++){const start=performance.now();d.renderOnce();sync();times.push(performance.now()-start);}
     times.sort((a,b)=>a-b);rows.push({transferEnabled,medianMS:times[4],minMS:times[0],resolution:d.getState().render.resolution,renderer:d.getState().render.renderer,error:g.getError()});
    }
    return rows;
   });results.push({version,rows});console.log(version,JSON.stringify(rows));await page.close();
  }
  fs.writeFileSync(path.join(__dirname,'artifacts/unified-performance.json'),JSON.stringify(results,null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
