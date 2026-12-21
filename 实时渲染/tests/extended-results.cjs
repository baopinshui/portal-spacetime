const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.join(__dirname,'..'),folder=path.join(root,'examples/extended-results');
const names=process.argv.slice(2).length?process.argv.slice(2):['rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_roll','dust_si_roll','dust_rel_flip','dust_si_flip'];
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});const reports=[];
try{for(const name of names){
 const page=await browser.newPage({viewport:{width:160,height:120}});page.on('pageerror',e=>console.log('PAGE ERROR',name,e.message));page.on('crash',()=>console.log('CRASH',name));
 await page.addInitScript(()=>{window.links=0;const link=WebGL2RenderingContext.prototype.linkProgram;WebGL2RenderingContext.prototype.linkProgram=function(p){links++;return link.call(this,p);};const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});});
 await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href);await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:180000,polling:100});
 const before=await page.evaluate(()=>({links,state:portalDebug.getState().render}));assert(before.state.ready,JSON.stringify(before));
 const shots={rel_roll:'02_rel_roll_entry',si_soft_roll:'03_si_soft_roll_entry',si_hard_roll:'04_si_hard_roll_entry',rel_flip_edge_far:'08_rel_flip_edge_far_entry',dust_rel_roll:'05_dust_rel_roll_entry',dust_si_roll:'06_dust_si_roll_entry',dust_rel_flip:'10_dust_rel_flip_entry',dust_si_flip:'11_dust_si_flip_entry'};
 const files=[path.join(root,'elastic-view/newmetric-'+shots[name]+'/initial.scene.json'),...['.psolid.gz','.lod.gz','.bvh.gz'].map(s=>path.join(folder,name+s))].filter(fs.existsSync);await page.locator('#stateFile').setInputFiles(files);
 await page.waitForFunction(()=>document.getElementById('studioStatus').textContent.includes('场景已载入')||document.getElementById('studioStatus').textContent.includes('载入失败'),null,{timeout:240000,polling:100});
 const report=await page.evaluate(async()=>{
  const d=portalDebug;if(!d.elastic.dataset||document.getElementById('studioStatus').textContent.includes('载入失败'))throw Error(document.getElementById('studioStatus').textContent);d.setPaused(true);const m=d.elastic.dataset.meta,gl=d.gl,C=m.c,rows=[];
  const read=()=>{d.renderOnce();const out=new Uint8Array(160*120*4);gl.readPixels(0,0,160,120,gl.RGBA,gl.UNSIGNED_BYTE,out);return out;};
  const colors=m.matter==='dust'?[3,2]:[0,1,2];
  for(const seconds of [C===1?1.5:-1,6]){
   d.setCamera({...d.getState().camera,coordinateTime:seconds*C});document.getElementById(seconds!==6?'elasticEntryView':'elasticExitView').click();
   if(seconds===6){document.getElementById('elasticBodyView').click();}
   for(const color of colors){d.elastic.color=color;d.setSettings({transferEnabled:false});const a=read();
    const tree=d.elastic.dataset.timeTree;d.elastic.dataset.timeTree=null;const b=read();d.elastic.dataset.timeTree=tree;
    let total=0,bad=0;for(let i=0;i<a.length;i++){const e=Math.abs(a[i]-b[i]);total+=e;if(e>20)bad++;}
    rows.push({seconds,color,camera:d.getState().camera,instances:d.getState().render.elasticRaster?.instances,meanError:total/a.length,badFraction:bad/a.length,unique:new Set(a).size,glError:gl.getError(),links});
   }
  }
  // Test the specialized result geodesics against the ordinary shared program,
  // with the material intersection disabled on both sides of this comparison.
  const saved=d.elastic.dataset;const originalNodes=saved.timeNodes,originalTree=saved.timeTree;saved.timeNodes=0;saved.timeTree=null;
  const target=gl.createTexture();gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,target);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,3,3,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,target,0);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  const rays=[];for(const side of [0,1])for(const mix of [0,1]){
   const g=d.geometry,ev=g.worldEvent(side,2*C,[.2,.1,.9]);d.setCamera({mode:'free',state:{chart:0,q:ev.q},coordinateTime:ev.time,U:g.worldFour(side,[1,0,0,0],2*C),E:[[-1,0,0],[0,1,0],[0,0,-1]].map(v=>g.worldFour(side,[0,...v],2*C))});
   d.setSettings({debug:7,rayMix:mix,budget:1024,transferEnabled:false});
   const run=()=>{gl.bindFramebuffer(gl.FRAMEBUFFER,fb);d.renderOnce({rect:[0,0,3,3],size:[3,3],origin:[0,0]});const a=new Float32Array(4);gl.readPixels(1,1,1,1,gl.RGBA,gl.FLOAT,a);gl.bindFramebuffer(gl.FRAMEBUFFER,null);return [...a];};
   const specialized=run();d.elastic.dataset=null;const generic=run();d.elastic.dataset=saved;rays.push({side,mix,specialized,generic,error:Math.hypot(...specialized.map((x,i)=>x-generic[i])),glError:gl.getError()});
  }
  saved.timeNodes=originalNodes;saved.timeTree=originalTree;gl.deleteFramebuffer(fb);gl.deleteTexture(target);d.setSettings({debug:0,rayMix:0});d.setCamera({...d.getState().camera,coordinateTime:6*C,mode:'static'});document.getElementById('elasticBodyView').click();d.elastic.color=m.matter==='dust'?3:2;read();
  return {camera:d.getState().camera,asset:d.elastic.asset,vertices:m.vertices,surfaceN:m.surfaceN,defaultTransfer:false,stressDisabled:document.querySelector('#elasticColor [value="1"]').disabled,rows,rays,links,render:d.getState().render};
 });
 // Save only the canvas, independent of the collapsed control panel.
 const url=await page.evaluate(()=>{portalDebug.renderOnce();return portalDebug.gl.canvas.toDataURL();});fs.writeFileSync(path.join(__dirname,'artifacts',name+'-extended.png'),Buffer.from(url.split(',')[1],'base64'));
 reports.push(report);fs.writeFileSync(path.join(__dirname,'artifacts','extended-'+name+'.json'),JSON.stringify(report,null,2));
 for(const r of report.rows){assert.equal(r.glError,0);assert.equal(r.links,before.links);assert(r.unique>8);assert(r.meanError<3&&r.badFraction<.03,JSON.stringify(r));}
 for(const r of report.rays){assert.equal(r.glError,0);assert(r.error<.001,JSON.stringify(r));}
 assert.equal(report.links,before.links);assert.equal(report.stressDisabled,name.startsWith('dust'));console.log('PASS',name,JSON.stringify({rows:report.rows,rays:report.rays}));await page.close();
}}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
