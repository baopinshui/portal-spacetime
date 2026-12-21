// Compare the optimized GPU glyph traversal with the original union of boxes.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const context=vm.createContext({bodySegments:[],gl:null,buildObjectIndex:()=>({})});
vm.runInContext(html.match(/function packScene\(\)\{[\s\S]*?\n\}/)[0]+';packScene();',context);
const bars=Array.from(context.objectTextureData.data),shader=html.slice(html.indexOf('void labelBox('),html.indexOf('void shadeObjectHit('));
let seed=78431;const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const N=8192,inputs=new Float32Array(N*12);
for(let i=0;i<N;i++){
 const scale=[.01,1,100][i%3],h=[.19,.25,.05].map(x=>x*scale);
 const p=h.map(x=>(random()*2-1)*x*(i%4===0?.9:8));
 const d=p.map((x,j)=>(random()*2-1)*h[j]-x),length=Math.hypot(...d);
 d.forEach((x,j)=>d[j]=x/length);if(i%5===0)d[i%3]=0;
 inputs.set([...p,i%7===0?random()*scale:1e19],i*4);
 inputs.set([...d,i%2],(N+i)*4);inputs.set([...h,0],(2*N+i)*4);
}
function reference(i){
 const p=Array.from(inputs.slice(i*4,i*4+3)),d=Array.from(inputs.slice((N+i)*4,(N+i)*4+3)),h=Array.from(inputs.slice((2*N+i)*4,(2*N+i)*4+3));
 let best=inputs[i*4+3],normal=[0,0,0];
 function box(center,size,axis){
  const across=[-axis[1],axis[0]],q=p.map((x,j)=>x-center[j]);
  const P=[q[0]*axis[0]+q[1]*axis[1],q[0]*across[0]+q[1]*across[1],q[2]],D=[d[0]*axis[0]+d[1]*axis[1],d[0]*across[0]+d[1]*across[1],d[2]];
  let near=-1e19,far=1e19,nearN,farN;
  for(let j=0;j<3;j++){
   if(Math.abs(D[j])<1e-12){if(Math.abs(P[j])>size[j])return;continue;}
   const a=(-size[j]-P[j])/D[j],b=(size[j]-P[j])/D[j],lo=Math.min(a,b),hi=Math.max(a,b);
   if(lo>near){near=lo;nearN=[j,-Math.sign(D[j])];}if(hi<far){far=hi;farN=[j,Math.sign(D[j])];}
  }
  if(near>far||far<=1e-5||near>=best)return;
  const entering=near>1e-5,t=entering?near:far;if(t>=best)return;
  const n=[0,0,0],[dim,sign]=entering?nearN:farN;n[dim]=sign;
  best=t;normal=[n[0]*axis[0]+n[1]*across[0],n[0]*axis[1]+n[1]*across[1],n[2]];
 }
 box([0,0,0],[h[0],h[1],h[2]*.24],[1,0]);
 const letterB=inputs[(N+i)*4+3]>.5,start=letterB?3:0,count=letterB?10:3,scale=h[0]/.19;
 for(const side of [-1,1])for(let j=start;j<start+count;j++){
  const b=bars.slice(j*4,j*4+4),a=bars.slice(64+j*4,64+j*4+2);
  box([b[0]*side*scale,b[1]*scale,side*h[2]*.62],[b[2]*scale,b[3]*scale,h[2]*.38],[a[0]*side,a[1]]);
 }
 return [best,...normal];
}
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage();await page.setContent('<canvas></canvas>');
 const actual=await page.evaluate(({N,bars,inputs,shader})=>{
  const canvas=document.querySelector('canvas');canvas.width=N;canvas.height=1;
  const gl=canvas.getContext('webgl2');if(!gl.getExtension('EXT_color_buffer_float'))throw Error('float target unavailable');
  function compile(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  const vs=compile(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}');
  const fs=compile(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;precision highp int;
uniform highp sampler2D uObjects;uniform highp sampler2D uInput;
const int uObjectCount=0;const float FAR=1.e19;
float epsGeo(){return 1.e-5;}vec4 obj(int row,int column){return texelFetch(uObjects,ivec2(column,row),0);}
vec3 resultNormal=vec3(0.);
void acceptObjectHit(int row,float t,vec3 n,vec3 p,vec3 d,vec4 X,vec4 K,float tau0,float tauD,inout float best){if(t>epsGeo()&&t<best){best=t;resultNormal=n;}}
${shader}
out vec4 result;
void main(){int i=int(gl_FragCoord.x);vec4 p=texelFetch(uInput,ivec2(i,0),0),d=texelFetch(uInput,ivec2(i,1),0),h=texelFetch(uInput,ivec2(i,2),0);float best=p.w;portalLabelHit(0,p.xyz,d.xyz,h.xyz,d.w>.5,vec4(0.),vec4(0.),0.,0.,best);result=vec4(best,resultNormal);}`);
  const program=gl.createProgram();gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
  function texture(unit,w,h,data){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,w,h,0,gl.RGBA,gl.FLOAT,data?new Float32Array(data):null);return t;}
  texture(0,16,2,bars);texture(1,N,3,inputs);const out=texture(2,N,1,null);gl.uniform1i(gl.getUniformLocation(program,'uObjects'),0);gl.uniform1i(gl.getUniformLocation(program,'uInput'),1);
  const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,out,0);gl.viewport(0,0,N,1);gl.drawArrays(gl.TRIANGLES,0,3);
  const pixels=new Float32Array(N*4);gl.readPixels(0,0,N,1,gl.RGBA,gl.FLOAT,pixels);if(gl.getError())throw Error('GL error');return Array.from(pixels);
 },{N,bars,inputs:Array.from(inputs),shader});
 let hits=0;for(let i=0;i<N;i++){const expected=reference(i),got=actual.slice(i*4,i*4+4);if(expected[0]<inputs[i*4+3])hits++;
  // At the shared plate/glyph interface, equal-distance solids may select
  // either opposing Z normal after float rounding; both are the same surface.
  const z=inputs[i*4+2]+got[0]*inputs[(N+i)*4+2],hz=inputs[(2*N+i)*4+2];
  const shared=Math.abs(Math.abs(z)-hz*.24)<1e-5*hz&&Math.abs(got[3])===1&&Math.abs(expected[3])===1;
  for(let j=0;j<4;j++)assert((j===3&&shared)||Math.abs(got[j]-expected[j])<3e-4*Math.max(1,Math.abs(expected[j])),`ray ${i} channel ${j}: ${got} != ${expected}`);
 }
 console.log(`PASS: ${N} GPU rays (${hits} hits), A/B, front/back, edge-on, inside bounds, clipped nearest distance and three scales`);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
