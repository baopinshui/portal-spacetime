// Fresh isolated profile, normal headed Edge (window placed off screen), no
// watchdog bypass. Exercise the actual asynchronous preparation path cold.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),profile=path.join(root,'proper-portal/compile-headed-profile'),probe=path.join(root,'proper-portal/compile-headed-probe.html');
let html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
html=html.replace(/(<script id="inertialFragmentShader"[^>]*>)[\s\S]*?(<\/script>)/,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.,0.,0.,1.);}$2').replaceAll('stencil:true','stencil:false');
fs.writeFileSync(probe,html);
(async()=>{const context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:false,viewport:{width:1912,height:994},args:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer','--window-position=-20000,-20000']});try{
 const page=context.pages()[0],errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(probe).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:60000});
 console.log('START headed cold finite',new Date().toISOString());
 const result=await page.evaluate(async()=>{
  const d=portalDebug;d.setScene({params:{R:2,a:.3,h:.12},mouths:[{center:[-14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0},{center:[14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0,motion:{mode:'loop',keys:[{tau:0,omega:[0,.16,0]},{tau:40,omega:[0,.16,0]}]}}],objects:[]});
  let ticks=0,last=performance.now(),gap=0;const timer=setInterval(()=>{const now=performance.now();gap=Math.max(gap,now-last);last=now;ticks++;},100),start=performance.now();
  try{await d.prepareRenderer();d.setSettings({dynamicScale:.25,budget:64});d.renderOnce();const gl=d.gl,pixel=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);return {ms:performance.now()-start,ticks,gap,pixel:[...pixel],error:gl.getError(),render:d.getState().render};}finally{clearInterval(timer);}
 });
 fs.writeFileSync(path.join(root,'proper-portal/compile-headed-result.json'),JSON.stringify({...result,errors},null,2));assert(!result.render.contextLost&&!result.render.stopped);assert(result.error===0&&result.pixel[3]===255);assert(!errors.length,errors.join('\n'));assert(result.render.properCompileState.parallel);console.log('PASS headed Edge cold compile and first dynamic draw',result.ms,'ms; max heartbeat gap',result.gap,'ms');
}finally{await context.close();}})().catch(e=>{console.error(e);process.exit(1)});
