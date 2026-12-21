  const B=cfg.mouths[1].center,launch=98,count=1085,route=[],events=[];
  const initial=rig(launch),c=new PortalCamera(geometry,{chart:0,pair:0,q:initial.eye});
  const heading=unit([A[0]-initial.eye[0],0,A[2]-initial.eye[2]]);
  c.reset({chart:0,pair:0,q:initial.eye},heading,[0,1,0]);
  c.coordinateTime=initial.T;c.properTime=initial.T;c.setMode('free');
  const rapidity=Math.atanh(.205);
  function snap(){return {state:structuredClone(c.state),U:c.U.slice(),E:c.E.map(e=>e.slice()),T:c.coordinateTime,tau:c.properTime};}
  let lastYaw=null,gap=Infinity,seamDist=null;
  for(let k=launch;k<count;k++){
    if(k>launch){
      const n=12,step=(rig(k).T-rig(k-1).T)/n;
      for(let j=0;j<n;j++){
        const u=k-1+j/n,v=u+1/n,h=rapidity*(ease(v,launch,launch+42)-ease(u,launch,launch+42));
        if(h)c._boost([0,0,1],h/2);
        const prev=c.state.chart;c.update(step,{thrust:[0,0,0]});if(c.frozen)throw Error(c.lastError);
        if(h)c._boost([0,0,1],h/2);
        if(c.state.chart!==prev)events.push({k:v,chart:c.state.chart,T:c.coordinateTime,q:c.state.q.slice(),U:c.U.slice()});
      }
    }
    const s=snap();route[k]=s;
    if(s.state.chart===0){
      for(const o of cfg.objects){
        const q=sub(s.state.q,o.position);
        if(o.type==='sphere')gap=Math.min(gap,norm(q)-o.size[0]);
        if(o.type==='clock'||o.type==='box')gap=Math.min(gap,norm(q.map((x,j)=>Math.max(0,Math.abs(x)-o.size[j]))));
      }
    }
    if(events.length===2){
      const target=unit(sub(B,s.state.q)),ray=c.E.map(e=>e[0]+dot(target,e.slice(1)));
      let yaw=Math.atan2(ray[0],ray[2]);
      if(lastYaw!==null)yaw=lastYaw+Math.atan2(Math.sin(yaw-lastYaw),Math.cos(yaw-lastYaw));
      lastYaw=yaw;
      const pitch=Math.atan2(ray[1],Math.hypot(ray[0],ray[2])),u=ease(k,660,826);
      const initialAxes=c.E.map(e=>e.slice());
      c.look(yaw*u,pitch*u);
      // Level the head as the look-back completes; keep the transported view through the mouth.
      const up=[0,1,0],roll=Math.atan2(-dot(c.E[0].slice(1),up),dot(c.E[1].slice(1),up));
      c.look(0,0,roll*ease(k,677,832));
      s.E=c.E.map(e=>e.slice());c.E=initialAxes;
      if(k===716)seamDist=norm(sub(B,s.state.q));
    }
  }
  if(events.length!==2||events[1].chart!==0||seamDist<1.4||gap<.2)throw Error('Flight audit '+JSON.stringify({events,seamDist,gap}));
  const axisB=cfg.mouths[1].basis[2],exit=events[1],u=exit.U.slice(1);
  const tangent=sub(u,mul(axisB,dot(u,axisB))),exitSpeed=norm(u)/exit.U[0];
  if(norm(tangent)>5e-5||Math.abs(exitSpeed-.205)>5e-5)throw Error('Exit momentum '+JSON.stringify({tangent,exitSpeed}));
  window.rollFrame=k=>{
    if(k<launch){const {eye,aim,T}=rig(k);camera.reset({chart:0,pair:0,q:eye},unit(sub(aim,eye)),[0,1,0]);camera.setMode('static');camera.coordinateTime=T;camera.properTime=T;}
    else{const s=route[k];camera.state=structuredClone(s.state);camera.U=s.U.slice();camera.E=s.E.map(e=>e.slice());camera.mode='free';camera.coordinateTime=s.T;camera.properTime=s.tau;}
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {launch,events,seamDist,clearance:gap,exitSpeed,tangentialMomentum:norm(tangent),
    samples:[98,140,240,480,620,690,716,780,866,1084].map(k=>[k,route[k]]),renderer:getState().render.renderer};
