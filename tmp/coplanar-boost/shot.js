window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:false,colorShift:false,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};
  base.mouths=base.mouths.slice(0,2);
  base.mouths.forEach((m,i)=>{
    m.center=[i?3.75:-3.75,0,0];
    m.basis=i?[[-1,0,0],[0,1,0],[0,0,-1]]:[[1,0,0],[0,1,0],[0,0,1]];
  });
  base.objects=base.objects.filter(o=>['ground','sphere1','sphere2','box1'].includes(o.id));
  const props={sphere1:[8,-2.5,-14],sphere2:[-8,-2.7,-9],box1:[1,-2.4,-16]};
  for(const o of base.objects)if(props[o.id]){
    o.position=props[o.id];if(o.type==='sphere')o.size=Array(3).fill(o.id==='sphere1'?1:.8);
    else o.size=[.75,1.1,.75];
  }
  const speed=.45, velocity=[speed,0,0],gamma=1/Math.sqrt(1-speed*speed);
  const boosted=structuredClone(base);
  // At lab simultaneity T=0, x=x'/gamma and the mouth clock reads -v*x'.
  for(const m of boosted.mouths){
    m.clock=-speed*m.center[0];m.center[0]/=gamma;m.velocity=velocity;
  }
  const out=document.createElement('canvas');out.width=1920;out.height=1080;
  const ctx=out.getContext('2d',{alpha:false});
  const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*x*(10+x*(-15+6*x));};
  let installed=null;
  function portalFrame(k,moving){
    const scene=moving?boosted:base;
    if(installed!==scene){setScene(scene);installed=scene;}
    const angle=(-9+19*k/665)*Math.PI/180;
    const eye=[14*Math.sin(angle),2.05,14*Math.cos(angle)];
    camera.reset({chart:0,pair:0,q:eye},eye.map((x,i)=>(i===1?.28:0)-x),[0,1,0]);
    const t=(k-465)/60;
    camera.coordinateTime=t;camera.properTime=t;
    if(moving){
      const pose=PortalStudioCore.snapshot(camera);
      const event=PortalMotion.boost([t,...eye],velocity);
      pose.state.q=event.slice(1);pose.coordinateTime=event[0];
      pose.U=PortalMotion.boost(pose.U,velocity);
      pose.E=pose.E.map(axis=>PortalMotion.boost(axis,velocity));
      PortalStudioCore.install(camera,pose);
    }
    settings.fov=63;
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
  }
  const desk=returnDesk.contentWindow;
  desk.showPaper=true;
  desk.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:1.8,softPaper:1,downward:true};
  const target=[1,16.36,-.35+.68*(.35+.5*(.045-.4+.045+1.8))];
  window.returnFrame=k=>{
    const shrink=ease(k/88), slide=ease((k-104)/84);
    const panelWidth=1920-Math.round(960*shrink);
    const width=1920-panelWidth+Math.round(960*slide);
    const blend=ease((k-465)/50);
    if(width){
      const left=Math.floor((1920-width)/2);
      if(blend<1){
        portalFrame(k,false);
        ctx.drawImage(canvas,left,0,width,1080,0,0,width,1080);
      }
      if(blend>0){
        portalFrame(k,true);ctx.globalAlpha=blend;
        ctx.drawImage(canvas,left,0,width,1080,0,0,width,1080);
        ctx.globalAlpha=1;
      }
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
  return {frames:666,firstFrame:33934,endExclusive:34600,defaultParams:{R:2,a:.3,h:.12}};
};
