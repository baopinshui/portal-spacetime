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
  // The centre lies on B's incoming worldline, 3.75 units upstream of A's plane.
  addClock('incoming-lab-clock',[B[0]-.38,.94,A[2]+3.75],.54,[.97,.68,.22],[0,0,0]);
  setScene(scene);
  const eye=[3.0,4.4,-24.8], aim=[-.55,.20,3.9];
  camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
  settings.fov=53;
  const observationTime = z => (B[2]-z)/beta + Math.hypot(B[0]-eye[0],eye[1],z-eye[2]);
  const film=document.createElement('canvas');
  film.width=1920;film.height=1080;
  const ctx=film.getContext('2d');
  const track=ClockWorldlines.build(scene.objects[scene.objects.length-1],geometry);
  const out=track.segments[track.segments.length-1],leaveTime=track.events[1].event[0];
  const leave=out.O.slice(1).map((x,i)=>x+(leaveTime-out.O[0])*out.U[i+1]/out.U[0]);
  const eyeA=[-.9,3.9,-14.6],targetA=[7.75,.50,-2.7];
  const arrivalAtCamera=leaveTime+Math.hypot(...C.sub(leave,eyeA));
  const smooth=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)};
  function view(pos,target,fov,t){
    camera.reset({chart:0,pair:0,q:pos},C.unit(C.sub(target,pos)),[0,1,0]);
    settings.fov=fov;camera.coordinateTime=t;camera.properTime=t;
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
  }
  window.returnFrame = (j) => {
    const t=observationTime(13.2)+(j-489)*.023;
    // Each camera receives photons from the actual crossing event at its own observation time.
    const switchView=smooth((j-722)/24);
    if(switchView<1){
      view(eye,aim,53,t);
      ctx.globalAlpha=1;ctx.drawImage(canvas,0,0);
    }
    if(switchView>0){
      const follow=smooth((j-805)/254);
      view(eyeA,C.add(targetA,[0,0,-3.6*follow]),48,arrivalAtCamera+(j-793)*.017);
      ctx.globalAlpha=switchView;ctx.drawImage(canvas,0,0);ctx.globalAlpha=1;
    }
    window.frameDiagnostics={t,switchView,leave};
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  window.clockAudit={objects:scene.objects,events:track.events,segments:track.segments.map(s=>({chart:s.chart,O:s.O,U:s.U,E:s.E,pair:s.pair}))};
  return {frames:1059,events:track.events,segments:track.segments.map(s=>[s.chart,s.O,s.U])};
};


