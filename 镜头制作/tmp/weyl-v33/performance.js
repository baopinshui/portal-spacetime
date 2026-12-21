const pf=await ev(async()=>{
 const d=portalDebug, sleep=(t)=>new Promise(resolve=>setTimeout(resolve,t)),frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const result=[];
 for(const [t,v,c] of [[-16,0,1],[5,0,1],[0,4,1],[-16,0,299792458]]){
  d.setLightSpeed(c);weyl.seek(t);weyl.view(v);if(v!==4)document.querySelector('#btnPause').click();
  await sleep(800);
  const a=d.getState().render,dt=[],gpu=[];
  let s=await frame(),end=s;
  while(end<s+2200){
   const now=await frame();dt.push(now-end);end=now;
   if(dt.length%12===0)gpu.push(d.getState().render.gpuFrameMS);
  }
  const z=d.getState().render;
  dt.sort((a,b)=>a-b);gpu.sort((a,b)=>a-b);const elapsed=(end-s)/1000;
  result.push({t,v,c,render:z.renderer,pixels:z.resolution,submitted:(z.frameCount-a.frameCount)/elapsed,completed:(z.completedFrameCount-a.completedFrameCount)/elapsed,raf:dt.length/elapsed,med:dt[Math.floor(dt.length/2)],q95:dt[Math.floor(dt.length*.95)],gpuMS:gpu[Math.floor(gpu.length/2)],errors:d.gl.getError()});
 }
 return result;
});
fs.writeFileSync(path.join(here,'vulkan.json'),JSON.stringify(pf,null,2));console.table(pf.map(({render,...r})=>r));
