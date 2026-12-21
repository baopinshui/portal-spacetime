const fs=require('fs'),path=require('path'),cp=require('child_process'),req=n=>require(path.join(path.dirname(process.execPath),'../node_modules',n)),{chromium}=req('playwright');
process.chdir(__dirname);
const src='../../examples/weyl-flight/src/',read=f=>fs.readFileSync(f,'utf8'),args=process.argv.slice(2);
const start=Date.now();
const load=()=>cp.execFileSync('python',['-B',src+'build.py','gpu'],{maxBuffer:4e6,encoding:'utf8'});
const main='../../portal_realtime_v3_3.html';
const shots=[{c:1.5,t:100/60},{c:30,t:269/60}];
(async()=>{
const browser=await chromium.launch({channel:'msedge',headless:false,chromiumSandbox:false,args:['--use-angle=vulkan','--disable-extensions','--disable-software-rasterizer','--no-sandbox','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows']});
try{
for(const mode of (args[1]||'movie,formal').split(',')){
 const original=mode.startsWith('formal');
 const p=await browser.newPage({viewport:{width:1920,height:1080}});
 p.on('pageerror',e=>console.log('ERROR',e.stack?.slice(0,500)));p.on('console',m=>{if(m.type()==='error')console.log('error',m.text().slice(0,500))});
 let html=original?read(main):load();
 if(args.includes('inspect'))html=require('./inspect-shader.cjs')(html,mode);
 if(args.includes('patch'))html=require('./patch-cuts.cjs')(html,mode);
 if(original&&!args.includes('inspect')&&!args.includes('patch'))await p.goto(require('url').pathToFileURL(path.resolve(main)).href,{waitUntil:'domcontentloaded'});
 else{await p.route('http://localhost/test',r=>r.fulfill({contentType:'text/html; charset=utf-8',body:html}));await p.goto('http://localhost/test',{waitUntil:'domcontentloaded'})}
 await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped||document.querySelector('#startupLog')?.textContent.includes('ERROR:'),null,{timeout:120000});
 const ready=await p.evaluate(()=>{const d=window.portalDebug,r=d?.getState().render;d?.setPaused(true);return [r?.ready,r?.renderer,r?.resolution,r?.errors,document.querySelector('#startupLog')?.textContent.slice(0,1200)]});
 console.log(mode,Date.now()-start,...ready);if(!ready[0]||!ready[1].includes('Vulkan'))throw Error('startup');
 if(original)await p.addScriptTag({content:read(src+'scene.js')});
 const ev=(fn,...rest)=>p.evaluate(fn,...rest);
 await p.addScriptTag({content:read('probe-env.js')});
 await eval('(async()=>{'+read(args[0]+'.js')+'})()');
 await p.close();
}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
