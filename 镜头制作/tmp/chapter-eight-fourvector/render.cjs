// Reuse the preceding camera's exact room, contact maps and family of initial ray tangents.
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
  const [dir='full',spec='0:916',w='1920',scale='2']=process.argv.slice(2);
  const frames=JSON.parse(fs.readFileSync('samples.json','utf8'));
  const [a,b]=spec.split(':').map(Number);
  const list=spec.includes(':')?Array.from({length:b-a},(_,i)=>a+i):spec.split(',').map(Number);
  const width=+w,ss=+scale;
  fs.mkdirSync(dir,{recursive:true});
  const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,
    args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
  try {
    const page=await browser.newPage({viewport:{width:960,height:540}});
    page.on('pageerror',e=>console.error(e.message.slice(0,700)));
    await page.goto(pathToFileURL(path.resolve(__dirname,'../chapter-eight-spacelike/take.html')).href+'?render=1');
    await page.waitForFunction(()=>!!window.WeylRoom,{},{timeout:20000});
    const gpu=await page.evaluate(()=>{
      const gl=document.getElementById('room').getContext('webgl2');
      return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
    });
    if(!gpu.includes('Vulkan'))throw Error(gpu);
    console.log(gpu);
    const t0=Date.now();
    let count=0;
    for(const k of list) {
      const file=path.join(dir,String(k).padStart(3,'0')+'.png');
      if(fs.existsSync(file))continue;
      const data=await page.evaluate(({k,width,ss,samples})=>{
        let canvas,im;
        const n=samples.length;
        const sum=window.accum??=new Uint16Array(4*width*(width*9/16));
        for(let j=0;j<n;j++){
          canvas=WeylRoom.frame(k,width,{...samples[j],ss}).canvas;
          const gl=document.getElementById('room').getContext('webgl2');
          if(gl.getError()||gl.isContextLost())throw Error('WebGL readback at '+k);
          if(n===1)break;
          const ctx=canvas.getContext('2d');
          im=ctx.getImageData(0,0,canvas.width,canvas.height);
          const img=im.data;
          if(j===0)sum.set(img);
          else if(j===n-1){
            for(let i=0;i<sum.length;i++)img[i]=(sum[i]+img[i])/n;
            ctx.putImageData(im,0,0);
          } else {
            for(let i=0;i<sum.length;i++)sum[i]+=img[i];
          }
        }
        return canvas.toDataURL().split(',')[1];
      },{k,width,ss,samples:frames[k]});
      fs.writeFileSync(file+'.partial',Buffer.from(data,'base64'));
      fs.renameSync(file+'.partial',file);
      if(++count%40===0||count===list.length)console.log(k,Date.now()-t0);
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,1200));process.exitCode=1})
