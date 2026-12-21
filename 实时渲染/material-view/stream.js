function rimPlaceExterior(a,roots,placement){
 for(let ch=0;ch<2;ch++){
  const root=roots[ch];if(root<0)continue;
  const {sign,center}=placement[ch],end=a.tree[12*root+10];
  for(let j=0;j<3;j++){
   if(sign[j]>0)continue;
   const twice=2*center[j];
   for(let n=root;n<end;n++){
    const at=12*n,lo=a.tree[at+j];
    a.tree[at+j]=twice-a.tree[at+4+j];a.tree[at+4+j]=twice-lo;
    const begin=a.tree[at+8],count=a.tree[at+9];
    for(let v=6*begin;v<6*(begin+count);v++)a.position[4*v+j]=twice-a.position[4*v+j];
   }
  }
 }
}
// Prepare a small run of neighbouring intervals together. The first interval
// overlaps the previous run so a retarded ray can straddle the handover.
async function rimDecodeWindow({buffers,packets,L,pose,placement}){
 const names=['position','labels','material','fields'],count=packets.reduce((s,p)=>s+p.prisms,0);
 const arrays=names.map(()=>new Float32Array(count*24)),trees=[],roots=[],boxes=[];
 let prisms=0,nodes=0;
 for(let i=0;i<buffers.length;i++){
  const {meta,arrays:a}=await rimPacket(buffers[i],packets[i]);buffers[i]=null;
  if(placement)rimPlaceExterior(a,meta.roots,placement);
  names.forEach((k,n)=>arrays[n].set(a[k],prisms*24));
  const local=a.tree.slice();
  for(let at=0;at<local.length;at+=12){
   if(local[at+9]>0)local[at+8]+=prisms;
   local[at+10]+=nodes;
  }
  trees.push(local);
  for(const root of meta.roots)roots.push(root<0?-1:nodes+root);
  boxes.push(meta.roots.slice(0,2).filter(r=>r>=0).map(r=>[Array.from(a.tree.subarray(12*r,12*r+3)),Array.from(a.tree.subarray(12*r+4,12*r+7))]));
  nodes+=local.length/12;prisms+=meta.prisms;
 }
 arrays.push(new Float32Array(nodes*12));let pos=0;
 for(const tree of trees){arrays[4].set(tree,pos);pos+=tree.length;}
 const tree=arrays[4],leaves=materialLeafBounds(arrays[0],tree);
 // Short intervals need fewer time bins. These bounds only cull candidates.
 const duration=Math.max(...packets.map(p=>p.end-p.start),0),maxBins=Math.min(8,Math.max(2,Math.ceil(duration*60)));
 const slices=materialSlices(tree,leaves,roots,L,maxBins);
 arrays.push(materialPlanes(arrays[0]),slices.data,materialGrid(arrays[0],tree,roots,slices,2));
 const screen=pose?packets.map((p,i)=>{
  const n=materialTileBins(p),group=roots.slice(i*5,i*5+5);
  return Array.from({length:n},(_,b)=>{
   const tile=materialBuildTiles(tree,leaves,group,true,0,pose,...materialTileSpan(p,b,n));
   if(!tile)return null;
   const index=arrays.push(tile.packed)-1;
   return {index,cols:tile.cols,cells:tile.cells};
  });
 }):[];
 return {arrays,tree,leaves,prisms,nodes,roots,boxes,bins:slices.bins,screen,poseKey:pose?.key};
}
function rimWorkerSource(){
 return [rimPlaceExterior,rimPacket,materialLeafBounds,materialBinRange,materialPlanes,materialSlices,materialGrid,materialProjection,materialBuildTiles,materialTileSpan,materialTileBins,rimDecodeWindow].map(f=>f.toString()).join('\n')+
  '\nonmessage=async e=>{try{const p=await rimDecodeWindow(e.data);postMessage({p},[...p.arrays.map(a=>a.buffer),p.leaves.buffer]);}catch(e){postMessage({error:e.message});}};';
}
function rimDisposeWindow(d,w){
 d.windows.delete(w.key);w.disposed=true;
 // Live textures belong to elasticRelease or the newly activated window.
 for(const t of d.active===w?w.textures.slice(8):w.textures)gl.deleteTexture(t);
 w.payload=null;w.resolve?.();w.resolve=null;
}
function rimRelease(){
 const d=elasticState.dataset;if(!d?.windows)return;
 d.closed=true;clearTimeout(d.pump);
 for(const slot of d.workers)slot.worker.terminate();
 for(const w of d.windows.values())rimDisposeWindow(d,w);
}
function rimMakeWorker(d){
 if(!d.workerSource)d.workerSource=rimWorkerSource();
 const url=URL.createObjectURL(new Blob([d.workerSource],{type:'text/javascript'}));
 let worker;try{worker=new Worker(url,{name:'材料播放预读'});}finally{URL.revokeObjectURL(url);}
 const slot={worker,job:null};d.workers.push(slot);
 function finish(result){
  const w=slot.job;slot.job=null;
  if(!d.closed&&w&&!w.disposed){w.error=result.error;if(result.p)w.payload=result.p;}
  if(!d.closed)rimSchedule(d);
 }
 worker.onmessage=e=>finish(e.data);
 worker.onerror=e=>{
  worker.terminate();d.workers.splice(d.workers.indexOf(slot),1);
  finish({error:e.message||'材料预读线程失败'});
 };
 return slot;
}
async function rimJob(d,w){
 const packets=d.meta.packets.slice(w.first,w.end);
 w.started=true;d.inflight=(d.inflight||0)+1;
 try{
  const buffers=await Promise.all(packets.map(p=>sceneAsset(p.file).arrayBuffer()));
  if(w.disposed)return;
  const job={packets,buffers,placement:d.placement,L:Math.PI*d.meta.h/2,pose:materialTileView(null)};
  if(!buffers.length||typeof Worker==='undefined'){w.payload=await rimDecodeWindow(job);return;}
  const slot=d.workers.find(s=>!s.job)||rimMakeWorker(d);
  slot.worker.postMessage(job,buffers);slot.job=w;
 }catch(e){w.error=e.message;}
 finally{d.inflight--;rimSchedule(d);}
}
function rimWindow(d,first,end){
 const key=first+','+end;let w=d.windows.get(key);if(w)return w;
 w={key,first,end,textures:[],index:0,row:0};w.done=new Promise(resolve=>w.resolve=resolve);
 d.windows.set(key,w);return w;
}
function rimGpuBudget(){
 const memory=globalThis.navigator?.deviceMemory||8;
 return Math.min(2048,256*memory)*1024*1024;
}
function rimPlan(d,ids){
 if(!d.groups){
  d.groups=[];let start=0,count=0;
  for(let i=0;i<d.meta.packets.length;i++){
   const n=d.meta.packets[i].prisms;
   if(i>start&&(i-start>=4||count+n>250000)){d.groups.push([start,i]);start=i;count=0;}
   count+=n;
  }
  d.groups.push([start,d.meta.packets.length]);
 }
 if(!ids.length)return [rimWindow(d,0,0)];
 const first=ids[0],last=ids.at(-1),i=d.groups.findIndex(g=>last<g[1]),out=[];
 const [a,b]=d.groups[i],lo=Math.max(0,a-1);
 // A distant observer may need more than one group's past light cone.
 if(first<lo)return [rimWindow(d,first,last+1)];
 out.push(rimWindow(d,lo,b));
 let prisms=0;
 for(let j=i+1;j<d.groups.length;j++){
  const [a,b]=d.groups[j],start=a-1;
  if(d.meta.packets[a].start>d.meta.packets[last].end+1.5)break;
  const cost=d.meta.packets.slice(start,b).reduce((s,p)=>s+p.prisms,0);
  if(prisms+cost>4900000*rimGpuBudget()/(2048*1024*1024))break;
  prisms+=cost;out.push(rimWindow(d,start,b));
 }
 return out;
}
function rimSchedule(d){
 if(d.closed||d.pump!=null)return;
 d.pump=setTimeout(()=>{d.pump=null;rimPump(d);},0);
}
function rimUpload(d,w,budget){
 const p=w.payload,limit=d.texLimit??=gl.getParameter(gl.MAX_TEXTURE_SIZE);
 while(w.index<p.arrays.length&&budget>0){
  const a=p.arrays[w.index],count=Math.ceil(a.length/4),width=Math.min(4096,limit,Math.max(1,count)),height=Math.max(1,Math.ceil(count/width));
  if(height>limit)throw Error('材料播放窗口超出显卡纹理容量');
  let t=w.textures[w.index];
  if(!t){
   t=gl.createTexture();w.textures.push(t);gl.bindTexture(gl.TEXTURE_2D,t);
   gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,width,height);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  }else gl.bindTexture(gl.TEXTURE_2D,t);
  const full=Math.floor(count/width),rows=Math.min(full-w.row,Math.max(1,Math.floor(budget/(16*width))));
  if(rows>0){
   gl.texSubImage2D(gl.TEXTURE_2D,0,0,w.row,width,rows,gl.RGBA,gl.FLOAT,a,w.row*4*width);
   w.row+=rows;budget-=rows*16*width;
  }
  if(w.row<full)break;
  if(count%width)gl.texSubImage2D(gl.TEXTURE_2D,0,0,full,count%width,1,gl.RGBA,gl.FLOAT,a,full*width*4);
  w.row=0;w.index++;
 }
 if(w.index===p.arrays.length){
  if(gl.getError()!==gl.NO_ERROR)throw Error('显卡无法上传材料播放窗口');
  w.bytes=p.arrays.reduce((sum,a)=>sum+a.byteLength,0);
  delete p.arrays;w.ready=true;w.resolve();w.resolve=null;
 }
}
function rimPump(d){
 if(d.closed||!d.plan)return;
 const maxWorkers=Math.min(4,Math.max(1,Math.floor((globalThis.navigator?.hardwareConcurrency||4)/2)));
 let loading=(d.inflight||0)+d.workers.filter(s=>s.job).length;
 for(const w of d.plan){
  if(loading>=maxWorkers)break;
  if(!w.started){loading++;rimJob(d,w);}
 }
 // Warm video memory ahead of the observer. The remaining lookahead stays
 // in host memory until the older GPU window has been retired.
 let resident=d.active?.bytes||0,upload=null;
 for(const w of d.plan){
  if(w.error){w.resolve?.();w.resolve=null;continue;}
  if(w===d.active)continue;
  if(w.ready){resident+=w.bytes;continue;}
  if(w.payload&&(resident<rimGpuBudget()||w===d.plan[0])){upload=w;break;}
  if(!w.payload)break;
 }
 if(upload){
  try{
   gl.activeTexture(gl.TEXTURE0+13);
   const begin=performance.now();
   for(let i=0;i<12&&!upload.ready;i++){
    rimUpload(d,upload,4*1024*1024);
    if(performance.now()-begin>=4)break;
   }
  }catch(e){
   for(const t of upload.textures)gl.deleteTexture(t);
   upload.textures=[];upload.payload=null;upload.error=e.message;upload.resolve?.();upload.resolve=null;
  }
  finally{gl.activeTexture(gl.TEXTURE0);}
  rimSchedule(d);
 }
}
function rimRequest(d,ids){
 const key=ids.join(',');
 if(key===d.requestKey)return d.plan[0];
 d.requestKey=key;d.plan=rimPlan(d,ids);const keep=new Set(d.plan);
 for(const w of d.windows.values())if(w!==d.active&&!keep.has(w))rimDisposeWindow(d,w);
 rimSchedule(d);return d.plan[0];
}
function rimActivate(d,w,ids){
 const p=w.payload,old=d.active;d.active=w;elasticState.textures=w.textures.slice(0,8);
 const roots=[],boxes=[];
 for(let i=w.first;i<w.end;i++){
  const n=i-w.first,visible=ids.includes(i);
  if(visible){roots.push(...p.roots.slice(5*n,5*n+5));boxes.push(...p.boxes[n]);}
 }
 Object.assign(d,{leafBounds:p.leaves,sliceBins:p.bins,rootOffset:ids.length?5*(ids[0]-w.first):0,roots,nodes:p.nodes,prisms:p.prisms,coverBounds:boxes,tileTree:p.tree,loadedKey:ids.join(','),loadedIDs:ids});
 if(old&&old!==w&&!d.plan.includes(old))rimDisposeWindow(d,old);
 diagnostics.materialResidentBytes=Array.from(d.windows.values()).reduce((sum,v)=>sum+(v.bytes||0),0);
 rimSchedule(d);
}
function rimReady(){
 const d=elasticState.dataset;if(!d?.windows)return true;
 try{
  const ids=rimWanted(d),key=ids.join(',');
  if(d.loadedKey===key)return true;
  const w=rimRequest(d,ids);
  const active=d.active;
  if(active&&ids.length&&ids[0]>=active.first&&ids.at(-1)<active.end)rimActivate(d,active,ids);
  else if(w.ready)rimActivate(d,w,ids);
  else if(w.error)throw Error(w.error);
  else {
   // A single late packet only needs its own upload. Prime again after
   // jumping across nonresident intervals, as when dragging the timeline.
   const packets=d.meta.packets,T=camera.coordinateTime/lightC();
   if(!active||active.first===active.end||T<packets[active.first].start-.15||T>packets[active.end-1].end+.15)d.buffering=true;
   return false;
  }
  return true;
 }catch(e){if(d.error!==e.message){d.error=e.message;elasticStatus('材料播放失败：'+e.message);changeTimeScale(0);}return false;}
}
async function rimPrime(d){
 const ids=rimWanted(d),w=rimRequest(d,ids);
 await w.done;if(d.closed||w.disposed)return;if(w.error)throw Error(w.error);
 rimActivate(d,w,ids);d.buffering=true;
 elasticStatus(d.meta.kind+' · '+d.meta.start.toFixed(3)+'—'+d.meta.end.toFixed(3)+' s · '+d.meta.termination);
}

