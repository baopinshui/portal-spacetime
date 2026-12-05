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
  const clock0=replay.sample(967/60).coordinateTime+(1628+572)/60;
  const before = {...params};
  if(before.R!==2 || before.a!==0.3) throw Error('Unexpected v3.3 defaults');
  let g=geometry,a=g.a,h=g.h;
  const R=g.R,frames=759;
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
        if(Math.abs(p[0])>3.48+5*(a-.3)||p[1]<-4.35||p[1]>6.84)break;
        line.push([...p,j*.025,st.chart]);
        if(st.chart>=3)rimSteps++;
        if((st.chart===1||st.chart===2)&&oldChart>=3)sections++;
        oldChart=st.chart;
        const next=g.advance4(st,t,k,.025);
        if(!next.ok)throw Error('ray '+i+' step '+j+' '+next.reason);
        if(next.state.chart===0 && (st.chart!==0 || h===0 || Math.hypot(...next.state.q.map((v,i)=>v-st.q[i]))>1)){
          const norm=i=>Math.hypot(...g.localPoint(i,next.state.q,next.time));
          m=norm(0)<norm(1)?0:1;
        }
        st=next.state;t=next.time;k=next.k;
      }
      rays.push(line);stats.push([rimSteps,sections]);
    }
    const front=rays[7][1].slice(0,3).map((v,j)=>v-receiver[j]);
    return {rays,receiver,front,a,h,R,stats};
  }

  const desk=rayDesk.contentWindow;
  const scale=.34/.3,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
  const world=p=>[1-scale*p[0],16.36-scale*p[1],midZ+scale*p[2]];
  const first=-95*Math.PI/180, join=92;
  window.orbitFrame=n=>{
    const amount=ease(n/205);
    const nextA=mix(before.a,2*before.a,amount),nextH=before.h*(1-amount);
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=1-amount;
      setParameters({R:before.R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const theta=first+2*Math.PI*lap(clip((n-join)/(frames-1-join)));
    const enter=ease(n/join);
    const x=mix(1.5356483306089768,R+R*Math.cos(theta),enter);
    const z=mix(-3.3040338089234513,a+R*Math.sin(theta),enter);
    const side=theta>Math.PI?1:0, handed=side?-1:1;
    const map=v=>g.worldVector(side,g.gluingVector(side,[v[0],v[1],handed*v[2]]));
    const bearing=theta+Math.PI;
    const yaw=mix(115*Math.PI/180,bearing,enter);
    const fx=Math.cos(yaw),fz=Math.sin(yaw);
    const local=[x,0,side?2*a-z:z], time=clock0+n/60;
    const state={chart:0,pair:0,q:g.worldPoint(side,g.gluingVector(side,local),time)};
    const clearance=Math.hypot(Math.max(0,Math.abs(x)-R),local[2])-a;
    if(clearance < -1e-8) throw Error('Inside excised region: '+n);
    const rad=Math.hypot(x-R,z-a);
    if(n>=join && Math.abs(rad-R)>1e-9) throw Error('Camera radius drift');
    const actual={state,side,mode:'static',coordinateTime:time,properTime:time,
      U:[1,0,0,0],E:[map([-fz,0,fx]),map([0,1,0]),map([fx,0,fz])].map(v=>[0,...v])};
    PortalStudioCore.install(camera,actual);
    settings.fov=97;
    draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);
    const data=trace(actual,97,n), rec=data.receiver;
    const broad=ease(n/140),aim=[mix(.76+.26*rec[0],.35+.47*rec[0],broad),mix(.42*rec[1],.47*rec[1],broad),-.55*rec[2]];
    const span=mix(5.35,6.65,broad),az=.089,tilt=mix(40,51,broad)*Math.PI/180;
    const eye=[aim[0]-span*Math.cos(az),aim[1]-span*Math.sin(az),aim[2]+span*Math.tan(tilt)];
    desk.followCamera={eye:world(eye),target:world(aim),fov:62};
    desk.flowTime=(3580+n)/60;desk.activeSide=side;desk.markOpacity=1;desk.quiet=0;
    desk.setRayGeometry(data);
    ctx.drawImage(desk.paintDiameter(desk.flowTime),960,0);
    ctx.fillStyle='#f5f5f0';ctx.fillRect(958,0,4,1080);
    window.frameDiagnostics={n,a,h,rays:data.rays.length,theta,side,rad,clearance,x,z:local[2],fov:settings.fov};
    return output.toDataURL('image/jpeg',.973).split(',')[1];
  };
  return {R,a,h:g.h,frames};
};

