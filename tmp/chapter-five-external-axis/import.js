// Sampled rest tetrads and proper accelerations use the native Track layout.
window.prepareFilmTracks=async function(){
  const buffers=await Promise.all([0,1].map(async i=>{
    const response=await fetch('mouth-'+i+'.bin');
    return new Float64Array(await response.arrayBuffer());
  }));
  window.loadFilmTrack=(tr,m,r,shape)=>{
    const data=buffers[Number(m.center[0]>0)], P=ProperPortal, samples=[];
    const vec=(j,n)=>Array.from(data.subarray(j,j+n));
    for(let i=0;i<data.length;i+=33){
      const F=[0,1,2,3].map(k=>vec(i+5+4*k,4)),a=vec(i+21,3),w=vec(i+24,3);
      samples.push({t:data[i],z:vec(i+1,4),F,a,w,ad:vec(i+27,3),wd:vec(i+30,3),angle:0,dF:P.derivative(F,a,w)});
    }
    const first=samples[0],last=samples.at(-1),period=last.t-first.t;
    Object.assign(tr,{m,unitC:1,keys:samples.map(s=>({tau:s.t,a:s.a,w:s.w})),samples,
      active:true,fromFilm:true,loop:false,harmonic:false,linearCenter:false,spinAxis:null,spinTotal:0,
      start:first.t,end:last.t,period,dt:period/(samples.length-1),cycleDelta:P.sub(last.z,first.z),drift:[0,0,0],
      maxAccel:Math.max(...samples.map(s=>P.norm(s.a))),
      accelSupport:Math.max(...samples.map(s=>shape.R*Math.hypot(s.a[0],s.a[1])+shape.a*P.norm(s.a))),
      bounds:{lo:[1,2,3].map(j=>Math.min(...samples.map(s=>s.z[j]))-r),hi:[1,2,3].map(j=>Math.max(...samples.map(s=>s.z[j]))+r),
        maxGamma:Math.max(...samples.map(s=>s.F[0][0])),radius:r}});
    tr.controls=t=>{
      const j=Math.max(0,Math.min(samples.length-2,Math.floor((t-tr.start)/tr.dt))),p=samples[j],q=samples[j+1];
      const x=Math.max(0,Math.min(1,(t-p.t)/tr.dt)),args=(key,d)=>[p[key],q[key],p[d],q[d],tr.dt,x];
      return {a:P.herm(...args('a','ad')),w:P.herm(...args('w','wd')),ad:P.hermD(...args('a','ad')),wd:P.hermD(...args('w','wd'))};
    };
  };
};
