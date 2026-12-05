const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const p=await b.newPage();await p.setViewportSize({width:320,height:180});await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await p.goto(pathToFileURL(path.resolve('portal_realtime_v3_3.html')).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{polling:100,timeout:180000});
 const result=await p.evaluate(()=>{const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);const I=[[1,0,0],[0,1,0],[0,0,1]];
  const common=document.getElementById('imageControls').contains(document.getElementById('transferQuality'))&&!document.getElementById('editMotionWrap').contains(document.getElementById('transferQuality'));
  d.setScene({params:{R:2,a:.3,h:.12},mouths:[{center:[-7,0,0],basis:I},{center:[7,0,0],basis:I}],objects:[],settings:{lightSpeed:1,transferEnabled:true},camera:{mode:'static',state:{chart:0,q:[7,0,5]},coordinateTime:0,properTime:0,forward:[0,0,-1],up:[0,1,0]}});
  const scale=document.getElementById('dynamicScale');scale.value='.5';// Use the exact serialized option value.
  scale.value='0.5';scale.dispatchEvent(new Event('change'));d.renderOnce();const half=d.getState().render.resolution;
  scale.value='1';scale.dispatchEvent(new Event('change'));d.renderOnce();const full=d.getState().render.resolution;
  const scene=d.getState();scene.mouths[1].motion={keys:[{tau:0},{tau:3,a:[.01,0,.02],omega:[0,.04,0]},{tau:6}]};d.setScene(scene);d.renderOnce();
  const gl=d.gl,texture=d.proper.texture,old=gl.texSubImage2D.bind(gl),image=gl.texImage2D.bind(gl);let uploads=0;for(const [name,fn] of [['texSubImage2D',old],['texImage2D',image]])gl[name]=function(...args){if(gl.getParameter(gl.TEXTURE_BINDING_2D)===texture)uploads++;return fn(...args);};
  const camera=d.getState().camera,frames=[];for(let i=0;i<12;i++){d.setCamera({...camera,coordinateTime:1+i/60});const start=performance.now();d.renderOnce();frames.push(performance.now()-start);}gl.texSubImage2D=old;gl.texImage2D=image;
  return {common,half,full,trajectoryUploads:uploads,frames,glError:gl.getError(),programs:d.getState().render.rendererPrograms};
 });
 assert(result.common);assert.deepEqual(result.half,[160,90]);assert.deepEqual(result.full,[320,180]);assert.equal(result.trajectoryUploads,0);assert.equal(result.glError,0);fs.writeFileSync('tests/artifacts/render-frame-state.json',JSON.stringify(result,null,2));console.log('PASS common controls, full/half output and zero trajectory reuploads during clock advance',JSON.stringify(result));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
