const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:1000,height:650}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.setContent('<style>body{margin:0;background:#101c2a}</style><canvas width="1000" height="650"></canvas>');for(const name of ['core','diagram'])await page.addScriptTag({content:fs.readFileSync(path.join(__dirname,'../studio',name+'.js'),'utf8')});
 console.log(await page.evaluate(()=>{const D=PortalDiagram,canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d'),params={R:2,a:.65,h:.45},actual={left:[1,-.65,-.45],opacity:0};let occluded=0,visible=0;
  const spec={fullSurface:true,keys:[{t:0,expand:1}],annotations:[{space:'surface',coordinates:'uv',patch:'throat',points:[[.375,0],[.375,1]],color:'#ff6688',width:5},{space:'surface',coordinates:'uv',patch:'throat',points:[[0,.5],[1,.5]],color:'#e7f577',width:4},{space:'surface',coordinates:'uv',patch:'b',points:[[0,.55],[1,.55]],color:'#65ffe6',width:4}]};
  function render(angles){ctx.fillStyle='#101c2a';ctx.fillRect(0,0,1000,650);const s=D.state(spec,1,actual,params);s.angles=angles;return D.draw(ctx,1000,650,s,actual,1);}
  for(const angles of [[0,0,0],[160,0,0],[-70,15,0]]){const view=render(angles);
   for(const patch of ['throat','a','b'])for(let u=0;u<1;u+=.025){const p=D.surfacePoint(patch,[u,.5],params),q=view.P(p);q.opposite=p.opposite;if(D.surfaceVisibility(view.P,q)<.8)occluded++;else visible++;}
  }
  if(!visible||!occluded)throw Error('missing visible/occluded segments');render([0,0,0]);window.surfacePreview={spec,params,actual,render};return {visible,occluded};
 }));
 const dir=path.join(__dirname,'../examples/diagram-surface-verification');fs.mkdirSync(dir,{recursive:true});
 for(const [name,angles] of [['front',[0,0,0]],['back',[160,0,0]]]){await page.evaluate(a=>surfacePreview.render(a),angles);await page.screenshot({path:path.join(dir,name+'.png')});}
 // Exercise optional full-surface UI and authored UV paths, then reload JSON.
 await page.setViewportSize({width:161,height:90});await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
 console.log(await page.evaluate(async()=>{const s=portalStudio,d=portalDebug,check=(v,m)=>{if(!v)throw Error(m)};check(d.getState().render.ready,'WebGL initialization');d.setPaused(true);const scene=d.getState();
  s.load({scene,timeline:{width:160,height:90,fps:60,shots:[{duration:3,diagram:{keys:[{t:0,expand:1,R:2,a:.65,h:.45}]}}]}});s.seek(1);check(!document.getElementById('studioFullSurface').checked,'completion enabled by default');document.getElementById('studioFullSurface').click();check(s.document().timeline.shots[0].diagram.fullSurface,'checkbox not saved');
  const authored={space:'surface',coordinates:'uv',patch:'throat',points:[[.375,0],[.375,1]],color:'#ff6688',width:4,start:0,drawDuration:1};s.addAnnotation(authored);
  let doc=s.document(),line=doc.timeline.shots[0].diagram.annotations[0];check(line?.coordinates==='uv'&&line.space==='surface','authored surface path missing');const points=JSON.stringify(line.points);s.load(doc);check(JSON.stringify(s.document().timeline.shots[0].diagram.annotations[0].points)===points,'annotation roundtrip');s.seek(1);const first=Array.from(s.getFrame().getContext('2d').getImageData(0,0,160,90).data);s.seek(2);s.seek(1);const second=Array.from(s.getFrame().getContext('2d').getImageData(0,0,160,90).data);check(JSON.stringify(first)===JSON.stringify(second),'nondeterministic surface seek');
  const video=await s.exportVideo({start:1,end:1+2/60,width:160,height:90,fps:60,download:false});check(video.size>100,'export');
  const q=scene.camera.state.q;let view;const original=PortalDiagram.draw;PortalDiagram.draw=(...args)=>{view=original(...args);return view};
  s.load({scene,timeline:{width:160,height:90,fps:60,shots:[{duration:3,camera:{mode:'static',path:[{t:0,position:q},{t:3,position:q.map((v,i)=>v+(i===0?.4:0))}]},diagram:{freezeBackground:false,dimBackground:false,keys:[{t:0,expand:0,rect:[.046,.055,.18,.3]},{t:2,expand:1,rect:[0,0,1/3,1]}]}}]}});
  const early=s.seek(.5),p0=d.camera.state.q.slice(),later=s.seek(1.5);check(later.mainTime===1.5&&early.mainTime===.5,'expanded overlay freezes background');check(d.camera.state.q[0]>p0[0],'camera did not move');
  const alpha=document.getElementById('studioCanvas').getContext('2d').getImageData(150,40,1,1).data[3];check(alpha===0,'undimmed background was covered');s.seek(2);check(Math.abs(view.rect.w-161/3)<1e-6&&view.rect.h===90,'animated left third layout');
  const movingVideo=await s.exportVideo({start:.5,end:.5+2/60,width:160,height:90,fps:60,download:false});check(movingVideo.size>100,'moving overlay export');return {authoredSurface:true,optionalFullSurface:true,jsonRoundtrip:true,deterministicSeek:true,movingUndimmedLayout:true,videoBytes:video.size,movingVideoBytes:movingVideo.size};
 }));assert.deepStrictEqual(errors,[]);console.log('PASS: authored UV curves, translucent occlusion, optional full surface, JSON and video');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
