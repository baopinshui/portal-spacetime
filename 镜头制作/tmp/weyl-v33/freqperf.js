const snapshot=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_diagnostics (6).json','utf8'));
const tag=process.argv[3]||'ref';
const data=await ev(async({camera,settings})=>{
 const d=portalDebug,g=d.gl;weyl.seek(0);d.setPaused(true);d.setSettings({...settings,timeScale:0});d.setCamera(camera);
 const raf=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 await new Promise(r=>setTimeout(r,1200));
 const a=d.getState().render,dt=[],gpu=[];
 let start=await raf(),t=start;
 while(t-start<3100){
  let tm=await raf();dt.push(tm-t);t=tm;
  if(dt.length%9===0)gpu.push(d.getState().render.gpuFrameMS);
 }
 let b=d.getState().render;
 dt.sort((a,b)=>a-b);gpu.sort((a,b)=>a-b);
 const elapsed=(t-start)/1000;
 return {renderer:b.renderer,size:b.resolution,submitted:(b.frameCount-a.frameCount)/elapsed,completed:(b.completedFrameCount-a.completedFrameCount)/elapsed,raf:dt.length/elapsed,med:dt[Math.floor(dt.length/2)],q95:dt[Math.floor(dt.length*.95)],gpuMS:gpu[Math.floor(gpu.length/2)],errors:g.getError(),t:d.camera.coordinateTime};
},snapshot);
console.log(data);fs.writeFileSync(path.join(here,'freqperf-'+tag+'.json'),JSON.stringify(data,null,2))
