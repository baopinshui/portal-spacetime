window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};setScene(base);
  const out=document.createElement('canvas');out.width=1920;out.height=1080;
  const ctx=out.getContext('2d',{alpha:false});
  const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*x*(10+x*(-15+6*x));};
  const gate=base.mouths[0].center,q0=prior.state.q;
  const radius=Math.hypot(q0[0]-gate[0],q0[2]-gate[2]);
  const height=q0[1]-gate[1],theta0=Math.atan2(gate[0]-q0[0],q0[2]-gate[2]);
  const pitch=-Math.atan2(height,radius),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const desk=returnDesk.contentWindow;
  desk.showPaper=true;
  desk.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:1.8,softPaper:1,downward:true};
  const target=[1,16.36,-.35+.68*(.35+.5*(.045-.4+.045+1.8))];
  window.returnFrame=k=>{
    const expand=ease(k/66),width=Math.round(960*(1-expand));
    const theta=theta0-(k+518)*4.5/60*Math.PI/180,yaw=Math.PI+theta;
    const cy=Math.cos(yaw),sy=Math.sin(yaw);
    const pose={state:{chart:0,pair:0,q:[gate[0]-radius*Math.sin(theta),gate[1]+height,gate[2]+radius*Math.cos(theta)]},
      U:[1,0,0,0],E:[[0,-cy,0,-sy],[0,sp*sy,cp,-sp*cy],[0,-sy*cp,sp,cy*cp]],
      coordinateTime:prior.coordinateTime+(k+518)/60,properTime:prior.properTime+(k+518)/60,mode:'static'};
    PortalStudioCore.install(camera,pose);
    if(width>0){
    settings.fov=2*Math.atan(Math.tan(base.settings.fov*Math.PI/360)*width/1920)*180/Math.PI;
    settings.exposure=base.settings.exposure;
    draw({rect:[0,0,width,1080],origin:[0,0],size:[width,1080]},true);
    ctx.drawImage(canvas,0,0,width,1080,0,0,width,1080);
    }
    {
      const angle=8*Math.PI/180;
      const eye=[target[0]-14*Math.cos(angle),target[1]-14*Math.sin(angle),target[2]+8.1];
      desk.filmCamera={target,eye,fov:36-6*expand};
      desk.holeOffset=3.9*ease((k-66)/138)-6.4*ease((k-220)/162);
      ctx.drawImage(desk.PortalPaperRender.frame(1920-width,1080,{params:{R:2,a:.3,h:.12},local:0,shot:{duration:54}}),width,0);
      ctx.fillStyle='rgba(245,245,240,'+(1-expand)+')';ctx.fillRect(width-2,0,4,1080);
    }
    window.frameDiagnostics={k,width,offset:desk.holeOffset};
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:395,firstFrame:33539,endExclusive:33934,defaultParams:{R:2,a:.3,h:.12}};
};
