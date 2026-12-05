let properProgram=null,properLocations={},properCompile=null;const properPrograms={},properCompiles={};
function properCompileNotice(show){
 let n=$('properCompileNotice');
 if(!n&&show){n=document.createElement('div');n.id='properCompileNotice';n.style.cssText='position:fixed;left:50%;top:20px;transform:translateX(-50%);z-index:50;padding:10px 18px;background:#112531;color:#def5f3;border:1px solid #427b80;border-radius:8px;pointer-events:none;font:13px sans-serif';document.body.appendChild(n);}
 if(!n)return;n.hidden=!show;if(!show)return;
 const first=diagnostics.properWarmup?.phase==='submitted',state=first?diagnostics.properWarmup:diagnostics.properCompileState;
 const name=({finite:'有限厚度主程序',thin:'零厚度主程序',mapFinite:'光路采样程序',resolve:'画面合成程序',resolveSolid:'弹性体合成程序',elasticRasterUnits:'弹性体表面缓存',elasticDirectUnits:'弹性体直接合成'})[state?.kind]||'运动门渲染器';
 const elapsed=Number.isFinite(state?.start)?Math.max(0,Math.floor((performance.now()-state.start)/1000)):0;
 n.textContent=(first?'正在验证':'正在准备')+name+(first?'的首次绘制':'')+' · '+elapsed+' 秒 · 场景时间暂停';
}
// Poll KHR completion before requesting link status so driver compilation does
// not block the UI. Inertial scenes never create this program.
function ensureProperKind(kind){
 if(gl.isContextLost()||stopped)return false;
 const cached=properPrograms[kind];
 if(cached)return true;
 properCompile=properCompiles[kind];
 if(!properCompile){const parallel=gl.getExtension('KHR_parallel_shader_compile'),start=performance.now();diagnostics.properCompileState={kind,phase:'submit',parallel:!!parallel,start};diagnostics.properCompiling=true;const vs=gl.createShader(gl.VERTEX_SHADER),fs=gl.createShader(gl.FRAGMENT_SHADER),p=gl.createProgram();const feedback=kind==='mapFinite';gl.shaderSource(vs,$(feedback?'mapFiniteVertexShader':'vertexShader').textContent.trim());gl.shaderSource(fs,feedback?'#version 300 es\nprecision highp float;out vec4 unusedColor;void main(){unusedColor=vec4(0.);}':$(kind==='resolve'?'resolveFragmentShader':kind==='mapFinite'?'mapFiniteFragmentShader':kind==='mapThin'?'mapThinFragmentShader':kind==='thin'?'thinFragmentShader':'fragmentShader').textContent.trim());gl.compileShader(vs);gl.compileShader(fs);gl.attachShader(p,vs);gl.attachShader(p,fs);if(feedback)gl.transformFeedbackVaryings(p,['outColor','properOutK','properOutMeta'],gl.SEPARATE_ATTRIBS);gl.linkProgram(p);properCompile=properCompiles[kind]={p,vs,fs,parallel,start};diagnostics.properCompileState.phase='await-completion';diagnostics[kind+'CompileCount']=(diagnostics[kind+'CompileCount']||0)+1;properCompileNotice(false);}
 const {p,vs,fs,parallel,start}=properCompile;
 if(diagnostics.properCompileState.kind!==kind)diagnostics.properCompileState={kind,phase:'await-completion',parallel:!!parallel,start};
 if(parallel&&!gl.getProgramParameter(p,parallel.COMPLETION_STATUS_KHR)){properCompileNotice(performance.now()-start>500);return false;}
 diagnostics.properCompileState.phase='check-status';
 const vertexOK=gl.getShaderParameter(vs,gl.COMPILE_STATUS),fragmentOK=gl.getShaderParameter(fs,gl.COMPILE_STATUS);
 if(!vertexOK||!fragmentOK||!gl.getProgramParameter(p,gl.LINK_STATUS)){const error=gl.getShaderInfoLog(vs)+'\n'+gl.getShaderInfoLog(fs)+'\n'+gl.getProgramInfoLog(p);gl.deleteProgram(p);gl.deleteShader(vs);gl.deleteShader(fs);delete properCompiles[kind];properCompile=null;diagnostics.properCompiling=false;properCompileNotice(false);stopWithError('运动门渲染器未完成',error);throw Error(error);}
 diagnostics.properCompileState.phase='uniforms';
 const resultLocations={};for(let j=0;j<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);j++){const info=gl.getActiveUniform(p,j);resultLocations[info.name]=gl.getUniformLocation(p,info.name);}
 gl.deleteShader(vs);gl.deleteShader(fs);properPrograms[kind]={program:p,locations:resultLocations};delete properCompiles[kind];properCompile=null;diagnostics.properCompiling=false;diagnostics[kind+'LinkMS']=performance.now()-start;diagnostics.properCompileMS=performance.now()-start;diagnostics[kind+'CompileMS']=diagnostics.properCompileMS;diagnostics.properCompileState={kind,phase:'ready',parallel:!!parallel,ms:diagnostics.properCompileMS};properCompileNotice(false);resizePending=true;lastFrame=0;return true;
}
let properMapAvailable;
function ensureProperProgram(){
 if(gl.isContextLost()||stopped)return false;
 const kind=geometry.proper.thin?'thin':'finite';if(properMapAvailable===undefined)properMapAvailable=properTransferSupported();
 // Thin face scattering is already analytic. Avoid compiling a second copy
 // of its exceptional finite-limit solvers into an MRT transfer program.
 const kinds=kind==='finite'&&properMapAvailable&&settings.transferEnabled!==false?[kind,'mapFinite','resolve']:[kind];let complete=true;
 // Only one link is pending at a time. KHR keeps the UI responsive without
 // overlapping several large native compiler jobs on the same device.
 for(const name of kinds)if(!ensureProperKind(name)){complete=false;break;}
 if(gl.isContextLost()||stopped)return false;
 if(!complete){const pending=kinds.filter(name=>properCompiles[name]);properCompile=properCompiles[pending[0]];diagnostics.properCompiling=true;diagnostics.properCompileState={kind:pending.join('+'),phase:'await-completion',parallel:!!properCompile?.parallel,start:properCompile?.start};properCompileNotice(properCompile&&performance.now()-properCompile.start>500);return false;}
 const current=properPrograms[kind];properProgram=current.program;properLocations=current.locations;properCompile=null;diagnostics.properCompiling=false;
 if(!ensureProperWarmup(kinds))return false;
 properCompileNotice(false);return true;
}
async function prepareProperRenderer(){if(!ProperPortal.setup(geometry).active)return;while(!ensureProperProgram()){if(stopped||gl.isContextLost())throw Error('运动门渲染已停止');await new Promise(resolve=>setTimeout(resolve,30));}}

