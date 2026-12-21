const fs=require('fs'),path=require('path'),assert=require('assert'),{chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
// Test parameter state and program reuse with cheap kernels. Actual kernels
// are independently checked by proper-gpu and common-flat-gpu-metric.
let html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8').replace('window.portalDebug={getState,','window.portalDebug={checkResultSceneForTest:elasticCheckScene,getState,');
html=html.replace(/(<script id="([^"]+)" type="x-shader\/x-(vertex|fragment)">)[\s\S]*?(<\/script>)/g,(_,tag,id,type,end)=>{
 if(id==='vertexShader')return _;
 const source=type==='vertex'?(id==='mapFiniteVertexShader'?'out vec4 outColor,properOutK,properOutMeta,properOutSolid;void main(){gl_Position=vec4(0.,0.,0.,1.);gl_PointSize=1.;outColor=properOutK=properOutMeta=properOutSolid=vec4(0.);}':'void main(){gl_Position=vec4(2.,2.,2.,1.);}'):'out vec4 outColor;void main(){outColor=vec4(.2,.3,.4,1.);}';
 return tag+'#version 300 es\nprecision highp float;\n'+source+end;
});
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=d3d11','--enable-gpu','--disable-software-rasterizer']});try{
 const page=await browser.newPage({viewport:{width:32,height:32}});await page.goto('about:blank');await page.setContent(html);await page.waitForFunction(()=>portalDebug?.getState().render.ready||portalDebug?.getState().render.stopped);
 const rows=await page.evaluate(async()=>{const d=portalDebug;if(!d.getState().render.ready)throw Error(JSON.stringify(d.getState().render));d.setPaused(true);const I=[[1,0,0],[0,1,0],[0,0,1]],base=[{center:[-20,0,0],basis:I},{center:[20,6,0],basis:I}],rows=[];
 const record=label=>rows.push({label,params:d.getState().params,h:d.geometry.h,a:d.geometry.a,inputDisabled:document.getElementById('ph').disabled,rangeDisabled:document.getElementById('rh').disabled,compiles:d.getState().render.finiteCompileCount});
 d.setScene({params:{R:2,a:.3,h:.45},mouths:base,objects:[]});record('inertial');
 const moving=base.map((m,i)=>i?{...m,motion:{mode:'loop',keys:[{tau:0,omega:[0,.08,0]},{tau:80,omega:[0,.08,0]}]}}:m);
 d.setScene({params:{R:2,a:.3,h:.12},mouths:moving,objects:[]});record('moving-import');
 d.setParams({a:.5,h:.04});record('moving-resize');d.setParams({h:.8});record('moving-h-only');
 d.setParams({a:0,h:0});record('thin');d.setParams({a:.3});record('finite-again');
 let rejected=false;try{d.checkResultSceneForTest({params:{R:2,a:.3,h:.12},mouths:moving},1);}catch(e){rejected=e.message.includes('旧度规');}if(!rejected)throw Error('Old-metric offline results must not silently use the new metric');
 d.setScene({mouths:base,objects:[],params:{a:.3,h:.45}});record('inertial-again');await d.prepareRenderer();return rows;});
 for(const r of rows){assert.equal(r.params.h,r.h);assert.equal(r.params.a,r.a);if(r.label.startsWith('inertial')){assert.equal(r.h,.45);assert(!r.inputDisabled&&!r.rangeDisabled);}else{assert(r.inputDisabled&&r.rangeDisabled);assert.equal(r.h,2*r.a/Math.PI);}assert.equal(r.compiles,rows[0].compiles);}
 console.log('PASS inertia-only free ratio, a-preserving motion lock, imports, edits, zero thickness, program reuse',rows);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});
