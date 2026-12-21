// Compare captured geodesic payloads against the previous fragment/MRT kernel.
// The old MRT draw is deliberately confined to SwiftShader, not the failing
// hardware backend. Compare all three hop layers and causal ray settings.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const root=path.resolve(__dirname,'..');
const probe=`window.transferProbe=async function(){
 const w=16,h=10;properMapResize(w,h);properMapPass=1;properMapAspect=h/w;
 const p=gl.createProgram();
 for(const [type,id] of [[gl.VERTEX_SHADER,'vertexShader'],[gl.FRAGMENT_SHADER,'mapFiniteFragmentShader']]){
  const s=gl.createShader(type);gl.shaderSource(s,document.getElementById(id).textContent.trim());gl.compileShader(s);gl.attachShader(p,s);gl.deleteShader(s);
 }
 gl.linkProgram(p);const ext=gl.getExtension('KHR_parallel_shader_compile');
 while(ext&&!gl.getProgramParameter(p,ext.COMPLETION_STATUS_KHR))await new Promise(r=>setTimeout(r,20));
 if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
 const uniforms={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const u=gl.getActiveUniform(p,i);uniforms[u.name]=gl.getUniformLocation(p,u.name);}
 if(!gl.getExtension('EXT_color_buffer_float'))throw Error('Reference MRT needs float output');
 const fbo=gl.createFramebuffer(),textures=[];gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
 for(let i=0;i<3;i++){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,w,h,0,gl.RGBA,gl.FLOAT,null);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,t,0);textures.push(t);}
 gl.drawBuffers([gl.COLOR_ATTACHMENT0,gl.COLOR_ATTACHMENT1,gl.COLOR_ATTACHMENT2]);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Reference framebuffer');
 const result=[];gl.disable(gl.SCISSOR_TEST);gl.disable(gl.STENCIL_TEST);
 for(const mix of [0,.5,1])for(const time of [0,4]){
  settings.rayMix=mix;camera.coordinateTime=time;
  for(let layer=0;layer<3;layer++){
   properMapHop=layer+1;gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,w,h);drawPass(p,uniforms,{size:[w,h],origin:[0,0]});
   const reference=[];for(let j=0;j<3;j++){const a=new Float32Array(w*h*4);gl.readBuffer(gl.COLOR_ATTACHMENT0+j);gl.readPixels(0,0,w,h,gl.RGBA,gl.FLOAT,a);reference.push(a);}
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);properMapCompute(properPrograms.mapFinite,layer);
   const captured=[];for(const b of properMapTarget.buffers){const a=new Float32Array(w*h*4);gl.bindBuffer(gl.COPY_READ_BUFFER,b);gl.getBufferSubData(gl.COPY_READ_BUFFER,0,a);captured.push(a);}gl.bindBuffer(gl.COPY_READ_BUFFER,null);
   let valid=0,pathMismatch=0,maxRelative=0,nonfinite=0;
   for(let k=0;k<w*h*4;k+=4){
    if(captured[2][k]!==reference[2][k]||captured[2][k+1]!==reference[2][k+1]||captured[2][k+3]!==reference[2][k+3])pathMismatch++;
    if(reference[2][k]<=0)continue;valid++;
    for(let j=0;j<3;j++)for(let c=0;c<4;c++){const a=reference[j][k+c],b=captured[j][k+c];if(!Number.isFinite(a)||!Number.isFinite(b))nonfinite++;maxRelative=Math.max(maxRelative,Math.abs(a-b)/(1+Math.abs(a)));}
   }
   // Also verify the GPU-only buffer-to-array-texture copy at this layer.
   const copyFbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,copyFbo);let copyMismatch=0;
   for(let j=0;j<3;j++){gl.framebufferTextureLayer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,properMapTarget.textures[j],0,layer);const a=new Float32Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.FLOAT,a);for(let k=0;k<a.length;k++)if(!Object.is(a[k],captured[j][k]))copyMismatch++;}
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(copyFbo);
   result.push({mix,time,layer,valid,pathMismatch,maxRelative,nonfinite,copyMismatch});
  }
 }
 properMapPass=0;textures.forEach(t=>gl.deleteTexture(t));gl.deleteFramebuffer(fbo);gl.deleteProgram(p);
 return {rows:result,error:gl.getError(),lost:gl.isContextLost()};
};`;
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:160,height:100}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8').replace(/(<script id="inertialFragmentShader"[^>]*>)[\s\S]*?(<\/script>)/,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.);}$2').replace('if(gl.getParameter(gl.STENCIL_BITS)>0){','if(false){').replace('window.portalDebug={',probe+'window.portalDebug={');
 await page.goto('about:blank');await page.setContent(html);await page.waitForFunction(()=>window.portalDebug?.getState().render.ready);
 await page.evaluate(scene=>{portalDebug.setScene(scene);portalDebug.setPaused(true);},require('../proper-portal/finite-startup-repro.json'));
 await page.evaluate(()=>portalDebug.prepareRenderer());const result=await page.evaluate(()=>transferProbe());
 assert(!errors.length,errors.join('\n'));assert(!result.lost);assert.equal(result.error,0);assert(result.rows.some(r=>r.valid>0));
 for(const r of result.rows){assert.equal(r.pathMismatch,0,JSON.stringify(r));assert.equal(r.nonfinite,0);assert.equal(r.copyMismatch,0);assert(r.maxRelative<1e-5,JSON.stringify(r));}
 fs.writeFileSync(path.join(root,'proper-portal/transfer-feedback-result.json'),JSON.stringify(result,null,2));console.log('PASS transform feedback matches fragment payloads and texture uploads',JSON.stringify(result));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});
