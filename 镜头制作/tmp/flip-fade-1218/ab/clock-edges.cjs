const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url')
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}))

;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const w=640,h=360,ss=1;
 const page=await browser.newPage({viewport:{width:w,height:h}});
 page.on('pageerror',e=>console.error(e.message.slice(0,400)));
 const file=path.resolve('../../portal_realtime_v3_3.html'),url=pathToFileURL(file).href;
 const read=name=>JSON.parse(fs.readFileSync(name,'utf8').replace(/^\uFEFF/,''));
const html=fs.readFileSync(file,'utf8').replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,rebuildObjects,packScene,shade(f){settings.fov=f;},getStock(){
 let G=geometry, M=mouthConfigs;
 try{mouthConfigs=null;geometry=makeGeometry({...params});return defaultSceneObjects();}
 finally{geometry=G;mouthConfigs=M;}
 },`);
 
 const modified=html.replaceAll('return mix(spectral,hue*','if(uFrequencyLog.x<0.&&D>1.)return spectral;\n  return mix(spectral,hue*')
   .replaceAll('abs(log2(D))*uFrequencyLog.x','abs(log2(D)*uFrequencyLog.x)')
   .replace('[1/Math.log2(a),1/Math.log2(b/a)]','[(window.noForcedViolet?-1:1)/Math.log2(a),1/Math.log2(b/a)]');
 if(!modified.includes('window.noForcedViolet'))throw Error('no frequency control');
 await page.route(url,route=>route.fulfill({status:200,body:modified,contentType:'text/html;charset=UTF-8'}));
 await page.goto(url,{timeout:120000});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 const cfg=read('../chapter-eight-soft-turn/v33-724.json');
 cfg.camera.coordinateTime=0;
 const a=await page.evaluate(async cfg=>{
  const d=portalDebug;d.setScene(cfg);d.setPaused(true);await d.prepareRenderer();d.setPaused(true);
  return {stock:d.getStock(),stats:d.getState().settings,renderer:d.getState().render.renderer}
 },cfg);
 const job={id:'master'},data=read('take.json');
     const stats=await page.evaluate(eval(fs.readFileSync('pull.js','utf8')), {w,h,ss,base:data.base,cube:data.cube,arrivalAngles:data.arrivalAngles,plain:cfg.objects});
for(const k of [0, 220, 475, 731]){for(const variant of [0,1]){
 await page.evaluate(b=>{window.noForcedViolet=!!b},variant);
const img=(await page.evaluate(o=>window.stage(o),data.frames[k])).png;
fs.writeFileSync("D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\ab\\clock-edges_"+k+'_'+variant+'.png',Buffer.from(img,'base64'));
}}}finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})