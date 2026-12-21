const path=require("path"),fs=require("fs"),{chromium}=require(path.join(path.dirname(process.execPath),"../node_modules/playwright")),assert=require("assert");
const html=fs.readFileSync('portal_realtime_v3_3.html','utf8');
assert.doesNotMatch(html,/transferEnabled|光路复用|properMap|rayMapProgram|shiftSwatch/i);
assert.match(html,/#shiftStrip\{[^}]*linear-gradient\(/);
assert.doesNotMatch(html.replace(/#shiftStrip(?:\.openEnds)?\{[^}]*\}/g,''),/gradient\(/i);
(async()=>{
const url=require('url').pathToFileURL(path.resolve('portal_realtime_v3_3.html')).href;
const profile=fs.mkdtempSync(path.join(require('os').tmpdir(),'portal-workspace-'));
const b=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:false,ignoreDefaultArgs:true,viewport:null,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--no-sandbox','--remote-debugging-pipe','--no-first-run','--no-default-browser-check','--window-size=1510,960','--user-data-dir='+profile,url]});try{
const p=b.pages().find(p=>p.url()===url)||b.pages()[0],errors=[];
p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
p.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,300))});
await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped||document.getElementById('startupLog')?.textContent,null,{polling:250,timeout:180000});
const render=await p.evaluate(()=>window.portalDebug?.getState().render);
if(!render?.ready)throw Error(await p.locator('#startupLog').textContent()||'Startup failed');
console.log(render.renderer);assert.match(render.renderer,/Vulkan/);

