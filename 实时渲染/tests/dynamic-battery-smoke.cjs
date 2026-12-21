// Functionality only: software WebGL, at most 72 rays per scene, no animation,
// no frame timing, no FPS measurement, and no hardware GPU request.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{const page=await browser.newPage({viewport:{width:960,height:640}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));await page.addInitScript(()=>window.requestAnimationFrame=()=>0);
await page.goto(require('url').pathToFileURL(path.resolve(__dirname,'../portal_realtime_dynamic_legacy.html')).href);
await page.waitForFunction(()=>dynamicLab.ready||document.getElementById('startupLog').textContent,null,{timeout:120000});
assert(await page.evaluate(()=>dynamicLab.ready),await page.locator('#startupLog').textContent());
assert(await page.evaluate(()=>dynamicLab.state.paused),'must open paused');
const report={kind:'small software functionality check; no performance measurement',scenes:[]};
for(const s of [{pair:0,t:0},{pair:0,t:12*Math.PI/.14,budget:8192},{pair:1,t:12*Math.PI/.14},{pair:2,t:20*Math.PI/.14},{pair:3,t:3},{pair:0,t:0,inside:true}]){
const result=await page.evaluate(s=>{dynamicLab.state.pair=s.pair;dynamicLab.seek(s.t);dynamicLab.focus(1);dynamicLab.state.resolution=.012;document.getElementById('budget').value=String(s.budget||2048);if(s.inside){dynamicLab.state.camera.chart=1;dynamicLab.state.camera.q=[.15,0,0];}const result=dynamicLab.readDiagnostics();dynamicLab.updateUI();return {...result,glError:dynamicLab.gl.getError(),lost:dynamicLab.gl.isContextLost(),size:dynamicLab.stats().size};},s);
report.scenes.push({...s,...result});console.log('SCENE',s,result);assert(!result.glError&&!result.lost);assert.equal(result.counts.slice(3).reduce((a,b)=>a+b),0,'numerical failure in software smoke');}
const controls=await page.evaluate(()=>{document.getElementById('a').value=.15;document.getElementById('a').dispatchEvent(new Event('input'));document.getElementById('h').value=1;document.getElementById('h').dispatchEvent(new Event('input'));const safe=dynamicLab.config.h<dynamicLab.config.a;document.getElementById('defaults').click();dynamicLab.state.pair=0;document.getElementById('launch').click();dynamicLab.state.paused=true;dynamicLab.state.body.advance(.1,100);dynamicLab.updateUI();const stats=document.getElementById('bodyStats').textContent,card=!document.getElementById('bodyCard').hidden;dynamicLab.render();const glError=dynamicLab.gl.getError();document.getElementById('clearBody').click();return {safe,config:{...dynamicLab.config},stats,card,cleared:!dynamicLab.state.body,glError};});
assert(controls.safe&&controls.card&&controls.cleared&&controls.stats.includes('潮汐'));assert.equal(controls.config.h,.12);assert.equal(controls.glError,0);assert.equal(errors.length,0);
report.controls=controls;report.errors=errors;fs.writeFileSync(path.resolve(__dirname,'../dynamic-lab/software-smoke.json'),JSON.stringify(report,null,2));console.log('PASS software WebGL / four metrics / strong winding / body UI / parameter limits; no FPS test');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});
