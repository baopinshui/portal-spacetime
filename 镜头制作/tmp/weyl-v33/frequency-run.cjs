const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url'),req=n=>require(path.join(path.dirname(process.execPath),'../node_modules',n)),{chromium}=req('playwright'),sharp=req('sharp');
const here=__dirname,file=path.resolve('portal_realtime_v3_3_weyl.html');
const url=pathToFileURL(file).href+(process.argv[2]==='classic'?'?model=classic':'');
const folder=path.join(here,'edge-test-frequency');
(async()=>{
 const viewport={width:1920,height:1080};
 const ctx=await chromium.launchPersistentContext(folder,{channel:'msedge',headless:false,chromiumSandbox:false,ignoreDefaultArgs:true,viewport,args:['--use-angle=vulkan','--no-sandbox','--disable-extensions','--no-first-run','--no-default-browser-check','--remote-debugging-pipe','--user-data-dir='+folder,'--edge-skip-compat-layer-relaunch','--disable-software-rasterizer',url]});
 try{
  const p=ctx.pages().find(p=>p.url().startsWith('file:'))||ctx.pages()[0]; await p.bringToFront();
  p.on('pageerror',e=>console.error(e.stack));p.on('console',m=>{if(m.type()!=='warning')console.log(m.text().slice(0,420));});
  const ev=(...args)=>p.evaluate(...args);
  const wait=ms=>p.waitForTimeout(ms);
  const save=async(name,clean=false)=>{await wait(130);const buf=clean?Buffer.from(await ev(()=>{portalDebug.renderOnce();return portalDebug.gl.canvas.toDataURL('image/png').split(',')[1]}),'base64'):await p.screenshot();fs.writeFileSync(path.join(here,name+'.png'),buf);await sharp(buf).resize(1040).png().toFile(path.join(here,name+'-s.png'))};
  try{await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:process.argv[2]==='classic'?90000:9000})}catch{}
  const res=await ev(()=>{const d=window.portalDebug?.getState(),r=d?.render;return {url:location.href,ready:r?.ready,r:r?.renderer,stage:r?.stage,t:r?.rendererPrepareMS,info:document.querySelector('#startupLog').innerText.slice(0,600),pageErrors:undefined,err:r?.errors,w:d?.weyl}});
  console.log(res);if(p.pageErrors)console.log((await p.pageErrors()).map(e=>e.stack));if(!res.ready){await save('fail');throw Error('startup failed');}
  if(!res.r.includes('Vulkan'))throw Error('Vulkan unavailable');
  if(process.argv[2]==='classic'){await wait(450);console.log(await ev(()=>portalDebug.gl.getError()));return}
  await eval('(async()=>{'+fs.readFileSync(path.join(here,(process.argv[2]||'inspect')+'.js'),'utf8')+'})()');
 }finally{await ctx.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
