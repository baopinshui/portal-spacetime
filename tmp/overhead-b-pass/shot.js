window.startReturn = function(source) {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  const scene = structuredClone(source);
  Object.assign(scene.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  scene.params = {R:2,a:.3,h:.12};
  const beta = .8, gamma = 1/Math.sqrt(1-beta*beta);
  const A = [7.5,0,1.65], B = [-5.7,0,296.7047466666667];
  const velocity = [0,0,-beta], rest = [0,0,0];
  scene.mouths = scene.mouths.slice(0,2);
  scene.mouths.forEach((mouth,i) => {
    Object.assign(mouth,{center:i?B:A,basis:[[-1,0,0],[0,1,0],[0,0,-1]],clock:0,velocity:i?velocity:rest});
  });
  const clock = source.objects.find(o=>o.id==='clock1');
  scene.objects = scene.objects.filter(o=>o.id==='ground');
  const C = PortalStudioCore, gold = [.98,.63,.12], aqua = [.08,.83,.91], offset = 216.5;
  function addClock(id,position,size,color,angles=rest,speed=rest,proper=offset) {
    scene.objects.push({...structuredClone(clock),id,name:id,position,chart:0,time:0,angles,velocity:speed,proper,size:[size,size,size],color});
  }
  addClock('A-rim-clock',C.add(A,[.79,-.42,-1.12]),.43,gold);
  addClock('B-rim-clock',C.add(B,[.85,.27,-1.22/gamma]),.43,aqua,rest,velocity,offset-beta*1.22);
  addClock('ground-clock-left',[9.8,-2.8,-.85],.7,gold,[58,0,0]);
  addClock('ground-clock-right',[-8.65,-2.8,-5.35],.7,gold,[20,0,0]);
  setScene(scene);
  const eye=[.5,23,-12], aim=[.5,-.9,-.4];
  camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,0,1]);
  settings.fov=63;
  const observationTime = z => (B[2]-z)/beta + Math.hypot(B[0]-eye[0],eye[1],z-eye[2]);
  const film=document.createElement('canvas');
  film.width=1920;film.height=1080;
  const ctx=film.getContext('2d');
  window.returnFrame = () => {
    const t=observationTime(A[2]);
    camera.coordinateTime=t;
    camera.properTime=t;
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
    ctx.drawImage(canvas,0,0);
    window.frameDiagnostics={t};
    return film.toDataURL('image/png').split(',')[1];
  };
  return {frames:1};
};


