 // Accumulate the moving-camera shutter in half floats. Keep the same
 // display clipping as the normal RGBA8 render before averaging.
 const flightResolve=build(`#version 300 es
 precision highp float;
 uniform highp sampler2D radiance;
 uniform float divisor;
 out vec4 result;
 void main(){result=vec4(texelFetch(radiance,ivec2(gl_FragCoord.xy),0).rgb/divisor,1.);}`);
 let flightBuffer;
 window.exposeFlight=(k,w,style)=>{
    const N=style.motion;
    if(!flightBuffer){
       if(!gl.getExtension('EXT_color_buffer_float'))throw Error("float accumulation unavailable");
       flightBuffer=surface(w,w*9/16,gl.RGBA16F,0,15);
       gl.activeTexture(gl.TEXTURE0);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,flightBuffer);
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
    for(let i=0;i<N;i++){
       const jx=((i*7+.5)%N)/N-.5,jy=((i*13+.5)%N)/N-.5;
       chapter(k+((i+.5)/N-.5)*.26,w,1,{...style,jx,jy});
    }
    gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.useProgram(flightResolve);
    gl.uniform1i(gl.getUniformLocation(flightResolve,'radiance'),15);
    gl.uniform1f(gl.getUniformLocation(flightResolve,'divisor'),N);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.useProgram(program);
    return canvas;
 };