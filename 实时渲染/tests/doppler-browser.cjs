const assert=require('assert'),path=require('path'),{pathToFileURL}=require('url');
let playwright;try{playwright=require('playwright');}catch{playwright=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));}
(async()=>{
  const browser=await playwright.chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:129,height:129},deviceScaleFactor:1}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
    await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit',timeout:120000});
    await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
    const results=await page.evaluate(()=>{
      const debug=portalDebug;if(!debug.getState().render.ready)throw Error(JSON.stringify(debug.getState().render));debug.setPaused(true);
      const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[100,100,0],basis:I,velocity:[0,0,0]},{center:[200,200,0],basis:I,velocity:[0,0,0]}];
      function setup(v,chart=0){
        debug.setScene({params:{R:2,a:.16,h:1.2},mouths,objects:[{id:'emitter',name:'emitter',type:'sphere',chart,position:chart?[0,0,-.5]:[0,0,-8],velocity:[0,0,v],angles:[0,0,0],size:chart?[.1,.1,.1]:[1.5,1.5,1.5],color:[.12,.08,.04],style:0,time:0,proper:0}],camera:{state:{chart,q:chart?[0,0,1]:[0,0,0]},mode:'static',forward:[0,0,-1],up:[0,1,0],coordinateTime:0},settings:{rayMode:0,exposure:.5,debug:0,doppler:false,colorShift:false}});
      }
      function sample(doppler,colorShift){debug.setSettings({doppler,colorShift});debug.renderOnce();const bytes=new Uint8Array(4),gl=debug.gl;gl.readPixels(64,64,1,1,gl.RGBA,gl.UNSIGNED_BYTE,bytes);if(gl.getError())throw Error('GL error');return Array.from(bytes.slice(0,3));}
      const result=[];for(const v of [0,.6,-.6]){setup(v);result.push({v,base:sample(false,false),brightness:sample(true,false),color:sample(false,true),both:sample(true,true)});if(debug.getState().camera.U.slice(1).some(x=>Math.abs(x)>1e-12))throw Error('Observer must be stationary');}
      setup(.2,1);result.push({v:.2,chart:1,base:sample(false,false),brightness:sample(true,false)});
      for(const v of [.6,-.6]){setup(v);debug.setSettings({brightnessMin:.75,brightnessMax:1.25});result.push({v,range:[.75,1.25],base:sample(false,false),brightness:sample(true,false)});}
      setup(.6);debug.setScene({settings:{doppler:false,colorShift:true}});const saved=debug.getState();debug.setScene({settings:{doppler:true,colorShift:false}});debug.setScene(saved);
      if(document.querySelector('#colorShift').getAttribute('aria-pressed')!=='true'||document.querySelector('#doppler').getAttribute('aria-pressed')!=='false')throw Error('Independent settings round-trip failed');
      document.querySelector('#doppler').click();if(!debug.getState().settings.colorShift||!debug.getState().settings.doppler)throw Error('Brightness switch altered color switch');
      document.querySelector('#colorShift').click();if(debug.getState().settings.colorShift||!debug.getState().settings.doppler)throw Error('Color switch altered brightness switch');
      // Simultaneity pictures have spacelike rays and no photon frequency ratio.
      debug.setSettings({rayMode:1});const off=sample(false,false),on=sample(true,true);if(JSON.stringify(off)!==JSON.stringify(on))throw Error('Spacelike rays were assigned a photon frequency');
      return result;
    });
    const linear=p=>p.map(c=>-Math.log(1-Math.pow(c/255,2.2))/.5),lum=p=>p[0]*.3+p[1]*.6+p[2]*.1;
    for(const r of results){const D=Math.sqrt((1+r.v)/(1-r.v)),range=r.range||[.5,2],expected=Math.max(range[0],Math.min(range[1],D**3)),ratio=lum(linear(r.brightness))/lum(linear(r.base));assert(Math.abs(ratio/expected-1)<.06,`v=${r.v}: D³ measured ${ratio}, expected ${expected}`);if(r.color){const color=linear(r.color),base=linear(r.base);assert(Math.abs(lum(color)/lum(base)-1)<.05,'Color-only shift changed normalized brightness');const combined=lum(linear(r.both))/lum(color);assert(Math.abs(combined/expected-1)<.08,'Combined controls do not compose');}}
    assert.deepStrictEqual(results[0].base,results[0].color,'Unit frequency shift must preserve RGB');
    assert(results[1].color[2]>results[1].color[0],'Approach must blueshift');
    assert(results[2].color[0]>results[2].color[2],'Recession must redshift');
    assert.deepStrictEqual(errors,[]);console.log(JSON.stringify(results,null,2));
    console.log('PASS: stationary observer / moving emitter D³, throat emitter, independent RGB shift, combined effects, settings round-trip, spacelike exclusion');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
