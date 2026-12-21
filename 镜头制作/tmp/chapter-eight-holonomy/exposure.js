 // While the camera is stationary, render the room and its depth once per
 // frame. Resolve the moving solid against that depth at every shutter time.
 const temporalVS=titleVS.replace('out vec3 albedo;', 'uniform vec2 jitter;out vec3 albedo;')
   .replace('vec3 u=normalize', 'gl_Position.xy+=gl_Position.w*jitter;vec3 u=normalize');
 const temporalFS=`#version 300 es
 precision highp float;
 in vec3 albedo;
 uniform highp sampler2D roomZ;
 uniform vec2 ratio;
 out vec4 result;
 void main(){
   if(gl_FragCoord.z>texelFetch(roomZ,ivec2(gl_FragCoord.xy*ratio),0).r)discard;
   result=vec4(albedo,1.);
 }`;
 const sampleProgram=build(temporalFS,temporalVS);
 const average=build(`#version 300 es
 precision highp float;
 uniform sampler2D sampleColor;
 out vec4 result;
 void main(){result=texelFetch(sampleColor,ivec2(gl_FragCoord.xy),0);}`);
 const mixdown=build(`#version 300 es
 precision highp float;
 uniform highp sampler2D roomColor,energy;
 uniform float count;
 uniform vec2 ratio;
 out vec4 result;
 void main(){
   vec4 a=texelFetch(energy,ivec2(gl_FragCoord.xy/ratio),0)/count;
   vec3 scene=texelFetch(roomColor,ivec2(gl_FragCoord.xy),0).rgb;
   result=vec4(a.rgb+(1.-a.a)*scene,1.);
 }`);
 const sampleLoc=Object.fromEntries(['origin','axes','lens','orbit','extent','roomZ','ratio','jitter'].map(k=>[k,gl.getUniformLocation(sampleProgram,k)]));
 let surfaces=null;
 function surface(w,h,format,zSlot,colorSlot){
    const f=gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,f);
    function attach(slot,fmt,attachment){
      gl.activeTexture(gl.TEXTURE0+slot);
      gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
      gl.texStorage2D(gl.TEXTURE_2D,1,fmt,w,h);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,attachment,gl.TEXTURE_2D,gl.getParameter(gl.TEXTURE_BINDING_2D),0);
    }
    attach(colorSlot,format,gl.COLOR_ATTACHMENT0);
    if(zSlot)attach(zSlot,gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT);
    else if(format===gl.RGBA8){
      const z=gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER,z);
      gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,z);
    }
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error("sampling target");
    return f;
 }
 window.startExposure=(w,h)=>{
   if(!pose?.samples)return;
   if(!surfaces){
      if(!gl.getExtension('EXT_color_buffer_float'))throw Error("float accumulation unavailable");
      const x=w/pose.ss,y=h/pose.ss;
      surfaces={w,h,x,y,room:surface(w,h,gl.RGBA8,12,13),sample:surface(x,y,gl.RGBA8,0,14),sum:surface(x,y,gl.RGBA16F,0,15)};
      gl.activeTexture(gl.TEXTURE0);
   }
   if(surfaces.w!==w||surfaces.h!==h)throw Error("one resolution per film render");
   gl.bindFramebuffer(gl.FRAMEBUFFER,surfaces.room);
 };
 function resolveExposure(w,h,o){
    const {x,y,sample,sum}=surfaces;
    const f=1/Math.tan(o.hfov*Math.PI/360);
    gl.viewport(0,0,x,y);
    gl.clearColor(0,0,0,0);
    gl.bindFramebuffer(gl.FRAMEBUFFER,sum);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.blendFunc(gl.ONE,gl.ONE);
    gl.useProgram(average);gl.uniform1i(gl.getUniformLocation(average,'sampleColor'),14);
    gl.useProgram(sampleProgram);
    gl.uniform3fv(sampleLoc.origin,o.eye);gl.uniformMatrix3fv(sampleLoc.axes,false,o.basis);
    gl.uniform3f(sampleLoc.lens,f,f*w/h,.04*o.scale);
    gl.uniform1i(sampleLoc.roomZ,12);gl.uniform2f(sampleLoc.ratio,w/x,h/y);
    const N=pose.samples.length;
    for(let i=0;i<N;i++){
       const g=pose.samples[i];
       gl.useProgram(sampleProgram);gl.bindVertexArray(typeVAO);
       gl.bindFramebuffer(gl.FRAMEBUFFER,sample);
       gl.enable(gl.DEPTH_TEST);
       gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
       gl.uniform3fv(sampleLoc.orbit,g.orbit);gl.uniform3fv(sampleLoc.extent,g.extent);
       gl.uniform2f(sampleLoc.jitter,(((i*43+.5)%N)/N-.5)*2/x,(((i*71+.5)%N)/N-.5)*2/y);
       gl.drawArrays(gl.TRIANGLES,0,glyphData.byteLength/28);
       gl.bindVertexArray(null);gl.disable(gl.DEPTH_TEST);
       gl.bindFramebuffer(gl.FRAMEBUFFER,sum);
       gl.useProgram(average);gl.enable(gl.BLEND);
       gl.drawArrays(gl.TRIANGLES,0,3);
       gl.disable(gl.BLEND);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.viewport(0,0,w,h);
    gl.useProgram(mixdown);
    gl.uniform1i(gl.getUniformLocation(mixdown,'energy'),15);
    gl.uniform1i(gl.getUniformLocation(mixdown,'roomColor'),13);
    gl.uniform1f(gl.getUniformLocation(mixdown,'count'),N);
    gl.uniform2f(gl.getUniformLocation(mixdown,'ratio'),w/x,h/y);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.useProgram(program);
 }
