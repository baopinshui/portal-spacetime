const path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:320,height:180}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);else window.testTick=cb;});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.testTick,null,{timeout:120000});
 console.log(await page.evaluate(()=>{
  const d=portalDebug,I=[[1,0,0],[0,1,0],[0,0,1]],near=(a,b)=>{if(Math.abs(a-b)>1e-8)throw Error(`${a} != ${b}`)};
  d.setScene({mouths:[{center:[100,100,0],basis:I,velocity:[0,0,0]},{center:[200,200,0],basis:I,velocity:[0,0,0]}],objects:[],camera:{state:{chart:0,q:[0,0,0]},forward:[0,0,-1],mode:'static',speed:1,coordinateTime:0},settings:{timeScale:1,keySmoothing:.2,mouseSmoothing:.2}});
  d.setPaused(false);testTick(1000);window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW'}));
  for(let i=1;i<=4;i++)testTick(1000+50*i);near(d.camera.state.q[2],-.2*Math.exp(-1));
  window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW'}));for(let i=5;i<=8;i++)testTick(1000+50*i);
  near(d.camera.state.q[2],-(.2-.2*(1-Math.exp(-1))*Math.exp(-1)));
  window.dispatchEvent(new Event('blur'));const z=d.camera.state.q[2];testTick(1450);testTick(1500);near(d.camera.state.q[2],z);
  const saved=d.getState();d.setScene({...saved,settings:{keySmoothing:0,mouseSmoothing:0}});d.setScene(saved);
  if(document.querySelector('#keySmoothing').value!=='0.2'||document.querySelector('#mouseSmoothing').value!=='0.2')throw Error('Settings round-trip');
  portalStudio.clean(true);window.mouseTurn=0;const look=d.camera.look.bind(d.camera);d.camera.look=(x,y,z)=>{window.mouseTurn+=x;return look(x,y,z)};
  testTick(1550);return 'PASS: real key events, exponential travel and release, blur clears residual, settings round-trip';
 }));
 await page.mouse.move(120,110);await page.mouse.down();await page.mouse.move(160,110);await page.mouse.up();
 console.log(await page.evaluate(()=>{const near=(a,b)=>{if(Math.abs(a-b)>1e-8)throw Error(`${a} != ${b}`)};
  near(mouseTurn,0);for(let i=1;i<=4;i++)testTick(1550+50*i);near(mouseTurn,.14*(1-Math.exp(-1)));
  for(let i=5;i<=8;i++)testTick(1550+50*i);near(mouseTurn,.14*(1-Math.exp(-2)));
  window.dispatchEvent(new Event('blur'));const old=mouseTurn;testTick(2000);testTick(2050);near(mouseTurn,old);
  return 'PASS: real pointer drag, exponential tail after release, no stale turn after blur';
 }));
 assert.deepStrictEqual(errors,[]);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
