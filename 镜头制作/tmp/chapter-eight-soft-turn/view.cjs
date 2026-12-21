const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
const [dir="try",spec="0:3",width='960',ss="1",input="external.json"]=process.argv.slice(2);
const data=JSON.parse(fs.readFileSync(input,'utf8').replace(/^\uFEFF/,''));
const [a,b]=spec.split(':').map(Number),ks=spec.includes(':')?Array.from({length:b-a},(_,j)=>a+j):spec.split(',').map(Number);
const w=+width,h=w*9/16,scale=+ss;fs.mkdirSync(dir,{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const page=await browser.newPage({viewport:{width:w*scale,height:h*scale}});
 page.on('pageerror',e=>console.log(e.message.slice(0,400)));
 page.setDefaultNavigationTimeout(120000);await page.goto(pathToFileURL(path.resolve(__dirname,'../../portal_realtime_v3_3.html')).href);
 await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 console.log(await page.evaluate(async({cfg,w,h})=>{
  const d=window.portalDebug;
  d.setPaused(true);d.setScene(cfg);d.setPaused(true);await d.prepareRenderer();d.setPaused(true);
  const out=document.createElement('canvas');out.width=w;out.height=h;
  const c=out.getContext('2d',{alpha:false});c.imageSmoothingQuality='high';
  window.pullShot=({camera,fov})=>{
    d.setSettings({fov});d.setCamera(camera);d.setPaused(true);d.renderOnce();
    const gl=d.gl;if(gl.getError()||gl.isContextLost())throw Error('GL error');
    c.drawImage(gl.canvas,0,0,w,h);
    return out.toDataURL().split(',')[1];
  };
  return [d.getState().render.renderer,d.gl.canvas.width,d.gl.canvas.height,d.getState().settings.lightSpeed,d.getState().mouths.map(m=>m.weylScale)];
 },{cfg:data.cfg,w,h}));
 const t0=Date.now();
 for(const k of ks){
   const p=path.join(dir,String(k).padStart(3,'0')+'.png');if(fs.existsSync(p))continue;
   const r=await page.evaluate(opt=>window.pullShot(opt),data.views[k]);
   fs.writeFileSync(p+'.partial',Buffer.from(r,'base64'));fs.renameSync(p+'.partial',p);
   if(k===ks[0]||k%40===0||k===ks.at(-1))console.log(k,Date.now()-t0);
 }
}finally{await browser.close()}
})().catch(e=>{console.log(e.stack.slice(0,900));process.exitCode=1});
