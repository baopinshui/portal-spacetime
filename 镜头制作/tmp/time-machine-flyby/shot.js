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
  const waiting=[B[0]-.38,.94,A[2]+3.75];
  const dx=waiting[0]-A[0],dz=waiting[2]-A[2],miss=2.50;
  const yaw=Math.atan2(-dx,-dz)+Math.asin((.38-miss)/Math.hypot(dx,dz));
  const turn=([x,y,z])=>[Math.cos(yaw)*x+Math.sin(yaw)*z,y,-Math.sin(yaw)*x+Math.cos(yaw)*z];
  scene.mouths[0].basis=scene.mouths[0].basis.map(turn);
  const clock = source.objects.find(o=>o.id==='clock1');
  scene.objects = scene.objects.filter(o=>o.id==='ground');
  const C = PortalStudioCore, gold = [.98,.63,.12], aqua = [.08,.83,.91], offset = 216.5;
  function addClock(id,position,size,color,angles=rest,speed=rest,proper=offset) {
    scene.objects.push({...structuredClone(clock),id,name:id,position,chart:0,time:0,angles,velocity:speed,proper,size:[size,size,size],color});
  }
  addClock('A-rim-clock',C.add(A,turn([.79,-.42,-1.12])),.43,gold);
  addClock('B-rim-clock',C.add(B,[.85,.27,-1.22/gamma]),.43,aqua,rest,velocity,offset-beta*1.22);
  addClock('ground-clock-left',[9.8,-2.8,-.85],.7,gold,[58,0,0]);
  addClock('ground-clock-right',[-8.65,-2.8,-5.35],.7,gold,[20,0,0]);
  // The centre lies on B's incoming worldline, 3.75 units upstream of A's plane.
  addClock('incoming-lab-clock',waiting,.54,[.97,.68,.22],[0,0,0]);
  setScene(scene);
  const eye=[-11.5,16,-14],aim=[.1,.65,4],forward=C.unit(C.sub(aim,eye));
  camera.reset({chart:0,pair:0,q:eye},forward,[0,1,0]);settings.fov=50;
  const track=ClockWorldlines.build(scene.objects[scene.objects.length-1],geometry);
  const out=track.segments[2],enter=track.events[0].event[0],exit=track.events[1].event[0];
  const speed=out.U.slice(1).map(x=>x/out.U[0]);
  const at=t=>C.add(out.O.slice(1),C.mul(speed,t-out.O[0]));
  const flyby=exit+C.dot(C.sub(waiting,at(exit)),speed)/C.dot(speed,speed);
  const distance=(a,b)=>Math.hypot(...C.sub(a,b));
  const seen=(t,p)=>t+distance(p,eye);
  const showExit=seen(exit,at(exit)),showFlyby=seen(flyby,at(flyby)),showEnter=seen(enter,waiting);
  const rate=(showFlyby-showExit)/(336-72),lastRate=.045;
  const t1=showFlyby+(420-336)*rate,t2=showEnter-(810-655)*lastRate;
  function time(j){
    if(j<=420)return showFlyby+(j-336)*rate;
    if(j>=655)return showEnter+(j-810)*lastRate;
    const n=235,u=(j-420)/n;
    return (1-u)**2*(1+2*u)*t1+u*(1-u)**2*n*rate+u*u*(3-2*u)*t2-u*u*(1-u)*n*lastRate;
  }
  const film=document.createElement('canvas');film.width=1920;film.height=1080;const ctx=film.getContext('2d');
  // Direct-view position on the past light cone of this camera.
  function apparent(t){
    const q=C.sub(at(t),eye),v2=C.dot(speed,speed),qv=C.dot(q,speed);
    const delay=C.dot(q,q)/(Math.sqrt(qv*qv+(1-v2)*C.dot(q,q))+qv);
    return at(t-delay);
  }
  const right=C.unit([ -forward[2],0,forward[0] ]),up=C.unit([-right[2]*forward[1],right[2]*forward[0]-right[0]*forward[2],right[0]*forward[1]]);
  function screen(p){const d=C.sub(p,eye),sc=960/(Math.tan(settings.fov*Math.PI/360)*C.dot(d,forward));return [960+sc*C.dot(d,right),540-sc*C.dot(d,up)];}
  function fade(j,a,b,n){const u=Math.max(0,Math.min(1,(j-a)/n,(b-j)/n));return u*u*(3-2*u);}
  function label(point,caption,side,alpha){
    if(alpha<=0)return;
    const [x,y]=point, tx=Math.max(110,Math.min(1790,x+(side?86:-80))), ty=y+(side?-107:100);
    ctx.save();ctx.globalAlpha=alpha;ctx.lineCap='round';ctx.lineJoin='round';
    ctx.beginPath();ctx.moveTo(x+(side?16:-14),y+(side?-17:19));
    ctx.lineTo(tx+(side?-13:13),ty+(side?13:-15));
    for(const [col,w] of [['rgba(13,21,29,.87)',6],['#fff5dc',2.3]]){ctx.lineWidth=w;ctx.strokeStyle=col;ctx.stroke();}
    ctx.font='bold 33px Microsoft YaHei';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.lineWidth=6;ctx.strokeStyle='#24303b';ctx.strokeText(caption,tx,ty);
    ctx.fillStyle='#fff5dc';ctx.fillText(caption,tx,ty);ctx.restore();
  }
  window.returnFrame=j=>{
    const t=time(j);camera.coordinateTime=t;camera.properTime=t;
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);ctx.drawImage(canvas,0,0);
    label(screen(waiting),'等待 B 门',1,fade(j,-16,804,14));
    label(screen(apparent(t)),'从 A 门飞出',0,fade(j,88,422,14));
    if(j>423&&j<656){
      ctx.save();ctx.globalAlpha=fade(j,423,656,16);ctx.font='bold 30px Microsoft YaHei';ctx.lineWidth=5;ctx.strokeStyle='#202830';ctx.fillStyle='#fff';
      ctx.strokeText('时间加速',70,85);ctx.fillText('时间加速',70,85);ctx.restore();
    }
    window.frameDiagnostics={j,t,waiting:screen(waiting),traveler:screen(apparent(t))};
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  window.clockAudit={yaw:yaw*180/Math.PI,A,B,waiting,eye,aim,enter,exit,flyby,centres:distance(waiting,at(flyby)),speed,
    atExit:at(exit),atFlyby:at(flyby),showExit,showFlyby,showEnter,events:track.events,segments:track.segments.map(s=>({O:s.O,U:s.U,chart:s.chart})),mouths:scene.mouths};
  if(track.events.length!==2||!(exit<flyby&&flyby<enter)||Math.abs(distance(waiting,at(flyby))-miss)>.001)throw Error('事件检查失败 '+JSON.stringify(clockAudit));
  camera.coordinateTime=showFlyby;camera.properTime=showFlyby;
  const snapshot=getState();
  window.flybyScene={params:snapshot.params,mouths:scene.mouths,objects:scene.objects,camera:snapshot.camera,settings:{...scene.settings,fov:settings.fov,timeScale:0}};
  setScene(window.flybyScene);
  const reloaded=ClockWorldlines.build(scene.objects[scene.objects.length-1],geometry);
  if(Math.abs(reloaded.events[0].event[0]-enter)>1e-7||Math.abs(reloaded.events[1].event[0]-exit)>1e-7)throw Error('场景重载后事件变化');
  return {frames:900,yaw:clockAudit.yaw,exit,flyby,enter};
};

