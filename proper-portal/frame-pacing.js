// Keep at most three live views in flight. Never wait on the GPU: an occupied
// queue skips this submission while the simulation continues at RAF time.
// Explicit export/probe draws are controlled by their caller and bypass this.
const properFrameQueue=[];
let properFrameTimer,properFrameQuery=null,properFramePeriod=0,properNextFrameAt=0;
function properCanSubmit(){
 while(properFrameQueue.length){
  const frame=properFrameQueue[0],status=gl.clientWaitSync(frame.sync,0,0);
  if(status!==gl.ALREADY_SIGNALED&&status!==gl.CONDITION_SATISFIED)break;
  gl.deleteSync(frame.sync);properFrameQueue.shift();
  if(diagnostics.properFirstFrame?.atFrame===frame.number){diagnostics.properFirstFrame.phase='gpu-complete';diagnostics.properFirstFrame.elapsedMS=performance.now()-frame.start;}
  if(frame.query){
   const milliseconds=gl.getQueryParameter(frame.query,gl.QUERY_RESULT)/1e6;
   if(!gl.getParameter(properFrameTimer.GPU_DISJOINT_EXT))properFramePeriod=properFramePeriod?properFramePeriod+.15*(milliseconds-properFramePeriod):milliseconds;
   gl.deleteQuery(frame.query);
  }
  diagnostics.completedFrameCount=(diagnostics.completedFrameCount||0)+1;
 }
 diagnostics.framesInFlight=properFrameQueue.length;
 const now=performance.now();
 if(properFrameQueue.length>=3||now<properNextFrameAt){diagnostics.deferredFrames=(diagnostics.deferredFrames||0)+1;return false;}
 // Carry the fractional display interval: e.g. a 13 ms GPU on a 165 Hz
 // display needs a regular mix of two and three refresh intervals.
 const period=properFramePeriod;
 properNextFrameAt=properNextFrameAt+period>now?properNextFrameAt+period:now+period;
 diagnostics.gpuFrameMS=period;
 if(properFrameTimer===undefined)properFrameTimer=gl.getExtension('EXT_disjoint_timer_query_webgl2');
 if(properFrameTimer){properFrameQuery=gl.createQuery();gl.beginQuery(properFrameTimer.TIME_ELAPSED_EXT,properFrameQuery);}
 return true;
}
function properQueueSubmitted(){
 if(properFrameQuery)gl.endQuery(properFrameTimer.TIME_ELAPSED_EXT);
 const kind=unifiedGeometryKind(),number=frameCount+1,start=performance.now();
 if(diagnostics.properFirstFrame?.kind!==kind)diagnostics.properFirstFrame={kind,phase:'submitted',atFrame:number,start};
 properFrameQueue.push({sync:gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0),query:properFrameQuery,number,start});properFrameQuery=null;
 diagnostics.framesInFlight=properFrameQueue.length;
}
