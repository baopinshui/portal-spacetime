// Run with deno run -A. Exercise the viewer's real packet stream and two-pass
// material shaders against ANGLE/Vulkan, without a browser compositor.
import fs from 'node:fs';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.dirname(here);
const [src=here,endArg='2',out,startArg='0',warmArg='0']=Deno.args;
const end=Number(endArg),start=Number(startArg),warm=Number(warmArg),W=Number(Deno.env.get("RIM_BENCH_W")||1912),H=Number(Deno.env.get("RIM_BENCH_H")||994);
const movie=Deno.env.get('PORTAL_MOVIE_SHOT')?JSON.parse(Deno.env.get('PORTAL_MOVIE_SHOT')):null;
const dir=movie?.folder||path.join(root,'examples/material-results/slow-rim-exterior'),html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
const dll=Deno.env.get('PORTAL_ANGLE_DLL')||path.join(Deno.env.get('LOCALAPPDATA'),'Programs/Microsoft VS Code/69047191fc');
const cstr=x=>new TextEncoder().encode(x+'\0'),ptr=Deno.UnsafePointer;
Deno.dlopen('kernel32.dll',{SetDllDirectoryW:{parameters:['buffer'],result:'bool'}}).symbols.SetDllDirectoryW(new Uint16Array([...dll+'\0'].map(c=>c.charCodeAt(0))));
const libs=[];
function library(file,defs){
 const desc={};for(const [name,types] of Object.entries(defs)){const [result,...parameters]=types.split(' ');desc[name]={result,parameters};}
 const lib=Deno.dlopen(path.join(dll,file),desc);libs.push(lib);return lib.symbols;
}
const E=library('libEGL.dll',{eglGetProcAddress:'pointer buffer',eglInitialize:'u32 pointer buffer buffer',eglChooseConfig:'u32 pointer buffer buffer i32 buffer',eglCreatePbufferSurface:'pointer pointer pointer buffer',eglCreateContext:'pointer pointer pointer pointer buffer',eglMakeCurrent:'u32 pointer pointer pointer pointer'});
const platform=new Deno.UnsafeFnPointer(E.eglGetProcAddress(cstr('eglGetPlatformDisplayEXT')),{parameters:['u32','pointer','buffer'],result:'pointer'});
const I=(...a)=>new Int32Array(a),display=platform.call(0x3202,null,I(0x3203,0x3450,0x3038)),int=new Int32Array(1),conf=new BigUint64Array(1);
if(!E.eglInitialize(display,int,int)||!E.eglChooseConfig(display,I(0x3033,1,0x3040,64,0x3024,8,0x3023,8,0x3022,8,0x3026,8,0x3038),conf,1,int)||!int[0])throw Error('Vulkan EGL config');
const cfg=ptr.create(conf[0]),surface=E.eglCreatePbufferSurface(display,cfg,I(0x3057,W,0x3056,H,0x3038)),context=E.eglCreateContext(display,cfg,null,I(0x3098,3,0x3038));
if(!E.eglMakeCurrent(display,surface,surface,context))throw Error('EGL context');
const G=library('libGLESv2.dll',{glGetString:'pointer u32',glGetIntegerv:'void u32 buffer',glGetError:'u32',glCreateShader:'u32 u32',glShaderSource:'void u32 i32 buffer buffer',glCompileShader:'void u32',glCreateProgram:'u32',glAttachShader:'void u32 u32',glLinkProgram:'void u32',glGetProgramiv:'void u32 u32 buffer',glGetProgramInfoLog:'void u32 i32 buffer buffer',glUseProgram:'void u32',glGetUniformLocation:'i32 u32 buffer',glUniform1i:'void i32 i32',glUniform1f:'void i32 f32',glUniform1iv:'void i32 i32 buffer',glUniform2fv:'void i32 i32 buffer',glUniform3fv:'void i32 i32 buffer',glUniform4fv:'void i32 i32 buffer',glUniformMatrix3fv:'void i32 i32 u8 buffer',glGenTextures:'void i32 buffer',glActiveTexture:'void u32',glBindTexture:'void u32 u32',glTexImage2D:'void u32 i32 i32 i32 i32 i32 u32 u32 buffer',glTexStorage2D:'void u32 i32 u32 i32 i32',glTexSubImage2D:'void u32 i32 i32 i32 i32 i32 u32 u32 buffer',glTexParameteri:'void u32 u32 i32',glDeleteTextures:'void i32 buffer',glPixelStorei:'void u32 i32',glViewport:'void i32 i32 i32 i32',glScissor:'void i32 i32 i32 i32',glEnable:'void u32',glDisable:'void u32',glClear:'void u32',glStencilMask:'void u32',glStencilFunc:'void u32 i32 u32',glStencilOp:'void u32 u32 u32',glDrawArrays:'void u32 i32 i32',glFinish:'void',glReadPixels:'void i32 i32 i32 i32 u32 u32 buffer'});
const renderer=new Deno.UnsafePointerView(G.glGetString(0x1f01)).getCString();if(!/NVIDIA.*Vulkan|Vulkan.*NVIDIA/.test(renderer))throw Error(renderer);
console.log(renderer);
const gl={TEXTURE_2D:3553,TEXTURE0:33984,MAX_TEXTURE_SIZE:3379,RGBA32F:34836,RGBA32I:36226,RGBA:6408,RGBA_INTEGER:36249,FLOAT:5126,INT:5124,TEXTURE_MIN_FILTER:10241,TEXTURE_MAG_FILTER:10240,TEXTURE_WRAP_S:10242,TEXTURE_WRAP_T:10243,CLAMP_TO_EDGE:33071,NEAREST:9728,UNPACK_ALIGNMENT:3317,NO_ERROR:0,TEXTURE14:33998,createTexture(){G.glGenTextures(1,int);return int[0];},deleteTexture:t=>G.glDeleteTextures(1,I(t)),getParameter(p){G.glGetIntegerv(p,int);return int[0];},texSubImage2D(t,l,x,y,w,h,f,k,a,offset=0){G.glTexSubImage2D(t,l,x,y,w,h,f,k,a.subarray(offset));}};
for(const n of ['activeTexture','bindTexture','texStorage2D','texParameteri','pixelStorei','texImage2D','getError'])gl[n]=G['gl'+n[0].toUpperCase()+n.slice(1)];
function shader(type,s){const bytes=cstr(s),n=G.glCreateShader(type);G.glShaderSource(n,1,new BigUint64Array([ptr.value(ptr.of(bytes))]),I(bytes.length-1));G.glCompileShader(n);return n;}
const vs=shader(35633,'#version 300 es\nvoid main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0.,1.);}');
const fallback=!fs.existsSync(path.join(src,'stream.js'));
const program=name=>{
 const p=G.glCreateProgram();let s=html.match(new RegExp('<script id="'+name+'"[^>]*>([\\s\\S]*?)</script>'))[1].trim();
 if(fallback)s=s.replace('uRimRootCount,uRimRootOffset,uRimRoots','uRimRootCount,uRimRoots').replace('2*((root+uRimRootOffset)*uRimBins+bin)','2*(root*uRimBins+bin)');
 G.glAttachShader(p,vs);G.glAttachShader(p,shader(35632,s));G.glLinkProgram(p);G.glGetProgramiv(p,35714,int);if(!int[0]){const b=new Uint8Array(20000);G.glGetProgramInfoLog(p,b.length,int,b);throw Error(new TextDecoder().decode(b.subarray(0,int[0])));}return p;
};
const direct=program('atlasExteriorShader'),full=program('atlasFragmentShader');let prog;
const locations=new Map();
function loc(k){const key=prog+':'+k;if(!locations.has(key))locations.set(key,G.glGetUniformLocation(prog,cstr(k)));return locations.get(key);}
function uniform(k,method,v){
 const l=loc(k);if(l<0)return;
 if(method==='uniform1i')G.glUniform1i(l,v);else if(method==='uniform1f')G.glUniform1f(l,v);
 else if(method==='uniform1iv')G.glUniform1iv(l,v.length,new Int32Array(v));
 else {const d=Number(method[7]);G['glUniform'+d+'fv'](l,v.length/d,new Float32Array(v));}
}
const norm=a=>{const s=Math.hypot(...a);return a.map(x=>x/s);},f=norm([-1,-.018,-.4]),r=norm([-f[2],0,f[0]]),up=[r[1]*f[2]-r[2]*f[1],r[2]*f[0]-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];
const cam={coordinateTime:start*299792458,U:[1,0,0,0],state:{chart:0,q:[-1.698,.01,.239]},_restDirections:()=>[r,up,f]};
const files=new Map(),manifest=JSON.parse(fs.readFileSync(Deno.env.get('RIM_BENCH_MANIFEST')||path.join(dir,'result.material.json'),'utf8'));
for(const p of manifest.packets)files.set(p.file,{name:p.file,arrayBuffer:async()=>{const data=await Deno.readFile(path.join(dir,p.file));return data.buffer;}});
const nativeWorker=globalThis.Worker;
class FileWorker{
 constructor(url){
  // Deno workers use modules. Keep the browser's classic onmessage semantics.
  this.worker=new nativeWorker(url,{type:'module'});this.worker.onmessage=e=>this.onmessage?.(e);this.worker.onerror=e=>this.onerror?.(e);
 }
 postMessage(job,transfer){this.worker.postMessage(job,transfer);}
 terminate(){this.worker.terminate();}
}
const state={dataset:null,textures:[]};
const inject={gl,Worker:FileWorker,uniform,elasticState:state,diagnostics:{},camera:cam,lightC:()=>299792458,params:{R:2,a:.09},settings:{budget:512,fov:movie?110:65},geometry:{mouths:[{center:[-6,0,0]},{center:[0,0,0]}]},sceneAsset:n=>files.get(n),elasticStatus:s=>{if(s.includes('失败'))console.error(s);},changeTimeScale:()=>{},canvas:{width:W,height:H},PortalStudioCore:{rayVisual:()=>({blend:0})}};
const solid=html.match(/function solidTexture\([^\n]+/)[0],names=['planes','slices','grid','runtime',...fallback?[]:['stream'],'tiles'];
const code=names.map(n=>fs.readFileSync(path.join(src,n+'.js'),'utf8')).join('\n');
const host=Function(...Object.keys(inject),solid+'\n'+code+'\nreturn {rimLoadManifest,rimReady,rimBind,rimRelease,materialTileLists,solidTexture,'+(fallback?'prime:d=>rimPrepare(d,rimWanted(d)),canPlay:()=>true':'prime:rimPrime,canPlay:rimCanPlay')+'};')(...Object.values(inject));
const tex=(unit,data,integer=false)=>{gl.activeTexture(33984+unit);return host.solidTexture(data,4,integer);};
tex(9,new Int32Array(4),true);const objects=JSON.parse(execFileSync('node',[path.join(here,'benchmark_objects.cjs'),String(start),path.join(dir,'scene.json')]));
const objectTexture=tex(0,new Float32Array(objects.data));gl.texImage2D(3553,0,34836,objects.width,objects.height,0,6408,5126,new Float32Array(objects.data));
for(const p of [direct,full]){
 G.glUseProgram(prog=p);
 for(const [k,v] of Object.entries({uResolution:[W,H],uCamU:[1,0,0,0],uParams:[2,.09,.18/Math.PI],uCamRight:[0,...r],uCamUp:[0,...up],uCamForward:[0,...f],uCamQ:cam.state.q,'uCenters[0]':[-6,0,0,0,0,0],'uGluing[0]':[0,-1]}))uniform(k,'uniform'+(k==='uCenters[0]'?3:v.length)+'fv',v);
 for(const [k,v] of Object.entries({uObjects:0,uObjectCount:objects.height-2,uBudget:512,uMouthCount:2,uProperStages:4,uRootSteps:18,uSolidColor:0,uSolidPatch:9,uSolidLinks:9,uSolidTriangles:9,uMaterialTiles:14}))uniform(k,'uniform1i',v);
 for(const [k,v] of Object.entries({uTanHalfFov:Math.tan(65*Math.PI/360),uInvC:1/299792458,uStep:.1,uExposure:1.1,uSceneScale:2,uFogDistance:movie?0:170,uGround:-4}))uniform(k,'uniform1f',v);
 uniform('uObjectHeads[0]','uniform1iv',objects.heads);G.glUniformMatrix3fv(loc('uBases[0]'),2,0,new Float32Array([1,0,0,0,1,0,0,0,1,1,0,0,0,1,0,0,0,1]));
}
G.glViewport(0,0,W,H);G.glScissor(0,0,W,H);state.color=0;
const ds=await host.rimLoadManifest({text:async()=>JSON.stringify(manifest)});state.dataset=ds;
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const scene=movie?JSON.parse(fs.readFileSync(path.join(dir,'scene.json'),'utf8')):null;
if(movie){
 ds.placement=scene.mouths.map((m,i)=>({sign:m.basis.map((axis,j)=>axis[j]),center:m.center}));
 state.color=1;inject.geometry.mouths=scene.mouths;
 for(const p of [direct,full]){
  G.glUseProgram(prog=p);uniform('uTanHalfFov','uniform1f',Math.tan(110*Math.PI/360));
  G.glUniformMatrix3fv(loc('uBases[0]'),2,0,new Float32Array(scene.mouths.flatMap(m=>m.basis.flat())));
 }
}
let init=performance.now();await host.prime(ds);
function draw(){
 const tiles=host.materialTileLists(ds,null);
 if(tiles){gl.activeTexture(33998);gl.bindTexture(3553,tiles.texture);}
 G.glDisable(3089);
 if(tiles){G.glEnable(2960);G.glStencilMask(1);G.glClear(1024);G.glStencilFunc(519,1,1);G.glStencilOp(7680,7680,7681);}
 function pass(p){
  G.glUseProgram(prog=p);gl.activeTexture(33984);gl.bindTexture(3553,objectTexture);host.rimBind();uniform('uTileColumns','uniform1i',tiles?.cols||0);uniform('uAtlasContinuation','uniform1i',p===full&&tiles?1:0);
  G.glEnable(3089);for(let y=0;y<H;y+=256)for(let x=0;x<W;x+=256){G.glScissor(x,y,Math.min(256,W-x),Math.min(256,H-y));G.glDrawArrays(4,0,3);}
 }
 if(tiles){pass(direct);G.glStencilMask(0);G.glStencilFunc(514,0,1);G.glStencilOp(7680,7680,7680);}
 pass(full);G.glDisable(2960);G.glDisable(3089);G.glFinish();const err=gl.getError();if(err)throw Error('draw '+err);
}
if(movie){
 const {recordShot}=await import('./record_rim_shot.mjs');
 await recordShot({movie,W,H,cam,host,ds,gl:G,draw,sleep,setFrame:(axes,U)=>{
  for(const p of [direct,full]){
   G.glUseProgram(prog=p);uniform('uCamQ','uniform3fv',cam.state.q);uniform('uCamU','uniform4fv',U);
   ['uCamRight','uCamUp','uCamForward'].forEach((k,i)=>uniform(k,'uniform4fv',axes[i]));
  }
 }});
 host.rimRelease();Deno.exit();
}
draw();const initialMs=performance.now()-init;
if(warm)await sleep(warm);
console.log('start',Math.round(initialMs),'ms',ds.windows?.size,ds.plan?.filter(w=>w.ready).length);
if(Deno.env.get('RIM_PROBE')){
 const hashes={},times=JSON.parse(Deno.env.get('RIM_PROBE'));
 for(const T of times){
  cam.coordinateTime=T*299792458;
  while(!host.rimReady()||!ds.sliceBins){if(ds.error)throw Error(ds.error);await sleep(10);}
  draw();const raw=new Uint8Array(W*H*4);G.glReadPixels(0,0,W,H,6408,5121,raw);
  if(Deno.env.get('RIM_IMAGES'))fs.writeFileSync(path.join(Deno.env.get('RIM_IMAGES'),T+'.rgba.gz'),gzipSync(raw,{level:1}));
  hashes[T]=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),b=>b.toString(16).padStart(2,'0')).join('');
 }
 fs.writeFileSync(out,JSON.stringify(hashes,null,2));host.rimRelease();Deno.exit();
}
let startup=performance.now();
while(!host.canPlay(ds)){await sleep(16);draw();if(performance.now()-startup>60000)throw Error('Initial GPU buffer timed out');}
const bufferMs=performance.now()-startup;
let clock=performance.now(),prev=clock,shown=clock,frames=0,blocked=0;
const gaps=[],renders=[],samples=[];let shownTime=start,peakWindowBytes=0;
while(cam.coordinateTime/299792458<end||!host.rimReady()){
 await sleep(Math.max(0,16.667-(performance.now()-prev)));
 if(performance.now()-clock>240000)throw Error('Playback timed out');
 if(ds.windows){const bytes=Array.from(ds.windows.values()).reduce((s,w)=>s+(w.bytes||0),0);peakWindowBytes=Math.max(peakWindowBytes,bytes);}
 const now=performance.now(),dt=Math.min(.08,(now-prev)/1000);prev=now;
 if(host.rimReady()&&host.canPlay(ds))cam.coordinateTime=Math.min(end,cam.coordinateTime/299792458+dt)*299792458;
 if(!host.rimReady()){blocked++;if(ds.error)throw Error(ds.error);continue;}
 const t=performance.now();draw();const done=performance.now();if(cam.coordinateTime/299792458!==shownTime){renders.push(done-t);gaps.push(done-shown);shown=done;frames++;shownTime=cam.coordinateTime/299792458;samples.push(shownTime);}

}
host.rimRelease();
const stats=a=>{const s=a.slice().sort((a,b)=>a-b),p=x=>+s[Math.min(s.length-1,Math.ceil(s.length*x)-1)].toFixed(2);return {median:p(.5),p95:p(.95),max:p(1)};};
const report={renderer,resolution:[W,H],start,end,initialMs,bufferMs,warmMs:warm,peakWindowBytes,wallSeconds:(shown-clock)/1000,frames,blocked,frameGapMs:stats(gaps),renderMs:stats(renders),gaps,samples};
console.log(JSON.stringify({...report,gaps:undefined,samples:undefined}));if(out)fs.writeFileSync(out,JSON.stringify(report,null,2));
Deno.exit(0);
