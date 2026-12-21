// Compare continuation against a fresh trace from the eye, including budget
// exhaustion and a portal arrangement with three or more successive exits.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const probe=`window.transferProbe=function(){const w=32,h=18;properMapResize(w,h);properMapPass=1;properMapAspect=h/w;const layers=[];for(let layer=0;layer<3;layer++){properMapCompute(properPrograms.mapFinite,layer);const outputs=properMapTarget.buffers.map(b=>{const a=new Float32Array(w*h*4);gl.bindBuffer(gl.COPY_READ_BUFFER,b);gl.getBufferSubData(gl.COPY_READ_BUFFER,0,a);return [...a];});gl.bindBuffer(gl.COPY_READ_BUFFER,null);layers.push(outputs);}properMapPass=0;return {layers,error:gl.getError()};};`;
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const source=fs.readFileSync('portal_realtime_v3_3.html','utf8').replace('window.portalDebug={',probe+'window.portalDebug={'),results=[];
 for(const restart of [true,false]){
  const p=await b.newPage();await p.setViewportSize({width:64,height:36});p.on('pageerror',e=>console.error(e));await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  await p.goto('about:blank');await p.setContent(restart?source.replaceAll('if(uProperMapHop>1){','if(false){'):source);
  await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{polling:100,timeout:180000});assert(await p.evaluate(()=>portalDebug.getState().render.ready));
  const rows=await p.evaluate(()=>{const d=portalDebug,I=[[1,0,0],[0,1,0],[0,0,1]],B=[[-1,0,0],[0,1,0],[0,0,-1]],rows=[];d.setPaused(true);
   for(const motion of ['static','spin','acceleration'])for(const mix of [0,.5,1])for(const budget of [8,512]){
    const keys=motion==='spin'?[{tau:0,omega:[0,.02,0]},{tau:2*Math.PI/.02,omega:[0,.02,0]}]:[{tau:0},{tau:3,a:[0,0,.01]},{tau:6},{tau:9,a:[0,0,-.01]},{tau:12}];
    d.setScene({params:{R:2,a:.3,h:.12},mouths:[{center:[0,0,0],basis:I},{center:[0,0,5],basis:B,...(motion==='static'?{}:{motion:{mode:motion==='spin'?'loop':'once',keys}})}],objects:[],settings:{lightSpeed:1,rayMix:mix,budget,fov:20,transferEnabled:false},camera:{mode:'static',state:{chart:0,q:[0,0,2]},forward:[0,0,-1],up:[0,1,0],coordinateTime:4,properTime:0}});
    d.renderOnce();rows.push({motion,mix,budget,...transferProbe()});
   }return rows;});results.push(rows);await p.close();console.log('CAPTURED',restart?'restart':'continuation');
 }
 const report=[];for(let i=0;i<results[0].length;i++)for(let layer=0;layer<3;layer++){
  const a=results[0][i],b=results[1][i],x=a.layers[layer],y=b.layers[layer];assert.equal(a.error,0);assert.equal(b.error,0);let valid=0,pathMismatch=0,maxRelative=0;
  for(let j=0;j<x[2].length;j+=4){if(Math.floor(x[2][j])!==Math.floor(y[2][j])||(x[2][j]>0&&(x[2][j+1]!==y[2][j+1]||x[2][j+3]!==y[2][j+3])))pathMismatch++;
   if(x[2][j]<=0)continue;valid++;for(let k=0;k<2;k++)for(let c=0;c<4;c++){assert(Number.isFinite(y[k][j+c]));maxRelative=Math.max(maxRelative,Math.abs(x[k][j+c]-y[k][j+c])/(1+Math.abs(x[k][j+c])));}
  }report.push({motion:a.motion,mix:a.mix,budget:a.budget,layer,valid,pathMismatch,maxRelative});
 }
 fs.writeFileSync('tests/artifacts/transfer-continuation.json',JSON.stringify(report,null,2));for(const r of report){assert.equal(r.pathMismatch,0,JSON.stringify(r));assert(r.maxRelative<2e-4,JSON.stringify(r));}assert(report.some(r=>r.layer===2&&r.valid>0));console.log('PASS',JSON.stringify(report));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
