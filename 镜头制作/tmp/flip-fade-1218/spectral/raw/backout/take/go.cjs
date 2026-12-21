const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url')
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}))

;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const w=1920,h=1080,ss=2;
 const page=await browser.newPage({viewport:{width:w,height:h}});
 page.on('pageerror',e=>console.error(e.message.slice(0,400)));
 const file=path.resolve('../../portal_realtime_v3_3.html'),url=pathToFileURL(file).href;
 const read=name=>JSON.parse(fs.readFileSync(name,'utf8').replace(/^\uFEFF/,''));
const html=fs.readFileSync(file,'utf8').replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,rebuildObjects,packScene,shade(f){settings.fov=f;},getStock(){
 let G=geometry, M=mouthConfigs;
 try{mouthConfigs=null;geometry=makeGeometry({...params});return defaultSceneObjects();}
 finally{geometry=G;mouthConfigs=M;}
 },`);
 
 const modified=html;
 if(!html.includes('uFadePerOctave')||html.includes('mix(spectral,hue'))throw Error('wrong shader');
 await page.route(url,route=>route.fulfill({status:200,body:modified,contentType:'text/html;charset=UTF-8'}));
 await page.goto(url,{timeout:120000});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 await page.setViewportSize({width:w*ss,height:h*ss});
const cfg=read('../chapter-eight-soft-turn/v33-724.json');
 cfg.camera.coordinateTime=0;
 const a=await page.evaluate(async cfg=>{
  const d=portalDebug;d.setScene(cfg);d.setPaused(true);await d.prepareRenderer();d.setPaused(true);
  return {stock:d.getStock(),stats:d.getState().settings,renderer:d.getState().render.renderer}
 },cfg);
 const job={id:'take'},data=read('take.json');
     const stats=await page.evaluate(eval(fs.readFileSync('pull.js','utf8')), {w,h,ss,base:data.base,cube:data.cube,cfg});

 const {spawn:launch}=require('node:child_process'),{once:wait}=require('events');
 const dir="D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\raw\\backout\\take";
 const parts=[[332, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199], ["C:\\Users\\bcy00\\AppData\\Local\\Microsoft\\WinGet\\Packages\\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-N-123778-g3b55818764-win64-gpl\\bin\\ffmpeg.exe", "-v", "error", "-nostdin", "-y", "-xerror", "-threads", "3", "-f", "image2pipe", "-vcodec", "png", "-framerate", "60", "-i", "pipe:0", "-an", "-filter_threads", "2", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "6", "-crf", "11", "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\332.part.mp4"]]];
 const tm=Date.now();
 for(const [id,keys,args] of parts){
    const enc=id?launch(args[0],args.slice(1),{windowsHide:true,stdio:['pipe','ignore','inherit']}):null;
    const exited=enc?wait(enc,'exit'):null;
    try{
      for(const k of keys){
        const buf=Buffer.from((await page.evaluate(o=>window.stage(o),data.frames[k])).png,'base64');
        if(enc&&!enc.stdin.write(buf))await wait(enc.stdin,'drain');
        const sample=(k===keys.at(-1)||k===keys[0]||k%100===0);
        if(!id||sample||k===64){
          const file=path.join(dir,(k<0?'-'+String(-k).padStart(3,'0'):String(k).padStart(4,'0'))+'.png');
          fs.writeFileSync(file+'.tmp',buf);fs.renameSync(file+'.tmp',file);
        }
        if(sample)console.log(id,k,keys.at(-1),Math.round((Date.now()-tm)/1000));
      }
      if(enc){enc.stdin.end();if((await exited)[0])throw Error('encoder');fs.renameSync(args.at(-1),args.at(-1).replace('.part.mp4','.mp4'))}
    }finally{enc?.kill()}
 }
 }finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})