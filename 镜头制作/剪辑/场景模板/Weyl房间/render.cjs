// Local film exporter. Invoke from the workspace with Node and Playwright.
// Uses a temporary Chromium profile and this workstation's no-sandbox setting.
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const html=path.resolve(__dirname,'../../../Weyl-3+1D.html');
async function run(job,dir){
 const {width=1920,settings={},frames=[{}],first=0,motion}=job;
 if(!Array.isArray(frames)||!frames.length)throw Error('frames 需要非空数组');
 fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:[
   '--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas'
 ]});
 try{
   const p=await browser.newPage({viewport:{width:960,height:540}});
   p.on('pageerror',x=>console.error(x.message));
   await p.goto(pathToFileURL(html).href+'?render=1');
   const gpu=await p.evaluate(()=>{
     if(!window.WeylRoom)throw Error(document.getElementById('fail').textContent||'未能启动 Weyl 房间');
     return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
   });
   if(!gpu.includes('Vulkan'))throw Error('需要 Vulkan 后端，实际为 '+gpu);
   console.log(gpu);
   if(motion)await p.evaluate(m=>WeylRoom.begin(m.view??0,m),motion);
   const manifest=[];
   for(const [index,item] of frames.entries()){
     const k=first+index;
     const frame=await p.evaluate(({k,width,item,settings,live})=>{
       const {control=[0,0,0],turn,action,...params}=item;
       if(action){
         if(!live)throw Error('action 需要 motion 作为起始状态');
         for(const a of [].concat(action))WeylRoom.action(a);
       }
       const state=live?WeylRoom.state():{};
       const out=renderFrame(k,width,{...state,quality:.55,...settings,...params,format:'png'});
       if(live){out.watch=state.watch;WeylRoom.step(1/60,control,turn);}
       if(gl.getError()||!out.image)throw Error('第 '+k+' 帧输出失败');
       return out;
     },{k,width,item,settings,live:!!motion});
     const {image,...meta}=frame;
     const name=String(k).padStart(6,'0')+'.png';
     fs.writeFileSync(path.join(dir,name),Buffer.from(image,'base64'));
     manifest.push({file:name,k,...meta});
     if(index===0||(index+1)%30===0||index+1===frames.length)console.log(index+1,'/',frames.length,name);
   }
   fs.writeFileSync(path.join(dir,'frames.json'),JSON.stringify({fps:60,frames:manifest},null,2));
   return manifest;
 }finally{await browser.close();}
}
module.exports=run;
if(require.main===module){
 const [src,dir]=process.argv.slice(2);
 if(!src||!dir)throw Error('用法：node render.cjs 镜头.json 输出目录');
 run(JSON.parse(fs.readFileSync(src,'utf8').replace(/^\uFEFF/,'')),path.resolve(dir))
 .catch(e=>{console.error(e);process.exitCode=1});
}