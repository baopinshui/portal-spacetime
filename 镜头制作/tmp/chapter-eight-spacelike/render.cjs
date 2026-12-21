const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const [dir,frames,w='1920',scale='2',file='poses.json']=process.argv.slice(2);
 const poses=JSON.parse(fs.readFileSync(file,'utf8'));
 const list=frames.includes(':')?Array.from({length:+frames.split(':')[1]-Number(frames.split(':')[0])},(_,i)=>i+Number(frames.split(':')[0])):frames.split(',').map(Number);
 const width=+w,ss=+scale; fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,700)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'take.html')).href+'?render=1');
 await p.waitForFunction(()=>!!window.WeylRoom,{},{timeout:20000});
 const t0=Date.now();
 for(const k of list){
  const target=path.join(dir,String(k).padStart(3,'0')+'.png');if(fs.existsSync(target))continue;
  const [s,gpu]=await p.evaluate(({k,width,ss,params})=>{
     const f=WeylRoom.frame(k,width,{...params,ss});
     const gl=document.getElementById('room').getContext('webgl2');
     if(gl.getError())throw Error('GL');
     return [f.canvas.toDataURL().split(',')[1],gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)];
   },{k,width,ss,params:poses[k]});
   if(!gpu.includes('Vulkan'))throw Error(gpu);
   if(k===list[0])console.log(gpu);
   fs.writeFileSync(target,Buffer.from(s,'base64'));if(k%60===0)console.log(k,Date.now()-t0);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,960));process.exitCode=1})