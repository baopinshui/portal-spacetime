// A temporary no-input continuation of the current observer, not a storyboard
// or a second scene clock. The live camera object is never advanced or replaced
// permanently. Output timestamps follow the video's 60 fps clock.
let properVideoJob=null,properVideoOverlay=null;
function properVideoOptions(options={}){
 const number=(value,fallback)=>value===undefined?fallback:Number(value);
 const requestedVideoDuration=number(options.videoDuration??options.duration??options.properDuration,10),width=number(options.width,1920),height=number(options.height,1080),scale=number(options.scale,1),mbps=number(options.mbps,0),fps=60;
 if(!Number.isFinite(requestedVideoDuration)||requestedVideoDuration<1/fps||requestedVideoDuration>3600)throw Error('视频时长须为 1/60–3600 秒');
 const frames=Math.round(requestedVideoDuration*fps),videoDuration=frames/fps,properDuration=number(options.properDuration,videoDuration);
 if(!Number.isFinite(properDuration)||properDuration<=0||properDuration>3600)throw Error('固有时长须大于 0 秒且不超过 3600 秒');
 if(![width,height].every(v=>Number.isInteger(v)&&v>=64&&v<=4096))throw Error('输出宽高须为 64–4096 的整数');
 if(!Number.isFinite(scale)||scale<.1||scale>1)throw Error('计算比例须为 10%–100%');
 if(!Number.isFinite(mbps)||mbps<0||mbps>200)throw Error('码率须为 0–200 Mbps；0 为自动');
 return {width,height,scale,fps,frames,properDuration,videoDuration,requestedVideoDuration,computeWidth:Math.max(2,Math.round(width*scale)),computeHeight:Math.max(2,Math.round(height*scale)),bitrate:mbps?Math.round(mbps*1e6):Math.max(2000000,Math.round(width*height*fps*.16))};
}
function properVideoStatus(text){$('properVideoProgress').textContent=text;$('properVideoStatus').textContent=text;}
function properVideoCheck(){
 if(properVideoJob?.cancel||studio?.cancelExport)throw Error('已取消导出');
 if(stopped||!gl||gl.isContextLost())throw Error('渲染已停止，无法继续导出');
 if(camera.frozen)throw Error('相机推进停止：'+(camera.lastError||'无法继续输运'));
}
const properVideoYield=()=>new Promise(resolve=>setTimeout(resolve,0));
async function properVideoPrepare(){
 while(true){
  properVideoCheck();
  if(ensureUnitsInertial()&&(!ProperPortal.setup(geometry).active||ensureProperProgram()))return;
  properVideoStatus('正在准备当前场景的渲染程序…可按 Esc 取消');
  await new Promise(resolve=>setTimeout(resolve,30));
 }
}
async function properVideoAdvance(seconds){
 // At most 1/120 proper second per step, exactly as interactive integration.
 // A relative delta avoids introducing another large absolute c*t subtraction.
 const count=Math.max(1,Math.ceil(seconds*120)),step=seconds/count,C=lightC();
 for(let i=0;i<count;i++){
  if(i>0&&i%120===0)await properVideoYield();
  properVideoCheck();const before=camera.properTime;
  advanceSceneTime(step,{thrust:[0,0,0],roll:0});
  properVideoCheck();
  const actual=(camera.properTime-before)/C;
  const tolerance=Math.max(1e-9,8*Number.EPSILON*Math.abs(before)/C);
  if(!(actual>0)||Math.abs(actual-step)>tolerance)throw Error('相机固有时推进未完成，已停止导出');
 }
}
async function exportProperVideo(options={}){
 if(properVideoJob||studio?.exporting||sceneDocumentBusy)throw Error('另一个载入或导出任务正在进行');
 if(!ready||stopped)throw Error('请等待场景初始化完成后再导出');
 if(lightTransition)throw Error('请等待光速切换完成后再导出');
 if(camera.frozen)throw Error('相机已停止输运，请先恢复有效的相机状态');
 if(typeof VideoEncoder==='undefined'||typeof VideoFrame==='undefined')throw Error('当前浏览器未提供 WebCodecs 视频编码');
 const spec=properVideoOptions(options),copy=PortalStudioCore.snapshot(camera);
 const previous={camera,settings:{...settings},paused,braking,exportSize:studioExportSize,playing:studio.playing,cancelExport:studio.cancelExport};
 const controls=Array.from(document.querySelectorAll('#panel button,#panel input,#panel select,#panel textarea,#footer button'));
 const disabled=controls.map(e=>e.disabled),oldInert=[canvas.inert,$('studioCanvas').inert];
 const report={...spec,duration:spec.videoDuration,requestedDuration:spec.requestedVideoDuration,state:'preparing',encodedFrames:0,start:copy,startedMS:performance.now()};
 let encoder,encoderError=null,bytes=0;const chunks=[];
 // Capture the observer before the first await, including its transported frame.
 camera=new PortalCamera(geometry,copy.state);PortalStudioCore.install(camera,copy);
 for(const key of ['speed','acceleration','maxGamma','transitions'])camera[key]=previous.camera[key];
 braking=previous.braking?{...previous.braking}:false;
 keys.clear();inputSmoother.reset();paused=true;settings.timeScale=1;
 studio.playing=false;studio.exporting=true;studio.cancelExport=false;
 properVideoJob={cancel:false};diagnostics.properVideoExport=report;
 controls.forEach(e=>e.disabled=true);canvas.inert=true;$('studioCanvas').inert=true;
 properVideoOverlay.hidden=false;$('properVideoCancel').focus?.();
 studioExportSize=[spec.computeWidth,spec.computeHeight];resizePending=true;
 try{
  properVideoStatus('正在检查视频编码器…');
  const config={codec:'vp8',width:spec.width,height:spec.height,framerate:spec.fps,bitrate:spec.bitrate,latencyMode:'quality'};
  if(!(await VideoEncoder.isConfigSupported(config)).supported)throw Error('当前浏览器不支持这组 VP8 编码尺寸或码率');
  properVideoCheck();
  const output=document.createElement('canvas');output.width=spec.width;output.height=spec.height;
  const ctx=output.getContext('2d',{alpha:false});if(!ctx)throw Error('无法创建视频输出画布');
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  encoder=new VideoEncoder({output:chunk=>{
   const data=new Uint8Array(chunk.byteLength);chunk.copyTo(data);chunks.push({timestamp:chunk.timestamp,key:chunk.type==='key',data});bytes+=data.length;
  },error:e=>{encoderError=e;}});encoder.configure(config);
  await properVideoPrepare();report.state='rendering';
  for(let i=0;i<spec.frames;i++){
   properVideoCheck();if(encoderError)throw encoderError;
   if(bytes>750000000)throw Error('编码数据已达到内存上限，请缩短导出时长或降低码率');
   const submitted=frameCount;draw(null,true);
   if(frameCount===submitted)throw Error('本帧尚未完成渲染，已停止导出以避免重复画面');
   properVideoCheck();ctx.drawImage(canvas,0,0,spec.width,spec.height);
   const timestamp=Math.round(i*1e6/spec.fps),duration=Math.round((i+1)*1e6/spec.fps)-timestamp;
   const frame=new VideoFrame(output,{timestamp,duration});
   try{encoder.encode(frame,{keyFrame:i%(2*spec.fps)===0});}finally{frame.close();}
   await properVideoAdvance(spec.properDuration/spec.frames);report.encodedFrames=i+1;
   if((i+1)%8===0||encoder.encodeQueueSize>4)await encoder.flush();
   properVideoStatus('正在导出 '+(i+1)+' / '+spec.frames+' 帧 · 视频 '+((i+1)/spec.fps).toFixed(2)+' / '+spec.videoDuration.toFixed(2)+' 秒 · 固有时 '+(spec.properDuration*(i+1)/spec.frames).toFixed(3)+' / '+spec.properDuration+' 秒');
   await properVideoYield();
  }
  properVideoCheck();await encoder.flush();if(encoderError)throw encoderError;
  properVideoCheck();if(chunks.length!==spec.frames)throw Error('编码器返回的帧数不完整');
  chunks.sort((a,b)=>a.timestamp-b.timestamp);
  const blob=PortalWebM.mux(chunks,spec.width,spec.height,spec.fps);
  report.end=PortalStudioCore.snapshot(camera);report.bytes=blob.size;report.state='complete';
  if(options.download!==false){const link=document.createElement('a'),url=URL.createObjectURL(blob);link.href=url;link.download='portal-proper-'+spec.properDuration+'s-video-'+spec.videoDuration.toFixed(3)+'s.webm';link.click();setTimeout(()=>URL.revokeObjectURL(url),60000);}
  properVideoStatus('已导出：固有时 '+spec.properDuration+' 秒 → 视频 '+spec.videoDuration.toFixed(3)+' 秒 · '+spec.width+'×'+spec.height+' · 60 fps；已恢复导出前状态。');
  return blob;
 }catch(e){report.state=properVideoJob.cancel||studio.cancelExport?'cancelled':'failed';report.error=e.message;properVideoStatus(e.message+'；已恢复导出前状态。');throw e;}
 finally{
  if(encoder&&encoder.state!=='closed')encoder.close();
  report.elapsedMS=performance.now()-report.startedMS;
  camera=previous.camera;Object.assign(settings,previous.settings);paused=previous.paused;braking=previous.braking;
  studio.playing=previous.playing;studio.exporting=false;studio.cancelExport=previous.cancelExport;studioExportSize=previous.exportSize;
  properVideoJob=null;properVideoOverlay.hidden=true;
  controls.forEach((e,i)=>e.disabled=disabled[i]);canvas.inert=oldInert[0];$('studioCanvas').inert=oldInert[1];
  keys.clear();inputSmoother.reset();lastFrame=0;resizePending=true;
  $('smoothBrake').classList.toggle('active',!!braking);$('smoothBrake').textContent=braking?'刹停中…':'平滑刹停';
  syncCameraUI();updateHUD();
 }
}
function installProperVideo(){
 const box=document.createElement('details');box.innerHTML=`<summary>快捷导出 · 接下来的相机固有时</summary>
 <div class="editVector two"><label><span>固有时长 / 秒</span><input id="properVideoSeconds" type="number" min="0" max="3600" step="any" value="10"></label><label><span>视频时长 / 秒</span><input id="properVideoOutputSeconds" type="number" min="${1/60}" max="3600" step="any" value="10"></label></div>
 <div class="editVector two"><label><span>视频宽度</span><input id="properVideoWidth" type="number" min="64" max="4096" step="1" value="1920"></label><label><span>视频高度</span><input id="properVideoHeight" type="number" min="64" max="4096" step="1" value="1080"></label></div><div class="row"><label for="properVideoScale">计算比例 / %</label><input id="properVideoScale" type="number" min="10" max="100" step="5" value="100" style="width:90px"></div><div class="row"><label for="properVideoMbps">码率 / Mbps</label><input id="properVideoMbps" type="number" min="0" max="200" step="1" value="0" style="width:90px"></div>
 <div class="hint">例如：固有时长 3 秒、视频时长 6 秒，导出为半速。固定 60 fps，仅视频时长就近对齐到整帧，不受场景播放倍率影响。</div><div class="hint">0 Mbps 为自动。计算比例作用于宽高，再放大到视频尺寸；其余画质设置沿用当前场景。</div><div class="hint" style="margin-top:8px">从当前状态无输入续算，已有速度和正在执行的刹停保留。只导出主画面；结束或取消后恢复原场景。</div><button id="properVideoStart" class="wide" style="margin-top:8px">导出接下来这段 · WebM</button><div id="properVideoStatus" class="hint" role="status"></div>`;
 box.open=true;$('studioRecord').textContent='导出分镜 · WebM';$('studioPanel').appendChild(box);
 properVideoOverlay=document.createElement('div');properVideoOverlay.hidden=true;
 properVideoOverlay.setAttribute('role','dialog');properVideoOverlay.setAttribute('aria-modal','true');
 properVideoOverlay.style.cssText='position:fixed;inset:0;z-index:10000;background:#081521d9;padding:20vh 12vw;color:#d7eded';
 properVideoOverlay.innerHTML='<h2>正在生成 WebM 视频</h2><p id="properVideoProgress" role="status"></p><button id="properVideoCancel">取消导出 · Esc</button>';
 document.body.appendChild(properVideoOverlay);
 $('properVideoCancel').onclick=()=>{if(properVideoJob)properVideoJob.cancel=true;};
 $('properVideoStart').onclick=()=>exportProperVideo({properDuration:Number($('properVideoSeconds').value),videoDuration:Number($('properVideoOutputSeconds').value),width:Number($('properVideoWidth').value),height:Number($('properVideoHeight').value),scale:Number($('properVideoScale').value)/100,mbps:Number($('properVideoMbps').value)}).catch(e=>{properVideoStatus(e.message);toast(e.message);});
 studio.exportProperVideo=exportProperVideo;
}
