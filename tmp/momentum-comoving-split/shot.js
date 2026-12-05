window.startReturn = function(source) {
  cancelAnimationFrame(raf);
  paused=true;studioExportSize=[1920,1080];resize();
  const C=PortalStudioCore,W=ClockWorldlines,S=structuredClone(source);
  const rest=[0,0,0], beta=.8, dt=.12, start=233, altitude=9.7;
  S.params={R:2,a:.3,h:.12};
  Object.assign(S.settings,{doppler:true,colorShift:false,fogDistance:0,transferEnabled:false,budget:512});
  S.mouths=S.mouths.slice(0,2);
  S.mouths.forEach((m,i)=>Object.assign(m,{
    center:i?[-5.7,0,296.7047466666667]:[7.5,0,1.65],
    basis:[[-1,0,0],[0,1,0],[0,0,-1]],clock:0,velocity:i?[0,0,-beta]:rest
  }));
  S.objects=S.objects.filter(o=>o.id==='ground');
  const halfThroat=Math.PI*S.params.h/2, mid=-S.params.a+halfThroat;
  const samples=[
    [1,121,-.68,.21,.39,.55,'box',[1,.61,.10],.38],
    [0,184,-.78,-.18,.25,.72,'sphere',[1,.92,.64],.36],
    [1,256,.74,.32,-.40,.46,'box',[.96,.22,.47],.34],
    [1,324,-.32,-.24,.16,.83,'sphere',[.61,.90,.20],.39],
    [0,399,.80,.12,-.44,.54,'box',[.65,.41,1],.36],
    [1,470,.35,-.11,.30,.64,'sphere',[1,.58,.22],.38]
  ];
  for(const [i,frame,x,y,vx,vz,type,color,r] of samples){
    const m=S.mouths[i],speed=[vx,0,vz];
    const crossTime=start+frame*dt-Math.hypot(x,altitude-y,halfThroat);
    const initial=W.worldEvent([crossTime-6,x-vx*6,y,-S.params.a-vz*6],m);
    const U=W.worldFour(PortalMotion.boost([1,0,0,0],speed),m);
    S.objects.push({id:'pass-'+frame,name:'pass-'+frame,type,chart:0,position:initial.slice(1),
      time:initial[0],proper:0,velocity:U.slice(1).map(v=>v/U[0]),angles:[0,0,0],
      size:[r,r,r],style:type==='sphere'?1:0,color});
  }
  setScene(S);
  const paths=S.objects.slice(1).map(o=>{
    const path=W.build(o,geometry);
    return {id:o.id,events:path.events,segments:path.segments.map(s=>({O:s.O,U:s.U,chart:s.chart}))};
  });
  window.clockAudit=paths;
  const oldEye=[3,4.4,-24.8],oldTarget=[-.55,.20,3.9],oldTime=247.93931846430214;
  const f=C.unit(C.sub(oldTarget,oldEye)),deg=180/Math.PI;
  const initial=C.quat([Math.atan2(-f[0],-f[2])*deg,Math.asin(f[1])*deg,0]);
  const orientations=[C.quat([0,-90,0]),C.quat([180,-90,0])];
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  function pane(i,j,blend){
    const m=S.mouths[i],tau=start+j*dt;
    const target=W.worldEvent([tau,0,altitude,mid],m);
    const pos=C.mix(oldEye,target.slice(1),blend);
    pos[1]+=2.4*Math.sin(Math.PI*blend);
    const axes=C.basis(C.slerp(initial,orientations[i],blend));
    camera.reset({chart:0,pair:0,q:pos},C.mul(axes[2],-1),axes[1]);
    const v=C.mul(m.velocity,blend);
    camera.U=PortalMotion.boost([1,0,0,0],v);
    camera.E=camera.E.map(e=>PortalMotion.boost(e,v));
    camera.coordinateTime=C.mix(oldTime+j*.021,target[0],blend);
    camera.properTime=tau;
    settings.fov=C.mix(53,52,blend);
    draw({rect:[0,i?540:0,1920,540],origin:[0,0],size:[1920,1080]},true);
  }
  window.returnFrame=j=>{
    const blend=C.ease(j/65),open=C.ease(j/22);
    pane(1,j,blend);pane(0,j,blend);ctx.drawImage(canvas,0,0);
    ctx.save();ctx.globalAlpha=open*.82;ctx.fillStyle='#edf3f5';ctx.fillRect(0,539,1920,2);ctx.restore();
    const alpha=C.ease((j-42)/25);
    if(alpha>0){
      ctx.save();ctx.globalAlpha=alpha;ctx.font='bold 32px Microsoft YaHei';ctx.textBaseline='top';
      ctx.lineJoin='round';ctx.lineWidth=5;ctx.strokeStyle='#232933';ctx.fillStyle='white';
      for(const [y,title] of [[35,'B 门参考系'],[575,'A 门参考系']]){
        ctx.strokeText(title,48,y);ctx.fillText(title,48,y);
      }
      ctx.restore();
    }
    window.frameDiagnostics={j,blend};
    return film.toDataURL('image/jpeg',.973).split(',')[1];
  };
  return {frames:530,events:paths.map(p=>p.events.map(e=>[e.mouth,e.from]))};
};
