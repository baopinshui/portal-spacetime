import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import {createRequire} from 'node:module';
import {gunzipSync} from 'node:zlib';
const root=Deno.cwd(),src=path.join(root,'material-view'),here=src,W=1920,H=1080;
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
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

const extra=library('libGLESv2.dll',{glUniform1fv:'void i32 i32 buffer',glTexImage3D:'void u32 i32 i32 i32 i32 i32 i32 u32 u32 buffer',glUniform2iv:'void i32 i32 buffer',glUniform3iv:'void i32 i32 buffer',glUniform4iv:'void i32 i32 buffer'});
Object.assign(gl,{R32F:33326,RED:6403,TEXTURE_2D_ARRAY:35866,TEXTURE1:33985,TEXTURE5:33989,TEXTURE8:33992,TEXTURE15:33999,TEXTURE2:33986,TRIANGLES:4,texImage3D:extra.glTexImage3D,bindVertexArray:()=>{},useProgram:G.glUseProgram,uniform1i:G.glUniform1i,uniform1f:G.glUniform1f,uniformMatrix3fv:(l,transpose,v)=>G.glUniformMatrix3fv(l,v.length/9,0,new Float32Array(v))});
for(const n of [1,2,3,4])for(const dtype of ['i','f']){
 const key='Uniform'+n+dtype+'v',fn=G['gl'+key]||extra['gl'+key];
 gl['u'+key.slice(1)]=(l,v)=>fn(l,v.length/n,dtype==='f'?new Float32Array(v):new Int32Array(v));
}
const req=createRequire(path.join(root,'tests','units-elastic.cjs'));
const harness=fs.readFileSync(path.join(root,'tests','units-elastic.cjs'),'utf8').split('let base=D.getState()')[0];
const {c,D}=Function('require','__dirname',harness+';return {c,D}')(req,path.join(root,'tests'));
const folder=path.join(root,'examples','向右跟拍_B入A出碰撞'), doc=JSON.parse(fs.readFileSync(path.join(folder,'跟拍_吞入出射与相撞.json'),'utf8')), shot=doc.timeline.shots[0];
const cam=shot.camera,ks=cam.path;
const p0=ks[1].position,p1=ks[2].position,t0=ks[1].t,t1=ks[2].t,v=p1.map((x,i)=>(x-p0[i])/(t1-t0));
const pos=t=>p0.map((x,i)=>x+v[i]*(t-t0));
const a=7,b=18.8,dx=1.75;
const entry=pos(a);entry[0]-=dx;entry[2]+=.8;
const leave=pos(b);
ks.splice(2,0,{t:a,ease:'linear',position:entry,out:entry.map((x,i)=>x+v[i]*(b-a)/3)},{t:b,ease:'linear',position:leave,in:leave.map((x,i)=>x-v[i]*(b-a)/3)});
ks[1].out=ks[1].position.map((x,i)=>x+v[i]*(a-t0)/3);ks[2].in=ks[2].position.map((x,i)=>x-v[i]*(a-t0)/3);

doc.scene.settings.fov=116;shot.camera.fov=116;shot.camera.orientation[0].angles[0]=-36;shot.camera.orientation[0].ease="cubic";D.setScene(doc.scene);
const name=doc.scene.elasticResult.asset;
let raw=gunzipSync(fs.readFileSync(path.join(folder,name))),len=raw.readUInt32LE(8),meta=JSON.parse(raw.toString('utf8',12,12+len)),arr={};
for(const [k,a] of Object.entries(meta.arrays)){
 const T=a.dtype==='int32'?Int32Array:Float32Array;
 arr[k]=new T(raw.buffer,raw.byteOffset+12+len+a.offset,a.bytes/4);
}
let lodraw=gunzipSync(fs.readFileSync(path.join(folder,name.replace('.psolid.gz','.lod.gz')))),nl=lodraw.readUInt32LE(8),lm=JSON.parse(lodraw.toString('utf8',12,12+nl));
const offset=lodraw.byteOffset+12+nl;
c.dataForFilm={meta,arrays:arr,lod:{patches:lm.patches,grid:new Int32Array(lodraw.buffer,offset,lm.patchBytes/4),error:new Float32Array(lodraw.buffer,offset+lm.patchBytes,(lodraw.length-12-nl-lm.patchBytes)/4)}};
c.nativeGL=gl;c.doc=doc;
const setup=html.slice(html.indexOf('const a=data.arrays;data.baseTriangles='),html.indexOf('await elasticApplyDisplay(saved);syncUnitsUI();',html.indexOf('const a=data.arrays;data.baseTriangles=')));
c.hostEval('gl=nativeGL;canvas.width=1920;canvas.height=1080;{const data=dataForFilm,asset=doc.scene.elasticResult.asset;'+setup+'Object.assign(elasticState,doc.scene.elasticResult);}');
if(gl.getError())throw Error('error uploading dataset');
const track=c.hostEval('PortalStudioCore.cameraTrack(PortalStudioCore.snapshot(camera),doc.timeline.shots[0].camera,geometry,doc.timeline.shots[0].duration)');
const direct=program('materialExteriorShader'),full=program('solidFragmentShader');
const makeLoc=p=>new Proxy({}, {get:(o,k)=>{if(!(k in o)){const x=G.glGetUniformLocation(p,cstr(k));o[k]=x===-1?null:x;}return o[k];}});
const programs=[direct,full].map(p=>[p,makeLoc(p)]);
const drawHost=c.hostEval('(p,l,cb)=>drawPass(p,l,null,cb)');
const prep=c.hostEval('s=>{PortalStudioCore.install(camera,s);unitsPrepareFrame();currentMaterialTiles=materialTileLists(elasticState.dataset,null);materialPass=true;}');
const pixels=new Uint8Array(W*H*4);
const ff=Deno.args[0],output=Deno.args[1],preview=Deno.args.includes('--check');
const frames=preview?[0,228,306,372,420,480,600,1050,1180]:Array.from({length:Math.ceil(shot.duration*60)},(_,i)=>i);
const encoder=new Deno.Command(ff,{args:['-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgba','-video_size',W+'x'+H,'-framerate','60','-i','pipe:0','-vf','vflip','-an','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',output],stdin:'piped',stdout:'null',stderr:'inherit'}).spawn();
const writer=encoder.stdin.getWriter();
try{
 G.glViewport(0,0,W,H);
 for(const i of frames){
  const s=track.sample(i/60);prep(s);
  G.glDisable(3089);G.glEnable(2960);G.glStencilMask(1);G.glClear(1024);G.glStencilFunc(519,1,1);G.glStencilOp(7680,7680,7681);
  const submit=()=>{G.glEnable(3089);for(let y=0;y<H;y+=256)for(let x=0;x<W;x+=256){G.glScissor(x,y,Math.min(256,W-x),Math.min(256,H-y));G.glDrawArrays(4,0,3);}G.glDisable(3089);};
  drawHost(...programs[0],submit);
  G.glStencilMask(0);G.glStencilFunc(514,0,1);G.glStencilOp(7680,7680,7680);
  drawHost(...programs[1],submit);G.glDisable(2960);
  G.glReadPixels(0,0,W,H,6408,5121,pixels);
  const error=gl.getError();if(error)throw Error('frame '+i+' GL error '+error);
  await writer.write(pixels);
  if(i%60===0||preview)console.log('frame',i,new Date().toISOString());
 }
}finally{await writer.close();}
if(!(await encoder.status).success)throw Error('encoder failed');

