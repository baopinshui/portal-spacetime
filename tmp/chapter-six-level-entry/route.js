function runRoute(camera,cfg){
  const {add,sub,mul,dot,norm}=ProperPortal;
  const path=[],notes=[];
  const baseTau=camera.properTime;
  const state=()=>({state:structuredClone(camera.state),T:camera.coordinateTime,tau:camera.properTime,U:camera.U.slice(),E:camera.E.map(e=>e.slice())});
  const report=(t,label)=>notes.push({t:+t.toFixed(2),label,chart:camera.state.chart,q:camera.state.q.map(n=>+n.toFixed(4)),v:camera.U.slice(1).map(v=>+(v/camera.U[0]).toFixed(4)),T:+camera.coordinateTime.toFixed(4)});

  const sampleDt=1/120, g=camera.geometry, axis=[cfg.mouths[0].center[0],camera.state.q[1],cfg.mouths[0].center[2]];
  const primarySpeed=.16, exteriorTurn=1.2, standOff=.62;
  const withdrawDirection=[Math.cos(1.24),0,Math.sin(1.24)];
  const capture=()=>{if(camera.frozen||camera.tetradError()>1e-8)throw Error(camera.lastError||'tetrad');path.push(state());};
  function steerTo(v){
    const gamma=1/Math.sqrt(1-dot(v,v)),target=[gamma,...mul(v,gamma)];
    const n=camera.E.map(e=>ProperPortal.md(target,e)),sn=norm(n);
    if(sn>1e-14)camera._boost(mul(n,1/sn),Math.asinh(sn));
  }
  const mark=(label)=>report(camera.properTime-baseTau,label);
  capture();
  let exitA,was=camera.state.chart;
  for(let j=0;j<1100;j++){
    const t=(j+.5)*sampleDt;
    camera.acceleration=t<1.4?.52*Math.sin(Math.PI*t/1.4)**2:0;
    camera.update(sampleDt,{thrust:withdrawDirection});capture();
    if(was!==camera.state.chart){mark('withdraw to exterior A');exitA=path.length-1;was=camera.state.chart;}
    if(exitA && path.length-exitA>40)break;
  }
  if(camera.state.chart!==0)throw Error('Did not retreat through A');
  const turnStart=path.length-1;
  const tStart=camera.coordinateTime,pStart=camera.state.q.slice(),vStart=mul(camera.U.slice(1),1/camera.U[0]);
  const expectedEntry=tStart+exteriorTurn+(standOff-cfg.params.a)/primarySpeed;
  const normal=g.worldFour(0,[0,0,0,1],expectedEntry).slice(1);
  const face=g.localEvent(0,tStart,pStart).q[2]>0?1:-1;
  const tilt=-.8, cs=Math.cos(tilt), sn=Math.sin(tilt);
  const approach=mul([cs*normal[0]+sn*normal[2],0,-sn*normal[0]+cs*normal[2]],face);
  const pFinish=add(axis,mul(approach,standOff)),vFinish=mul(approach,-primarySpeed);
  const delta=sub(pFinish,pStart),tv=mul(vStart,exteriorTurn),te=mul(vFinish,exteriorTurn);
  function position(u){
    const h=u**3*(10+u*(-15+6*u)),h0=u-6*u**3+8*u**4-3*u**5,h1=-4*u**3+7*u**4-3*u**5;
    return add(add(pStart,mul(delta,h)),add(mul(tv,h0),mul(te,h1)));
  }
  function velocity(u){
    const h=30*u*u*(1-u)**2,h0=1-18*u*u+32*u**3-15*u**4,h1=-12*u*u+28*u**3-15*u**4;
    return add(mul(delta,h/exteriorTurn),add(mul(vStart,h0),mul(vFinish,h1)));
  }
  let minGap=1e5,maxBeta=0;
  const steps=Math.round(exteriorTurn/sampleDt);
  for(let j=0;j<steps;j++){
    const u0=j/steps,u1=(j+1)/steps,dt=exteriorTurn/steps;
    const v=mul(sub(position(u1),position(u0)),1/dt);
    if(norm(v)>=.97)throw Error('Exterior turn velocity '+norm(v));
    steerTo(v);
    const tau=camera._drift(dt/camera.U[0]);camera.properTime+=tau;
    if(camera.state.chart!==0)throw Error('Early crossing at u='+u1);
    steerTo(velocity(u1));camera.orthonormalize();capture();
    minGap=Math.min(minGap,Math.abs(g.localEvent(0,camera.coordinateTime,camera.state.q).q[2])-cfg.params.a);
    maxBeta=Math.max(maxBeta,norm(v));
  }
  mark('release');const released=path.length-1;
  let enter,leave,exitedTau;
  for(let j=0;j<3000;j++){
    camera.update(sampleDt,{thrust:[0,0,0]});capture();
    if(was!==camera.state.chart){
      mark(was===0?'enter A':'exit B');if(was===0)enter=path.length-1;else{leave=path.length-1;exitedTau=camera.properTime;}
      was=camera.state.chart;
    }
    if(leave&&camera.properTime-exitedTau>3)break;
  }
  mark('end');
  const endSpeed=camera.beta;
  if(norm(sub(path[leave].state.q,cfg.mouths[1].center))>cfg.params.R+.31||
     Math.abs(endSpeed-primarySpeed)>1e-7||minGap<0)throw Error('Incorrect exit or speed');
  const audit={notes,minGap,maxBeta,exitA,released,enter,leave,primarySpeed,endSpeed,baseTau};
  const restore=p=>{camera.state=structuredClone(p.state);camera.coordinateTime=p.T;camera.properTime=p.tau;camera.U=p.U.slice();camera.E=p.E.map(e=>e.slice());};
  function sample(t){
    let lo=0,hi=path.length-1;
    while(hi-lo>1){const m=(lo+hi)>>1;if(path[m].tau<=t)lo=m;else hi=m;}
    const before=path[lo],dt=t-before.tau;restore(before);
    if(dt>1e-12){
      if(lo<turnStart){
        const tau=before.tau-baseTau+dt/2;
        camera.acceleration=tau<1.4?.52*Math.sin(Math.PI*tau/1.4)**2:0;camera.update(dt,{thrust:withdrawDirection});
      }else if(lo<released){
        const h=dt/(path[hi].tau-before.tau)*(path[hi].T-before.T),u0=(before.T-tStart)/exteriorTurn,u1=u0+h/exteriorTurn;
        const v=mul(sub(position(u1),position(u0)),1/h);
        steerTo(v);camera.properTime+=camera._drift(h/camera.U[0]);steerTo(velocity(u1));camera.orthonormalize();
      }else camera.update(dt,{thrust:[0,0,0]});
    }
    if(camera.frozen||camera.tetradError()>1e-8)throw Error('Subframe transport');
    return state();
  }
  // Map the continuous proper-time flight to narration. Preserve the apparent clock rate at entry and exit.
  const at=i=>path[i].tau-baseTau;
  const anchors=[[0,0,1],[145,at(exitA),1.75],[208,at(released),1.65],[260,at(enter),1.65],[378,at(leave),1.65],[471,at(leave)+1.65*93/60,1.65]];
  const frames=[];
  for(let k=1;k<=471;k++){
    const i=anchors.findIndex((a,j)=>j+1<anchors.length&&k>a[0]&&k<=anchors[j+1][0]);
    const [a,x,m0]=anchors[i],[b,y,m1]=anchors[i+1],u=(k-a)/(b-a),d=(b-a)/60;
    const t=(1-u)**2*(1+2*u)*x+u*u*(3-2*u)*y+d*u*(1-u)*(m0*(1-u)-m1*u);
    frames.push(sample(baseTau+t));
  }
  if(frames.some((p,i)=>i&&p.tau<=frames[i-1].tau))throw Error('Nonmonotonic film time');
  return {audit:{...audit,anchors},frames};
}
