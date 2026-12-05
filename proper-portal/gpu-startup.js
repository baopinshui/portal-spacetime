// Linking is not the end of native pipeline preparation on all ANGLE backends.
// Exercise each actual output path with one sample and wait for its
// GPU fence before submitting the next program. No finish(), worker or retry.
const properWarmPrograms=new Set();let properWarmup=null;
function properRestoreStencil(state,face,back){
 const at=name=>state[(back?'STENCIL_BACK_':'STENCIL_')+name];
 gl.stencilMaskSeparate(face,at('WRITEMASK'));
 gl.stencilFuncSeparate(face,at('FUNC'),at('REF'),at('VALUE_MASK'));
 gl.stencilOpSeparate(face,at('FAIL'),at('PASS_DEPTH_FAIL'),at('PASS_DEPTH_PASS'));
}
function properSubmitWarmup(kind){
 if(resizePending)resize();
 const names=['DRAW_FRAMEBUFFER_BINDING','READ_FRAMEBUFFER_BINDING','VIEWPORT','SCISSOR_BOX','STENCIL_CLEAR_VALUE','CURRENT_PROGRAM','VERTEX_ARRAY_BINDING','ACTIVE_TEXTURE'];
 for(const side of ['STENCIL_','STENCIL_BACK_'])for(const name of ['WRITEMASK','FUNC','REF','VALUE_MASK','FAIL','PASS_DEPTH_FAIL','PASS_DEPTH_PASS'])names.push(side+name);
 const state=Object.fromEntries(names.map(name=>[name,gl.getParameter(gl[name])]));
 const scissor=gl.isEnabled(gl.SCISSOR_TEST),stencil=gl.isEnabled(gl.STENCIL_TEST),oldPass=properMapPass,oldHop=properMapHop,oldAspect=properMapAspect;
 const entry=properPrograms[kind];diagnostics.properWarmup={kind,phase:'submitted',start:performance.now()};
 try{
  gl.enable(gl.SCISSOR_TEST);gl.scissor(0,0,1,1);gl.disable(gl.STENCIL_TEST);
  properMapPass=0;
  if(kind==='mapFinite'){
   const scale=Math.max(.0625,Math.min(.5,settings.transferScale??.125));
   const w=Math.max(4,Math.ceil(canvas.width*scale)),h=Math.max(4,Math.ceil(canvas.height*scale));properMapResize(w,h);
   properMapPass=1;properMapAspect=canvas.height/canvas.width;
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   properMapCompute(entry,0,1,false);
  }else{
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,canvas.width,canvas.height);
   if(kind==='resolve'){
    gl.enable(gl.STENCIL_TEST);gl.stencilMask(255);gl.clearStencil(0);gl.clear(gl.STENCIL_BUFFER_BIT);
    gl.stencilFunc(gl.ALWAYS,1,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);
   }
   drawPass(entry.program,entry.locations,null);
  }
  properWarmup={kind,fence:gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0)};gl.flush();
 }finally{
  properMapPass=oldPass;properMapHop=oldHop;properMapAspect=oldAspect;
  gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,state.DRAW_FRAMEBUFFER_BINDING);gl.bindFramebuffer(gl.READ_FRAMEBUFFER,state.READ_FRAMEBUFFER_BINDING);
  gl.viewport(...state.VIEWPORT);gl.scissor(...state.SCISSOR_BOX);gl.clearStencil(state.STENCIL_CLEAR_VALUE);
  properRestoreStencil(state,gl.FRONT,false);properRestoreStencil(state,gl.BACK,true);
  if(scissor)gl.enable(gl.SCISSOR_TEST);else gl.disable(gl.SCISSOR_TEST);
  if(stencil)gl.enable(gl.STENCIL_TEST);else gl.disable(gl.STENCIL_TEST);
  gl.useProgram(state.CURRENT_PROGRAM);gl.bindVertexArray(state.VERTEX_ARRAY_BINDING);gl.activeTexture(state.ACTIVE_TEXTURE);
 }
}
function ensureProperWarmup(kinds){
 if(gl.isContextLost()||stopped)return false;
 if(properWarmup){
  const status=gl.clientWaitSync(properWarmup.fence,0,0);
  if(status===gl.TIMEOUT_EXPIRED){properCompileNotice(true);return false;}
  if(status===gl.WAIT_FAILED){if(!gl.isContextLost())stopWithError('运动门首次绘制未完成','GPU 完成同步失败；已停止提交绘制。');return false;}
  gl.deleteSync(properWarmup.fence);
  const error=gl.getError();diagnostics.properWarmup.glError=error;
  if(error!==gl.NO_ERROR){diagnostics.properWarmup.phase='failed';stopWithError('运动门首次绘制失败',properWarmup.kind+'：WebGL 错误 '+error);return false;}
  properWarmPrograms.add(properWarmup.kind);
  diagnostics.properWarmup.phase='gpu-complete';diagnostics.properWarmup.elapsedMS=performance.now()-diagnostics.properWarmup.start;
  (diagnostics.properWarmupHistory??=[]).push({...diagnostics.properWarmup});properWarmup=null;
 }
 const next=kinds.find(kind=>!properWarmPrograms.has(kind));
 if(!next){diagnostics.properPreparing=false;return true;}
 if(!properPollFirstFrame())return false;
 diagnostics.properPreparing=true;properSubmitWarmup(next);properCompileNotice(true);return false;
}
