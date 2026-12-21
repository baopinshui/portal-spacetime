const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const [dir='ref',frames='0',w='864',scale='1',motion='1']=process.argv.slice(2);
 const list=frames.includes(':')?Array.from({length:+frames.split(':')[1]-Number(frames.split(':')[0])},(_,i)=>i+Number(frames.split(':')[0])):frames.split(',').map(Number);
 const width=+w,ss=+scale; fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,700)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'take.html')).href+'?render=1');
 await p.waitForFunction(()=>!!window.WeylRoom,{},{timeout:20000});
 if(dir==='ref'){
   const data=await p.evaluate(()=>window.chairGeometry);
   fs.writeFileSync('geometry.json',JSON.stringify(data));console.log(data.radius,data.half,data.pivot);
 }
 const poses=dir==='ref'?null:JSON.parse(fs.readFileSync('flight.json','utf8'));
 for(const k of list){
  const file=path.join(dir,String(k).padStart(3,'0')+'.png');if(fs.existsSync(file))continue;
  let samples=poses?poses[k]:[{}];
  if(motion==='1') samples=[samples[(samples.length-1)/2]];
  const [s,gpu]=await p.evaluate(({k,width,ss,samples})=>{
     const a=199.7*Math.PI/180,b=.24392280301657746,c=.14358984364119254,z=-.024268206730219486;
     const {cos,sin}=Math;
     const r=[sin(b),-cos(b),0],u=[-sin(c)*cos(b),-sin(c)*sin(b),cos(c)],f=[cos(c)*cos(b),cos(c)*sin(b),sin(c)];
     const basis=[...r.map((x,j)=>x*cos(z)+u[j]*sin(z)),...u.map((x,j)=>x*cos(z)-r[j]*sin(z)),...f];
     const out=window.outputFrame||(window.outputFrame=document.createElement('canvas'));
     out.width=width;out.height=width*9/16;const ctx=out.getContext('2d',{alpha:false});
     for(let j=0;j<samples.length;j++){
       const opts={time:77.06,c:299792458,shift:false,clockShift:false,ss,spacelike:false,hfov:123,eye:[7.03*cos(a),7.03*sin(a),2.52],basis,...samples[j]};
       const f=WeylRoom.frame(k,width,opts);
       ctx.globalAlpha=1/(j+1);ctx.drawImage(f.canvas,0,0);
     }
     const gl=document.getElementById('room').getContext('webgl2');
     if(gl.getError())throw Error('GL');
     return [out.toDataURL().split(',')[1],gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)];
   },{k,width,ss,samples});
   if(!gpu.includes('Vulkan'))throw Error(gpu);
   if(k===list[0])console.log(gpu);
   fs.writeFileSync(file,Buffer.from(s,'base64'));if(k%30===0)console.log(k);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,960));process.exitCode=1})