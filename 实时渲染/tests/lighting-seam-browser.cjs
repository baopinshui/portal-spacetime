const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:480,height:300}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t)});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});
 await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
 const scene=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures/swept-clock-lighting.json'),'utf8').replace(/^\uFEFF/,''));
 const result=await page.evaluate(scene=>{
  const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));
  d.setScene(scene);d.setPaused(true);d.setSettings({fov:20});d.renderOnce();
  const gl=d.gl,pixel=x=>{const p=new Uint8Array(4);gl.readPixels(x,183,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);return [...p].slice(0,3)};
  return {left:pixel(300),right:pixel(308),dark:pixel(320),error:gl.getError(),charts:d.segments.filter(s=>s.id==='clock1').map(s=>s.chart)};
 },scene);
 assert(result.charts.includes(0)&&result.charts.includes(1),'Fixture must span exterior and throat');
 for(let i=0;i<3;i++)assert(Math.abs(result.left[i]-result.right[i])<=2,'Same material cell jumps in brightness at chart seam');
 assert(result.left[0]-result.left[2]>50,'Samples must hit yellow clock material');
 assert(result.left[0]-result.dark[0]>50,'Actual checker contrast must remain');
 assert.equal(result.error,0);assert.deepStrictEqual(errors,[]);console.log(result);
 console.log('PASS: moving-mouth lighting continuity, material contrast, shader compilation and GL state');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
