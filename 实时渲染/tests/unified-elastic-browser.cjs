const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const vulkan=process.argv.includes('--vulkan');
 const browser=await chromium.launch({channel:'msedge',headless:true,args:vulkan?['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:32,height:32}});page.on('pageerror',e=>console.log('ERROR',e.message));
  await page.addInitScript(()=>{window.links=0;const link=WebGL2RenderingContext.prototype.linkProgram;WebGL2RenderingContext.prototype.linkProgram=function(p){links++;return link.call(this,p);};const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});});
  await page.goto(pathToFileURL(path.resolve(__dirname,'../portal_realtime_v3_3.html')).href);
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:180000,polling:100});
  const before=await page.evaluate(()=>({links,state:portalDebug.getState().render}));assert(before.state.ready,JSON.stringify(before));console.log('STARTUP',before.links);
  const folder=path.join(__dirname,'../examples/extended-results');
  await page.locator('#stateFile').setInputFiles([
   path.join(__dirname,'../elastic-view/newmetric-04_si_hard_roll_entry/initial.scene.json'),
   ...['si_hard_roll.psolid.gz','si_hard_roll.lod.gz'].map(p=>path.join(folder,p))
  ]);
  await page.waitForFunction(()=>!!portalDebug.elastic.dataset||document.getElementById('studioStatus').textContent.includes('载入失败'),null,{timeout:180000,polling:100});
  const report=await page.evaluate(async()=>{
   const d=portalDebug;if(!d.elastic.dataset)throw Error(document.getElementById('studioStatus').textContent);d.setPaused(true);d.elastic.section=false;d.elastic.opacity=1;await d.prepareRenderer();
   const gl=d.gl,rows=[];const read=()=>{d.renderOnce();const pixels=new Uint8Array(32*32*4);gl.readPixels(0,0,32,32,gl.RGBA,gl.UNSIGNED_BYTE,pixels);return pixels;};
   // Small physical boost avoids the optional raster cache, so this compares
   // the common transfer sampler/resolver against the complete elastic tracer.
   const old=d.getState().camera,beta=1e-5,v=[beta,0,0],U=PortalMotion.boost(old.U,v),E=old.E.map(e=>PortalMotion.boost(e,v));
   for(const seconds of [-6,0,6])for(const color of [0,2]){
    d.elastic.color=color;d.setCamera({...old,mode:'free',U,E,coordinateTime:seconds*299792458});
    d.setSettings({transferEnabled:false});const exact=read();d.setSettings({transferEnabled:true});const mapped=read();
    let error=0,max=0,changed=0;for(let i=0;i<exact.length;i++){const delta=Math.abs(exact[i]-mapped[i]);error+=delta;max=Math.max(max,delta);if(delta>8)changed++;}
    rows.push({seconds,color,meanError:error/exact.length,maxError:max,changedFraction:changed/exact.length,glError:gl.getError(),links});
   }
   // Compare the optional surface raster pipeline with the same exact camera.
   d.setCamera({...old,mode:'static',U:[1,0,0,0],E:old.E.map(e=>[0,...e.slice(1)]),coordinateTime:0});d.elastic.color=2;d.setSettings({transferEnabled:false});
   const tree=d.elastic.dataset.timeTree;d.elastic.dataset.timeTree=null;const full=read();d.elastic.dataset.timeTree=tree;
   const fast=read();let total=0,changed=0;for(let i=0;i<full.length;i++){const error=Math.abs(full[i]-fast[i]);total+=error;if(error>8)changed++;}
   const raster={meanError:total/full.length,changedFraction:changed/full.length,glError:gl.getError(),instances:d.getState().render.elasticRaster?.instances,uniqueValues:new Set(fast).size,links};
   return {rows,raster,links,render:d.getState().render,asset:d.elastic.asset,vertices:d.elastic.dataset.meta.vertices};
  });
  fs.writeFileSync(path.join(__dirname,'artifacts','unified-elastic'+(vulkan?'-vulkan':'')+'.json'),JSON.stringify(report,null,2));
  for(const r of report.rows){assert.equal(r.glError,0,JSON.stringify(r));assert.equal(r.links,before.links);assert(r.meanError<3&&r.changedFraction<.03,JSON.stringify(r));}
  assert(report.raster.instances>0&&report.raster.uniqueValues>8,JSON.stringify(report.raster));assert.equal(report.raster.glError,0);assert.equal(report.raster.links,before.links);assert(report.raster.meanError<3&&report.raster.changedFraction<.03,JSON.stringify(report.raster));
  console.log('PASS actual SI elastic dataset / shared transfer / material changes / no extra program links',JSON.stringify(report.rows));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
