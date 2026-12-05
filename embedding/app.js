(function(){
'use strict';
const M=PortalEmbeddingModel,R=PortalEmbeddingRender,$=id=>document.getElementById(id),canvas=$('film');
const builtIn=JSON.parse($('lesson-data').textContent),film=JSON.parse($('paper-data').textContent),bridge=JSON.parse($('handoff-data').textContent);let doc,time=0,playing=false,exporting=false,cancel=false,last=0,current=-1;
function status(s){$('status').textContent=s;}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);}
function saveJSON(value,name){download(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}),name);}
function render(t=time,target=canvas){const frame=M.sample(doc,t);R.draw(target.getContext('2d'),target.width,target.height,frame);return frame;}
function sync(frame){$('seek').value=time;$('clock').textContent=time.toFixed(2)+' / '+doc.duration.toFixed(2)+' s';$('play').textContent=playing?'暂停':'播放';$('chapter').value=frame.index;
  const isFilm=frame.shot.kind==='paperFilm';$('chapters').hidden=isFilm&&doc.shots.length===1;$('paperMarks').hidden=!isFilm;
  if(isFilm){const mark=frame.local/frame.shot.duration*PortalPaperFilm.duration;$('paperSeek').value=Array.from($('paperSeek').options).filter(o=>Number(o.value)<=mark+.00001).at(-1).value;}
  if(current!==frame.index){current=frame.index;$('narration').textContent=(frame.shot.narration||[]).map(p=>p.text).join('\n');$('source').textContent=frame.shot.sourceParagraphs?.length?'逐行稿 · 第 '+frame.shot.sourceParagraphs.join('、')+' 段':'衔接保留画面';}
}
function seek(t){time=PortalStudioCore.clamp(Number(t)||0,0,doc.duration);const frame=render();sync(frame);return {time,chapter:frame.shot.id,index:frame.index,local:frame.local,params:frame.params};}
function load(input){if(exporting)throw Error('导出期间不能载入分镜');const next=M.validate(input);doc=next;time=0;playing=false;current=-1;canvas.width=doc.width;canvas.height=doc.height;
  $('width').value=doc.width;$('height').value=doc.height;$('seek').max=doc.duration;$('end').value=doc.duration.toFixed(6);$('start').value=0;
  $('chapter').replaceChildren(...doc.shots.map((s,i)=>{const option=document.createElement('option');option.value=i;option.textContent=String(i+1).padStart(2,'0')+' / '+s.title;return option;}));$('json').value=JSON.stringify(doc,null,2);$('handoff').disabled=doc.shots.at(-1).kind!=='bridge';seek(0);return documentCopy();
}
function documentCopy(){return JSON.parse(JSON.stringify(doc));}
function handoff(){const f=M.sample(doc,Math.max(0,doc.duration-1/60));if(f.shot.kind!=='bridge')throw Error('最后一个镜头需要为 bridge 类型');
  const spec=f.shot.diagram,s=PortalDiagram.state(spec,f.local,{left:[0,0,0],opacity:0},f.params);
  if((s.dim??.74*s.expand)!==1)throw Error('衔接镜头须设置 dim: 1，以保证两页背景逐像素一致');
  if(!spec.keys?.some(k=>k.marker))throw Error('衔接镜头须指定 marker，以固定相机标记的位置');
  const key={t:0,expand:s.expand,unfold:s.unfold,dim:1,angles:s.angles,eye:s.eye,target:s.target,zoom:s.zoom,marker:s.marker,R:s.params.R,a:s.params.a,h:s.params.h};if(s.animatedRect)key.rect=s.rect;
  const result=JSON.parse(JSON.stringify(bridge));result.scene.params={...f.params};result.timeline.width=doc.width;result.timeline.height=doc.height;
  result.timeline.shots[0].diagram={...spec,rect:s.rect,annotations:(spec.annotations||[]).map(a=>({...a,start:(a.start||0)-f.local,...(a.end===undefined?{}:{end:a.end-f.local})})),keys:[key,{...key,t:2},{t:5,expand:0,unfold:0,dim:0,...(s.animatedRect?{rect:[.046,.055,.18,.30]}:{})},{t:8,expand:0,unfold:0,dim:0}]};return result;
}
function chapterStart(i){return doc.shots.slice(0,i).reduce((s,x)=>s+x.duration,0);}
function jump(i){playing=false;seek(chapterStart(Math.max(0,Math.min(doc.shots.length-1,i))));}
function pause(){playing=false;sync(M.sample(doc,time));}
function play(){if(exporting)return;if(time>=doc.duration)seek(0);playing=true;last=0;sync(M.sample(doc,time));}
async function exportVideo(options={}){if(exporting)throw Error('已经在导出');if(typeof VideoEncoder==='undefined')throw Error('此浏览器不支持 WebCodecs；请用 Edge 或 Chrome 打开');
  const width=options.width??doc.width,height=options.height??doc.height,fps=options.fps??60,start=options.start??0,end=options.end??doc.duration;
  if(fps!==60)throw Error('输出统一为 60 fps');if(!Number.isInteger(width)||!Number.isInteger(height)||width<160||height<90||width>4096||height>4096)throw Error('输出尺寸超出范围');if(!Number.isFinite(start)||!Number.isFinite(end)||start<0||end<=start||end>doc.duration+1/120)throw Error('无效导出范围');
  const first=Math.round(start*fps),lastFrame=Math.round(end*fps),count=lastFrame-first;if(count<1)throw Error('导出范围不足一帧');
  const config={codec:'vp8',width,height,framerate:fps,bitrate:options.bitrate||Math.max(2000000,width*height*fps*.16),latencyMode:'quality'};if(!(await VideoEncoder.isConfigSupported(config)).supported)throw Error('当前浏览器不支持 VP8 编码');
  const output=document.createElement('canvas');output.width=width;output.height=height;const chunks=[];let bytes=0,encoder,error;const previousTime=time,wasPlaying=playing;pause();exporting=true;cancel=false;$('cancel').disabled=false;$('export').disabled=true;
  try{encoder=new VideoEncoder({output:chunk=>{const data=new Uint8Array(chunk.byteLength);chunk.copyTo(data);chunks.push({timestamp:chunk.timestamp,key:chunk.type==='key',data});bytes+=data.length;},error:e=>error=e});encoder.configure(config);
    for(let i=0;i<count;i++){if(cancel)throw Error('导出已取消');if(error)throw error;if(bytes>750000000)throw Error('已达到内存上限，请按章节导出');render((first+i)/fps,output);const frame=new VideoFrame(output,{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)});try{encoder.encode(frame,{keyFrame:i%(2*fps)===0});}finally{frame.close();}
      if(i%8===0||encoder.encodeQueueSize>8){await encoder.flush();status('正在导出 '+(i+1)+' / '+count+' 帧');await new Promise(r=>setTimeout(r,0));}
    }
    await encoder.flush();if(error)throw error;const blob=PortalWebM.mux(chunks,width,height,fps);if(options.download!==false)download(blob,'portal-embedding.webm');status('已完成：'+count+' 帧 · 60 fps · '+width+' × '+height);return blob;
  }finally{if(encoder&&encoder.state!=='closed')encoder.close();exporting=false;$('cancel').disabled=true;$('export').disabled=false;seek(previousTime);if(wasPlaying)play();}
}
const action=f=>async()=>{try{await f();}catch(e){status(e.message);}};
$('play').onclick=()=>playing?pause():play();$('previous').onclick=()=>jump(current-1);$('next').onclick=()=>jump(current+1);$('chapter').onchange=()=>jump(Number($('chapter').value));$('seek').oninput=()=>{const targetTime=$('seek').value;pause();seek(targetTime)};$('frameBack').onclick=()=>{pause();seek(time-1/60)};
$('clean').onclick=()=>document.body.classList.toggle('clean');$('load').onclick=()=>$('file').click();$('file').onchange=action(async()=>{const file=$('file').files?.[0];if(file)load(JSON.parse(await file.text()));$('file').value='';});$('save').onclick=()=>saveJSON(documentCopy(),doc.shots[0].kind==='paperFilm'?'embedding-paper-film.json':'embedding-lesson.json');$('reset').onclick=action(()=>load(builtIn));$('apply').onclick=action(()=>load(JSON.parse($('json').value)));
$('paperPreset').onclick=action(()=>load(film));$('paperSeek').onchange=()=>{const mark=Number($('paperSeek').value);pause();seek(chapterStart(current)+mark/PortalPaperFilm.duration*doc.shots[current].duration);};
$('rangeChapter').onclick=()=>{const start=chapterStart(current);$('start').value=start.toFixed(6);$('end').value=(start+doc.shots[current].duration).toFixed(6)};$('rangeAll').onclick=()=>{$('start').value=0;$('end').value=doc.duration.toFixed(6)};
$('export').onclick=action(()=>exportVideo({start:$('start').valueAsNumber,end:$('end').valueAsNumber,width:$('width').valueAsNumber,height:$('height').valueAsNumber}));$('cancel').onclick=()=>cancel=true;
$('png').onclick=()=>canvas.toBlob(b=>download(b,'embedding-frame-'+Math.round(time*60)+'.png'));$('handoff').onclick=action(()=>saveJSON(handoff(),'embedding-to-portal.json'));
window.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','SELECT'].includes(e.target?.tagName))return;if(e.code==='Space'){e.preventDefault();playing?pause():play()}else if(e.code==='KeyH')document.body.classList.toggle('clean');else if(e.code==='Escape'){cancel=true;document.body.classList.remove('clean')}else if(e.code==='ArrowLeft'||e.code==='ArrowRight'){e.preventDefault();pause();seek(time+(e.code==='ArrowLeft'?-1:1)/60)}});
function tick(now){if(playing&&!exporting){if(last)seek(time+(now-last)/1000);if(time>=doc.duration)pause();}last=now;requestAnimationFrame(tick);}
window.portalEmbedding={load,document:documentCopy,seek,play,pause,renderFrame:(t,width=doc.width,height=doc.height)=>{const c=document.createElement('canvas');c.width=width;c.height=height;render(t,c);return c;},getFrame:()=>canvas,exportVideo,cancelExport:()=>cancel=true,getStatus:()=>({time,total:doc.duration,chapter:doc.shots[current]?.id,playing,exporting}),handoff,clean:v=>document.body.classList.toggle('clean',!!v)};
try{load(location.hash==='#lesson'?builtIn:film);requestAnimationFrame(tick);}catch(e){status('初始化失败：'+e.message);throw e;}
})();
