// Offline JS/DOM test double, not browser automation. GPU shaders are separately
// compiled with glslangValidator; this test does not claim visual/browser QA.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=__dirname,html=fs.readFileSync(path.join(root,'preview.html'),'utf8');
const data=html.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1];
const js=html.match(/<\/script><script>([\s\S]*?)<\/script>/)[1];
let shaderCount=0,draws=0,badFloats=0;
function gl(){let id=1;const constants={},shaders=[];return new Proxy({
 createShader(type){const s={type};shaders.push(s);return s},shaderSource(s,src){s.src=src;if(shaderCount++<4)fs.writeFileSync(path.join(root,`preview-shader-${shaderCount}.${src.includes('gl_Position')?'vert':'frag'}`),src)},
 getShaderParameter(){return true},getProgramParameter(){return true},getUniformLocation(p,name){return {name}},createProgram(){return{}},createBuffer(){return{}},createVertexArray(){return{}},
 bufferData(target,a){if(ArrayBuffer.isView(a))for(const x of a)if(!Number.isFinite(x))badFloats++},bufferSubData(target,offset,a){for(const x of a)if(!Number.isFinite(x))badFloats++},drawArrays(){draws++}
 },{get(o,k){if(k in o)return o[k];if(k===k.toUpperCase())return constants[k]??=id++;return()=>{}}})}
class Element{
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.value='';this.checked=false;this.style={};this.clientWidth=620;this.clientHeight=330;this.children=[];this.textContent='';this.innerHTML='';this.hidden=new Set;this.classList={toggle:(v,on)=>{if(on)this.hidden.add(v);else this.hidden.delete(v)},contains:v=>this.hidden.has(v)};this.queries={}}
 append(x){this.children.push(x)}querySelector(q){return this.queries[q]??=new Element(q==='canvas'?'canvas':'div')}getContext(){return this.context??=gl()}addEventListener(){}setPointerCapture(){}
}
const elements={};for(const id of['data','case','grid','time','view','color','cut','wire','amplify','play','start','passage','outgoing','end','rate','loop','clock','modeHint','camera','status'])elements[id]=new Element();
elements.data.textContent=data;elements.view.value='chart';elements.color.value='strain';elements.cut.value='1';elements.rate.value='1';elements.case.value='all';
const sandbox={console,TextDecoder,TextEncoder,Uint8Array,Float32Array,ArrayBuffer,Blob,Response,DecompressionStream,atob,devicePixelRatio:1,requestAnimationFrame(){},addEventListener(){},document:{getElementById:id=>elements[id],createElement:tag=>new Element(tag),activeElement:new Element('body')}};sandbox.window=sandbox;
vm.createContext(sandbox);vm.runInContext(js,sandbox,{timeout:20000});
(async()=>{
 const started=Date.now();while(!sandbox.previewReady){if(sandbox.previewErrors.length)throw Error(sandbox.previewErrors.join('\n'));if(Date.now()-started>30000)throw Error('load timeout');await new Promise(r=>setTimeout(r,30))}
 const preview=sandbox.preview;assert.equal(preview.panels.length,4);const snapshots=[];
 for(const t of[-6,-1,0,1,3,24,60])for(const view of['chart','entry','exit'])for(const color of['checker','strain','stress']){
   elements.view.value=view;elements.color.value=color;elements.cut.value=t===0?'0':'1';preview.setTime(t);
   for(const p of preview.panels){assert(p.lastState.time>=p.d.times[0]-1e-8);assert(p.lastState.time<=p.d.times.at(-1)+1e-8);if(color==='stress')assert(p.d.stressTimes.some(x=>Math.abs(x-p.lastState.time)<1e-8))}
   if(t===0&&view==='chart')snapshots.push({t,view,color,panels:preview.panels.map(p=>p.lastState)})
 }
 elements.view.value='chart';elements.color.value='stress';preview.setTime(0);const hard=preview.panels[2],before=Array.from(hard.scalar);elements.amplify.checked=true;preview.draw();assert.deepEqual(Array.from(hard.scalar),before);assert.equal(hard.lastState.amplification,1e7);
 elements.case.value='2';elements.case.onchange();assert(!preview.panels[2].card.classList.contains('hidden'));assert(preview.panels[0].card.classList.contains('hidden'));
 elements.case.value='all';elements.case.onchange();elements.start.onclick();assert.equal(preview.time,-6);elements.passage.onclick();assert.equal(preview.time,0);elements.end.onclick();assert.equal(preview.time,60);
 assert.equal(badFloats,0);assert.equal(sandbox.previewErrors.length,0);
 const report={method:'Offline JS VM with DOM/WebGL test doubles; not a browser visual test',cases:4,drawCalls:draws,nonfiniteGPUUploads:badFloats,errors:sandbox.previewErrors,snapshots};fs.writeFileSync(path.join(root,'preview-logic-check.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({draws,badFloats,errors:sandbox.previewErrors,loadedSeconds:(Date.now()-started)/1000}));
})().catch(e=>{console.error(e);process.exitCode=1});
