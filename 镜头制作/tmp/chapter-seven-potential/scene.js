window.makeComparisonFrames=async function(width,scene) {
  cancelAnimationFrame(raf);
  paused=true;
  studioExportSize=[width,width*9/16];
  resize();
  const view={rect:[0,0,...studioExportSize],size:studioExportSize,origin:[0,0]};
  const film=document.createElement('canvas');
  [film.width,film.height]=studioExportSize;
  const ctx=film.getContext('2d',{alpha:false});
  const c=scene.settings.lightSpeed;
  const clocks=scene.objects.filter(o=>o.type==='clock').map(o=>[o,o.proper]);
  const [eye,forward]=[[-8.739999999999998, 2.31, 0.3], [-0.029088168681790306, -0.998087787893929, -0.054540316278356774]];
  const initial={chart:0,pair:0,q:eye};
  scene.camera={state:initial,forward,up:[0,1,0],mode:'static'};
  setScene(scene);
  let state=initial, ray=[1,0,-1,0], opticalTime=0, distance=0, switches=0;
  const axes=camera.E.map(v=>v.slice());
  let basis=axes.map(v=>v.slice());
  const along=axes.map(e=>-e[2]), rest=[1,0,0,0];
  window.travelProof={frequency:false,maxTransitions:0,interiorFrames:0,entry:null,exit:null};
  function advanceTo(d) {
    if(d<distance-1e-9)throw Error('Shutter time out of order');
    while(d-distance>1e-9){
      const step=Math.min(12,d-distance);
      const path=geometry.advance4(state,opticalTime,ray,step,basis);
      if(!path.ok || Math.abs(path.travelled-step)>1e-6)throw Error('Fall: '+path.reason);
      state=path.state;ray=path.k;basis=path.vectors;opticalTime=path.time;
      distance+=step;switches+=path.transitions;
    }
  }
  window.comparisonFrame=async function(p) {
    for(const [o,initial] of clocks)o.proper=initial+p.time*c;
    studioTransition=true;
    try{setScene(scene);}finally{studioTransition=false;}
    const weights=p.sharp?[-.22,0,.22]:[0];
    let samples=0;
    for(const offset of weights){
      const tau=p.fallTime+offset*.008,v=9.8*tau,b=v/c,gamma=1/Math.sqrt(1-b*b);
      advanceTo(.5*9.8*tau*tau);
      const direction=[0,...ray.slice(1)];
      camera.state=state;
      camera.U=rest.map((x,i)=>gamma*(x+b*direction[i]));
      camera.E=basis.map((e,j)=>e.map((x,i)=>x+along[j]*((gamma*gamma*b*b/(1+gamma))*direction[i]+gamma*b*rest[i])));
      camera.mode='free';
      await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;draw(view,true);
      ctx.globalAlpha=1/(++samples);ctx.drawImage(canvas,0,0);ctx.globalAlpha=1;
      window.travelProof.maxTransitions=switches;
      if(state.chart!==0)window.travelProof.interiorFrames++;
    }
    const report={time:p.fallTime,speed:9.8*p.fallTime,distance,switches};
    if(!window.travelProof.entry)window.travelProof.entry=report;
    window.travelProof.exit=report;
    if(!window.travelProof.frequency) {
      const prog=gl.getParameter(gl.CURRENT_PROGRAM);
      window.travelProof.frequency=['uColorShift','uDoppler'].every(name=>Number(gl.getUniform(prog,gl.getUniformLocation(prog,name)))===1);
      if(!window.travelProof.frequency)throw Error('Frequency disabled');
    }
    return film.toDataURL('image/jpeg',.976).split(',')[1];
  };
};
