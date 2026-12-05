const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),{chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..'),folder=path.join(root,'examples/extended-results');
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:false,args:['--use-angle=vulkan','--no-sandbox','--disable-extensions']});
try{const page=await browser.newPage({viewport:{width:1100,height:760}}),errors=[];page.on('pageerror',e=>{errors.push(e.message);console.log('PAGE ERROR',e.message)});
await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href);await page.waitForFunction(()=>window.portalDebug?.getState().render?.ready,{},{timeout:120000});console.log('Vulkan HTML ready');
await page.locator('#sceneFolderFiles').setInputFiles(folder);await page.waitForFunction(()=>document.querySelector('#sceneDocuments').options.length===11,{},{timeout:60000});
for(const index of [0,8,5]){
 if(index!==0){await page.selectOption('#sceneDocuments',String(index));}
 const names=['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll'];
 await page.waitForFunction(name=>window.portalDebug.getState().elasticResult?.asset===name+'.psolid.gz'&&!document.querySelector('#elasticStatus').textContent.includes('正在'),names[index],{timeout:180000});
 const firstFrame=await page.evaluate(()=>portalDebug.getState().render.frameCount);
 await page.waitForFunction(n=>portalDebug.getState().render.frameCount>=n+3,firstFrame,{timeout:60000});
 const state=await page.evaluate(()=>portalDebug.getState());if(state.render.stopped||state.camera.lastError)throw Error(JSON.stringify(state));
 console.log('LOADED',names[index],state.params.h);await page.screenshot({path:path.join(__dirname,'scene-loaded-'+names[index]+'.png')});
}
if(errors.length)throw Error(errors.join('\n'));fs.writeFileSync(path.join(__dirname,'scene-ui-verification.json'),JSON.stringify({visible:true,backend:'Vulkan',sandbox:false,collectionScenes:11,loaded:['rel_center','dust_si_flip','si_hard_roll'],errors},null,2));
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
