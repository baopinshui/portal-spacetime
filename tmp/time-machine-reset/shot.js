window.startReturn = function(source,targetScene) {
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

  const stage=structuredClone(targetScene);
  const original=structuredClone(S);
  const tStart=start+530*dt+dt*2749+.060*(2749-165)-.128*(2749-820-60);

  const yaw=Math.atan2(stage.mouths[0].basis[2][0]*-1,stage.mouths[0].basis[2][2]*-1);
  const endFrame=756, cameraAim=C.add(A,[0,.27,0]), baseAngle=-.42+.00062*(2749-1579-112-56);
  const clamp01=x=>Math.max(0,Math.min(1,x));
  const ease=x=>{x=clamp01(x);return x*x*x*(10+x*(-15+6*x));};
  const mix=(a,b,u)=>a+(b-a)*u;
  const turn=(v,ang)=>[Math.cos(ang)*v[0]+Math.sin(ang)*v[2],v[1],-Math.sin(ang)*v[0]+Math.cos(ang)*v[2]];
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  window.returnFrame=i=>{
    const k=i+1,u=k/endFrame,motion=ease((k-14)/700);
    const angle=yaw*ease((k-34)/580);
    const t=mix(tStart+.028*k,0,motion);
    const b=beta;
    const properFactor=Math.sqrt(1-b*b);
    const obj=structuredClone(original);
    obj.mouths[0].basis=original.mouths[0].basis.map(v=>turn(v,angle));
    obj.mouths[1].velocity=[0,0,-b];
    const rim=obj.objects.find(o=>o.id==='A-rim-clock');
    rim.position=C.add(A,turn([.79,-.42,-1.12],angle));
    for(const o of obj.objects){
      if(o.id==='ground'||o.id.startsWith('pass-'))continue;
      o.proper=offset*(1-motion);
      if(o.id==='B-rim-clock'){
        o.position=C.add(B,[.85,.27,-1.22*properFactor]);
        o.velocity=[0,0,-b];o.proper-=b*1.22;
      }
    }
    if(k<128){
      const shrink=1-ease(k/128);
      for(const o of obj.objects.filter(o=>o.id.startsWith('pass-')))o.size=o.size.map(v=>v*shrink);
    }else obj.objects=obj.objects.filter(o=>!o.id.startsWith('pass-'));
    setScene(obj);
    const aim=C.mix(cameraAim,[.25,-.10,4.0],ease(k/704));
    const radius=mix(7.21,34,ease(k/733));
    const rise=mix(1.55,8.25,ease(k/724));
    const bearing=baseAngle+.00062*k+(-.00084-.00062)*k*u*.5-.48*ease(k/720);
    const eye=[aim[0]+Math.sin(bearing)*radius,aim[1]+rise,aim[2]-Math.cos(bearing)*radius];
    camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
    camera.coordinateTime=t;camera.properTime=t;settings.fov=mix(60.4,57,ease(k/695));
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
    ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:endFrame,yaw,startTime:tStart};
};


