window.startReturn = function(source) {
  cancelAnimationFrame(raf);
  paused=true;studioExportSize=[1920,1080];resize();
  const C=PortalStudioCore,W=ClockWorldlines,S=structuredClone(source);
  const rest=[0,0,0], beta=.8, dt=.096, start=233, altitude=9.7;
  S.params={R:2,a:.3,h:.12};
  Object.assign(S.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  S.mouths=S.mouths.slice(0,2);
  S.mouths.forEach((m,i)=>Object.assign(m,{
    center:i?[-5.7,0,296.7047466666667]:[7.5,0,1.65],
    basis:[[-1,0,0],[0,1,0],[0,0,-1]],clock:0,velocity:i?[0,0,-beta]:rest
  }));
  const A=S.mouths[0].center,B=S.mouths[1].center,velocity=S.mouths[1].velocity,gamma=1/.6;
  const clock = source.objects.find(o=>o.id==='clock1');
  S.objects = S.objects.filter(o=>o.id==='ground');
  const gold = [.98,.63,.12], aqua = [.08,.83,.91], offset = 216.5;
  function addClock(id,position,size,color,angles=rest,speed=rest,proper=offset) {
    S.objects.push({...structuredClone(clock),id,name:id,position,chart:0,time:0,angles,velocity:speed,proper,size:[size,size,size],color});
  }
  addClock('A-rim-clock',C.add(A,[.79,-.42,-1.12]),.43,gold);
  addClock('B-rim-clock',C.add(B,[.85,.27,-1.22/gamma]),.43,aqua,rest,velocity,offset-beta*1.22);
  addClock('ground-clock-left',[9.8,-2.8,-.85],.7,gold,[58,0,0]);
  addClock('ground-clock-right',[-8.65,-2.8,-5.35],.7,gold,[20,0,0]);
  // The centre lies on B's incoming worldline, 3.75 units upstream of A's plane.
  addClock('incoming-lab-clock',[B[0]-.38,.94,A[2]+3.75],.54,[.97,.68,.22],[0,0,0]);

  const halfThroat=Math.PI*S.params.h/2, mid=-S.params.a+halfThroat;
  const samples=[
    [1,186,-.68,1.14,.39,.55,'box',[1,.61,.10],.38],
    [0,248,-.78,1.11,.25,.72,'sphere',[1,.92,.64],.36],
    [1,308,.58,1.11,-.40,.46,'box',[.96,.22,.47],.34],
    [1,366,-.32,1.13,.16,.83,'sphere',[.61,.90,.20],.39],
    [0,428,.65,1.12,-.44,.54,'box',[.65,.41,1],.36],
    [1,488,.35,1.15,.30,.64,'sphere',[1,.58,.22],.38]
  ];
  for(const [i,frame,x,y,vx,vz,type,color,r] of samples){
    const m=S.mouths[i],speed=[vx,0,vz];
    const crossTime=start+frame*dt-Math.hypot(x,altitude-y,halfThroat);
    const initial=W.worldEvent([crossTime-6,x-vx*6,y,-S.params.a-vz*6],m);
    const U=W.worldFour(PortalMotion.boost([1,0,0,0],speed),m);
    S.objects.push({id:'pass-'+frame,name:'pass-'+frame,type,chart:0,position:initial.slice(1),
      time:initial[0],proper:0,velocity:U.slice(1).map(v=>v/U[0]),angles:[0,0,0],
      size:[r*.86,r*.86,r*.86],style:type==='sphere'?1:0,color});
  }
  setScene(S);
  const desk=returnDesk.contentWindow;
  desk.showPaper=true;
  desk.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:1.8,softPaper:1,downward:true};
  const target=[1,16.36,-.35+.68*(.35+.5*(.045-.4+.045+1.8))],ang=8*Math.PI/180;
  desk.filmCamera={target,eye:[target[0]-20*Math.cos(ang),target[1]-20*Math.sin(ang),target[2]+11.6],fov:29};
  function ease(k,n){let x=Math.max(0,Math.min(1,k/n));return x*x*x*(10+x*(-15+6*x));}
  // Integral of a cubic speed ramp. The clocks keep ticking forwards as the shot settles.
  function rampDistance(k,n){
    if(k<=0)return 0;
    if(k>=n)return k-n/2;
    const x=k/n;
    return n*x*x*x*(1-x/2);
  }
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  window.shiftAmount=0; const firstWorldFrame=1579;
  const from=[2.1,4.7,-29],fromAim=[.6,-.3,1.7],toAim=C.add(A,[0,.27,0]);
  const bearing=Math.atan2(from[0]-fromAim[0],fromAim[2]-from[2]);
  const radius=Math.hypot(from[0]-fromAim[0],from[2]-fromAim[2]);
  window.returnFrame=j=>{
    const k=firstWorldFrame+j,open=ease(j-4,85),edge=960+Math.round(960*open);
    const u=ease(j-4,226),settle=ease(j-195,153);
    const aim=C.mix(fromAim,toAim,u);
    const r=Math.exp((1-u)*Math.log(radius)+u*Math.log(7.38))-.17*settle;
    const b=bearing+(-.42-bearing)*u+.05*Math.sin(Math.PI*u)+.025*settle;
    const eye=[aim[0]+Math.sin(b)*r,aim[1]+(from[1]-fromAim[1])*(1-u)+1.55*u,
               aim[2]-Math.cos(b)*r];
    camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
    const tau=start+530*dt+dt*k+.060*rampDistance(k,330)-.128*rampDistance(k-820,120);
    camera.coordinateTime=tau;camera.properTime=tau;
    const lens=(1-u)*Math.tan(24*Math.PI/180)/960+u*Math.tan(30.2*Math.PI/180)/1920;
    settings.fov=2*Math.atan(lens*edge)*180/Math.PI;
    draw({rect:[0,0,edge,1080],origin:[0,0],size:[edge,1080]},true);
    ctx.drawImage(canvas,0,0);
    if(edge<1920){
      desk.holeOffset=2.95*Math.sin(2*Math.PI*k/840);
      ctx.drawImage(desk.PortalPaperRender.frame(960,1080,{params:S.params,local:0,shot:{duration:54}}),edge,0);
      ctx.fillStyle='rgba(24,28,33,.62)';ctx.fillRect(edge-3,0,6,1080);
      ctx.fillStyle='#edf3f5';ctx.fillRect(edge-2,0,4,1080);
    }
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:403};
};





