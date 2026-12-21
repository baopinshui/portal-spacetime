const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const assert=require('assert');
(async()=>{
const b=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const p=await b.newPage({viewport:{width:1440,height:950}});
 const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log('error',e.message)});
 p.on('console',m=>{if(m.type()==='error')console.log(m.text())});
 await p.goto(pathToFileURL(path.join(__dirname,'../单门_赤道带孔嵌入.html')).href,{timeout:120000});
 await p.waitForFunction(()=>ready>=0,null,{timeout:90000});
 const dest=file=>path.join(__dirname,file);
 await p.screenshot({path:dest('交互预览.png'),fullPage:true,timeout:90000});
 for(let k=0;k<4;k++){
  await p.evaluate(async i=>{await choose(5);show(i);draw();gl.finish()},k);
  const name=['初态定位','等距分条','选中条带','闭合短面'][k];
  await p.locator('#box').screenshot({path:dest(name+'.png')});
 }
 if(process.argv.includes('--preview'))return;
 for(let k=0;k<6;k++){
   await p.evaluate(async i=>{await choose(i);gl.finish()},k);
   const stats=await p.evaluate(()=>[F.n,ready,gl.getError(),C.width,C.height,C.toDataURL().length]);
   console.log(stats);assert(stats[1]===k&&stats[2]===0&&stats[5]>20000)
 }
 await p.locator('#toLeft').click();await p.locator('#pieces').click();await p.locator('#grid').click();
 await p.mouse.move(500,350);await p.mouse.down();await p.mouse.move(620,250);await p.mouse.up();
 await p.mouse.wheel(0,-140);
 await p.waitForTimeout(300);
 assert(await p.evaluate(()=>mode===1&&!pressed('grid')&&zoom>1&&selected===704));
 await p.locator('#reset').click();await p.locator('#grid').click();await p.locator('#pieces').click();
 await p.setViewportSize({width:420,height:870});
 await p.waitForTimeout(300);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&gl.getError()===0));
 assert.deepStrictEqual(errors,[]); console.log('Checks passed');
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
