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
  const established={...S,objects:S.objects.filter(o=>!o.id.startsWith('pass-'))};
  let showPasses=false;
  setScene(established);
  const paths=S.objects.filter(o=>o.id.startsWith("pass-")).map(o=>{
    const path=W.build(o,geometry);
    return {id:o.id,events:path.events,segments:path.segments.map(s=>({O:s.O,U:s.U,chart:s.chart}))};
  });
  window.clockAudit=paths;
  const oldEye=[3,4.4,-24.8],oldTarget=[-.55,.20,3.9],oldTime=247.96031846430214;
  const f=C.unit(C.sub(oldTarget,oldEye)),deg=180/Math.PI;
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  const focusA=W.worldEvent([0,0,0,mid],S.mouths[0]).slice(1);
  const rA=Math.hypot(oldEye[0]-focusA[0],oldEye[2]-focusA[2]);
  const startBearing=Math.atan2(oldEye[0]-focusA[0],oldEye[2]-focusA[2]);
  const originalYaw=Math.atan2(f[0],f[2]),originalPitch=Math.asin(f[1]);
  function shortest(a,b){return Math.atan2(Math.sin(b-a),Math.cos(b-a));}
  function pane(i,j,w){
    const m=S.mouths[i],tau=start+j*dt,at=W.worldEvent([tau,0,altitude,mid],m);
    const time=C.mix(oldTime+j*.021,at[0],w),v=C.mul(m.velocity,w);
    const pos=C.mix(oldEye,at.slice(1),w);
    let yaw,pitch;
    if(i===0){
      const radius=rA*(1-w),angle=startBearing*(1-w);
      pos[0]=focusA[0]+radius*Math.sin(angle);pos[2]=focusA[2]+radius*Math.cos(angle);
      yaw=startBearing+Math.PI+(angle-startBearing);
      pitch=-Math.atan2(pos[1],radius);
    }else{
      pos[0]=at[1]+(oldEye[0]-at[1])*(1-w)*(1-w);
      const r=C.sub(C.add(m.center,C.mul(m.velocity,time)),pos);
      r[2]+=-mid*.6;
      const rv=C.dot(r,m.velocity),delay=(Math.sqrt(rv*rv+.36*C.dot(r,r))-rv)/.36;
      const toMouth=PortalMotion.boost([-delay,...C.sub(r,C.mul(m.velocity,delay))],C.mul(v,-1));
      const d=C.unit(toMouth.slice(1));
      yaw=Math.hypot(d[0],d[2])>1e-7?Math.atan2(d[0],d[2]):0;
      yaw+=shortest(yaw,0)*C.ease((w-.76)/.24);
      pitch=Math.asin(Math.max(-1,Math.min(1,d[1])));
    }
    const lock=C.ease(j/73,'cubic');
    yaw=i===0?originalYaw+(yaw-originalYaw)*lock:originalYaw+shortest(originalYaw,yaw)*lock;
    pitch=C.mix(originalPitch,pitch,lock);
    const sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
    camera.reset({chart:0,pair:0,q:pos},[sy*cp,sp,cy*cp],[-sy*sp,cp,-cy*sp]);
    camera.U=PortalMotion.boost([1,0,0,0],v);
    camera.E=camera.E.map(e=>PortalMotion.boost(e,v));
    camera.coordinateTime=time;camera.properTime=tau;
    settings.fov=C.mix(53,52,w);
    const offset=(i?1:-1)*Math.round(170*Math.sin(Math.PI*w));
    draw({rect:[0,i?540:0,1920,540],origin:[0,offset],size:[1920,1080]},true);
  }
  window.returnFrame=j=>{
    // At this camera pose all six incoming bodies are outside both half-frames.
    if(showPasses!==(j>=145)){showPasses=j>=145;setScene(showPasses?S:established);}
    const blend=C.ease(j/165,"cubic"),open=C.ease(j/32);
    window.shiftAmount=1-C.ease((j-6)/115);
    pane(1,j,blend);pane(0,j,blend);ctx.drawImage(canvas,0,0);
    ctx.save();ctx.globalAlpha=open*.82;ctx.fillStyle='#edf3f5';ctx.fillRect(0,539,1920,2);ctx.restore();
    const alpha=C.ease((j-105)/40);
    if(alpha>0){
      ctx.save();ctx.globalAlpha=alpha;ctx.font='bold 32px Microsoft YaHei';ctx.textBaseline='top';
      ctx.lineJoin='round';ctx.lineWidth=5;ctx.strokeStyle='#232933';ctx.fillStyle='white';
      for(const [y,title] of [[35,'B 门参考系'],[575,'A 门参考系']]){
        ctx.strokeText(title,48,y);ctx.fillText(title,48,y);
      }
      ctx.restore();
    }
    window.frameDiagnostics={j,blend};
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:530,events:paths.map(p=>p.events.map(e=>[e.mouth,e.from]))};
};
