window.beginFork=async function(width){
  cancelAnimationFrame(raf);paused=true;
  const cfg=/* SCENE */;
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,transferEnabled:false,
    dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,exposure:1.5,debug:0,fov:89};
  const route=/* ROUTE */;
  const height=width*9/16, half=width/2, scale=width/1920;
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();
  cancelAnimationFrame(raf);paused=true;resize();
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ink=film.getContext('2d',{alpha:false});
  function ease(k,a,b){const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t**3*(10+t*(-15+6*t));}
  function pane(side,k,split){
    const p=route.tracks[side][k];
    camera.state=structuredClone(p.state);camera.U=p.U.slice();camera.E=p.E.map(e=>e.slice());
    camera.coordinateTime=p.T;camera.properTime=p.tau;camera.mode='free';
    // Preserve the optical centre at the join. Each half then gains its own principal point.
    const offset=(side===0?-1:1)*width*.25*split;
    const focal0=960/Math.tan(89*Math.PI/360),focal1=635;
    settings.fov=Math.atan(960/(focal0+(focal1-focal0)*split))*360/Math.PI;
    draw({rect:[side*half,0,half,height],size:[width,height],origin:[offset,0]},true);
    ink.drawImage(canvas,side*half,0,half,height,side*half,0,half,height);
  }
  window.forkFrame=k=>{
    const split=ease(k,0,77);
    pane(0,k,split);pane(1,k,split);
    ink.save();ink.scale(scale,scale);
    if(k>0){
      ink.globalAlpha=ease(k,2,36);
      ink.fillStyle='#f5f5f0';ink.fillRect(958,0,4,1080);
    }
    if(k>=route.freeze){
      ink.globalAlpha=.5+.5*ease(k,route.freeze,route.freeze+9);
      ink.fillStyle='#fff';ink.strokeStyle='#182029';ink.lineWidth=5;ink.lineJoin='round';
      for(const x of [44,65]){
        ink.beginPath();ink.roundRect(x,48,12,40,2);
        ink.stroke();ink.fill();
      }
    }
    ink.restore();
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {width,height,freeze:route.freeze,audit:route.audit,renderer:getState().render.renderer};
};
