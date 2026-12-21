const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url')
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}))
async function start(w,h,callback){
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
 const page=await browser.newPage({viewport:{width:w,height:h}});
 page.on('pageerror',e=>console.error(e.message.slice(0,400)));
 const file=path.resolve(__dirname,'../../portal_realtime_v3_3.html');
 const source=fs.readFileSync(file,'utf8').replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,rebuildObjects,packScene,shade(f){settings.fov=f;},getStock(){
 let G=geometry, M=mouthConfigs;
 try{mouthConfigs=null;geometry=makeGeometry({...params});return defaultSceneObjects();}
 finally{geometry=G;mouthConfigs=M;}
 },`);
 await page.route(pathToFileURL(file).href,route=>route.fulfill({status:200,body:source,contentType:'text/html;charset=UTF-8'}));
 page.setDefaultNavigationTimeout(120000);await page.goto(pathToFileURL(path.resolve(__dirname,'../../portal_realtime_v3_3.html')).href);
 await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 const dev=await page.evaluate(()=>{const d=portalDebug;d.setPaused(true);return [d.getState().render.renderer,d.gl.canvas.width,d.gl.canvas.height]});
 console.log(dev);if(!dev[0].includes('Vulkan'))throw Error('Need Vulkan');
 await callback(page);
 }finally{await browser.close()}
}
module.exports=start;
if(require.main===module)start(960,540,async p=>{
 const a=await p.evaluate(()=>{const d=portalDebug;return {objects:d.objects,methods:Object.keys(d),settings:d.getState().settings,initial:d.getState().mouths,api:[typeof compileScene,typeof rebuildObjects,typeof defaultSceneObjects,typeof unitsSegment,typeof bodySegments,typeof unitsEpoch]}});
 fs.writeFileSync('default.json',JSON.stringify(a,null,1));console.log(a.methods,a.api,a.objects.map(x=>[x.id,x.position,x.size]))
}).catch(e=>{console.error(e);process.exitCode=1})
