window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};
  base.mouths=base.mouths.slice(0,2);
  base.mouths.forEach((m,i)=>{
    m.center=[i?3.75:-3.75,0,0];
    m.basis=i?[[-1,0,0],[0,1,0],[0,0,-1]]:[[1,0,0],[0,1,0],[0,0,1]];
  });
  base.objects=base.objects.filter(o=>o.id==='ground');
  const velocity=base.mouths[0].basis[2].map(component=>.25*component);
  const boosted=structuredClone(base);
  // Both centres lie at z=0, so this boost leaves their T=0 centres and clocks unchanged.
  for(const mouth of boosted.mouths) mouth.velocity=velocity.slice();
  const angularRate=19*Math.PI/180/665;
  const initialAngle=10*Math.PI/180+angularRate;
  const startEye=[14*Math.sin(initialAngle),2.05,14*Math.cos(initialAngle)];
  const startTime=6.24*(666-465)/60;
  const mouthB=boosted.mouths[1];
  // Match the centre event on the incoming past light cone at the edit.
  const retardedTime=startTime-Math.hypot(...startEye.map((x,i)=>x-mouthB.center[i]));
  const stopEvent=PortalMotion.boost([retardedTime,...mouthB.center],velocity);
  mouthB.center=stopEvent.slice(1);
  mouthB.clock=retardedTime-stopEvent[0];
  mouthB.velocity=[0,0,0];

  const centreA=base.mouths[0].center;
  const relativeX=startEye[0]-centreA[0], relativeZ=startEye[2];
  const radius=Math.hypot(relativeX,relativeZ);
  const initialBearing=Math.atan2(relativeX,relativeZ);
  const cube=[-3.90,-.32,26.803453649];
  boosted.objects.push({id:'sweptCube',type:'box',name:'被扫过的立方体',chart:0,position:cube,velocity:[0,0,0],angles:[0,0,0],size:[.43,.43,.43],time:0,proper:0,style:0,color:[1,.59,.13]});
  setScene(boosted);
  const C=PortalStudioCore, restVelocity=[1,0,0,0];
  const bearing=initialBearing+angularRate*277;
  const initialEye=[centreA[0]+radius*Math.sin(bearing),2.05,radius*Math.cos(bearing)];
  const oldAim=[centreA[0]*.62,.28,0], oldForward=C.unit(C.sub(oldAim,initialEye));
  const origin=PortalMotion.boost([startTime+6.24*277/60,...initialEye],velocity);
  const startPos=origin.slice(1), dt=.104;
  const nextEye=[centreA[0]+radius*Math.sin(bearing+angularRate),2.05,radius*Math.cos(bearing+angularRate)];
  const nextEvent=PortalMotion.boost([startTime+6.24*278/60,...nextEye],velocity);
  const initialDrift=C.sub(nextEvent.slice(1),startPos);
  const parked=C.add(cube,[0,.78,3.6]);
  const approach=245, look=[0,-Math.sin(Math.PI/60),-Math.cos(Math.PI/60)];
  camera.reset({chart:0,pair:0,q:parked},look,[0,1,0]);
  const parkedAxes=C.snapshot(camera).E;
  const beginTime=origin[0]+approach*dt;
  const ease=u=>u*u*u*(10+u*(-15+6*u));
  // Align complete exit with the requested 09:51:36 edit.
  function exitPose(n){
    const time=origin[0]+dt*n+3.4*ease(Math.max(0,Math.min(1,(n-400)/218)));
    const result=geometry.advance4({chart:0,pair:0,q:parked},beginTime,restVelocity,time-beginTime,parkedAxes);
    if(!result.ok)throw Error('穿门失败 '+n);
    return {state:result.state,coordinateTime:result.time,U:result.k,E:result.vectors,mode:'static'};
  }
  const changeFrame=618;
  const departure=exitPose(changeFrame+1);
  if(departure.state.chart!==0)throw Error('转场开始时尚未出门');
  const phase=(frame,length)=>Math.min(1,Math.max(0,frame/length));
  function lookback(frame){
    const elapsedTime=frame*dt;
    const u=phase(frame,218), advance=ease(u);
    const side=ease(phase(frame,178));
    const rise=ease(phase(frame,196));
    // Match the incoming worldline tangent and ease to rest at the end.
    const carry=u*(1-u)**3*(1+3*u);
    const position=C.add(departure.state.q,[
      6.3*side,3.25*rise,-11.9*advance-.25*dt*218*carry
    ]);
    // Start tracking the cube during the pass. Gradually include B in the final composition.
    const q=phase(frame-180,72);
    const trackingFrame=frame<=180?frame:180+72*(q-2.5*q**4+3*q**5-q**6);
    const observedTime=trackingFrame*dt;
    const cubeAhead=[3.6,-.32,departure.state.q[2]-3.6-.25*observedTime];
    const group=C.mix(cubeAhead,mouthB.center,.35*advance);
    const aim=C.add(group,[0,.65*(1-ease(phase(frame,86))),0]);
    const towards=C.unit(C.sub(aim,position));
    const forward=C.unit(C.mix(look,towards,ease(phase(frame,68))));
    camera.reset({chart:0,pair:0,q:position},forward,[0,1,0]);
    const pose=C.snapshot(camera);
    const settle=ease(phase(frame,100)),motion=[0,0,-.25*(1-settle)];
    pose.U=PortalMotion.boost(restVelocity,motion);
    pose.E=pose.E.map(axis=>PortalMotion.boost(axis,motion));
    pose.coordinateTime=departure.coordinateTime+elapsedTime;
    return pose;
  }
  const last=lookback(254);
  C.install(camera,last);
  const rightForward=camera._restDirections()[2];
  const leftPosition=C.add(cube,[-7.4,4.4,8.1]);
  const leftAim=C.add(cube,[-.4,.75,-.35]);
  const makeView=(pose,fov)=>({spec:{},track:{sample:()=>pose},fov});
  const film=document.createElement('canvas');
  film.width=1920;film.height=1080;
  const mixCtx=film.getContext('2d',{alpha:false});
  const split=(left,right,framing)=>{
    window.filmRenderViews({views:[left,right],shot:{layout:{axis:'horizontal',keys:[{t:0,framing}]}}},0,0);
  };
  const marks={question:673,replay:990,verdict:1506,end:1849};
  const ramp=(x,n)=>ease(phase(x,n));
  const slowDistance=(f,span,initial=.111,final=.006)=>{
    const u=phase(f,span);
    return final*f+(initial-final)*span*(u-2.5*u**4+3*u**5-u**6);
  };
  function marker(kind,amount){
    if(amount<=0)return;
    const ctx=mixCtx;
    ctx.save();ctx.translate(960,505);ctx.scale(.91+.09*amount,.91+.09*amount);
    ctx.globalAlpha=amount;ctx.lineJoin='round';ctx.lineCap='round';
    const path=new Path2D();
    if(kind==='?'){
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 305px Arial';
      ctx.strokeStyle='#182029';ctx.lineWidth=12;ctx.strokeText('?',0,8);
      ctx.fillStyle='white';ctx.fillText('?',0,8);
    }else{
      if(kind==='yes'){path.moveTo(-106,1);path.lineTo(-33,73);path.lineTo(112,-78);}
      else{path.moveTo(-76,-76);path.lineTo(76,76);path.moveTo(76,-76);path.lineTo(-76,76);}
      for(const [color,width] of [['#1d252b',45],['#ffffff',38],[kind==='yes'?'#17ad56':'#df383d',24]]){
        ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke(path);
      }
    }
    ctx.restore();
  }
  function energyLabels(a,time,ink,p){
    if(ink<=0&&p<=0)return;
    const ctx=mixCtx;ctx.save();ctx.lineJoin='round';ctx.lineCap='round';
    ctx.globalAlpha=ink;ctx.fillStyle='#fff5de';ctx.strokeStyle='#17222a';ctx.lineWidth=6;
    ctx.font='600 40px "Microsoft YaHei"';ctx.strokeText('门框静能',54,84);ctx.fillText('门框静能',54,84);
    ctx.font='italic 46px Cambria, Georgia';ctx.strokeText('E₀ < 0',232,85);ctx.fillText('E₀ < 0',232,85);
    // Anchor p at the retarded image of A in the left camera, along the negative lab z-axis.
    C.install(camera,a);const axes=camera._restDirections(),eye=a.state.q;
    const delta=C.sub(C.add(centreA,C.mul(velocity,time)),eye);
    const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
    const dv=dot(delta,velocity),iv=1-dot(velocity,velocity);
    const delay=(Math.sqrt(dv*dv+iv*dot(delta,delta))-dv)/iv;
    const anchor=C.add(centreA,C.mul(velocity,time-delay));
    anchor[1]+=.65;
    const project=x=>{
      const q=C.sub(x,eye),scale=480/Math.tan(28*Math.PI/180)/dot(q,axes[2]);
      return [480+scale*dot(q,axes[0]),540-scale*dot(q,axes[1])];
    };
    const [x,y]=project(anchor),end=project(C.add(anchor,[0,0,-1]));
    const len=Math.hypot(end[0]-x,end[1]-y),dx=(end[0]-x)/len,dy=(end[1]-y)/len;
    const ex=x+185*dx,ey=y+185*dy;
    ctx.globalAlpha=p;const arrow=new Path2D();arrow.moveTo(x,y);arrow.lineTo(ex,ey);
    arrow.moveTo(ex-25*dx+12*dy,ey-25*dy-12*dx);arrow.lineTo(ex,ey);arrow.lineTo(ex-25*dx-12*dy,ey-25*dy+12*dx);
    ctx.strokeStyle='#18232a';ctx.lineWidth=13;ctx.stroke(arrow);ctx.strokeStyle='#ffd478';ctx.lineWidth=6;ctx.stroke(arrow);
    ctx.font='italic bold 51px Cambria, Georgia';ctx.strokeStyle='#17222a';ctx.lineWidth=7;ctx.fillStyle='#ffd478';
    ctx.strokeText('p',ex+10,ey-22);ctx.fillText('p',ex+10,ey-22);ctx.restore();
  }
  const first=38329,stop=38663-first,release=38974-first,landing=39174-first,end=39413-first;
  const startTime4=81+.111*516+slowDistance(343,66);
  const frozenTime=startTime4+.006*stop;
  const scaleClock=.24,size=1.52*scaleClock;
  const clockPos=[9.2,-3.5+size,-17.8];
  const closeEye=C.add(clockPos,C.mul([.32,1.04,7.25],scaleClock));
  const face=C.add(clockPos,[0,0,size]);
  const clock={...structuredClone(scene.objects.find(o=>o.id==='clock1')),id:'chapterClock',name:'第四节方块钟',
    position:clockPos,size:[size,size,size],velocity:[0,0,0],angles:[0,0,0],chart:0,time:0,
    proper:12.30+Math.hypot(...C.sub(face,closeEye))-frozenTime,color:[.94,.72,.29]};
  boosted.objects.push(clock);
  const reset=structuredClone(base);
  reset.objects.push(structuredClone(clock));
  reset.mouths.forEach((m,i)=>{
    m.center=[i?-3.75:3.75,0,1.65];
    m.basis=i?[[1,0,0],[0,1,0],[0,0,1]]:[[-1,0,0],[0,1,0],[0,0,-1]];
    m.velocity=[0,0,0];m.clock=0;
  });
  let which=null;
  const towardB=C.unit(C.sub(mouthB.center,last.state.q));
  const bForward=C.unit(C.mix(rightForward,towardB,.15));
  const yaw=v=>Math.atan2(v[0],-v[2]),pitch=v=>Math.asin(v[1]);
  const closeDirection=C.unit(C.sub(face,closeEye));
  const yawClose=yaw(closeDirection)-.245,pitchClose=pitch(closeDirection)+.025;
  const finalEye=[0,2.05,-12.9],finalDirection=C.unit(C.sub([0,.25,1.65],finalEye));
  const angleMix=(a,b,t)=>a+t*Math.atan2(Math.sin(b-a),Math.cos(b-a));
  function cameraPose(k,time){
    const approach=ramp(k-61,204),travel=ramp(k-84,183);
    const back=ramp(k-release-24,landing-release-24),pan=ramp(k-release-23,landing-release-27);
    const y=angleMix(angleMix(yaw(bForward),yawClose,approach),-Math.PI,pan);
    const p=C.mix(C.mix(pitch(bForward),pitchClose,approach),pitch(finalDirection),pan);
    const eye=C.mix(C.mix(last.state.q,closeEye,travel),finalEye,back);
    const v=[Math.sin(y)*Math.cos(p),Math.sin(p),-Math.cos(y)*Math.cos(p)];
    camera.reset({chart:0,pair:0,q:eye},v,[0,1,0]);const pose=C.snapshot(camera);
    pose.coordinateTime=time;pose.properTime=time;return pose;
  }
  function leftPose(time){
    const follow=Math.max(0,time-116),ahead=.24*(follow-5*(1-Math.exp(-follow/5)));
    camera.reset({chart:0,pair:0,q:leftPosition},C.unit(C.sub(C.add(leftAim,[0,0,ahead]),leftPosition)),[0,1,0]);
    const a=C.snapshot(camera);a.coordinateTime=time;a.properTime=time;return a;
  }
  const splitAt=39041,fullAt=40214,enter=40589,exitShot=40652,endAt=41537;
  const beta=.8,gamma=1/Math.sqrt(1-beta*beta),vel=[0,0,-beta],tauStep=.095;
  const A=[7.5,0,1.65],nB=[0,0,-1],xB=[-1,0,0];
  const lab1=[9.8,-2.80,-.85],lab2=[-8.65,-2.80,-5.35];
  const aClk=C.add(A,[.79,-.42,-1.12]);
  const bClk=C.add(C.mul(nB,1.22),C.add(C.mul(xB,-.85),[0,.27,0]));
  const gatePass=41454,slowAt=41412,slowSpan=40,slowFactor=.034;
  const storyTick=g=>{
    const f=g-slowAt;
    if(f<=0)return g-splitAt;
    const u=phase(f,slowSpan);
    const integral=u-2.5*u**4+3*u**5-u**6;
    return slowAt-splitAt+slowFactor*f+(1-slowFactor)*slowSpan*integral;
  };
  const tau=g=>storyTick(g)*tauStep;
  const B0=[-5.7,0,beta*gamma*tau(gatePass)-6.25];
  const Bworld=t=>C.add(B0,mul(vel,t));
  const live=structuredClone(reset);live.objects=live.objects.filter(o=>o.id==='ground');
  live.mouths[0].center=A;live.mouths[1].center=B0;live.mouths[1].basis=[xB,[0,1,0],nB];live.mouths[1].velocity=vel;
  const clockOffset=216.5;
  function addClock(id,pos,size,color,velocity=[0,0,0],proper=clockOffset,angles=[0,0,0]){
    live.objects.push({...structuredClone(clock),id,name:id,position:pos,velocity,proper,time:0,size:[size,size,size],angles,color});
  }
  const gold=[.98,.63,.12],aqua=[.08,.83,.91];
  addClock('A-rim-clock',aClk,.43,gold);
  addClock('B-rim-clock',C.add(B0,[bClk[0],bClk[1],bClk[2]/gamma]),.43,aqua,vel,clockOffset+beta*bClk[2],[0,0,0]);
  addClock('ground-clock-left',lab1,.70,gold,[0,0,0],clockOffset,[58,0,0]);
  addClock('ground-clock-right',lab2,.70,gold,[0,0,0],clockOffset,[20,0,0]);
  setScene(live);
  const mix=C.mix,add=C.add,sub=C.sub,mul=C.mul,unit=C.unit;
  function fromTo(pos,target,t){camera.reset({chart:0,pair:0,q:pos},unit(sub(target,pos)),[0,1,0]);const pose=C.snapshot(camera);pose.coordinateTime=t;pose.properTime=t;return pose;}
  function comoving(pos,target,t){
    const pose=fromTo(pos,target,t),event=PortalMotion.boost([t,...pos],vel);
    pose.state.q=add(B0,event.slice(1));pose.coordinateTime=event[0];pose.U=PortalMotion.boost([1,0,0,0],vel);pose.E=pose.E.map(e=>PortalMotion.boost(e,vel));return pose;
  }
  function viewport(pose,fov,start,width,origin=start,size=width){
    C.install(camera,pose);settings.fov=fov;
    draw({rect:[start,0,width,1080],origin:[origin,0],size:[size,1080]},true);
  }
  const aWide=add(A,[.74,.68,-8.30]),aTarget=add(A,[.56,-.97,0]);
  const bWide=add(mul(nB,8.35),[.95,-.24,0]),bTarget=add(mul(nB,.1),[0,-.12,0]);
  const groundEye=add(lab1,[-.95,1.35,-4.55]);
  const nearA=add(A,[.88,.55,-2.55]);
  const axialV=.76,enterTime=tau(enter);
  // Unfold the optical axis through both mouths using the transported reference event.
  const endDepth=nearA[2]-A[2]+axialV*(tau(exitShot)-enterTime);
  function crossPose(g,point,direction){
    const t=tau(g),origin=[point[0],point[1],nearA[2]];
    const pose=fromTo(origin,add(origin,direction),enterTime);
    const h=1/Math.sqrt(1-axialV**2),v4=[h,0,0,h*axialV];
    const travel=(point[2]-nearA[2])/axialV;
    const result=geometry.advance4(pose.state,t-travel,v4,travel/h,[...pose.E,[1,0,0,0]]);
    if(!result.ok)throw Error('crossing '+g+' '+result.reason);
    return {state:result.state,coordinateTime:result.time,properTime:t,U:result.vectors[3],E:result.vectors.slice(0,3),mode:'static'};
  }
  const exitPoint=add(A,[1.48,.55,endDepth]);
  const emerged=crossPose(exitShot,exitPoint,[0,0,1]);
  if(emerged.state.chart!==0||Math.abs(emerged.state.q[0]-A[0])<5)throw Error('B exit missed');
  const emEvent=PortalMotion.boost([emerged.coordinateTime,...sub(emerged.state.q,B0)],[0,0,beta]);
  const emLocal=emEvent.slice(1), emTimeOffset=emEvent[0]-tau(exitShot);
  // Across the flat interior, A's local x and z axes reverse with respect to B.
  const blueFromA=add(exitPoint,[-(bClk[0]-emLocal[0]),bClk[1]-emLocal[1],-(bClk[2]-emLocal[2])]);
  function pass(g){
    const u=phase(g-enter,exitShot-enter);
    const depth=(exitPoint[2]-nearA[2])*u*u*(2-u);
    const point=add(nearA,[.60*ease(u),0,depth]);
    return crossPose(g,point,unit(sub(blueFromA,point)));
  }
  const worldTime=g=>emerged.coordinateTime+gamma*(tau(g)-tau(exitShot));
  const bNearLocal=[.10,-.22,-5.95];
  const groundView=add(lab2,[.50,.72,-4.1]);
  const finalView=[-9.35,-2.86,-9.6],finalAim=[-3.12,-.05,-.42];
  function left(g){
    const t=tau(g),join=ramp(g-splitAt,131);
    let pos=aWide,aim=aTarget;
    if(join<1){
      const incoming=cameraPose(g-first,0);
      C.install(camera,incoming);
      const incomingDir=camera._restDirections()[2];
      pos=mix(incoming.state.q,aWide,join);
      aim=add(pos,unit(mix(incomingDir,unit(sub(aTarget,pos)),join)));
    }
    let fov=mix(62+4*ramp(splitAt-first-release-24,165),59,join);
    if(g>=fullAt){
      const ground=ramp(g-fullAt,108),rim=ramp(g-40414,105),align=ramp(g-40501,88);
      pos=mix(mix(mix(aWide,groundEye,ground),add(A,[-.9,.32,-3.65]),rim),nearA,align);
      const focus=mix(mix(aTarget,lab1,ground),aClk,rim);
      aim=mix(focus,blueFromA,align);
      fov=mix(mix(mix(59,42,ground),53,rim),73,align);
    }
    return [fromTo(pos,aim,t),fov];
  }
  function post(g){
    const t=tau(g)+emTimeOffset;
    const arcFrames=77,u=phase(g-exitShot,arcFrames),blend=u*u*(3-2*u);
    const drift=u*(1-u)**2*arcFrames*tauStep*axialV;
    const pos=add(mix(emLocal,bNearLocal,blend),[-.47*Math.sin(Math.PI*u)**2,0,-drift]);
    const focus=mix(bClk,mul(bClk,.44),ease(u));
    const direction=unit(sub(focus,pos));
    const local=comoving(pos,focus,t);
    const progress=ramp(g-40775,138);
    const toLab=1-(1-progress)**1.7;
    if(toLab===0)return [local,mix(73,61,ease(u))];
    const reveal=ramp(g-41135,179);
    const dest=mix(groundView,finalView,reveal),aim=mix(lab2,finalAim,reveal);
    const point=mix(local.state.q,dest,toLab);
    // Retain the higher eye line while passing the near edge of the floor clock.
    // Ease down to its dial on the final metres of the same backward move.
    const settle=1-ramp(Math.max(0,point[2]-dest[2]),8);
    point[1]=mix(local.state.q[1],dest[1],settle);
    const eventT=mix(local.coordinateTime,worldTime(g),toLab);
    const speed=Math.tanh((1-toLab)*Math.atanh(beta));
    // Hold the return bearing as the camera backs away. The floor clock enters
    // the lens only after the camera has backed past it.
    const forward=unit(mix(direction,unit(sub(aim,dest)),toLab));
    const pose=fromTo(point,add(point,forward),eventT);
    pose.U=PortalMotion.boost([1,0,0,0],[0,0,-speed]);pose.E=pose.E.map(e=>PortalMotion.boost(e,[0,0,-speed]));
    return [pose,mix(mix(61,44,settle),79,reveal)];
  }
  const start=41537,finish=42779,restore=42475-start;
  const speed=gamma*tauStep*slowFactor;
  const initial=worldTime(start-1);
  // Integrate the velocity envelope so that time and its first derivative match the cut.
  function elapsed(k){
    const slow=.000055;
    const n=k+1;
    const approach=slowDistance(n,52,speed,slow);
    if(n<=restore)return approach;
    const f=n-restore;
    return approach+(.0032-slow)*(f-slowDistance(f,56,1,0));
  }

  const baseTime=initial+elapsed(1241),length=43812-42779,second=43122-42779;
  const shotTime=k=>baseTime+.00048*(k+1)+(.0032-.00048)*integratedRate(k+1,75);
  function integratedRate(n,span){return slowDistance(n,span,1,0);}
  const centerOfB=t=>add(B0,mul(vel,t));
  const overlay=new Image();overlay.src=prior;await overlay.decode();
  function setPose(eye,aim,t,fov,w,h){
    C.install(camera,fromTo(eye,aim,t));settings.fov=fov;
    draw({rect:[0,0,w,h],origin:[0,0],size:[w,h]},true);
  }
  const chosenEye=[-2.38,.76,-12.04],chosenAim=[-5.65,-.88,-5.72];
  const firstFrame=43812,endFrame=44463;
  const panel=()=>{const c=document.createElement('canvas');c.width=1920;c.height=1080;return c;};
  const leftPanel=panel(),rightPanel=panel();
  const lc=leftPanel.getContext('2d',{alpha:false}),rc=rightPanel.getContext('2d',{alpha:false});
  // A steady reference for the outer path and a continuous view through B.
  function source(target,eye,aim,t,fov,inside,light){
    window.clockLight=[light,inside?1:0,0];setPose(eye,aim,t,fov,1920,1080);
    target.drawImage(canvas,0,0);
    if(!inside){target.save();target.filter='brightness('+(1-light)+')';target.drawImage(overlay,0,0);target.restore();}
  }
  function verdict(x,y,kind,ink,scale){
    if(ink<=0)return;
    const ctx=mixCtx,paths=kind==='yes'?[[[-83,0],[-27,54],[92,-67]]]:[[[-55,-55],[55,55]],[[55,-55],[-55,55]]];
    ctx.save();ctx.globalAlpha=Math.min(1,ink*2.5);ctx.translate(x,y);ctx.scale(scale,scale);ctx.lineCap='round';ctx.lineJoin='round';
    ctx.beginPath();
    for(let j=0;j<paths.length;j++){
      const path=paths[j],u=phase(ink*paths.length-j,1);
      if(u<=0)continue;
      const lengths=path.slice(1).map((v,i)=>Math.hypot(v[0]-path[i][0],v[1]-path[i][1]));
      let distance=u*lengths.reduce((a,b)=>a+b,0);ctx.moveTo(...path[0]);
      for(let i=0;i<lengths.length&&distance>0;i++){const t=Math.min(1,distance/lengths[i]);ctx.lineTo(...mix(path[i],path[i+1],t));distance-=lengths[i];}
    }
    for(const [c,w] of [['#192028',32],['#fffdf6',25],[kind==='yes'?'#20b76c':'#e34448',16]]){
      ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke();
    }ctx.restore();
  }
  // The reverse verdict replaces the first pair. A single check spans both pictures on the answer.
  window.returnFrame=k=>{
    const layout=ramp(k,47),intro=ramp(k-37,16),swap=ramp(k-135,17),agree=ramp(k-264,21);
    const leftLevel=(1-swap)*(1-agree)+agree,rightLevel=swap*(1-agree)+agree;
    const ctx=mixCtx;
    const rightTime=shotTime(length-1)+.00048*(k+1);
    if(layout>0)source(lc,finalView,finalAim,shotTime(70+k*.55),79,false,mix(.70,.48,leftLevel*intro));
    source(rc,chosenEye,chosenAim,rightTime,64,true,mix(.70,.48,rightLevel*intro));
    const rx=960*layout,w=1920-rx,h=w*9/16,y=(1080-h)/2;
    ctx.fillStyle='#10151c';ctx.fillRect(0,0,1920,1080);
    if(layout>0){
      ctx.save();ctx.globalAlpha=.13*layout;ctx.filter='blur(42px)';
      ctx.drawImage(leftPanel,rx-w-24,-36,w+48,1152);ctx.drawImage(rightPanel,rx-16,-36,w+48,1152);
      ctx.restore();
    }
    function paste(c,x,brightness){
      ctx.drawImage(c,x,y,w,h);
      if(brightness<1){ctx.fillStyle='rgba(4,8,13,'+(1-brightness)+')';ctx.fillRect(x,y,w,h);}
    }
    if(layout>0)paste(leftPanel,rx-w,1-.49*intro*(1-leftLevel));paste(rightPanel,rx,1-.49*intro*(1-rightLevel));
    if(layout>0){ctx.fillStyle='rgba(227,236,242,'+(.76*layout)+')';ctx.fillRect(rx-1,y,2,h);}
    const erase=1-ramp(k-258,12);
    const firstInk=intro*(1-ramp(k-133,10))*erase,secondInk=ramp(k-144,14)*erase;
    verdict(rx-w*.50,540,'yes',firstInk,.77);verdict(rx+w*.50,540,'no',firstInk,.77);
    verdict(rx-w*.50,540,'no',secondInk,.77);verdict(rx+w*.50,540,'yes',secondInk,.77);
    verdict(960,540,'yes',ramp(k-272,18),1.14);
    return film.toDataURL('image/jpeg',.972).split(',')[1];
  };
  return {frames:endFrame-firstFrame,firstFrame};
};
