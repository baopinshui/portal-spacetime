const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const tag=process.argv[2]||'current',file=path.resolve(process.argv[3]||'portal_realtime_v3_3.html');
(async()=>{const browser=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const p=await browser.newPage();await p.setViewportSize({width:640,height:480});p.on('pageerror',e=>console.error(e));p.on('console',m=>console.log('PAGE',m.text()));
 await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await p.goto(pathToFileURL(file).href);console.log('LOADED');for(let i=0;i<300;i++){const state=await p.evaluate(()=>window.portalDebug?.getState().render);if(state?.ready||state?.stopped)break;if(i%10===0)console.log('PREPARING',JSON.stringify(state));await new Promise(r=>setTimeout(r,1000));}
 assert(await p.evaluate(()=>portalDebug.getState().render.ready),JSON.stringify(await p.evaluate(()=>portalDebug.getState().render)));console.log('READY');
 const folder=path.resolve('examples/elastic-results');await p.locator('#stateFile').setInputFiles(['hard_center.scene.json','hard_center.psolid.gz','hard_center.lod.gz','hard_center.bvh.gz'].map(f=>path.join(folder,f)));
 await p.waitForFunction(()=>!!portalDebug.elastic.dataset,null,{timeout:180000,polling:100});
 const reports=[];
 for(const seconds of [-4.5698,0,6])for(const raster of [true,false]){
  const result=await p.evaluate(({seconds,raster})=>{const d=portalDebug;d.setPaused(true);d.setCamera({...d.getState().camera,coordinateTime:seconds*299792458});document.getElementById('elasticBodyView').click();d.setSettings({transferEnabled:false});d.elastic.color=0;
   const tree=d.elastic.dataset.timeTree;if(!raster)d.elastic.dataset.timeTree=null;d.renderOnce();const png=d.gl.canvas.toDataURL('image/png');d.elastic.dataset.timeTree=tree;
   return {png,state:d.getState(),glError:d.gl.getError()};},{seconds,raster});
  fs.writeFileSync(`tests/artifacts/checker-${tag}-${seconds}-${raster?'raster':'full'}.png`,Buffer.from(result.png.split(',')[1],'base64'));delete result.png;reports.push({seconds,raster,...result});console.log(seconds,raster,result.glError);
 }
 fs.writeFileSync(`tests/artifacts/checker-${tag}.json`,JSON.stringify(reports,null,2));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
