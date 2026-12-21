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
  window.travelProof={maxTransitions:0,interiorFrames:0,frequency:false};
  window.comparisonFrame=async function(p) {
    for(const [o,initial] of clocks)o.proper=initial+p.time*c;
    const state={chart:0,pair:0,q:p.eye};
    scene.camera={state,forward:p.forward,up:[0,1,0],mode:'static'};
    studioTransition=true;
    try {setScene(scene);} finally {studioTransition=false;}
    const beta=(p.fallTime>0?[0,-9.8*p.fallTime,0]:p.velocity).map(x=>x/c);
    const U=PortalMotion.boost([1,0,0,0],beta);
    const E=camera.E.map(v=>PortalMotion.boost(v,beta));
    if(p.dist>0) {
      // In this stationary low-speed geometry the direction follows a spatial geodesic.
      // Parameterize it by accumulated falling distance and transport the camera tetrad.
      const path=geometry.advance4(state,0,[1,0,-1,0],p.dist,[...E,U]);
      if(!path.ok || Math.abs(path.travelled-p.dist)>1e-6)throw Error('Camera travel '+path.reason);
      camera.state=path.state;camera.E=path.vectors.slice(0,3);camera.U=path.vectors[3];
      window.travelProof.maxTransitions=Math.max(window.travelProof.maxTransitions,path.transitions);
      if(path.state.chart!==0)window.travelProof.interiorFrames++;
    } else {camera.U=U;camera.E=E;}
    camera.mode='free';
    await prepareProperRenderer();
    cancelAnimationFrame(raf);paused=true;
    draw(view,true);
    if(!window.travelProof.frequency) {
      const prog=gl.getParameter(gl.CURRENT_PROGRAM);
      window.travelProof.frequency=['uColorShift','uDoppler'].every(name=>Number(gl.getUniform(prog,gl.getUniformLocation(prog,name)))===1);
      if(!window.travelProof.frequency)throw Error('Frequency disabled');
    }
    ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.976).split(',')[1];
  };
};
