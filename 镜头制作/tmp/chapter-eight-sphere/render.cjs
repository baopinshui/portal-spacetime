const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const [dir='stills',frames='0,10,20,31,38,43,50,58,64,77,90,104,125,145,165,183,200,212,230,288',w='800',scale='1']=process.argv.slice(2);
 const list=frames.includes(':')?Array.from({length:+frames.split(':')[1]-Number(frames.split(':')[0])},(_,i)=>i+Number(frames.split(':')[0])):frames.split(',').map(Number);
 const width=+w,ss=+scale;
 fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,700)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'sphere.html')).href);
 await p.waitForFunction(()=>!!window.sphereFilm||!!window.failure);
 for(const k of list){
  const file=path.join(dir,String(k).padStart(3,'0')+'.png');if(fs.existsSync(file))continue;
  const [s,gpu]=await p.evaluate(({k,width,ss})=>{
    if(window.failure)throw Error(window.failure);
    const c=sphereFilm(k,width*ss);
    const gl=c.getContext('webgl2'),gpu=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
    if(gl.getError())throw Error('GL');
    let out=c;
    if(ss>1){
      out=window.outputFrame||(window.outputFrame=document.createElement('canvas'));
      out.width=width;out.height=width*9/16;
      const ctx=out.getContext('2d',{alpha:false});
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      ctx.drawImage(c,0,0,width,width*9/16);
    }
    return [out.toDataURL().split(',')[1],gpu];
  },{k,width,ss});
  if(!gpu.includes('Vulkan'))throw Error(gpu);
  if(k===list[0])console.log(gpu);
  fs.writeFileSync(file,Buffer.from(s,'base64'));
  if(k%30===0)console.log(k);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,960));process.exitCode=1})