const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const [dir='stills',frames='0,20,32,45,50,60,77,100,450,490,520,624,650,784,970',w='800',scale='1']=process.argv.slice(2);
 const list=frames.includes(':')?Array.from({length:+frames.split(':')[1]-Number(frames.split(':')[0])},(_,i)=>i+Number(frames.split(':')[0])):frames.split(',').map(Number);
 const width=+w,ss=+scale;
 fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,700)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'vortex.html')).href);
 await p.waitForFunction(()=>!!window.vortexFilm||!!window.failure);
 for(const k of list){
  const file=path.join(dir,String(k).padStart(4,'0')+'.png');if(fs.existsSync(file))continue;
  const [s,gpu]=await p.evaluate(({k,width,ss})=>{
    if(window.failure)throw Error(window.failure);
    const exposure=(ss>1&&k>10&&k<91)?(k>30&&k<72?5:3):1;
    const sample=i=>k+((i+.5)/exposure-.5)*.34;
    const c=vortexFilm(sample(0),width*ss);
    const gl=c.getContext('webgl2'),gpu=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
    if(gl.getError())throw Error('GL');
    let out=c;
    if(ss>1){
      out=window.outputFrame||(window.outputFrame=document.createElement('canvas'));
      out.width=width;out.height=width*9/16;
      const ctx=out.getContext('2d',{alpha:false});
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      for(let j=0;j<exposure;j++){
         if(j)vortexFilm(sample(j),width*ss);
         ctx.globalAlpha=1/(j+1);ctx.drawImage(c,0,0,width,width*9/16);
      }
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