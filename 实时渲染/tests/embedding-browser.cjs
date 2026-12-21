const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.join(__dirname,'..'),dir=path.join(root,'embedding/verification');fs.mkdirSync(dir,{recursive:true});
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:960,height:540}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(root,'portal_embedding_studio.html')).href+'#lesson');await page.waitForFunction(()=>window.portalEmbedding);
 const result=await page.evaluate(()=>{const s=portalEmbedding,doc=s.document();for(let i=0,t=0;i<doc.shots.length;t+=doc.shots[i++].duration){const state=s.seek(t+doc.shots[i].duration*.55);if(state.index!==i)throw Error('wrong chapter seek');const pixels=s.getFrame().getContext('2d').getImageData(0,0,1920,1080).data;if(!pixels.some((v,i)=>i%4!==3&&v>30))throw Error('empty chapter');}return {chapters:doc.shots.length,duration:doc.duration};});console.log(result);
 // Every illustration is rendered from the same public API used by export.
 const lesson=await page.evaluate(()=>portalEmbedding.document());let start=0;
 for(const shot of lesson.shots){const t=start+shot.duration*.75;start+=shot.duration;const png=await page.evaluate(t=>portalEmbedding.renderFrame(t,960,540).toDataURL().split(',')[1],t);fs.writeFileSync(path.join(dir,shot.id+'.png'),Buffer.from(png,'base64'));}
 const test=JSON.parse(fs.readFileSync(path.join(root,'examples/embedding-construction-test.json'),'utf8'));await page.evaluate(doc=>portalEmbedding.load(doc),test);
 for(const t of [0,7,11,15,19,23,31,38]){const png=await page.evaluate(t=>portalEmbedding.renderFrame(t,960,540).toDataURL().split(',')[1],t);fs.writeFileSync(path.join(dir,'construction-'+t+'.png'),Buffer.from(png,'base64'));}
 console.log(await page.evaluate(async()=>{const s=portalEmbedding;s.seek(15);const a=s.getFrame().toDataURL();s.seek(38);s.seek(0);s.seek(15);if(a!==s.getFrame().toDataURL())throw Error('nondeterministic seek');const doc=s.document();s.load(doc);s.seek(15);if(a!==s.getFrame().toDataURL())throw Error('JSON roundtrip differs');
  const blob=await s.exportVideo({start:14,end:14+4/60,width:320,height:180,download:false});if(blob.size<100)throw Error('empty video');return {deterministic:true,roundTrip:true,videoBytes:blob.size};}));
 await page.evaluate(doc=>portalEmbedding.load(doc),lesson);
 const handoff=await page.evaluate(()=>portalEmbedding.handoff()),old=await browser.newPage({viewport:{width:161,height:90}});old.on('pageerror',e=>errors.push(e.message));
 await old.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await old.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await old.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 const rows=[];for(const [width,height] of [[640,360],[1920,1080]]){
  const expected=await page.evaluate(({width,height})=>{const s=portalEmbedding,c=s.renderFrame(s.getStatus().total-1/60,width,height);return c.toDataURL().split(',')[1]},{width,height});
  await old.setViewportSize({width,height});const actual=await old.evaluate(doc=>{portalStudio.load(doc);portalStudio.seek(0,true);return portalStudio.getFrame().toDataURL().split(',')[1]},handoff);
  const compare=await page.evaluate(async({expected,actual,width,height})=>{async function pixels(data){const image=new Image();image.src='data:image/png;base64,'+data;await image.decode();const c=document.createElement('canvas');c.width=width;c.height=height;c.getContext('2d').drawImage(image,0,0);return c.getContext('2d').getImageData(0,0,width,height).data;}const a=await pixels(expected),b=await pixels(actual);let changed=0,max=0;for(let i=0;i<a.length;i++){const d=Math.abs(a[i]-b[i]);if(d)changed++;max=Math.max(max,d);}return {width,height,changedChannels:changed,maxDifference:max};},{expected,actual,width,height});
  rows.push(compare);fs.writeFileSync(path.join(dir,'handoff-new-'+width+'.png'),Buffer.from(expected,'base64'));fs.writeFileSync(path.join(dir,'handoff-old-'+width+'.png'),Buffer.from(actual,'base64'));assert.equal(compare.changedChannels,0,'handoff pixels differ');console.log(compare);
 }
 fs.writeFileSync(path.join(dir,'checks.json'),JSON.stringify({source:result,handoff:rows,pageErrors:errors},null,2));assert.deepStrictEqual(errors,[]);console.log('PASS: all chapters, construction stages, seek/JSON/video and pixel-identical handoff at 1080p');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
