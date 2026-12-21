const fs=require('fs'),path=require('path'),assert=require('assert'),{c}=require('./proper-core.cjs'),{chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{const page=await browser.newPage(),cases=[];let seed=7123;const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
for(let j=0;j<160;j++){const p=j<80?[5*(random()-.5),5*(random()-.5),3+random()*2]:[3+random()*2,4.8*(random()-.5),.8*(random()-.5)],target=[4.8*(random()-.5),4.8*(random()-.5),.6*(random()-.5)],v=target.map((x,i)=>x-p[i]),n=Math.hypot(...v);cases.push({p,v:v.map(x=>x/n),cutoff:100});}
// Slab-relative corrections on these rays are smaller than a world-distance ULP.
const rimRays=[
  [[-1.014321542,8.5,15.258295243],[.1111821729,-.4751682967,-1.1202894982]],
  [[-1.014321542,8.5,15.258295243],[.1803715368,-.5139042649,-1.0852596847]],
  [[-13.4253843509,16.4638629795,-29.1446106588],[.3255391941,-.4465080267,.8334595462]],
  [[2.4807691159,17.0738629795,26.4243515138],[-.1226722923,-.4972654622,-.8588821624]]
];
for(const [p,v] of rimRays) cases.push({p,v,requireRim:true});
const fragment=fs.readFileSync(path.resolve(__dirname,'../portal_realtime_v3_3.html'),'utf8')
  .match(/<script id="fragmentShader"[^>]*>([\s\S]*?)<\/script>/)[1];
function shaderFunction(name){
  const signature=new RegExp('^(?:bool|float|int|vec[234]) '+name+'\\(', 'm').exec(fragment);
  assert(signature, 'Missing shader function '+name);
  const open=fragment.indexOf('{',signature.index);
  let end=open+1,depth=1;
  while(depth && end<fragment.length){
    if(fragment[end]==='{')depth++;
    if(fragment[end]==='}')depth--;
    end++;
  }
  assert.equal(depth,0);
  return fragment.slice(signature.index,end);
}
const kernel=['finite1','safeLength','unit','epsGeo','diskF','diskN','boxInterval',
  'mouthCbrt','mouthQuadratic','mouthCubicLargest','pmQuartic','rimEntryOffset','mouthHitLocal']
  .map(shaderFunction).join('\n');
const rows=await page.evaluate(({cases,kernel})=>{const gl=document.createElement('canvas').getContext('webgl2');gl.getExtension('EXT_color_buffer_float');const compile=(type,source)=>{const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;},program=gl.createProgram();gl.attachShader(program,compile(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(float((gl_VertexID<<1)&2)*2.-1.,float(gl_VertexID&2)*2.-1.,0.,1.);}'));gl.attachShader(program,compile(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;const float FAR=1.e19;uniform vec3 uParams,p,v;float mouthUnresolvedDistance=FAR;\n'+kernel+'\nout vec4 color;void main(){float h=mouthHitLocal(p,v,100.);color=vec4(h,mouthUnresolvedDistance,0.,1.);}'));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);gl.bindVertexArray(gl.createVertexArray());const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,1,1,0,gl.RGBA,gl.FLOAT,null);const fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);gl.viewport(0,0,1,1);gl.uniform3f(gl.getUniformLocation(program,'uParams'),2,.3,.12);return cases.map(c=>{for(const n of ['p','v'])gl.uniform3fv(gl.getUniformLocation(program,n),c[n]);gl.drawArrays(gl.TRIANGLES,0,3);const a=new Float32Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.FLOAT,a);if(gl.getError()||gl.isContextLost())throw Error('WebGL error');return Array.from(a);});},{cases,kernel});
let unresolved=0,worst=0,hits=0;
cases.forEach((ray,index)=>{
  const cpu=c.PortalMotion.discHit(ray.p,ray.v,2,.3,100);
  const [distance,flag]=rows[index];
  const context=JSON.stringify({ray,cpu,distance,flag});
  if(ray.requireRim){
    assert(cpu && cpu.face===0,context);
    assert(distance<1e18 && flag>1e18,context);
  }
  if(flag<1e18){unresolved++;return;}
  assert.equal(distance<1e18,!!cpu,context);
  if(cpu){
    hits++;
    const error=Math.abs(distance-cpu.t);
    worst=Math.max(worst,error);
    assert(error<.002,context);
  }
});
assert(unresolved<16);
console.log('PASS compact dynamic-program mouth intersections against original analytic roots',{hits,unresolved,worst});
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
