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
 const job={id:'brake'},data=read('brake.json');
     const stats=await page.evaluate(eval(fs.readFileSync('pull.js','utf8')), {w,h,ss,cfg,cube:data.cube,job});

 const {spawn:launch}=require('node:child_process'),{once:wait}=require('events');
 const dir="D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\raw\\shrinking-gate\\brake";
 const parts=[[0, [279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316], null]];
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