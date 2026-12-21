const all={},extents={};const env=process.env;
const names=(env.CASES||(f==='base'?'equal':'equal fixed wave')).split(' ');
const N=+(env.N||40);
const original=await ev(()=>portalDebug.getState());
await ev(()=>{portalDebug.setPaused(true);const gl=portalDebug.gl;window.tq=gl.getExtension('EXT_disjoint_timer_query_webgl2');if(!tq)throw Error('GPU timing unavailable')});
for(const name of names){
 const scene=name.startsWith('show')?await ev(id=>{document.getElementById(id).click();const s=portalDebug.getState();if(!s.passage)throw Error(document.getElementById('scaleHint').innerText);return s;},name):name==='legacy'?structuredClone(original):name==='swept'?JSON.parse(fs.readFileSync('examples/swept-object.json','utf8')).scene:JSON.parse(fs.readFileSync('examples/weyl-v33/'+name.split('_')[0]+'.json','utf8'));
 if(name==='legacy') {scene.camera.coordinateTime=0; scene.camera.properTime=0;}
 if(!scene.settings)scene.settings={};
 if(name==='legacy'||name==='swept')Object.assign(scene.settings,{transferEnabled:false,scale:1,dynamicScale:1});
 if(name.includes('same')){scene.settings.fov=57.1;scene.camera.state.q=[0,0,9.45];scene.mouths[0].center[0]=-2.715}
 if(name.includes('reuse'))scene.settings.transferEnabled=true;
 if(name.includes('full'))scene.settings.shiftCutoff=false;
 if(name.includes('rgb'))scene.settings.colorShift=true;
 if(name.includes('outside'))scene.settings.debug=9;
 if(name.includes('still')){delete scene.mouths[1].motion;scene.mouths[1].velocity=[0,0,0];}
 if(name.includes('wide'))scene.settings.fov=110;
 if(name.includes('no'))await ev(()=>window.disableMarkers=true);else await ev(()=>window.disableMarkers=false);
 const init=await ev(scene=>{
 const d=portalDebug;const s=d.setScene(scene);d.setPaused(true);window.samples=[];const gl=d.gl;
 let a=new Uint8Array(4);window.finish=()=>gl.readPixels(430,295,1,1,gl.RGBA,gl.UNSIGNED_BYTE,a);
 const cam=d.camera,phase0=cam.coordinateTime;
 window.renderBatch=(n,offset,P,warm=false)=>{
 const queries=[];let start=performance.now();
 for(let i=0;i<n;i++){
 cam.coordinateTime=s.passage?phase0+16*(((i+offset)*.61803398875%1)-.5):23.7232369696*((i+offset)*.61803398875%1);
 const q=gl.createQuery();gl.beginQuery(tq.TIME_ELAPSED_EXT,q);d.renderOnce();gl.endQuery(tq.TIME_ELAPSED_EXT);queries.push(q);
 }
 const submit=performance.now()-start;
 finish();const wall=performance.now()-start;
 window.batch={submit,wall,queries};return {n,wall,submit,err:gl.getError()};
 };
 window.readBatch=()=>{const b=window.batch;if(!gl.getQueryParameter(b.queries.at(-1),gl.QUERY_RESULT_AVAILABLE))return null;
 const t=b.queries.map(q=>{const r=gl.getQueryParameter(q,gl.QUERY_RESULT)*1e-6;gl.deleteQuery(q);return r;});const dj=gl.getParameter(tq.GPU_DISJOINT_EXT);return {gpu:t,disjoint:dj,wall:b.wall,submit:b.submit}};
 gl.getParameter(tq.GPU_DISJOINT_EXT);d.renderOnce();finish();
 return {size:[gl.drawingBufferWidth,gl.drawingBufferHeight],name:d.getState().render.renderer,fov:s.settings.fov,reuse:s.settings.transferEnabled};
 },scene);
 const batches=[]; const next=async(n,i)=>{const r=await ev(([n,i])=>renderBatch(n,i),[n,i]);if(r.err)throw Error(JSON.stringify(r));for(let j=0;j<60;j++){const b=await ev(()=>readBatch());if(b)return b;await sleep(5)}throw Error('timer')};
 const warm=await next(9,103);console.log(name,'warm',warm.gpu.map(x=>+x.toFixed(1)));
 for(let i=0;i<N;i+=10){const b=await next(Math.min(10,N-i),i);if(b.disjoint||b.gpu.some(x=>x<=0))throw Error('disjoint');batches.push(b);}
 const times=batches.flatMap(b=>b.gpu).sort((a,b)=>a-b),sum=times.reduce((a,b)=>a+b,0);
 const report={ms:sum/N,fps:1000*N/sum,p50:times[Math.floor(.5*N)],p95:times[Math.ceil(.95*N)-1],throughput:N*1000/batches.reduce((x,b)=>x+b.wall,0)};
 console.log(f,name,init.size,init.fov,report);all[name]={init,report,batches};fs.writeFileSync(path.join(__dirname,env.TAG||f+'-perf.json'),JSON.stringify(all,null,2));
}

