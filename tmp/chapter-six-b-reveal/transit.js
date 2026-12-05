  const depart=510,land=593,freezeSlice=556,span=11.10;
  const B=cfg.mouths[1],axisB=B.basis[2];
  const rightAtA=unit(cross(parkedForward,up));
  const axesAtA=[[1,0,0,0],[0,...rightAtA],[0,...up],[0,...parkedForward]];
  // Stage spatial camera positions on each simulation slice. A moving
  // viewpoint does not add a Doppler boost to either stationary observer.
  function through(k){
    const distance=span*ease(k,depart,land);
    const slice=sceneTime(Math.min(k,freezeSlice));
    const p=geometry.advance4({chart:0,pair:0,q:parkedEye},slice,[0,...parkedForward],distance,axesAtA);
    if(!p.ok)throw Error('Camera path '+k+': '+p.reason);
    return p;
  }
  const arrived=through(land);
  if(arrived.state.chart!==0||Math.hypot(...sub(arrived.state.q,B.center))>8)throw Error('Camera did not exit B');
  const side=Math.sign(dot(sub(arrived.state.q,B.center),axisB));
  const finalEye=add(B.center,mul(axisB,side*r)),target=mul(axisB,-side);
  const [endU,endR,endUp,endF]=arrived.vectors;
  const rest=e=>unit(sub(e.slice(1),mul(endU.slice(1),e[0]/(1+endU[0]))));
  const finalYaw=Math.atan2(dot(target,rest(endR)),dot(target,rest(endF)));
  const mix4=(a,aa,b,bb)=>a.map((x,j)=>aa*x+bb*b[j]);
  const clockAt=k=>sceneTime(k)+.074*(1-slowRate)*area(k,557,592);
  function transitPose(k){
    const p=k>=land?arrived:through(k);
    const [U,R,H,F]=p.vectors,turn=finalYaw*ease(k,542,land);
    const c=Math.cos(turn),s=Math.sin(turn);
    const state={...p.state,q:p.state.q.slice()};
    if(k>freezeSlice){
      if(state.chart!==0||Math.hypot(...sub(state.q,B.center))>10)throw Error('Exterior landing '+k);
      state.q=mix(state.q,finalEye,ease(k,freezeSlice,land));
    }
    const T=clockAt(k)+(p.time-sceneTime(Math.min(k,freezeSlice)));
    return {state,T,U,E:[mix4(R,c,F,-s),H,mix4(R,s,F,c)],transitions:p.transitions};
  }
  const samples=[];
  for(let k=depart;k<=land;k++){const p=transitPose(k);samples.push([k,p.state.chart,p.transitions,p.T,p.state.q,p.E[2]]);}
  const interiors=samples.filter(row=>row[1]!==0);
  if(!interiors.length||arrived.transitions<2||Math.abs(endU[0]-1)>1e-5)throw Error('Crossing or stationary frame failed');
  const atLand=transitPose(land);
  if(dot(atLand.E[2].slice(1),target)<.99999||Math.abs(transitPose(land+1).T-atLand.T-.074)>1e-6)
    throw Error('B view alignment or rate');
  window.transitFrame=k=>{
    if(k<=depart)return window.followFrame(k);
    const p=transitPose(k);
    camera.state=p.state;camera.U=p.U;camera.E=p.E;camera.coordinateTime=p.T;camera.properTime=p.T;
    settings.fov=finalFov;settings.debug=probe?60:0;view.origin[1]=-44*width/1920;
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL(probe?'image/png':'image/jpeg',.977).split(',')[1];
  };
  const transitAudit={depart,land,interiors:interiors.map(row=>row[0]),side,finalEye,finalYaw,atLand,
    firstHold:transitPose(land+1),lastHold:transitPose(1023),samples};
