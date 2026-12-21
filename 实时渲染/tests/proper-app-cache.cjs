const fs=require('fs'),path=require('path'),assert=require('assert'),{chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),profile=path.join(root,'proper-portal/cache-test-profile'),probe=path.join(root,'proper-portal/cache-app-probe.html');
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8').replace(/(<script id="inertialFragmentShader"[^>]*>)[\s\S]*?(<\/script>)/,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.,0.,0.,1.);}$2').replaceAll('stencil:true','stencil:false');
fs.writeFileSync(probe,html);
async function phase(context,name){
 const page=context.pages()[0]||await context.newPage();await page.setViewportSize({width:3,height:3});await page.goto(require('url').pathToFileURL(probe).href);
 await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
 const rows=[];
 for(const kind of ['finite','thin']){
  console.log('START',name,kind,new Date().toISOString());
  const result=await page.evaluate(async kind=>{
   const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);
   d.setScene({params:{R:2,a:kind==='thin'?0:.3,h:kind==='thin'?0:.12},mouths:[{center:[-14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0},{center:[14,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0,motion:{mode:'loop',keys:[{tau:0,omega:[0,.16,0]},{tau:40,omega:[0,.16,0]}]}}],objects:[]});
   let ticks=0,last=performance.now(),gap=0;const timer=setInterval(()=>{const now=performance.now();gap=Math.max(gap,now-last);last=now;ticks++;},100),start=performance.now();
   try{await d.prepareRenderer();const r=d.getState().render;return {kind,ms:performance.now()-start,linkMS:r[kind+'LinkMS'],compileState:r.properCompileState,ticks,gap};}finally{clearInterval(timer);}
  },kind);rows.push(result);console.log('DONE',name,result);
 }
 return {name,rows};
}
(async()=>{const report=[],options={channel:'msedge',headless:true,viewport:{width:3,height:3},args:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']};let context;try{
 context=await chromium.launchPersistentContext(profile,options);report.push(await phase(context,'first-open'));report.push(await phase(context,'reload'));await context.close();
 context=await chromium.launchPersistentContext(profile,options);report.push(await phase(context,'browser-restart'));
 fs.writeFileSync(path.join(root,'proper-portal/app-cache-results.json'),JSON.stringify(report,null,2));for(const phase of report.slice(1))for(const row of phase.rows)assert(row.ms<5000,JSON.stringify(row));console.log('PASS actual app reload and browser-restart shader cache with default browser cache settings');
 }finally{await context?.close();}})().catch(e=>{console.error(e);process.exit(1)});
