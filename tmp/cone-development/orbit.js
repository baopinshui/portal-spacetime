window.startOrbit = function (previous) {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  const track=previous.timeline.shots[0], baseCamera=structuredClone(previous.scene.camera);
  const end=PortalStudioCore.cameraTrack(baseCamera,track.camera,geometry,track.duration).end();
  baseCamera.state.q=geometry.worldPoint(0,[0,0,6.3],end.coordinateTime);
  baseCamera.coordinateTime=end.coordinateTime+503/60;
  baseCamera.properTime=baseCamera.coordinateTime;
  const replay=PortalStudioCore.cameraTrack(baseCamera,track.camera,geometry,track.duration);
  const clock0=replay.sample(967/60).coordinateTime+(1628+572+759)/60;
  const before = {...params};
  if(before.R!==2 || before.a!==0.3) throw Error('Unexpected v3.3 defaults');
  let g=geometry,a=g.a,h=g.h;
  const R=g.R,frames=252;
  const output=document.createElement('canvas');
  output.width=1920;output.height=1080;
  const ctx=output.getContext('2d');
  const clip=t=>Math.max(0,Math.min(1,t));
  const ease=t=>{t=clip(t);return t*t*t*(10+t*(-15+6*t));};
  const mix=(a,b,t)=>a+(b-a)*t;
  const tRamp=.12;
  // Integral of a cubic velocity ramp, joined to a constant angular speed.
  function lap(t){
    if(t<=0)return 0;if(t>=1)return 1;
    if(t>0.5)return 1-lap(1-t);
    if(t<tRamp){const u=t/tRamp;return tRamp*(u*u*u-.5*u**4)/(1-tRamp);}
    return (t-.5*tRamp)/(1-tRamp);
  }
  const shape=(st,side,t)=>{
    if(st.chart===0){
      const local=g.gluingVector(side,g.localPoint(side,st.q,t),true);
      if(Math.abs(local[1])>1e-7)throw Error('Ray left horizontal plane');
      return [local[0],local[2],side?h:-h,0,0,side?1:-1];
    }
    if(st.chart<=2){
      const [x,y,s]=st.q,d=st.chart===1?1:-1;
      if(Math.abs(y)>1e-7)throw Error('Throat left plane');
      const theta=s/h;
      return [x,d*g.bAt(s),h*Math.sin(theta),0,-d*Math.cos(theta),Math.sin(theta)];
    }
    const [s,beta,phi]=g.canonical(st).q,theta=s/h,b=g.bAt(s),sign=Math.cos(phi)>=0?1:-1;
    if(Math.abs(Math.sin(phi))>1e-7)throw Error('Rim left plane');
    return [sign*(R+b*Math.cos(beta)),b*Math.sin(beta),h*Math.sin(theta),-sign*Math.cos(beta)*Math.cos(theta),-Math.sin(beta)*Math.cos(theta),Math.sin(theta)];
  };
  function trace(s,fov,n){
    const receiver=shape(s.state,s.side,s.coordinateTime),rays=[],stats=[];
    for(let i=0;i<15;i++){
      const pixel=(i-7)/7;
      const angle=Math.atan(pixel*Math.tan(fov*Math.PI/360));
      let st=s.state,t=s.coordinateTime,m=s.side,k=[-1,...s.E[2].slice(1).map((x,j)=>Math.cos(angle)*x+Math.sin(angle)*s.E[0][j+1])];
      const line=[];let rimSteps=0,sections=0,oldChart=st.chart;
      const limit=Math.ceil(25.5/.025);
      for(let j=0;j<=limit;j++){
        if(st.pair&&st.chart!==0)break;
        const p=shape(st,m,t);
        if(Math.abs(p[0])>4.98||p[1]<-4.35||p[1]>6.84)break;
        line.push([...p,j*.025,st.chart,m]);
        if(st.chart>=3)rimSteps++;
        if((st.chart===1||st.chart===2)&&oldChart>=3)sections++;
        oldChart=st.chart;
        const next=g.advance4(st,t,k,.025);
        if(!next.ok && next.reason.includes('b=0 接缝'))break; if(!next.ok)throw Error('ray '+i+' step '+j+' '+next.reason);
        if(next.state.chart===0 && (st.chart!==0 || h===0 || Math.hypot(...next.state.q.map((v,i)=>v-st.q[i]))>1)){
          const norm=i=>Math.hypot(...g.localPoint(i,next.state.q,next.time));
          const nextSide=norm(0)<norm(1)?0:1;
          if(h===0 && nextSide!==m){
            const hit=g.intersectMouth(m,st.q,k.slice(1),.025);
            if(!hit)throw Error('Missing zero-length seam intersection');
            const edge=g.gluingVector(m,hit.p,true);
            const dist=j*.025+hit.t;
            if(hit.t>1e-8)line.push([edge[0],edge[2],0,0,0,m?1:-1,dist,0,m]);
            if(.025-hit.t>1e-8)line.push([edge[0],edge[2],0,0,0,nextSide?1:-1,dist,0,nextSide]);
          }
          m=nextSide;
        }
        st=next.state;t=next.time;k=next.k;
      }
      rays.push(line);stats.push([rimSteps,sections]);
    }
    let front;
    if(s.state.chart===0){const v=g.gluingVector(s.side,g.localVector(s.side,s.E[2].slice(1)),true);front=[v[0],v[2],0];}
    else{const v=s.E[2].slice(1),th=s.state.q[2]/h;front=[v[0],-Math.sin(th)*v[2],Math.cos(th)*v[2]];}
    return {rays,receiver,front,a,h,R,stats};
  }

  const desk=rayDesk.contentWindow;
  const scale=.34/.3,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
  const world=p=>[1-scale*p[0],16.36-scale*p[1],midZ+scale*p[2]];
  const alpha0=95*Math.PI/180, deep=.6, innerLen=Math.PI*deep;
  const entry=R*(alpha0+Math.PI), total=2*Math.PI*R+innerLen;
  const pivot=[1,15.34,7.8372];
  function spinWorld(v,angle){
    const c=Math.cos(angle),sn=Math.sin(angle),y=v[1]-pivot[1],z=v[2]-pivot[2];
    return [v[0],pivot[1]+c*y+sn*z,pivot[2]-sn*y+c*z];
  }
  const tipA=.36, tipH=.6, s0=-tipH*Math.acos(tipA/tipH);
  const tip=[-R,0,-tipH*Math.sin(s0/tipH)];
  const inWorld=p=>spinWorld(world(p),Math.PI);
  const blend3=(u,v,t)=>u.map((a,j)=>mix(a,v[j],t));
  const endDistance=total,endAngle=alpha0-2*Math.PI;
  const localX=R+R*Math.cos(endAngle),localZ=-R*Math.sin(endAngle);
  const seedEye=[localX-4.5,localZ-1.2,3.3],seedAim=[.76*localX+.16,.55*localZ,.6*.78];
  const cameraEnd=tip.map((v,i)=>v+[-.20,-.27,.48][i]);
  const patch=coneDemonstration(tip,inWorld,tipA,tipH);
  let seedRays;
  window.orbitFrame=function(n){
    const nextA=tipA*ease((n-13)/56),nextH=tipH;
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=0;setParameters({R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const time=clock0+(541+n)/60, side=0, z=localZ-a;
    const fx=-Math.cos(endAngle),fz=-Math.sin(endAngle);
    const map=v=>g.worldVector(side,g.gluingVector(side,[v[0],v[1],-v[2]]));
    const actual={state:{chart:0,pair:0,q:g.worldPoint(side,g.gluingVector(side,[localX,0,z]),time)},side,
      E:[map([fz,0,-fx]),map([0,1,0]),map([fx,0,fz])].map(v=>[0,...v]),
      mode:'static',coordinateTime:time,properTime:time,U:[1,0,0,0]};
    const expand=ease(n/49),left=Math.round(960*(1-expand));
    if(left){
      PortalStudioCore.install(camera,actual);settings.fov=97;
      draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
      ctx.drawImage(canvas,(960-left)/2,0,left,1080,0,0,left,1080);
    }
    const move=ease((n-18)/84);
    const observer=blend3(seedEye,cameraEnd,move);
    const target=blend3(seedAim,tip,move);
    desk.followCamera={eye:inWorld(observer),target:inWorld(target),fov:mix(62,52,move)};
    desk.pageFlip=Math.PI;desk.nearCut=-10/.6;desk.eyeOnPaper=observer;
    desk.activeSide=0;desk.markOpacity=1-ease(n/28);desk.quiet=0;desk.filmWidth=1920-left;
    desk.flowTime=(3580+759+541+n)/60;
    if(!seedRays && n<29)seedRays=trace(actual,97,n);
    if(n<29){seedRays.a=a;seedRays.h=h;desk.setRayGeometry(seedRays);}
    else{desk.setRayGeometry({R,a,h,rays:[],receiver:[0,0,0,0,0,1]});}
    if(n<=162)ctx.drawImage(desk.paintDiameter(desk.flowTime),left,0);
    if(left){ctx.fillStyle='#f5f5f0';ctx.fillRect(left-2,0,4,1080);}
    if(n>66)patch(ctx,n,desk.followCamera);
    window.frameDiagnostics={n,a:nextA,h:nextH,left,move};
    return output.toDataURL('image/jpeg',.972).split(',')[1];
  };
  return {R,frames};
};