if(process.env.SHOT)await p.screenshot({path:process.env.SHOT});
assert.strictEqual(await p.locator('#scenePreset').inputValue(),'classic');
await p.selectOption('#scenePreset','fixed');
const a=await p.locator('#size00').boundingBox();
await p.mouse.move(a.x+12,a.y+12);await p.mouse.down();await p.mouse.move(a.x+37,a.y+12,{steps:4});await p.mouse.up();
await p.waitForFunction(()=>portalDebug.geometry.R>2,null,{timeout:3000});
await p.locator('#undoPair').click();
const results=await p.evaluate(async()=>{
 const d=portalDebug,$=id=>document.getElementById(id),set=(id,v)=>{const el=$(id);el.value=v;el.dispatchEvent(new Event('change'))};
 const check=(cond,msg)=>{if(!cond)throw Error(msg+' / '+$('scaleHint').textContent+' / '+$('toast').textContent);};
 const close=(a,b)=>Math.abs(a-b)<1e-8;
 const g=d.gl;
 check(d.geometry.R===2,'undo drag');
 const opts=[...$('scenePreset').options];
 check(opts.map(o=>o.text).join('|')==='默认|惯性 Weyl 门|Weyl 门自穿|门的最一般情况|同步运动|等大探入|Weyl 门互穿|时间机器|单门翻转|超光速翻转|等大波|无限反传送门列|无限下落','preset list');
 for(const opt of opts){
  set('scenePreset',opt.value);d.setPaused(true);d.renderOnce();
  check($('scenePreset').value===opt.value&&g.getError()===0,opt.value);
  const s=d.getState().settings;
  check(s.fov===(s.tour?.hint?s.tour.views[0].fov:110)&&s.doppler&&s.colorShift,'view defaults '+opt.value);
  if(s.tour?.hint){
   const c=d.camera,scene=d.getState();
   check($('sceneAngles').children.length===s.tour.views.length,'bookmarks '+opt.value);
   if(opt.value==='machine'){
    const parts=d.segments.filter(x=>x.id==='incoming-lab-clock');
    check(parts.length===3&&parts[2].U[1]<-1,'clock transit');
    const out=parts[2],pass=out.O[0]+(-6.08-out.O[1])*out.U[0]/out.U[1];
    check(pass>229&&pass<240&&pass<(scene.mouths[1].center[2]-5.4)/.8,'flyby before entry');
   }
   if(opt.value==='flip'||opt.value==='horizon'){
    const [a,b]=d.proper.tracks;
    check(a.active&&!b.active&&close(a.controls(0).w[1],opt.value==='flip'?.31:1.16),'single flip');
   }
   if(opt.value==='horizon'){
    check(s.shiftTraceEnabled&&s.shiftTraceLimit===4096,'finite horizon trace');
    for(const j of [2,3]){
     $('sceneView'+j).click();
     check(c.mode==='free'&&close(c.beta,.65),'launch free observer');
     for(let k=0;k<340&&!c.frozen;k++)c.update(1/120,{});
     if(j===2)check(!c.frozen&&c.transitions===2&&c.state.chart===0,'exit horizon');
     else check(c.frozen&&c.lastAdvance.termination==='future-incomplete','blue branch');
    }
   }
   if(opt.value==='fall'){
    const arrivals=[];
    for(let j=0;j<1040;j++){
     const prev=c.state.chart;c.update(1/120,{});
     if(prev&&!c.state.chart)arrivals.push(j);
    }
    check(!c.frozen&&c.tetradError()<1e-8&&arrivals.length>=9&&arrivals.every((x,j)=>j<2||x-arrivals[j-1]<arrivals[j-1]-arrivals[j-2]),'repeated free fall '+arrivals);
   }
   if(d.geometry.development){
    const m=d.geometry.development;
    if(opt.value==='train'){
     check(close(m.clock(18),0)&&close(m.clock(0),-31.1),'paired epochs');
     const a=m.lift(60,1000),b=m.lift(60,1001);
     check(close(b.x-a.x,5.38)&&a.l===b.l&&close(b.epoch-a.epoch,18),'periodic continuation');
    }else{
     for(let n=-3;n<=3;n++){
      const t=16*2**n;
      check(close(m.lift(t,n).l,m.lift(t,n+1).l)&&m.lift(t/2,n).l<m.lift(t/2,n+1).l,'moving equality window');
     }
    }
    for(const n of [-1,0,1]){
     const o=m.lift(25,n),q=m.origin(o);q[0]-=o.l;
     const r=d.geometry.advance4({chart:0,q},25*m.c,[1,1,0,0],o.l*1.6);
     check(r.ok&&r.transitions===2&&r.state.lift.outside,'developed transit');
     const back=d.geometry.advance4(r.state,r.time,r.k.map(x=>-x),o.l*1.6);
     check(back.ok&&!back.state.lift.outside&&back.state.q.every((x,i)=>close(x,q[i]))&&close(back.time/m.c,25)&&close(back.state.ruler,1),'developed round trip');
    }
    for(const id of ['showBalls','showSigns','showBalls','showSigns']){$(id).click();d.renderOnce();check(!g.getError(),'developed markers');}
    $('developed').click();check(!d.geometry.development,'ordinary pair');
    $('developed').click();check(d.geometry.development,'restore chart');
   }
   await d.returnToSceneInitial();
   check(!c.frozen&&close(c.coordinateTime,scene.camera.coordinateTime)&&d.getState().settings.timeScale===0,'film reset '+opt.value);
  }
  if(opt.value==='motion-wave'){
   const [a,b]=d.proper.tracks;
   check(!a.active&&b.active&&!d.geometry.scales[0].e&&d.geometry.scales[1].e>0,'moving B only');
  }
  if(opt.value==='motion-wave'||opt.value==='sync'){
   const initial=d.proper,texture=initial.texture,frame=d.getState().render.frameCount;
   check(texture&&g.isTexture(texture),'motion texture ready');
   d.setCamera({...d.getState().camera,coordinateTime:3.43});
   $('showSigns').click();
   for(let j=0;j<6;j++)$('sceneInitial').click();
   const state=d.getState();
   check(state.camera.coordinateTime===0&&state.settings.timeScale===0&&state.settings.showSigns===s.showSigns,'reset state');
   check(state.render.frameCount===frame,'no stale frame on reset');
   check(d.proper===initial&&initial.texture===texture&&g.isTexture(texture),'reuse motion tracks and texture');
   d.renderOnce();check(!g.getError(),'render after repeated reset');
  }
  if(opt.value==='sync'){
   const [a,b]=d.proper.tracks;
   check(a.active&&b.active,'two moving mouths');
   const gap=b.m.center[0]-a.m.center[0];
   let min=Infinity,max=0,flip=0,roll=0,travel=0;
   for(let j=-120;j<=120;j++){
    const t=j*a.cycleDelta[0]/120,A=a.centerAt(t),B=b.centerAt(t);
    check(A.z.every((x,k)=>close(B.z[k]-x,k===1?gap:0)),'synchronized centers');
    check(A.F.every((v,k)=>v.every((x,l)=>close(x,(k%2?-1:1)*B.F[k][l]))),'frames after gluing');
    const [u,v]=ProperPortal.data(d.geometry,0,t).map(ProperPortal.unfold);
    check(['a','w','ad','wd'].every(k=>u[k].every((x,i)=>close(x,v[k][i])))&&close(u.H,v.H)&&close(u.Hd,v.Hd),'unfolded controls');
    const [r1,r2]=d.geometry.scales.map((scale,i)=>d.geometry.R*scale.b*(1+scale.e*Math.cos(scale.om*(i?B:A).tau+scale.phase)));
    check(close(r1,r2),'synchronized radii');
    min=Math.min(min,r1);max=Math.max(max,r1);
    flip=Math.max(flip,Math.hypot(A.w[0],A.w[1]));roll=Math.max(roll,Math.abs(A.w[2]));
    travel=Math.max(travel,Math.abs(A.z[1]-a.m.center[0]));
   }
   check(close(min,1.8)&&close(max,2.2)&&flip>.5&&roll>.2&&travel>.35,'combined motion');
   // Face rays must emerge translated with their direction and energy intact.
   const q=d.camera.state.q,t=3.43,scale=Math.tan(s.fov*Math.PI/360)/1912;
   for(const [x,y,i] of [[520,497,0],[586,497,0],[663,497,0],[1380,497,1],[1330,458,1]]){
    const v=[(2*x+1-1912)*scale,(994-2*y-1)*scale,-1],k=[-1,...v.map(x=>x/Math.hypot(...v))];
    const hit=d.geometry.intersectMouth4(i,q,t,k,12);
    check(hit?.face,'expected face hit '+x);
    const len=hit.t+.7,r=d.geometry.advance4({chart:0,q},t,k,len);
    check(r.ok&&r.transitions===2&&!r.state.chart,'direct transit '+x);
    check(r.k.every((z,j)=>Math.abs(z-k[j])<1e-6)&&Math.abs(r.state.ruler-1)<1e-6,'direction and frequency '+x);
    check(Math.abs(r.time-t+len)<1e-6&&r.state.q.every((z,j)=>Math.abs(z-q[j]-len*k[j+1]-(j===0?(i?-gap:gap):0))<1e-6),'translated event '+x);
   }
  }
 }
 set('scenePreset','coaxial');set('size01',.05);
 check(close(d.geometry.a,.05)&&close(d.geometry.h,.1/Math.PI),'flat cut linkage');
 set('scenePreset','sync');
 const beforeEdit=d.proper;
 set('size01',.17);
 check(close(d.geometry.h,.34/Math.PI)&&$('size02').readOnly,'accelerating pair linkage');
 set('scenePreset','fixed');set('scenePreset','sync');
 check(close(d.geometry.a,.17)&&d.proper!==beforeEdit,'reload edited moving draft');
 $('sceneInitial').click();
 check(d.proper===beforeEdit&&close(d.geometry.a,.09)&&$('undoPair').disabled,'reset edited moving pair');
 d.renderOnce();check(g.isTexture(d.proper.texture)&&!g.getError(),'render restored moving pair');
 set('scenePreset','classic');set('objectSelect','mouth2');set('size01',.27);
 check(d.geometry.shapes[1].a===.27&&d.geometry.a===.3,'pair isolation');
 $('loopEnabled').click();set('size00',1.7);
 check(close(d.geometry.scales[3].b,2/1.7),'keep opposite radius');
 set('size01',.24);set('size12',.1);
 check(close(d.geometry.shapes[1].h,.085),'B to A');
 set('objectSelect','mouth0');set('size10',1.85);
 check(close(d.geometry.a,.3*2/1.85)&&d.geometry.shapes[1].R===1.7,'symmetric edit');
 set('scenePreset','fixed');d.setPaused(true);
 d.setCamera({...d.getState().camera,coordinateTime:12.5,state:{chart:0,q:[1,1,10]}});
 set('size00',2.15);$('cameraInitial').click();
 check(d.camera.coordinateTime===12.5&&d.geometry.R===2.15&&d.camera.state.q[2]===11.6,'camera reset');
 $('sceneInitial').click();
 check(d.camera.coordinateTime===0&&d.geometry.R===2&&d.getState().settings.timeScale===0,'scene reset');
 const markers=()=>d.segments.filter(s=>s.id.startsWith('marker')).length;
 const all=markers();$('showSigns').click();check(markers()>0&&markers()<all,'balls');
 $('showBalls').click();check(markers()===0,'no markers');
 set('power',2000);$('view').dispatchEvent(new WheelEvent('wheel',{deltaY:-100}));check(d.camera.speed>2000,'speed');
 $('modeFree').click();set('power',.000001);$('view').dispatchEvent(new WheelEvent('wheel',{deltaY:100}));
 check(d.camera.acceleration<.000001&&d.camera.acceleration>0,'acceleration');
 set('scenePreset','classic');check(d.geometry.shapes[1].a===.24,'restore draft');
 set('objectSelect','mouth2');$('motionSpin').click();$('applyObject').click();
 const deadline=performance.now()+15000;
 while(!d.proper.pairs[1]&&performance.now()<deadline)await new Promise(resolve=>requestAnimationFrame(resolve));
 check(d.proper.pairs[1]&&!d.proper.pairs[0]&&close(d.geometry.shapes[1].h,.48/Math.PI),'spin '+$('editorMessage').textContent);
 set('scenePreset','fixed');d.setPaused(true);$('sceneInitial').click();
 set('fovValue',75);check(d.getState().settings.fov===75,'FOV');set('fovValue',110);
 for(const scale of [1.5,2,1]){set('dynamicScale',scale);check(d.getState().settings.dynamicScale===scale,'output scale');}
 
const ref=d.getState();delete ref.render;
ref.objects=[];ref.settings.showBalls=ref.settings.showSigns=false;
ref.params={R:1.7,a:.24,h:.085};ref.mouths[1].weylScale=2/1.7;

const dual=structuredClone(ref);
dual.mouths[0].pairShape=ref.params;
dual.params={R:2,a:.3,h:.12};
dual.mouths.unshift(...[-100,-120].map(x=>({...ref.mouths[0],center:[x,0,0]})));
function trace(doc){
 d.setScene(doc);
 let r=d.geometry.advance4({chart:0,q:[doc.mouths.at(-2).center[0],0,2]},0,[1,0,0,-1],2.6);
 if(!r.ok||r.transitions!==2)throw Error(JSON.stringify(r));
 d.renderOnce();
 const g=d.gl,w=g.drawingBufferWidth,h=g.drawingBufferHeight,px=new Uint8Array(w*h*4);
 g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,px);
 if(g.getError())throw Error('WebGL error');
 return {r,px};
}
const {r,px}=trace(ref),other=trace(dual);
 check(px.some((v,i)=>i%4!==3&&v>0),'nonempty frame');
 let changed=0,total=0;for(let i=0;i<px.length;i++){if(px[i]!==other.px[i])changed++;total+=Math.abs(px[i]-other.px[i]);}
 for(const h of [0,.36]){
 const doc=structuredClone(dual);delete doc.mouths[3].weylScale;
 doc.params.h=h;doc.mouths[2].pairShape.h=h;
 d.setScene(doc);d.renderOnce();check(!g.getError(),'special geometry '+h);
 }
 await d.loadDocument(ref);check($('scenePreset').value==='imported','import');
 d.setCamera({...ref.camera,coordinateTime:31});
 await d.returnToSceneInitial();
 check(d.camera.coordinateTime===ref.camera.coordinateTime&&d.getState().settings.timeScale===0,'import rewind');
 await d.loadDocument({scene:ref,timeline:{fps:60,width:320,height:180,shots:[{duration:1,timeScale:1}]}});
 const start=PortalStudioCore.snapshot(d.camera);
 portalStudio.seek(.5);
 await d.returnToSceneInitial();
 check(portalStudio.time===0&&!portalStudio.playing&&JSON.stringify(PortalStudioCore.snapshot(d.camera))===JSON.stringify(start),'storyboard rewind');
 portalStudio.clear();
 check(!portalStudio.timeline&&d.getState().settings.timeScale===0,'exit storyboard');
 return {cpu:JSON.stringify(r)===JSON.stringify(other.r),changed,total,n:px.length};
});
console.log(results);
assert(results.cpu);assert.strictEqual(results.changed,0);assert.deepStrictEqual(errors,[]);
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})
