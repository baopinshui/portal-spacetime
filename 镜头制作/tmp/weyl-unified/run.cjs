const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),req=n=>require(path.join(path.dirname(process.execPath),'../node_modules',n)),{chromium}=req('playwright'),sharp=req('sharp');
const f=process.argv[2]||'test',action=process.argv[3]||'qa';
const url=pathToFileURL(path.resolve(({diag:'tmp/weyl-unified/diag.html',test:'tmp/weyl-unified/test.html',base:'portal_realtime_v3_3.html',live:'portal_realtime_v3_3_weyl.html'})[f])).href+(process.argv[4]||'');
const folder=path.join(__dirname,'edge-'+(process.env.PROFILE||'test'));
(async()=>{
 const viewport={width:1920,height:1080};
 const start=Date.now();
 const ctx=await chromium.launchPersistentContext(folder,{channel:'msedge',headless:false,chromiumSandbox:false,ignoreDefaultArgs:true,viewport,args:['--use-angle=vulkan','--no-sandbox','--disable-extensions','--no-first-run','--no-default-browser-check','--remote-debugging-pipe','--user-data-dir='+folder,'--edge-skip-compat-layer-relaunch','--disable-software-rasterizer',url]});
 try{
  const p=ctx.pages().find(p=>p.url().startsWith('file:'))||ctx.pages()[0];await p.bringToFront();
  const ev=(...args)=>p.evaluate(...args),sleep=ms=>p.waitForTimeout(ms);
  const save=async(name,clean=false)=>{const buf=clean?Buffer.from(await ev(()=>{portalDebug.renderOnce();return portalDebug.gl.canvas.toDataURL('image/png').split(',')[1]}),'base64'):await p.screenshot();await sharp(buf).resize(960).png().toFile(path.join(__dirname,name+'.png'));};
  p.on('pageerror',e=>console.log('error',e.stack?.slice(0,900)));p.on('console',m=>{if(m.type()==='error')console.log('error',m.text().slice(0,600))});
  await p.waitForLoadState('domcontentloaded');
  try{await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped||!!document.querySelector('#startupLog')?.textContent.includes('ERROR:'),null,{polling:150,timeout:90000})}catch{}
  const res=await ev(()=>{const d=window.portalDebug?.getState(),r=d?.render;return {ready:r?.ready,r:r?.renderer,stage:r?.stage,t:r?.rendererPrepareMS,size:r?.resolution,info:document.querySelector('#startupLog')?.innerText.slice(0,1400),err:JSON.stringify(r?.errors)?.slice(0,800),stages:r?.rendererPrograms}});
  console.log('startup',Date.now()-start,res);if(p.pageErrors)console.log((await p.pageErrors()).map(e=>e.stack?.slice(0,900)).slice(-4));if(!res.ready||!res.r.includes('Vulkan'))throw Error('Vulkan startup failed');
  await eval('(async()=>{'+fs.readFileSync(path.join(__dirname,action+'.js'),'utf8')+'})()');
 }finally{await ctx.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
