const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const [dir='stills',frames='0,15,25,34,42,51,60,69,85,138,151,158,170,176,181,205,230,255,280,304',width='800',scale='1',config='{}']=process.argv.slice(2);
 const list=frames.includes(':')?Array.from({length:+frames.split(':')[1]-Number(frames.split(':')[0])},(_,i)=>i+Number(frames.split(':')[0])):frames.split(',').map(Number);
 const style=JSON.parse(config.endsWith('.json')?fs.readFileSync(config,'utf8'):config),w=Number(width),ss=Number(scale);fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,550)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'return.html')).href+'?render=1');
 await p.waitForFunction(()=>!!window.WeylRoom||!!document.getElementById('fail').textContent);
 const gpu=await p.evaluate(()=>{if(!window.WeylRoom)throw Error($('fail').textContent.slice(0,640));
 return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)});
 if(!gpu.includes('Vulkan'))throw Error(gpu);console.log(gpu);
 for(const k of list){
  const output=path.join(dir,String(k).padStart(3,'0')+'.png');if(fs.existsSync(output))continue;
  const encoded=await p.evaluate(({w,k,ss,style})=>{
    const fly=k>5&&k<108;
    const surf=fly&&style.motion>1?exposeFlight(k,w,style):chapter(k,w,ss,style);
    if(gl.getError())throw Error('GL');
    return surf.toDataURL('image/png').split(',')[1];
  },{w,k,ss,style});
  fs.writeFileSync(output,Buffer.from(encoded,'base64'));
  if(k%30===0)console.log(dir,k);
 }
 }finally{await browser.close();}
})().catch(e=>{console.error(String(e.stack).slice(0,980));process.exitCode=1});