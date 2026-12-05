window.startDiameter=(prev)=>{
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const C=PortalStudioCore,g=geometry,prior=prev.timeline.shots[0],tr=C.cameraTrack(prev.scene.camera,prior.camera,g,prior.duration),end=tr.end(),origin=g.localPoint(1,end.state.q,end.coordinateTime);
  const B=1, a=g.a,h=g.h,R=g.R,dest=[0,0,3.6],smooth=(v)=>C.ease(C.clamp(v,0,1));
  const start=end.coordinateTime;
  const forward=g.worldVector(B,[0,0,-1]),up=g.worldVector(B,[0,1,0]);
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
  const timeAtRest=start+2.4,recv=g.worldPoint(B,dest,timeAtRest),rays=[];
  for(let i=0;i<15;i++){
    const angle=(i-7)*47/7*Math.PI/180;
    let st={chart:0,pair:0,q:recv.slice()},t=timeAtRest,k=[-1,...g.worldVector(B,[Math.sin(angle),0,-Math.cos(angle)])],side=B;
    const line=[];
    for(let j=0;j<=340;j++){
      const p=shape(st,side,t);if(Math.abs(p[0])>3.45||Math.abs(p[1])>4.35)break;
      line.push(p.concat(j*.025));
      const next=g.advance4(st,t,k,.025);if(!next.ok)throw Error(next.reason);
      if(next.state.chart===0&&st.chart!==0){
        const da=g.localPoint(0,next.state.q,next.time),db=g.localPoint(1,next.state.q,next.time);
        side=Math.hypot(...da)<Math.hypot(...db)?0:1;
      }
      st=next.state;t=next.time;k=next.k;
    }
    rays.push(line);
  }
  const out=document.createElement('canvas');out.width=1920;out.height=1080;const ctx=out.getContext('2d');
  window.rayPanel={rays,receiver:shape({chart:0,q:recv},B,timeAtRest),a,h,R};
  window.diameterFrame=n=>{
    const t=n/60,advance=smooth(t/2.4),reveal=smooth((t-2.4)/3.65),w=Math.round(1920-960*reveal);
    const q=g.worldPoint(B,C.mix(origin,dest,advance),start+t);
    camera.reset({chart:0,pair:0,q},forward,up);camera.coordinateTime=start+t;camera.properTime=end.properTime+t;
    // Coordinate the dolly with the lens so the mouth grows gently as the pane narrows.
    const wanted=2*Math.atan((C.mix(origin[2]*Math.tan(110*Math.PI/360),dest[2]*Math.tan(97*Math.PI/360),smooth(t/6.05)))/g.localPoint(B,q,start+t)[2])*180/Math.PI;
    settings.fov=wanted;
    draw({rect:[0,0,w,1080],origin:[0,0],size:[w,1080]},true);
    ctx.drawImage(canvas,0,0,w,1080,0,0,w,1080);
    if(w<1920){const r=window.rayDesk.contentWindow.paintDiameter(t);ctx.drawImage(r,w,0);ctx.fillStyle='rgba(245,245,240,'+reveal+')';ctx.fillRect(w-2,0,4,1080);}
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {origin,receiver:recv,counts:rays.map(r=>r.length),endTime:start};
};
