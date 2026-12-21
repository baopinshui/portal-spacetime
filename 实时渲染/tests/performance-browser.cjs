const fs=require('fs'),path=require('path'),os=require('os'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:process.env.PORTAL_HARDWARE?[]:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:192,height:108}}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>console.log(m.text()));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(path.resolve(process.argv.slice(2).find(x=>!x.startsWith('--'))||'portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:180000});
 const result=await page.evaluate(()=>{
  const d=portalDebug,gl=d.gl,s=d.getState();if(!s.render.ready)throw Error(JSON.stringify(s.render));d.setPaused(true);
  const measure=(f,n=10)=>{const values=[];for(let i=0;i<n+2;i++){const t=performance.now();f();if(i>=2)values.push(performance.now()-t);}values.sort((a,b)=>a-b);return {median:values[Math.floor(n/2)],mean:values.reduce((a,b)=>a+b)/n};};
  const c=document.createElement('canvas');c.width=1920;c.height=1080;const ctx=c.getContext('2d'),actual=PortalDiagram.marker(d.camera,d.geometry),state=PortalDiagram.state(null,0,actual,s.params);
  const diagram=measure(()=>{ctx.clearRect(0,0,c.width,c.height);PortalDiagram.draw(ctx,c.width,c.height,state,actual,0);},30);
  const pixel=new Uint8Array(4),sync=()=>gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);console.log('diagram',JSON.stringify(diagram));const rows=[];for(const [name,camera] of [['home',null],['overview',{state:{chart:0,q:[9,7,12]},forward:[-9,-7,-12]}],['loop',{state:{chart:0,q:[3,0,0]},forward:[-1,0,0],coordinateTime:13}],['throat',{state:{chart:1,pair:1,q:[0,0,0]},forward:[0,0,1]}]]){
   if(camera)d.setCamera({...camera,mode:'static',up:[0,1,0]});
   const draw=measure(()=>{d.renderOnce();sync();},3),live=measure(()=>{d.renderOnce();portalStudio.live();sync();},3);
   console.log(name,JSON.stringify({draw,live}));d.renderOnce();const pixels=new Uint8Array(192*108*4);gl.readPixels(0,0,192,108,gl.RGBA,gl.UNSIGNED_BYTE,pixels);rows.push({name,draw,live,pixels:Array.from(pixels)});
  }
  return {renderer:s.render.renderer,segments:d.segments.length,diagram,rows};
 });
 for(const row of result.rows){const filename=path.join(os.tmpdir(),'portal-perf-'+row.name+'.rgba'),pixels=Buffer.from(row.pixels);delete row.pixels;if(process.argv.includes('--baseline'))fs.writeFileSync(filename,pixels);else if(fs.existsSync(filename)){const before=fs.readFileSync(filename);let n=0,max=0;for(let i=0;i<pixels.length;i++){const delta=Math.abs(pixels[i]-before[i]);if(delta>3)n++;max=Math.max(max,delta);}row.imageDifference={channelsAbove3:n,max};if(n>pixels.length*.001)throw Error('Render changed: '+JSON.stringify(row));}}
 if(errors.length)throw Error(errors.join('\n'));console.log(JSON.stringify(result,null,2));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});


