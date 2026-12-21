const fs=require('fs'),path=require('path'),os=require('os'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const frames=[];
 const current=path.join(__dirname,'../portal_realtime_v3_3.html'),backup=path.join(os.tmpdir(),'portal-before-analytic-optimization.html');
 for(const [version,file] of [process.argv[2]||(fs.existsSync(backup)?backup:current),current].entries()){
  const page=await browser.newPage({viewport:{width:129,height:97}});page.on('pageerror',e=>{throw e});
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t)});});
  await page.goto(pathToFileURL(file).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000,polling:100});
  frames.push(await page.evaluate(({reference,tilted})=>{
   const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);if(d.setAnalyticPass){if(!d.getState().render.analyticReady)throw Error('Analytic program unavailable');d.setAnalyticPass(!reference);}
   const initial=d.getState(),rows=[],image=name=>{d.renderOnce();const gl=d.gl,p=new Uint8Array(129*97*4);gl.readPixels(0,0,129,97,gl.RGBA,gl.UNSIGNED_BYTE,p);if(gl.getError())throw Error('GL error');rows.push({name,pixels:Array.from(p)})};
   for(const handedness of ['flip','preserve'])for(const mix of [0,.5,1]){
    const s=JSON.parse(JSON.stringify(initial));s.mouths[2].gluing={twist:37,handedness};d.setScene(s);d.setSettings({rayMix:mix,fov:70,doppler:true,colorShift:true});
    for(const [name,state,forward,time] of [
     ['front',{chart:0,q:[.9,.5,0]},[0,0,1],71],['past',{chart:0,q:[.9,.5,0]},[0,0,-1],-71],
     ['face',{chart:1,pair:1,q:[.8,.4,0]},[0,0,1],17],['empty',{chart:2,pair:1,q:[.3,.1,0]},[0,0,1],17],
     ['rim',{chart:1,pair:1,q:[1.99,0,0]},[.1,0,1],17]
    ]){d.setCamera({state,mode:'static',forward,up:[0,1,0],coordinateTime:time,properTime:0});image(`${handedness}/${mix}/${name}`);}
   }
   const I=[[1,0,0],[0,1,0],[0,0,1]],J=[[-1,0,0],[0,1,0],[0,0,-1]];
   d.setScene({params:{R:2,a:.3,h:.12},mouths:[{center:[0,0,3.6],basis:J,velocity:[.3,0,0],clock:.2},{center:[0,0,-3.6],basis:I,velocity:[.3,0,0],clock:-.3}],objects:[{id:'body',type:'sphere',chart:1,pair:0,position:[.8,0,0],velocity:[0,0,0],angles:[13,17,23],size:[.5,.5,.5],color:[1,.3,.1],time:0,proper:0}],camera:{state:{chart:0,q:[.5,.2,0]},mode:'static',forward:[0,0,1],up:[0,1,0],coordinateTime:0,properTime:0},settings:{rayMode:0,fov:90,doppler:true,colorShift:true}});
   image('moving mouths / sphere');
   // Nonparallel normals plus a steering clock: no closed inertial-loop assumption.
   for(const mix of [0,.5,1]){
    d.setScene(tilted);d.setSettings({rayMix:mix,fov:70});
    for(const [name,q,forward] of [['front',[.9,.5,0],[0,0,1]],['back',[.9,.5,0],[0,0,-1]],['axis',[0,0,0],[0,0,1]],['oblique',[.9,.5,0],[.35,0,1]]]){
     d.setCamera({state:{chart:0,q},mode:'static',forward,up:[0,1,0],coordinateTime:20,properTime:20});image('tilted-2deg/'+mix+'/'+name);
    }
   }
   return rows;
  },{reference:version===0,tilted:JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures/loop-tilted-2deg.json'),'utf8'))}));await page.close();
 }
 let changed=0,max=0;assert.equal(frames[0].length,frames[1].length);for(let j=0;j<frames[0].length;j++){const a=frames[0][j],b=frames[1][j];assert.equal(a.name,b.name);let above3=0;for(let i=0;i<a.pixels.length;i++){const v=Math.abs(a.pixels[i]-b.pixels[i]);if(v)changed++;if(v>3)above3++;max=Math.max(max,v);}assert(above3<10,`${a.name}: ${above3} changed channels`)}
 console.log({views:frames[0].length,changedChannels:changed,max});
 console.log('PASS: shortcut matches reference for both parities, twists, null/spacelike/intermediate rays, negative epochs, occupied/empty faces, near-rim rays and moving mouths');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
