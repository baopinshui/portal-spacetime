const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url'),os=require('os');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'../..'),direct=process.argv.includes('desktop');
const url=pathToFileURL(path.join(root,'Weyl-3+1D.html')).href+(direct?'':'?render=1');
async function main(){
 const profile=fs.mkdtempSync(path.join(__dirname,'profile-'));
 const args=['--use-angle=vulkan','--disable-software-rasterizer','--enable-gpu','--disable-accelerated-2d-canvas','--no-first-run','--no-default-browser-check'];
 if(direct)args.push('--remote-debugging-pipe','--user-data-dir='+profile,'--window-size=1350,840',url);
 const ctx=await chromium.launchPersistentContext(profile,{channel:'chrome',headless:!direct,chromiumSandbox:false,ignoreDefaultArgs:direct,viewport:direct?null:{width:1280,height:720},args:direct?[...args.slice(0,-1),'--no-sandbox',url]:args,timeout:26000});
 try{
 const page=ctx.pages()[0]||await ctx.newPage();
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.type(),m.text().slice(0,250))});page.on('pageerror',e=>console.log(e.message.slice(0,320)));
 if(!direct)await page.goto(url);
 await page.waitForFunction(()=>!!window.WeylRoom||!!document.querySelector('#fail')?.textContent,null,{timeout:40000});
 const info=await page.evaluate(()=>{let fail=document.querySelector('#fail')?.textContent;if(fail)throw Error(fail.slice(0,1300));return {mesh:WeylRoom.mesh,gl:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),error:gl.getError(),room:WeylRoom.room,state:WeylRoom.state()}});
 console.log(JSON.stringify(info));
 if(!info.gl.includes('Vulkan'))throw Error('non Vulkan');
 const shot=async(name,w,options={},k=0)=>{
  const a=await page.evaluate(({w,options,k})=>{const frame=renderFrame(k,w,options);if(gl.getError())throw Error('GL error');return frame.image},{options,k,w});
  fs.writeFileSync(path.join(__dirname,name+'.png'),Buffer.from(a,'base64'));
  console.log(name,a.length)
 };
 if(direct){
   await page.waitForFunction(()=>document.querySelector('#hudPos').textContent.includes('z '));await page.waitForTimeout(750);
   await page.screenshot({path:path.join(__dirname,'desktop.png')});
   await page.keyboard.press('6');await page.waitForTimeout(440);await page.keyboard.press('Space');await page.waitForTimeout(250);
   console.log('6',await page.evaluate(()=>[WeylRoom.state().eye,gl.getError(),document.querySelector('#fail').textContent]));
   const assert=require('node:assert/strict');
   await page.keyboard.press('Home');await page.keyboard.press('n');await page.keyboard.press('t');
   await page.waitForFunction(()=>WeylRoom.state().tool.lift===1);
   await page.mouse.click(654,390,{button:'right'});
   await page.waitForFunction(()=>WeylRoom.state().chair.phase==='held');
   await page.screenshot({path:path.join(__dirname,'active.png')});
   const state=()=>page.evaluate(()=>WeylRoom.state());
   assert.equal((await state()).c,299792458);
   await page.keyboard.press('h');await page.keyboard.press('h');
   await page.mouse.move(604,349);await page.mouse.down();await page.mouse.move(839,385,{steps:10});await page.mouse.up();
   assert.equal((await state()).chair.phase,'held');
   await page.mouse.click(713,358);await page.waitForFunction(()=>['air','slide','rest'].includes(WeylRoom.state().chair.phase));
   await page.keyboard.press('z');assert.equal((await state()).chair.phase,'home');
   await page.keyboard.press('y');await page.waitForFunction(()=>WeylRoom.state().chair.phase==='held');
   await page.keyboard.press('j');assert.ok((await state()).tool.follow);await page.keyboard.press('l');assert.ok(!(await state()).tool.follow);
   await page.keyboard.press('t');await page.waitForFunction(()=>WeylRoom.state().tool.lift===0);
   await page.keyboard.press('Home');await page.mouse.click(654,390,{button:'right'});
   await page.waitForFunction(()=>WeylRoom.state().chair.phase==='held');
   await page.mouse.click(654,390,{button:'right'});await page.waitForFunction(()=>WeylRoom.state().chair.phase==='rest');
   await page.keyboard.press('Home');await page.keyboard.press('Escape');
   assert.equal(await page.evaluate(()=>gl.getError()),0);
   console.log('desktop controls ok');
   return;
 }
 const task=process.argv[2]||'smoke';
 if(task==='smoke'){
  await shot('desk',1056,{},5);
  await shot('near',960,await page.evaluate(()=>WeylRoom.begin(5)),100);
  await shot('up',768,await page.evaluate(()=>WeylRoom.begin(2)));
  await shot('curved',820,{spacelike:true});
 }else await require('./'+task+'.cjs')(page,shot);
 }finally{await ctx.close();if(path.dirname(path.resolve(profile))===__dirname && /^profile-/.test(path.basename(profile)))fs.rmSync(profile,{recursive:true,force:true,maxRetries:4});}
}
main().catch(e=>{console.error(String(e.stack).slice(0,1300));process.exitCode=1});