 // Draw the solid and room together with depth before adding each shutter sample.
 const resolveFlight=build(`#version 300 es
 precision highp float;
 uniform highp sampler2D film;
 uniform float divisor;
 out vec4 result;
 void main(){result=vec4(texelFetch(film,ivec2(gl_FragCoord.xy),0).rgb/divisor,1.);}`);
 let sumBuffer,viewBuffer;
 window.exposeFlight=(k,w,style)=>{
    const N=style.motion,h=w*9/16;
    if(!sumBuffer){
       if(!gl.getExtension('EXT_color_buffer_float'))throw Error("float accumulation unavailable");
       sumBuffer=surface(w,h,gl.RGBA16F,0,15);
       viewBuffer=surface(w,h,gl.RGBA8,0,14);
       gl.activeTexture(gl.TEXTURE0);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,sumBuffer);
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
    gl.blendFunc(gl.ONE,gl.ONE);
    gl.useProgram(average);gl.uniform1i(gl.getUniformLocation(average,'sampleColor'),14);
    for(let i=0;i<N;i++){
       const jx=((i*7+.5)%N)/N-.5,jy=((i*13+.5)%N)/N-.5;
       gl.bindFramebuffer(gl.FRAMEBUFFER,viewBuffer);
       gl.useProgram(program);
       chapter(k+((i+.5)/N-.5)*.26,w,1,{...style,jx,jy});
       gl.bindFramebuffer(gl.FRAMEBUFFER,sumBuffer);gl.useProgram(average);
       gl.enable(gl.BLEND);gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.BLEND);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.useProgram(resolveFlight);
    gl.uniform1i(gl.getUniformLocation(resolveFlight,'film'),15);
    gl.uniform1f(gl.getUniformLocation(resolveFlight,'divisor'),N);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.useProgram(program);
    return canvas;
 };