const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=process.cwd();
async function capture(file,version,phase){
 const url=pathToFileURL(file).href,profile=path.join(__dirname,'profile-'+version+'-'+phase);
 const ctx=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:false,ignoreDefaultArgs:true,viewport:{width:720,height:480},args:['--remote-debugging-pipe','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--no-sandbox','--use-angle=vulkan','--disable-software-rasterizer',url]});
 try{
  const page=ctx.pages().find(p=>p.url()===url)||ctx.pages()[0];
  await page.waitForFunction(v=>v==='v4'?window.dynamicLab?.ready:window.portalDebug?.getState().render.ready,version,{timeout:180000});
  return await page.evaluate(v=>{
   const app=v==='v4'?dynamicLab:portalDebug,gl=app.gl;
   if(v==='v4'){app.state.paused=true;app.seek(0);app.focus(1);app.state.resolution=.5;app.render();}
   else {app.setPaused(true);app.reset();app.setPaused(true);app.renderOnce();}
   const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,raw=new Uint8Array(w*h*4),colors=[];
   gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,raw);
   for(let y=2;y<h;y+=7)for(let x=2;x<w;x+=7){let i=(y*w+x)*4;colors.push([raw[i],raw[i+1],raw[i+2]]);}
   return {w,h,colors,error:gl.getError(),gpu:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)};
  },version);
 }finally{await ctx.close();}
}
(async()=>{
 for(const [v,name] of [['v3','portal_realtime_v3_3.html'],['v4','portal_realtime_dynamic_v4.html']]){
  const oldPath=path.join(__dirname,name),newPath=path.join(root,name);
  const before=fs.readFileSync(oldPath,'utf8').replaceAll('\r\n','\n'),after=fs.readFileSync(newPath,'utf8').replaceAll('\r\n','\n');
  const def=/vec3 displayCurve\(vec3 x\)\{[^}]+\}/g;
  assert.equal(before.replace(def,'CURVE'),after.replace(def,'CURVE'));
  const implementations=after.match(def);assert(implementations.every(s=>s.includes('1.10')));
  const a=await capture(oldPath,v,'before'),b=await capture(newPath,v,'after');
  assert.equal(a.error,0);assert.equal(b.error,0);assert(/Vulkan/i.test(b.gpu));assert.equal(a.colors.length,b.colors.length);
  const range=c=>Math.max(...c)-Math.min(...c);
  const ratios=[];for(let i=0;i<a.colors.length;i++){const c=a.colors[i],n=b.colors[i];if(Math.min(...c)>12&&Math.max(...c)<241&&range(c)>25)ratios.push(range(n)/range(c));}
  ratios.sort((x,y)=>x-y);const median=ratios[Math.floor(ratios.length/2)];
  console.log(v,{shaderCopies:implementations.length,size:[b.w,b.h],gpu:b.gpu,measuredPixels:ratios.length,medianChromaRatio:median});assert(ratios.length>100&&median>1.06&&median<1.14);
 }
})().catch(e=>{console.error(e.message.slice(0,1400));process.exitCode=1;});
