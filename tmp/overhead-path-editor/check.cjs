const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require(path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'));
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,chromiumSandbox:true});
 try{
 const page=await b.newPage({viewport:{width:1440,height:900},acceptDownloads:true});
 const errs=[],remote=[];page.on('pageerror',e=>errs.push(String(e)));page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
 await page.goto(pathToFileURL(path.resolve('剪辑/分镜/时间机器预演/过顶翻转_相机轨迹编辑器.html')).href);
 await page.waitForFunction(()=>typeof railMap!=='undefined'&&railMap?.right>100);
 const baseline=JSON.parse(fs.readFileSync('tmp/time-machine-smooth-overhead/new-poses.json','utf8'));
 const parity=await page.evaluate(expected=>{
   const data=saveData(model);validate(data);
   const dif=(a,b)=>Math.max(...a.flat(Infinity).map((v,i)=>Math.abs(v-b.flat(Infinity)[i])));
   let eye=0,velocity=0,axes=0,fov=0,clock=0;
   data.samples.forEach((f,i)=>{const o=expected[i];eye=Math.max(eye,dif(f.eye,o.eye));velocity=Math.max(velocity,dif(f.velocity,o.speed));axes=Math.max(axes,dif(f.restAxes,o.axes));fov=Math.max(fov,Math.abs(f.horizontalFov-o.fov));clock=Math.max(clock,Math.abs(f.coordinateTime-REF.t0-o.elapsed))});
   return {eye,velocity,axes,fov,clock,duration:T,frames:data.samples.length,body:[innerWidth,innerHeight,document.body.scrollWidth,document.body.scrollHeight]};
 },baseline);
 console.log('source parity',parity);assert.ok(Math.max(parity.eye,parity.velocity,parity.axes,parity.fov,parity.clock)<2e-8);assert.equal(parity.frames,411);
 await page.screenshot({path:path.join(__dirname,'initial.png')});
 const mousePoint=async(canvas,expr)=>{const pt=await page.evaluate(expr),box=await page.locator('#'+canvas).boundingBox();return {x:box.x+pt[0],y:box.y+pt[1]}};
 async function drag(c,expr,dx,dy){const p=await mousePoint(c,expr);await page.mouse.move(p.x,p.y);await page.mouse.down();await page.mouse.move(p.x+dx,p.y+dy,{steps:7});await page.mouse.up();await page.evaluate(()=>new Promise(requestAnimationFrame))}
 const orig=await page.evaluate(()=>JSON.stringify(model));
 await drag('stage',()=>pick.find(h=>h.kind==='node'&&h.i===2).point,29,-18);
 assert.notEqual(await page.evaluate(()=>JSON.stringify(model)),orig);
 await page.click('#undo');assert.equal(await page.evaluate(()=>JSON.stringify(model)),orig);
 await page.click('#redo');
 await drag('stage',()=>pick.find(h=>h.kind==='out').point,-14,11);
 await page.click('[data-view="top"]');await page.click('[data-view="orbit"]');
 const pos=await page.evaluate(()=>JSON.stringify(model.position));
 await drag('tracks',()=>{const k=marks.find(k=>k.name==='orientation'&&k.i===2);return [k.x,k.y]},40,0);
 await page.locator('#fields input').nth(2).fill('23');await page.locator('#fields input').nth(2).press('Enter');
 assert.equal(pos,await page.evaluate(()=>JSON.stringify(model.position)));
 const changed=await page.evaluate(()=>({o:model.orientation[2],s:pose(model,model.orientation[2].time)}));assert.equal(changed.o.roll,23);assert.ok(changed.s.axes);assert.notEqual(changed.o.source,changed.o.time);
 const film=await page.locator('#film').boundingBox();await page.mouse.move(film.x+film.width/2,film.y+film.height/2);await page.mouse.down();await page.mouse.move(film.x+film.width/2+24,film.y+film.height/2+7,{steps:4});await page.mouse.up();
 assert.notEqual(await page.evaluate(()=>current().yaw),0);
 const pt=await mousePoint('tracks',()=>[railMap.left+.59*(railMap.right-railMap.left),12]);await page.mouse.click(pt.x,pt.y);
 await page.click('#add');assert.equal(await page.evaluate(()=>model.orientation.length),7);
 await page.click('#remove');assert.equal(await page.evaluate(()=>model.orientation.length),6);
 await page.click('#rewind');await page.uncheck('#loop');await page.click('#play');await page.waitForFunction(()=>!playing&&time>=T-1e-9,{},{timeout:3500});
 await page.selectOption('#pace','model');await page.click('#rewind');await page.click('#play');await page.waitForTimeout(320);await page.click('#play');const slow=await page.evaluate(()=>time);assert.ok(slow>.003&&slow<.07);
 const dl=page.waitForEvent('download');await page.click('#export');const file=await dl;const target=path.join(__dirname,'roundtrip.json');await file.saveAs(target);
 const data=JSON.parse(fs.readFileSync(target,'utf8'));assert.equal(data.samples.length,411);assert.equal(data.source.cutFrame,55659);
 const edited=await page.evaluate(()=>JSON.stringify(model));
 await page.reload();await page.setInputFiles('#file',target);
 await page.waitForFunction(()=>document.querySelector('#msg').textContent.includes('已载入'));assert.equal(edited,await page.evaluate(()=>JSON.stringify(model)));
 await page.screenshot({path:path.join(__dirname,'edited.png')});
 await page.setViewportSize({width:850,height:680});await page.evaluate(()=>new Promise(requestAnimationFrame));assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
 await page.setViewportSize({width:390,height:820});await page.evaluate(()=>new Promise(requestAnimationFrame));assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
 assert.deepEqual(errs,[]);assert.deepEqual(remote,[]);console.log('drag points / tangents, independent aim time and rotation, track insertion, both playback clocks, JSON roundtrip, offline load: passed');
 } finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