// At a cold start or seek, accumulate the short dense contact sequence once.
// Time continues at the chosen rate once the pending GPU windows are usable.
function rimCanPlay(d){
 if(!d.buffering)return true;
 const T=camera.coordinateTime/lightC(),plan=d.plan||[];
 let remaining=0,prisms=0,bytes=d.active&&!plan.includes(d.active)?d.active.bytes:0;
 for(const w of plan){
  if(w.first===w.end)break;
  const packets=d.meta.packets;
  const cost=packets.slice(w.first,w.end).reduce((s,p)=>s+p.prisms,0);
  const hostOnly=prisms&&(prisms+cost>3000000*rimGpuBudget()/(2048*1024*1024)||bytes>=rimGpuBudget());
  prisms+=cost;bytes+=w.bytes||0;
  if(!w.ready&&!w.error&&(!hostOnly||!w.payload))remaining++;
  if(packets[w.end-1].end>=T+.75)break;
 }
 if(remaining!==d.waitCount){
  elasticStatus(remaining?'正在缓冲播放，还需 '+remaining+' 组显示数据…':d.meta.kind+' · '+d.meta.start.toFixed(3)+'—'+d.meta.end.toFixed(3)+' s · '+d.meta.termination);
  d.waitCount=remaining;
 }
 d.buffering=remaining>0;return !d.buffering;
}
