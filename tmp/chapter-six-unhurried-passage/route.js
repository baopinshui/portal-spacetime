function runRoute(camera,cfg){
  const {add,sub,mul,dot,norm,metric}=ProperPortal;
  const g=camera.geometry, T0=camera.coordinateTime,axis=[cfg.mouths[0].center[0],camera.state.q[1],cfg.mouths[0].center[2]];
  const initial=camera.state.q.slice(),speed=.16,range=2.9;
  const staticSeconds=5.4,moveEnds=4.53,releaseFrame=124;
  const unit=v=>mul(v,1/norm(v)),clip=x=>Math.min(1,Math.max(0,x));
  const ease=x=>{x=clip(x);return x**3*(10+x*(-15+6*x));};
  const angle=v=>Math.atan2(v[2],v[0]);
  const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
  // Start on the positive face of A and move radially toward its stationary axis in the lab.
  const normalAtRelease=g.worldFour(0,[0,0,0,1],T0+staticSeconds).slice(1);
  const tilt=-.95,cs=Math.cos(tilt),sn=Math.sin(tilt);
  const outbound=[cs*normalAtRelease[0]+sn*normalAtRelease[2],0,-sn*normalAtRelease[0]+cs*normalAtRelease[2]];
  const landing=add(axis,mul(outbound,range)),approach=mul(outbound,-1);
  const startLocal=[initial[0],initial[1],-initial[2]];
  const initialF=camera.E[2].slice(1);
  const initialYaw=angle([initialF[0],initialF[1],-initialF[2]]);
  let targetYaw=angle(mul(startLocal,-1)),peakStaticBeta=0,maxAimRate=0;
  let exitA,entryA,exitB,entrySpeed,exitSpeed,releaseAlignment;
  const frames=[],events=[];
  const snapshot=()=>({state:structuredClone(camera.state),T:camera.coordinateTime,tau:camera.properTime,U:[...camera.U],E:camera.E.map(e=>[...e]),mode:camera.mode});
  const capture=()=>{if(camera.frozen||camera.tetradError()>1e-8)throw Error(camera.lastError||'Invalid observer');frames.push(snapshot());};
  camera.setMode('static');
  function staticStep(dt){
    const t=camera.coordinateTime-T0,nextT=camera.coordinateTime+dt;
    const blend=ease((t+dt)/moveEnds),destination=g.localEvent(0,nextT,landing).q;
    const p=add(mul(startLocal,1-blend),mul(destination,blend));
    const inside=camera.state.chart===1;
    const next=inside?[p[0],p[1],-p[2]]:g.worldEvent(0,nextT,p).q;
    const dq=mul(sub(next,camera.state.q),1/dt);
    const spatial=inside?metric(g,camera.state,camera.coordinateTime).toFrame([1,...dq]).slice(1):dq;
    camera.speed=norm(spatial);
    const drive=camera.speed>1e-12?camera.E.map(e=>dot(e.slice(1),spatial)/camera.speed):[0,0,0];
    camera.update(dt,{thrust:drive});
    if(inside&&camera.state.chart===0)exitA=camera.coordinateTime;
    peakStaticBeta=Math.max(peakStaticBeta,camera.beta);
    const nowInside=camera.state.chart===1;
    const q=nowInside?[camera.state.q[0],camera.state.q[1],-camera.state.q[2]]:g.localEvent(0,camera.coordinateTime,camera.state.q).q;
    targetYaw+=wrap(angle([-q[0],0,-q[2]])-targetYaw);
    const yaw=initialYaw+ease((t+dt)/(.84*moveEnds))*(targetYaw-initialYaw);
    const local=[Math.cos(yaw),0,Math.sin(yaw)];
    const forward=nowInside?[local[0],0,-local[2]]:g.worldFour(0,[0,...local],camera.coordinateTime).slice(1);
    const delta=Math.atan2(dot(forward,camera.E[0].slice(1)),dot(forward,camera.E[2].slice(1)));
    camera.look(delta);maxAimRate=Math.max(maxAimRate,Math.abs(delta)/dt);
  }
  const wallAt=k=>{
    const r=k/releaseFrame;
    return k/60+2*(staticSeconds-releaseFrame/60)*r**4*(2.5+r*(-3+r));
  };
  for(let k=1;k<=releaseFrame;k++){
    const dt=wallAt(k)-wallAt(k-1),n=Math.ceil(dt*240);
    for(let j=0;j<n;j++)staticStep(dt/n);
    capture();
  }
  if(!exitA||camera.state.chart!==0||norm(sub(camera.state.q,landing))>1e-5||peakStaticBeta!==0)throw Error('Static approach missed launch pose');
  releaseAlignment=dot(camera.E[2].slice(1),approach);
  if(releaseAlignment<1-1e-10)throw Error('Camera must face A at launch');
  const launch=snapshot();camera.setMode('free');
  // A short, smooth forward thrust sets the speed. Only Fermi-Walker transport acts on the axes from here on.
  const boostTime=1.25,eta=Math.atanh(speed),h=1/180;
  function flightStep(t,dt){
    const from=clip(t/boostTime),to=clip((t+dt)/boostTime);
    camera.acceleration=eta*(ease(to)-ease(from))/dt;
    camera.update(dt,{thrust:camera.acceleration>0?[0,0,1]:[0,0,0]});
    if(camera.frozen)throw Error(camera.lastError);
  }
  // Measure the physical seam times once, then sample the same controls exactly at film-frame times.
  let previous=0;
  for(let i=0;i<6500;i++){
    const t=i*h,previousSpeed=camera.beta;flightStep(t,h);
    const chart=camera.state.chart;
    if(chart!==previous){
      events.push({t:t+h,chart,q:camera.state.q.slice()});
      if(previous===0){entryA=t+h;entrySpeed=previousSpeed;}
      else{exitB=t+h;exitSpeed=camera.beta;break;}
      previous=chart;
    }
  }
  if(!exitB||norm(sub(camera.state.q,cfg.mouths[1].center))>cfg.params.R+.31||
     Math.abs(entrySpeed-speed)>1e-7||Math.abs(exitSpeed-speed)>1e-7)throw Error('Wrong flight '+JSON.stringify(events));
  camera.state=structuredClone(launch.state);camera.coordinateTime=launch.T;camera.properTime=launch.tau;
  camera.U=launch.U.slice();camera.E=launch.E.map(e=>e.slice());
  const releaseRate=2*staticSeconds/(releaseFrame/60)-1,coastRate=6.4,ramp=.8;
  // Advance the original source clock more slowly during the crossing.
  // A 28-frame ease-in, a 224-frame hold and an 84-frame ease-out add exactly 200 frames.
  const rampArea=(x,d)=>{
    if(x<=0)return 0;
    if(x>=d)return x-d/2;
    const u=x/d;
    return d*u**4*(2.5+u*(-3+u));
  };
  const sourceFrame=k=>k-(5/7)*(rampArea(k-270,28)-rampArea(k-522,84));
  let t=0;
  for(let k=releaseFrame+1;k<=671;k++){
    const seconds=(sourceFrame(k)-releaseFrame)/60,u=clip(seconds/ramp);
    const integral=ramp*u**4*(2.5+u*(-3+u))+Math.max(seconds-ramp,0);
    const end=releaseRate*seconds+(coastRate-releaseRate)*integral;
    const count=Math.ceil((end-t)/h),dt=(end-t)/count;
    for(let n=0;n<count;n++)flightStep(t+n*dt,dt);
    t=end;capture();
  }
  const entryFrame=frames.findIndex((p,i)=>i>=releaseFrame&&p.state.chart!==0)+1;
  const exitFrame=frames.findIndex((p,i)=>i>=entryFrame&&p.state.chart===0)+1;
  return {audit:{releaseFrame,entryFrame,exitFrame,exitA,entryA,exitB,entrySpeed,exitSpeed,landing,releaseAlignment,peakStaticBeta,maxAimRate,events},frames};
}
