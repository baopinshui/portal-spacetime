// Exercise context-loss reporting while a dynamic link is pending. This is
// deliberate WebGL context loss, not a GPU reset or a driver watchdog test.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),probe=path.join(root,'proper-portal/compile-loss-probe.html');
let html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
assert(!html.includes('properShaderWorker'),'Synchronous worker must not be shipped');
html=html.replace(/(<script id="(?:inertialFragmentShader|fragmentShader)"[^>]*>)[\s\S]*?(<\/script>)/g,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.,0.,0.,1.);}$2').replaceAll('stencil:true','stencil:false');
fs.writeFileSync(probe,html);
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']});try{
 const page=await browser.newPage({viewport:{width:360,height:240}});
 await page.addInitScript(()=>{window.Worker=function(){throw Error('Unexpected worker');};});
 await page.goto(pathToFileURL(probe).href);
 await page.waitForFunction(()=>window.portalDebug?.getState().render.ready);
 await page.evaluate(()=>{
  const d=portalDebug,gl=d.gl,ext=gl.getExtension('KHR_parallel_shader_compile');if(!ext)throw Error('Test requires parallel compilation');
  const get=gl.getProgramParameter.bind(gl);gl.getProgramParameter=(p,n)=>n===ext.COMPLETION_STATUS_KHR?false:get(p,n);
  d.setScene({params:{R:2,a:.3,h:.12},mouths:[{center:[-14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0},{center:[14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0,motion:{mode:'loop',keys:[{tau:0,omega:[0,.16,0]},{tau:40,omega:[0,.16,0]}]}}],objects:[]});
  d.renderOnce();if(!d.getState().render.properCompiling)throw Error('No pending link');
  gl.getExtension('WEBGL_lose_context').loseContext();
 });
 await page.waitForFunction(()=>portalDebug.getState().render.contextLost);
 const result=await page.evaluate(()=>({render:portalDebug.getState().render,noticeHidden:!document.getElementById('properCompileNotice')||document.getElementById('properCompileNotice').hidden}));
 assert(result.render.stopped&&!result.render.ready&&!result.render.properCompiling);
 const displayed=JSON.parse(result.render.errors.at(-1));
 assert(displayed.stopped&&!displayed.ready,'The displayed snapshot must describe the stopped state');
 assert.equal(result.render.properPendingCompiles.length,1,'Only one dynamic link may be outstanding');
 assert(result.render.properCompileState.lost&&result.render.properCompileState.phase==='await-completion');
 assert(result.noticeHidden);assert(Number.isFinite(result.render.properCompileState.elapsedMS));
 const scene=await page.evaluate(()=>portalDebug.getState());
 const rendered=await browser.newPage({viewport:{width:360,height:240}});
 await rendered.goto(pathToFileURL(probe).href);
 await rendered.waitForFunction(()=>window.portalDebug?.getState().render.ready);
 await rendered.evaluate(async scene=>{
  const d=portalDebug;d.setScene(scene);d.setSettings({transferEnabled:false});d.setPaused(true);
  await d.prepareRenderer();d.renderOnce();d.gl.getExtension('WEBGL_lose_context').loseContext();
 },scene);
 await rendered.waitForFunction(()=>portalDebug.getState().render.contextLost);
 result.afterLink=await rendered.evaluate(()=>portalDebug.getState().render);
 const afterLinkDisplayed=JSON.parse(result.afterLink.errors.at(-1));
 assert(result.afterLink.stopped&&!result.afterLink.ready&&!result.afterLink.properCompiling);
 assert(afterLinkDisplayed.stopped&&!afterLinkDisplayed.ready);
 assert.equal(result.afterLink.properCompileState.phase,'ready');
 assert(result.afterLink.properFirstFrame,'Record a submitted draw separately from link completion');
 fs.writeFileSync(path.join(root,'proper-portal/compile-loss-result.json'),JSON.stringify(result,null,2));
 console.log('PASS pending dynamic context loss stops rendering, hides preparation notice and preserves compilation phase');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
