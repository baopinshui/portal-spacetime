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
  const stop=PortalMotion.boost([retardedTime,...mouthB.center],velocity);
  mouthB.center=stop.slice(1);
  mouthB.clock=retardedTime-stop[0];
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
  const begin=81+.111*543,hold=begin+slowDistance(marks.question,70);
  const replayEnd=81+.111*(marks.verdict-marks.replay);
  function stateAt(k){
    if(k<marks.question)return {time:begin+slowDistance(k,70),ink:ramp(k,68),p:ramp(k-35,53),mosaic:0,query:0,yes:0,no:0};
    if(k<marks.replay){
      const f=k-marks.question,u=phase(f-85,232);
      // Join the normal playback rate as the two views reach their starting poses.
      const turn=hold+slowDistance(f,44,.006,0);
      const time=turn+(81-turn)*ease(u)-.111*232*(1-u)*u**3*(4-3*u);
      return {time,ink:1-ramp(f-62,85),p:1-ramp(f-9,62),
        mosaic:ramp(f,86)*(1-ramp(f-106,108)),query:ramp(f-26,38)*(1-ramp(f-142,61)),yes:0,no:0};
    }
    if(k<marks.verdict){
      const f=k-marks.replay;
      return {time:81+.111*f,ink:0,p:0,mosaic:0,query:0,yes:ramp(f-294,26),no:0};
    }
    const f=k-marks.verdict;
    return {time:replayEnd+slowDistance(f,66),ink:ramp(f,62),p:ramp(f-14,50),mosaic:0,query:0,
      yes:1-ramp(f,20),no:ramp(f-35,30)};
  }
  const pixels=document.createElement('canvas'),small=pixels.getContext('2d',{alpha:false});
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
  let cachedKey='',cachedPose;
  const still=document.createElement('canvas');still.width=1920;still.height=1080;
  const stillCtx=still.getContext('2d',{alpha:false});
  window.returnFrame=k=>{
    const s=stateAt(k),time=s.time,key=time+'|'+s.ink;
    if(key!==cachedKey){
      const follow=Math.max(0,time-116),ahead=.24*(follow-5*(1-Math.exp(-follow/5)));
      camera.reset({chart:0,pair:0,q:leftPosition},C.unit(C.sub(C.add(leftAim,[0,0,ahead]),leftPosition)),[0,1,0]);
      const a=C.snapshot(camera);a.coordinateTime=time;a.properTime=time;
      const towardB=C.unit(C.sub(mouthB.center,last.state.q));
      camera.reset(last.state,C.unit(C.mix(rightForward,towardB,.15)),[0,1,0]);
      const b=C.snapshot(camera);b.coordinateTime=time;b.properTime=time;
      window.energyInk=s.ink;
      split(makeView(a,56),makeView(b,57),1);
      stillCtx.drawImage(canvas,0,0);cachedKey=key;cachedPose=a;
    }
    mixCtx.drawImage(still,0,0);mixCtx.fillStyle='rgba(255,255,255,.85)';mixCtx.fillRect(959,0,2,1080);
    energyLabels(cachedPose,time,s.ink,s.p);
    if(s.mosaic>.002){
      const block=1+Math.round(73*s.mosaic);
      const w=Math.max(1,Math.round(1920/block)),h=Math.max(1,Math.round(1080/block));
      pixels.width=w;pixels.height=h;small.imageSmoothingEnabled=true;small.imageSmoothingQuality='high';
      small.drawImage(film,0,0,w,h);mixCtx.imageSmoothingEnabled=false;
      mixCtx.drawImage(pixels,0,0,1920,1080);mixCtx.imageSmoothingEnabled=true;
    }
    marker('?',s.query);marker('yes',s.yes);marker('no',s.no);
    window.frameDiagnostics={k,time,ink:s.ink};
    return film.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:marks.end,firstFrame:36480,endExclusive:38329};
};
