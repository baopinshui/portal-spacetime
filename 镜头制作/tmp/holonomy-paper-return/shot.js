window.startReturn = function(src) {
  cancelAnimationFrame(raf);
  paused=true;
  studioExportSize=[960,1080];
  resize();
  const scene=structuredClone(src);
  Object.assign(scene.settings,{doppler:false,colorShift:false,fogDistance:0,transferEnabled:false,budget:512});
  scene.params={R:2,a:.3,h:.12};
  const A=[7.5,0,1.65], B=[-5.7,0,296.7047466666667];
  const rest=[0,0,0],velocity=[0,0,-.8],gamma=5/3;
  scene.mouths=scene.mouths.slice(0,2);
  scene.mouths.forEach((m,i)=>Object.assign(m,{center:i?B:A,basis:[[-1,0,0],[0,1,0],[0,0,-1]],clock:0,velocity:i?velocity:rest}));
  const C=PortalStudioCore, model=scene.objects.find(o=>o.id==='clock1');
  scene.objects=scene.objects.filter(o=>o.id==='ground');
  function clock(id,position,size,color,angles=rest,speed=rest,proper=216.5){
    scene.objects.push({...structuredClone(model),id,name:id,position,chart:0,time:0,angles,velocity:speed,proper,size:[size,size,size],color});
  }
  const gold=[.98,.63,.12], cyan=[.08,.83,.91];
  clock('A-rim-clock',C.add(A,[.79,-.42,-1.12]),.43,gold);
  clock('B-rim-clock',C.add(B,[.85,.27,-1.22/gamma]),.43,cyan,rest,velocity,216.5-.8*1.22);
  clock('ground-clock-left',[9.8,-2.8,-.85],.7,gold,[58,0,0]);
  clock('ground-clock-right',[-8.65,-2.8,-5.35],.7,gold,[20,0,0]);
  setScene(scene);
  const eye=[2.1,4.7,-29],aim=[.6,-.3,1.7];
  camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
  settings.fov=48;
  const desk=returnDesk.contentWindow;
  desk.showPaper=true;
  desk.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:1.8,softPaper:1,downward:true};
  const target=[1,16.36,-.35+.68*(.35+.5*(.045-.4+.045+1.8))],ang=8*Math.PI/180;
  desk.filmCamera={target,eye:[target[0]-20*Math.cos(ang),target[1]-20*Math.sin(ang),target[2]+11.6],fov:29};
  const out=document.createElement('canvas');out.width=1920;out.height=1080;
  const ctx=out.getContext('2d',{alpha:false});
  window.returnFrame=k=>{
    const t=386+k*.028;
    camera.coordinateTime=t;camera.properTime=t;
    draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);
    desk.holeOffset=2.95*Math.sin(2*Math.PI*k/840);
    ctx.drawImage(desk.PortalPaperRender.frame(960,1080,{params:scene.params,local:0,shot:{duration:54}}),960,0);
    return out.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:971};
};

