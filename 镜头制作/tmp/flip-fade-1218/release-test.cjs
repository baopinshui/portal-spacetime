// Exercise the unmodified release. Debug 10 returns log2(nu_src/nu_obs),
// termination status, steps and emitter row in an RGBA32F target.
const path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(process.execPath,'../..')]}));
const root=path.resolve(__dirname,'../..');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,
  chromiumSandbox:!process.argv.includes('--no-sandbox'),
  args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-extensions']});
 try{
  const page=await browser.newPage({viewport:{width:1920,height:1080}});
  page.setDefaultNavigationTimeout(240000);await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href);
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:240000});
  await page.evaluate(()=>portalDebug.setPaused(true));
  await page.addScriptTag({path:path.join(root,'examples/weyl-flight/src/scene.js')});
  const results=await page.evaluate(timeFrames=>{
   const d=portalDebug,gl=d.gl,W=1920,H=1080,renderer=d.getState().render.renderer;
   if(!renderer.includes('Vulkan')||!gl.getExtension('EXT_color_buffer_float'))throw Error(renderer);
   const texture=gl.createTexture(),fb=gl.createFramebuffer();
   gl.bindTexture(gl.TEXTURE_2D,texture);
   gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,W,H);
   gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
   gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('RGBA32F');
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   function frame(c,t){
    const doc=flight(c);
    delete doc.mouths[1].pulse;doc.mouths[1].weylScale=.5;doc.camera=cameraAt(t,c);
    d.setScene(doc);d.setPaused(true);
    // The camera in the original shot has no marker spheres in front.
    for(const s of d.segments)if(c<100&&s.id.startsWith('marker')&&s.type==='sphere')s.size=[1e-6,1e-6,1e-6];
   }
   function read(x,y,limit,ruler=1,hard=false){
    if(ruler!=null)d.camera.state.ruler=ruler;
    d.setSettings({debug:10,shiftBWLimit:limit||64,shiftCutoff:!!limit,shiftTraceEnabled:hard,shiftTraceLimit:hard?64:4096});
    const rect=[x,H-1-y,1,1],v=new Float32Array(4);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
    d.renderOnce({size:[W,H],origin:[0,0],rect});
    gl.readPixels(...rect,gl.RGBA,gl.FLOAT,v);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    if(gl.getError())throw Error('GPU readback');
    return Array.from(v);
   }
   const cases=[];
   function check(x,y,ruler=1){cases.push([3,64,0].map(limit=>read(x,y,limit,ruler)))}
   frame(1.5,100/60);check(690,539);check(691,539);
   frame(30,269/60);check(224,539);const stopped=read(224,539,64,1,true);check(224,539,2**175);check(248,503);check(248,576);
   check(135,539);check(304,539);
   const ui=id=>document.getElementById(id);
   ui('unlimitedShift').click();ui('shiftTraceLimit').value=128;ui('shiftTraceLimit').dispatchEvent(new Event('change'));
   ui('shiftBWLimit').value=16;ui('shiftBWLimit').dispatchEvent(new Event('change'));
   const state=d.getState();d.setScene(state);const cfg=d.getState().settings;
   // Timing is opt-in. A synchronous centre read after every draw measures
   // complete frames including submission and readback, not monitor refresh.
   const rates=[];
   function timeView(label){
    if(!timeFrames)return;
    d.setSettings({debug:0,shiftTraceEnabled:false,transferEnabled:false});
    const pixel=new Uint8Array(4),ms=[];
    for(let j=-3;j<24;j++){
     const a=performance.now();
     d.renderOnce();gl.readPixels(W/2,H/2,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
     if(j>=0)ms.push(performance.now()-a);
    }
    const mean=ms.reduce((s,v)=>s+v)/ms.length;ms.sort((a,b)=>a-b);
    rates.push({label,size:[gl.drawingBufferWidth,gl.drawingBufferHeight],fps:+(1000/mean).toFixed(2),p50ms:ms[12],p95ms:ms[22],err:gl.getError()});
   }
   const trapped=[];
   for(const [ratio,offset,roll,block] of [[.5,0,0,false],[.67,.16,.45,false],[.39,.05,.77,false],[.5,0,0,true]]){
    const a=flight(1.5),B=a.mouths[1],l=Math.cos(roll),s=Math.sin(roll);
    delete B.pulse;B.weylScale=ratio;B.center=[offset,0,-6];B.velocity=[0,0,0];B.basis=[[-l,s,0],[s,l,0],[0,0,-1]];
    a.camera.state.q=[0,0,-1.5];a.camera.forward=[0,0,1];
    if(block)a.objects.push({...a.objects[1],id:'block',name:'block',position:[0,0,-3],size:[.25,.25,.25]});
    d.setScene(a);d.setPaused(true);
    if(!block&&ratio===.5)timeView('static 2:1');
    trapped.push([read(959,539,64),read(1240,539,64)]);
   }
   frame(299792458,5);
   timeView('self-crossing c=299792458');
   const wide=Array.from({length:14},(_,i)=>read(80+i*120,539,64));
   function field(){
    const size=[384,216],rect=[0,0,...size],v=new Float32Array(4*size[0]*size[1]);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);d.renderOnce({size,rect,origin:[0,0]});
    gl.readPixels(...rect,gl.RGBA,gl.FLOAT,v);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    const failures=[],stats=[0,0,0,0,0,0];let max=0;
    for(let i=0;i<v.length;i+=4){
     stats[v[i+1]]++;
     if(v[i+1]&&failures.length<4)failures.push([i/4%384,Math.floor(i/1536)]);
     max=Math.max(max,v[i+2]);
    }
    return {stats,failures,max};
   }
   const fields=[field()];frame(299792458,-2);read(15,15,64);fields.push(field());
   const body=flight(1.5);
   delete body.mouths[1].pulse;Object.assign(body.mouths[1],{weylScale:.5,velocity:[0,0,0],center:[0,0,6]});
   d.setScene(body);d.setPaused(true);const clocks=[];
   for(const [chart,q,forward,ruler] of [[0,[3,0,-1.5],[1,0,0],.125],[0,[0,0,-1.5],[0,0,1],.5],[1,[0,0,0],[.65,0,1],2],[3,[0,0,0],[1,0,0],.25]]){
    d.setCamera({state:{chart,q,ruler},mode:'static',coordinateTime:5,properTime:7,forward,up:[0,1,0]});
    const sample=()=>read(959,539,64,null),before=d.getState(),on=sample();
    ui('clockShift').click();const off=sample(),after=d.getState();
    ui('normalizeClock').click();ui('clockShift').click();const reset=sample(),now=d.getState();
    clocks.push([chart,before.scale.ruler,on,off,reset,now.scale.ruler,
     JSON.stringify(before.camera)===JSON.stringify(after.camera),
     now.camera.properTime===before.camera.properTime&&now.camera.coordinateTime===before.camera.coordinateTime&&JSON.stringify(now.camera.U)===JSON.stringify(before.camera.U)]);
   }
   // With beta=.6, D_forward=2. A -> B in the backwards trace supplies
   // another factor .5. Ignoring just the camera should leave D=1 on axis.
   function moving(ruler){
    d.setCamera({state:{chart:0,q:[0,0,-3.3],ruler},mode:'free',coordinateTime:5,properTime:7,
     U:[1.25,0,0,.75],E:[[0,-1,0,0],[0,0,1,0],[.75,0,0,1.25]],forward:[0,0,1],up:[0,1,0]});
   }
   function colors(){
    const size=[320,180],rect=[0,0,...size],v=new Uint8Array(4*size[0]*size[1]);
    d.setSettings({debug:0,clockShift:ui('clockShift').checked});
    d.renderOnce({size,rect,origin:[0,0]});gl.readPixels(...rect,gl.RGBA,gl.UNSIGNED_BYTE,v);
    return v;
   }
   moving(1);const reference=colors(),axis=read(959,539,64,null);
   const diff=v=>v.reduce((n,x,i)=>n+(x!==reference[i]),0);
   const rebase=[2**12,2**-12].map(S=>{
    moving(S);const cast=diff(colors());ui('clockShift').click();const ignored=diff(colors()),centre=read(959,539,64,null);
    const carry=d.getState().scale.ruler;ui('normalizeClock').click();ui('clockShift').click();
    const reset=diff(colors()),state=d.getState();
    return {S,cast,ignored,reset,carry,centre,U:state.camera.U,tau:state.camera.properTime};
   });
   return {renderer,cases,stopped,trapped,wide,fields,clocks,rates,rebase,axis,limits:[cfg.shiftTraceEnabled,cfg.shiftTraceLimit,cfg.shiftBWLimit,cfg.shiftDisplayLimit]};
  },process.argv.includes('--time'));
  if(results.rates.length)console.log('completion',JSON.stringify(results.rates));
  for(const [a,b,c] of results.cases){
   assert.deepEqual(a,b);assert.deepEqual(b,c);assert.equal(a[1],0);
   assert.ok(a.every(Number.isFinite));
  }
  const [l,r,large,recovered,red1,red2,axial,blue]=results.cases.map(c=>c[0][0]);
  assert.ok(Math.abs(2**l-8.255)<.01&&Math.abs(2**r-8.269)<.01);
  assert.ok(large>128&&Math.abs(large-recovered-175)<.0001&&Math.abs(recovered)<1);
  assert.ok(red1>6&&red2>6&&axial>128&&blue< -6);
  console.log(results.renderer,results.cases.map(c=>c[0]),results.stopped,results.limits);
  assert.equal(results.stopped[1],5);assert.deepEqual(results.limits,[true,128,16,2]);
  console.log('returns',JSON.stringify(results.trapped),'high',JSON.stringify(results.wide));
  for(const [inside,outside] of results.trapped.slice(0,3)){
   assert.equal(inside[3],-2);assert.equal(inside[1],0);assert.ok(inside[2]<4);
   assert.equal(outside[1],0);assert.notEqual(outside[3],-2);
  }
  assert.ok(results.trapped[3][0][3]>=0);
  console.log(JSON.stringify(results.fields));
  assert.ok(results.wide.every(x=>x[1]===0));
  assert.ok(results.fields.every(x=>!x.failures.length));
  console.log('clocks',JSON.stringify(results.clocks));
  for(const [chart,S,on,off,reset,normalized,preserved,stable] of results.clocks){
   assert.equal(on[1],0);assert.deepEqual(on.slice(1),off.slice(1));
   assert.ok(Math.abs(off[0]-on[0]-Math.log2(S))<2e-5);
   assert.deepEqual(off,reset);assert.ok(Math.abs(normalized-1)<1e-12&&preserved&&stable);
  }
  assert.ok(Math.abs(results.clocks[1][3][0]-1)<.00001);
  console.log('moving',JSON.stringify(results.rebase));
  for(const m of results.rebase){
   assert.ok(m.cast>0&&m.reset===0&&m.ignored===0&&m.carry===m.S);
   assert.deepEqual(m.centre,results.axis);assert.ok(Math.abs(m.centre[0])<.0001&&m.centre[2]===3);
   assert.ok(m.tau===7&&Math.abs(m.U[3]-.75)<1e-10);
  }
  if(process.argv.includes('--panel'))await page.locator('#clockSettings').screenshot({path:path.join(root,'tmp/weyl-unified/clock-test.png')});
  await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href+'?model=pocket');
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:240000});
  const pocket=await page.evaluate(()=>{
   const d=portalDebug,ui=id=>document.getElementById(id);
   d.setPaused(true);
   d.setCamera({state:{chart:3,q:[0,0,0]},forward:[1,0,0],up:[0,1,0],chartScale:4,coordinateTime:-4,properTime:3});
   const read=()=>{
    d.renderOnce();
    const gl=d.gl,p=gl.getParameter(gl.CURRENT_PROGRAM),s=d.getState();
    return [gl.getUniform(p,gl.getUniformLocation(p,'uLogRuler')),s.weyl.carriedScale,s.camera.properTime,s.settings.clockShift,gl.getError()];
   };
   const a=read();ui('clockShift').click();const b=read();
   ui('normalizeClock').click();ui('clockShift').click();return [a,b,read()];
  });
  console.log('pocket',pocket);
  assert.ok(pocket[0][0]===2&&pocket[1][0]===.5&&pocket[2][0]===.5&&Math.abs(pocket[2][1]-1)<1e-12);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

