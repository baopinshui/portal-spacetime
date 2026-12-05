window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};setScene(base);
  const out=document.createElement('canvas');out.width=1920;out.height=1080;
  const ctx=out.getContext('2d',{alpha:false});
  const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*x*(10+x*(-15+6*x));};
  const eyeWorld=[-15.2744,9.8773,12.6030], heading=.640717, tilt=-.321805;
  const forward=[Math.sin(heading)*Math.cos(tilt),Math.sin(tilt),-Math.cos(heading)*Math.cos(tilt)];
  camera.reset({chart:0,pair:0,q:eyeWorld},forward,[0,1,0]);
  settings.fov=2*Math.atan(348/279.6964)*180/Math.PI;
  settings.exposure=base.settings.exposure;
  const desk=returnDesk.contentWindow;
  desk.showPaper=true;
  desk.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:1.8,softPaper:1,downward:true};
  const target=[1,16.36,-.35+.68*(.35+.5*(.045-.4+.045+1.8))];
  window.returnFrame=k=>{
    const shrink=ease(k/88), slide=ease((k-104)/84);
    const panelWidth=1920-Math.round(960*shrink);
    const width=1920-panelWidth+Math.round(960*slide);
    camera.coordinateTime=prior.coordinateTime+(913+k)/60;
    camera.properTime=prior.properTime+(913+k)/60;
    if(width){
      draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
      ctx.drawImage(canvas,Math.floor((1920-width)/2),0,width,1080,0,0,width,1080);
    }
    if(width<1920){
      const angle=8*Math.PI/180;
      const eye=[target[0]-14*Math.cos(angle),target[1]-14*Math.sin(angle),target[2]+8.1];
      desk.filmCamera={target,eye,fov:30+6*shrink};
      desk.holeOffset=-2.5*(1-shrink);
      ctx.drawImage(desk.PortalPaperRender.frame(panelWidth,1080,{params:{R:2,a:.3,h:.12},local:0,shot:{duration:54}}),width,0);
      ctx.fillStyle='rgba(245,245,240,'+(shrink*(1-slide))+')';ctx.fillRect(width-2,0,4,1080);
    }
    window.frameDiagnostics={k,width,offset:desk.holeOffset};
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:317,firstFrame:33934,endExclusive:34251,defaultParams:{R:2,a:.3,h:.12}};
};
