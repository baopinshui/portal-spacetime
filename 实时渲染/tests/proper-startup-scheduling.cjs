// Fixed-stage scheduling uses cheap kernels; proper-gpu and unified-renderer
// cover the real mathematical kernels separately.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),hardware=process.argv.includes('--hardware');
let html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
html=html.replace(/(<script id="([^"]+)" type="x-shader\/x-(vertex|fragment)">)[\s\S]*?(<\/script>)/g,(_,tag,id,type,end)=>{
 if(id==='vertexShader')return _;
 const source=type==='vertex'?(id==='mapFiniteVertexShader'?'out vec4 outColor,properOutK,properOutMeta,properOutSolid;void main(){gl_Position=vec4(0.,0.,0.,1.);gl_PointSize=1.;outColor=properOutK=properOutMeta=properOutSolid=vec4(0.);}':'void main(){gl_Position=vec4(2.,2.,2.,1.);}'):'out vec4 outColor;void main(){outColor=vec4(.2,.3,.4,1.);}';
 return tag+'#version 300 es\nprecision highp float;\n'+source+end;
}).replace('window.portalDebug={getState,','window.portalDebug={warmupForTest:properSubmitWarmup,getState,');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:hardware?['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:32,height:32}});
  await page.addInitScript(()=>{
   window.gpuHold=true;window.draws=0;window.links=0;const P=WebGL2RenderingContext.prototype,wait=P.clientWaitSync;
   P.clientWaitSync=function(...args){return gpuHold?this.TIMEOUT_EXPIRED:wait.apply(this,args);};
   for(const [name,counter] of [['drawArrays','draws'],['drawArraysInstanced','draws'],['linkProgram','links']]){const original=P[name];P[name]=function(...args){window[counter]++;return original.apply(this,args);};}
   const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});
  });
  await page.goto('about:blank');await page.setContent(html);
  await page.waitForFunction(()=>portalDebug.getState().render.properWarmup?.phase==='submitted',null,{polling:20});
  const first=await page.evaluate(()=>({draws,links,render:portalDebug.getState().render}));
  await page.waitForTimeout(250);assert.equal(await page.evaluate(()=>draws),first.draws);assert.equal(first.draws,1);assert.equal(first.links,9);assert(!first.render.ready);
  await page.evaluate(()=>gpuHold=false);await page.waitForFunction(()=>portalDebug.getState().render.ready,null,{polling:20});
  const report=await page.evaluate(async()=>{
   const d=portalDebug,g=d.gl;d.setPaused(true);const initial=structuredClone(d.getState().render);
   for(const c of [3,299792458,1]){d.setLightSpeed(c,false);d.renderOnce();}
   d.setParams({a:0,h:0});d.renderOnce();d.setParams({a:.3,h:.12});d.renderOnce();const switched=structuredClone(d.getState().render);
   g.enable(g.SCISSOR_TEST);g.scissor(2,3,5,7);g.enable(g.STENCIL_TEST);g.stencilMask(31);g.stencilFunc(g.EQUAL,3,127);g.stencilOp(g.KEEP,g.INCR,g.REPLACE);
   const names=['SCISSOR_BOX','STENCIL_WRITEMASK','STENCIL_FUNC','STENCIL_REF','STENCIL_VALUE_MASK','STENCIL_FAIL','STENCIL_PASS_DEPTH_FAIL','STENCIL_PASS_DEPTH_PASS','VIEWPORT'];
   const snapshot=()=>Object.fromEntries(names.map(n=>[n,ArrayBuffer.isView(g.getParameter(g[n]))?[...g.getParameter(g[n])]:g.getParameter(g[n])]));
   const before=snapshot();d.warmupForTest('finite');const after=snapshot();await d.prepareRenderer();return {initial,switched,before,after,links,error:g.getError()};
  });
  assert.equal(report.initial.properWarmupHistory.length,9);assert.equal(report.switched.properWarmupHistory.length,9);assert.equal(report.links,9);assert.equal(report.error,0);assert.deepEqual(report.after,report.before);
  await page.evaluate(()=>portalDebug.gl.getExtension('WEBGL_lose_context').loseContext());await page.waitForFunction(()=>portalDebug.getState().render.contextLost,null,{polling:20});
  const lost=await page.evaluate(()=>portalDebug.getState().render);assert(lost.stopped&&!lost.ready);await page.waitForTimeout(200);assert.equal(await page.evaluate(()=>links),9);
  fs.writeFileSync(path.join(__dirname,'artifacts','unified-scheduling'+(hardware?'-hardware':'')+'.json'),JSON.stringify({first,report,lost},null,2));
  console.log('PASS nine serial startup warmups / no switch compilation or warmup / GL state restoration / no context-loss retry');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
