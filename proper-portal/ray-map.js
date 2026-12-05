// Full-resolution intersections and materials; only the curved transfer is
// sampled on a coarse grid. Stencil masks unsafe cells for the full tracer.
const properMapUnit=i=>i===3?8:2+i;
let properMapPass=0,properMapAspect=1,properMapHop=1,properMapTarget=null;
function properTransferSupported(){return gl.getParameter(gl.STENCIL_BITS)>0;}
function properMapUniforms(view){
 uniform('uProperMapPass','uniform1i',properMapPass);uniform('uProperMapHop','uniform1i',properMapHop);uniform('uTransferHops','uniform1i',properMapTarget?.layers||3);const size=view?.size||[canvas.width,canvas.height];uniform('uProperScreenAspect','uniform1f',properMapPass?properMapAspect:size[1]/size[0]);
 if(!properMapTarget)return;
 for(let i=0;i<properMapTarget.textures.length;i++){gl.activeTexture(gl.TEXTURE0+properMapUnit(i));gl.bindTexture(gl.TEXTURE_2D_ARRAY,properMapTarget.textures[i]);}
 uniform('uTransferSolid','uniform1i',8);uniform('uTransferX','uniform1i',2);uniform('uTransferK','uniform1i',3);uniform('uTransferMeta','uniform1i',4);uniform('uTransferSize','uniform2fv',[properMapTarget.width,properMapTarget.height]);uniform('uTransferTolerance','uniform1f',settings.transferTolerance??.65);uniform('uTransferDebug','uniform1i',settings.transferDebug?1:0);gl.activeTexture(gl.TEXTURE0);
}
function properMapResize(width,height){
 const outputs=elasticState?.dataset?4:3;if(properMapTarget?.width===width&&properMapTarget.height===height&&properMapTarget.textures.length===outputs)return;
 if(properMapTarget){properMapTarget.textures.forEach(t=>gl.deleteTexture(t));properMapTarget.buffers.forEach(b=>gl.deleteBuffer(b));gl.deleteTransformFeedback(properMapTarget.feedback);}
 const layers=3,textures=[],buffers=[],feedback=gl.createTransformFeedback();
 const oldFeedback=gl.getParameter(gl.TRANSFORM_FEEDBACK_BINDING),oldBuffer=gl.getParameter(gl.TRANSFORM_FEEDBACK_BUFFER_BINDING);
 gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK,feedback);
 for(let i=0;i<outputs;i++){
  const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+properMapUnit(i));gl.bindTexture(gl.TEXTURE_2D_ARRAY,texture);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.RGBA32F,width,height,layers);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);textures.push(texture);
  const buffer=gl.createBuffer();gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER,buffer);gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER,width*height*16,gl.DYNAMIC_COPY);gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER,i,buffer);buffers.push(buffer);
 }
 gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK,oldFeedback);gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER,oldBuffer);gl.activeTexture(gl.TEXTURE0);
 properMapTarget={width,height,layers,textures,buffers,feedback};
}
function properMapCompute(entry,layer,count=properMapTarget.width*properMapTarget.height,upload=true){
 const target=properMapTarget,oldFeedback=gl.getParameter(gl.TRANSFORM_FEEDBACK_BINDING),oldBuffer=gl.getParameter(gl.TRANSFORM_FEEDBACK_BUFFER_BINDING),discard=gl.isEnabled(gl.RASTERIZER_DISCARD);
 properMapHop=layer+1;
 gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK,target.feedback);gl.enable(gl.RASTERIZER_DISCARD);
 try{
  drawPass(entry.program,entry.locations,{size:[target.width,target.height],origin:[0,0]},()=>{
   gl.beginTransformFeedback(gl.POINTS);gl.drawArrays(gl.POINTS,0,count);gl.endTransformFeedback();
  });
 }finally{
  gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK,oldFeedback);gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER,oldBuffer);if(!discard)gl.disable(gl.RASTERIZER_DISCARD);
 }
 // Buffer-to-texture transfer; no JavaScript readPixels/getBufferSubData round trip.
 // Unbind transform feedback before using the same buffers for pixel unpack.
 if(upload){
  const unpack=gl.getParameter(gl.PIXEL_UNPACK_BUFFER_BINDING);
  for(let i=0;i<target.textures.length;i++){gl.activeTexture(gl.TEXTURE0+properMapUnit(i));gl.bindTexture(gl.TEXTURE_2D_ARRAY,target.textures[i]);gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER,target.buffers[i]);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,layer,target.width,target.height,1,gl.RGBA,gl.FLOAT,0);}
  gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER,unpack);gl.activeTexture(gl.TEXTURE0);
 }
 diagnostics.transferBackend='transform-feedback';
}
function drawProperMapped(view){
 diagnostics.transferResolution=null;
 if(geometry.proper.thin){diagnostics.transferResolution=null;diagnostics.transferBypass='thin-analytic';return false;}
 diagnostics.transferBypass=null;
 const resolve=properPrograms.resolve,map=properPrograms[geometry.proper.thin?'mapThin':'mapFinite'];if(view||settings.debug!==0||settings.transferEnabled===false||camera.state.chart!==0||!resolve||!map)return false;
 const scale=Math.max(.0625,Math.min(.5,settings.transferScale??.125)),width=Math.max(4,Math.ceil(canvas.width*scale)),height=Math.max(4,Math.ceil(canvas.height*scale));properMapResize(width,height);
 properMapAspect=canvas.height/canvas.width;properMapPass=1;gl.disable(gl.STENCIL_TEST);for(let layer=0;layer<properMapTarget.layers;layer++)properMapCompute(map,layer);properMapPass=0;
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,canvas.width,canvas.height);gl.enable(gl.STENCIL_TEST);gl.stencilMask(255);gl.clearStencil(0);gl.clear(gl.STENCIL_BUFFER_BIT);gl.stencilFunc(gl.ALWAYS,1,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);drawPass(resolve.program,resolve.locations,null);
 gl.stencilMask(0);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.KEEP);drawPass(properProgram,properLocations,null);gl.disable(gl.STENCIL_TEST);gl.stencilMask(255);diagnostics.transferResolution=[width,height];return true;
}