let properFirstFrameFence=null,properFirstFrameKind=null;
function properFrameSubmitted(){
 const kind=geometry.proper.thin?'thin':'finite';
 // Explicit captures may enqueue without waiting for the previous frame. Poll
 // its fence before replacing it so a completed first frame is still recorded.
 properPollFirstFrame();
 // This fence diagnoses the first completed draw of a stage. Steady-state
 // frames remain pipelined; waiting here serializes GPU work with browser RAF.
 if(properFirstFrameKind===kind)return;
 if(gl.isContextLost()||stopped)return;if(properFirstFrameFence){gl.deleteSync(properFirstFrameFence);properFirstFrameFence=null;}
 if(properFirstFrameKind!==kind){properFirstFrameKind=kind;diagnostics.properFirstFrame={kind,phase:'submitted',atFrame:frameCount+1,start:performance.now()};}
 diagnostics.properFrameInFlight=frameCount+1;
 properFirstFrameFence=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);gl.flush();
}
function properPollFirstFrame(){
 if(gl.isContextLost())return false;
 if(!properFirstFrameFence)return true;
 const status=gl.clientWaitSync(properFirstFrameFence,0,0);
 if(status===gl.ALREADY_SIGNALED||status===gl.CONDITION_SATISFIED){
  if(diagnostics.properFirstFrame?.phase==='submitted'){diagnostics.properFirstFrame.phase='gpu-complete';diagnostics.properFirstFrame.elapsedMS=performance.now()-diagnostics.properFirstFrame.start;}
  diagnostics.properCompletedFrame=diagnostics.properFrameInFlight;diagnostics.properFrameInFlight=null;
  gl.deleteSync(properFirstFrameFence);properFirstFrameFence=null;return true;
 }
 if(status===gl.WAIT_FAILED&&!gl.isContextLost())stopWithError('运动门绘制未完成','GPU 完成同步失败；已停止提交绘制。');
 return false;
}
