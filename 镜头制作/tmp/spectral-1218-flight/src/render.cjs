process.chdir(__dirname);
const fs=require('fs'),path=require('path'),cp=require('child_process'),req=n=>require(path.join(path.dirname(process.execPath),'../node_modules',n)),{chromium}=req('playwright'),sharp=req('sharp');
const args=process.argv.slice(2),movie=args.includes('movie'),view=args.includes('view');
const width=1920,height=1080;
const html=view?fs.readFileSync('../光路时空图.html'):cp.execFileSync('python',['-B','build.py','gpu'],{maxBuffer:5000000});
const ff=cp.execFileSync('python',['-c','import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'],{encoding:'utf8'}).trim();
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-extensions','--disable-software-rasterizer','--no-sandbox','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']});
 try{
 const p=await browser.newPage({viewport:view?{width:1440,height:900}:{width,height}});
 p.on('pageerror',e=>console.log('ERROR',e.stack?.slice(0,700)));p.on('console',m=>{if(m.type()==='error')console.log('error',m.text().slice(0,600))});
 await p.route('http://localhost/flight',r=>r.fulfill({contentType:'text/html; charset=utf-8',body:html}));
 await p.goto(view?require('url').pathToFileURL(path.resolve('../光路时空图.html')).href:'http://localhost/flight',{waitUntil:'domcontentloaded'});
 if(view){await eval('(async()=>{'+fs.readFileSync('test-view.js','utf8')+'})()');return}
 await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped||document.querySelector('#startupLog')?.textContent.includes('ERROR:'),null,{timeout:240000});
 const ready=await p.evaluate(()=>{const d=window.portalDebug,r=d?.getState().render;d?.setPaused(true);return [r?.ready,r?.renderer,r?.resolution,r?.errors,document.querySelector('#startupLog')?.textContent.slice(0,1200)]});
 console.log(ready);if(!ready[0]||!ready[1].includes('Vulkan'))throw Error('startup');
 for (const c of [1.5,299792458]){
 if(args.some(x=>+x>0)&&!args.includes(String(c)))continue;
 console.log(await p.evaluate(c=>{const d=portalDebug;let a=flight(c);const state=d.setScene(a);d.setPaused(true);const s=state.settings;return [d.geometry.scales[1].flight,d.geometry.mouths[1].velocity,state.camera.mode,s.lightSpeed,s.fov,s.colorShift,s.doppler,s.shiftTraceEnabled?s.shiftTraceLimit:'∞',s.shiftBWLimit,s.shiftDisplayLimit,s.shiftCutoff,s.rayMix,d.gl.getError()]},c));
 if(args.includes('test')){await eval('(async()=>{'+fs.readFileSync('optics.js','utf8')+'})()');continue}
 const frame=(t,debug=false)=>p.evaluate(([c,t,debug])=>{
  const d=portalDebug;d.setCamera(cameraAt(t,c));d.renderOnce();
  const gl=d.gl,canvas=gl.canvas;
  if(gl.getError())throw Error('GL failed');
  const img=canvas.toDataURL('image/jpeg',.975).split(',')[1];
  let errors=[];
  if(debug){d.setSettings({debug:5});d.renderOnce();const pix=new Uint8Array(canvas.width*canvas.height*4);gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pix);errors=[0,0,0,0,0];for(let i=0;i<pix.length;i+=4)errors[pix[i]]++;d.setSettings({debug:0})}
  return {img,errors}
 },[c,t,debug]);
 if(!movie){
  const tiles=[];let j=0;
  for(const t of [-10,-7,-5,-2,-.3,0,.3,2,5,8,10, -8.5]){
   const {img,errors}=await frame(t,true);console.log(t,errors.slice(1));
   tiles.push({input:await sharp(Buffer.from(img,'base64')).resize(480,270).png().toBuffer(),left:(j%3)*480,top:Math.floor(j/3)*270});j++;
  }
  await sharp({create:{width:1440,height:1080,channels:3,background:'black'}}).composite(tiles).jpeg({quality:93}).toFile('预览-'+c+'.jpg');continue;
 }
 const output='../'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';
 const enc=cp.spawn(ff,['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-threads','6','-crf','15','-movflags','+faststart',output],{stdio:['pipe','ignore','inherit'],windowsHide:true});
 const done=new Promise(resolve=>enc.on('close',resolve));const start=Date.now();
 for(let j=0;j<=1200;j++){
   const {img,errors}=await frame((j-600)/60,j%60===0||Math.abs(j-600)===18);if(errors.length)console.log('debug',j,...errors.slice(1));
   if(!enc.stdin.write(Buffer.from(img,'base64')))await new Promise(r=>enc.stdin.once('drain',r));
   if(j%120===0)console.log(c,j,(Date.now()-start)/1000);
 }
 enc.stdin.end();if(await done)throw Error('encoding failed');console.log('finished',output);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});



