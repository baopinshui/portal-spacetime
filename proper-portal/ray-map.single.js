// Full-resolution intersections and materials; only the curved transfer is
// sampled on a coarse grid. Stencil masks unsafe cells for the full tracer.
let properMapPass=0,properMapAspect=1,properMapTarget=null;
function properTransferSupported(){return !!gl.getExtension('EXT_color_buffer_float')&&gl.getParameter(gl.STENCIL_BITS)>0;}
function properMapUniforms(view){
 uniform('uProperMapPass','uniform1i',properMapPass);const size=view?.size||[canvas.width,canvas.height];uniform('uProperScreenAspect','uniform1f',properMapPass?properMapAspect:size[1]/size[0]);
 if(!properMapTarget)return;
 for(let i=0;i<3;i++){gl.activeTexture(gl.TEXTURE2+i);gl.bindTexture(gl.TEXTURE_2D,properMapTarget.textures[i]);}
 uniform('uTransferX','uniform1i',2);uniform('uTransferK','uniform1i',3);uniform('uTransferMeta','uniform1i',4);uniform('uTransferSize','uniform2fv',[properMapTarget.width,properMapTarget.height]);uniform('uTransferTolerance','uniform1f',settings.transferTolerance??.65);uniform('uTransferDebug','uniform1i',settings.transferDebug?1:0);gl.activeTexture(gl.TEXTURE0);
}
function properMapResize(width,height){
 if(properMapTarget?.width===width&&properMapTarget.height===height)return;
 if(properMapTarget){properMapTarget.textures.forEach(t=>gl.deleteTexture(t));gl.deleteFramebuffer(properMapTarget.fbo);}
 const fbo=gl.createFramebuffer(),textures=[];gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
 for(let i=0;i<3;i++){const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE2+i);gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,height,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,texture,0);textures.push(texture);}
 gl.drawBuffers([gl.COLOR_ATTACHMENT0,gl.COLOR_ATTACHMENT1,gl.COLOR_ATTACHMENT2]);const complete=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.activeTexture(gl.TEXTURE0);if(!complete)throw Error('光路采样缓冲区不可用');properMapTarget={width,height,fbo,textures};
}
function drawProperMapped(view){
 const resolve=properPrograms.resolve;if(view||settings.debug!==0||settings.transferEnabled===false||camera.state.chart!==0||!resolve)return false;
 const scale=Math.max(.0625,Math.min(.5,settings.transferScale??.125)),width=Math.max(4,Math.ceil(canvas.width*scale)),height=Math.max(4,Math.ceil(canvas.height*scale));properMapResize(width,height);
 properMapAspect=canvas.height/canvas.width;properMapPass=1;gl.bindFramebuffer(gl.FRAMEBUFFER,properMapTarget.fbo);gl.viewport(0,0,width,height);gl.disable(gl.STENCIL_TEST);drawPass(properProgram,properLocations,{size:[width,height],origin:[0,0]});properMapPass=0;
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,canvas.width,canvas.height);gl.enable(gl.STENCIL_TEST);gl.stencilMask(255);gl.clearStencil(0);gl.clear(gl.STENCIL_BUFFER_BIT);gl.stencilFunc(gl.ALWAYS,1,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);drawPass(resolve.program,resolve.locations,null);
 gl.stencilMask(0);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.KEEP);drawPass(properProgram,properLocations,null);gl.disable(gl.STENCIL_TEST);gl.stencilMask(255);diagnostics.transferResolution=[width,height];return true;
}
