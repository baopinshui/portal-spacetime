const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const p=await browser.newPage({viewport:{width:960,height:540}});p.on('pageerror',e=>console.error(e.message.slice(0,550)));
 await p.goto(pathToFileURL(path.resolve(__dirname,'desk.html')).href);
 await p.waitForFunction(()=>!!window.metricDesk||!!window.deskFailure);
 fs.mkdirSync('desk',{recursive:true});
 for(const n of [0,25,50,75,100]){
    const [s,gpu]=await p.evaluate(n=>{
      if(window.deskFailure)throw Error(window.deskFailure);
      const c=metricDesk(n/100,1920);
      const gl=c.getContext('webgl2'),gpu=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
      if(gl.getError())throw Error('GL');
      return [c.toDataURL().split(',')[1],gpu];
    },n);
    if(n===0)console.log(gpu);
    fs.writeFileSync('desk/'+String(n).padStart(3,'0')+'.png',Buffer.from(s,'base64'));
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,960));process.exitCode=1})