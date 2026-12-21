const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),os=require('os');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const target=process.argv[2]||'scout',isFull=target==='desk';
const start=Date.now(),log=x=>console.log(((Date.now()-start)/1000).toFixed(1),x);
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const page=await browser.newPage();page.on('pageerror',e=>log(e.message.slice(0,320)));
 const cloth=fs.readFileSync('fabric.bin'),stride=49*49*3*2*4;
 if(!fs.existsSync('scratch.txt'))fs.writeFileSync('scratch.txt',fs.mkdtempSync(path.join(os.tmpdir(),'ch8-curve-')));
 const folder=path.join(fs.readFileSync('scratch.txt','utf8'),target);fs.mkdirSync(folder,{recursive:true});
 await page.goto(pathToFileURL(path.resolve('stage.html')).href);
 const keys=isFull?Array.from({length:764},(_,k)=>k):[0,42,76,110,140,174,199,242,269,286,302,338,401,526,670,763];
 for(const k of keys){
   const dst=path.join(folder,k+'.png');
   if(fs.existsSync(dst))continue;
   const n=Math.max(k-205,0);
   const v=await page.evaluate(args=>capture(args),{k,w:isFull?1920:960,ss:isFull?2:1,cloth:k>175?cloth.subarray(n*stride,(n+1)*stride).toString('base64'):null});
   if(!v.gpu.includes('Vulkan'))throw Error(v.gpu);
   if(k===0||k%40===0)log([k,v.gpu]);
   fs.writeFileSync(dst+'.json',JSON.stringify(v.corners));
   fs.writeFileSync(dst+'.tmp',Buffer.from(v.img,'base64'));fs.renameSync(dst+'.tmp',dst);
 }
 log('complete');
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1})
