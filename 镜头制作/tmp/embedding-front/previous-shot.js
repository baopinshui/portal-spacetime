window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:0,h:0};setScene(base);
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
  const dir0=[.86,.36,1.0],len=Math.hypot(...dir0),distance=13;
  const initialAz=Math.atan2(dir0[1],dir0[0]),elevation=Math.asin(dir0[2]/len);
  window.returnFrame=k=>{
    const restore=ease(k/90),reveal=ease((k-12)/132),width=Math.round(1920-960*reveal);
    const shape={R:2,a:.3*restore,h:.12*restore};
    if(params.a!==shape.a||params.h!==shape.h)setParameters(shape);
    const theta=theta0-(k+1)*4.5/60*Math.PI/180,yaw=Math.PI+theta;
    const cy=Math.cos(yaw),sy=Math.sin(yaw);
    const pose={state:{chart:0,pair:0,q:[gate[0]-radius*Math.sin(theta),gate[1]+height,gate[2]+radius*Math.cos(theta)]},
      U:[1,0,0,0],E:[[0,-cy,0,-sy],[0,sp*sy,cp,-sp*cy],[0,-sy*cp,sp,cy*cp]],
      coordinateTime:prior.coordinateTime+(k+1)/60,properTime:prior.properTime+(k+1)/60,mode:'static'};
    PortalStudioCore.install(camera,pose);
    settings.fov=2*Math.atan(Math.tan(base.settings.fov*Math.PI/360)*width/1920)*180/Math.PI;
    settings.exposure=base.settings.exposure;
    draw({rect:[0,0,width,1080],origin:[0,0],size:[width,1080]},true);
    ctx.drawImage(canvas,0,0,width,1080,0,0,width,1080);
    if(width<1920){
      const az=initialAz+.014*k/60;
      const eye=[target[0]+distance*Math.cos(elevation)*Math.cos(az),target[1]+distance*Math.cos(elevation)*Math.sin(az),target[2]+distance*Math.sin(elevation)];
      desk.filmCamera={target,eye,fov:33};
      ctx.drawImage(desk.PortalPaperRender.frame(960,1080,{params:{R:2,a:.3,h:.12},local:0,shot:{duration:54}}),width,0);
      ctx.fillStyle='rgba(245,245,240,'+reveal+')';ctx.fillRect(width-2,0,4,1080);
    }
    const opacity=1-ease(k/30);
    window.frameDiagnostics={frame:33022+k,shape,width,formulaOpacity:opacity,pose};
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:517,firstFrame:33022,endExclusive:33539,defaultParams:{R:2,a:.3,h:.12}};
};
