window.startOrbit = function (previous) {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  settings.budget=32768;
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
  const R=g.R,frames=542;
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
  window.orbitFrame=n=>{
    const change=ease(n/204),nextA=deep*(1-change),nextH=deep*change;
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=0;setParameters({R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const distance=total*lap(n/(frames-1));
    const inside=distance>=entry && distance<entry+innerLen;
    const fromB=distance<entry,side=fromB?1:inside?(distance-entry<innerLen/2?1:0):0;
    const theta=inside?-Math.PI:alpha0-(distance-(fromB?0:innerLen))/R;
    const fx=-Math.cos(theta),fz=-Math.sin(theta),x=R+R*Math.cos(theta);
    const time=clock0+n/60,handed=fromB?1:-1;
    let actual;
    if(inside){
      const axial=g.L-(distance-entry);
      actual={state:{chart:2,pair:0,q:[0,0,axial]},side,E:[[0,0,0,1],[0,0,1,0],[0,1,0,0]]};
    }else{
      const local=[x,0,handed*(a+R*Math.sin(theta))];
      if(Math.hypot(Math.max(0,Math.abs(x)-R),local[2])+1e-8<a)throw Error('Outside path entered solid');
      const map=v=>g.worldVector(side,g.gluingVector(side,[v[0],v[1],handed*v[2]]));
      actual={state:{chart:0,pair:0,q:g.worldPoint(side,g.gluingVector(side,local),time)},side,
        E:[map([fz,0,-fx]),map([0,1,0]),map([fx,0,fz])].map(v=>[0,...v])};
    }
    Object.assign(actual,{mode:'static',coordinateTime:time,properTime:time,U:[1,0,0,0]});
    PortalStudioCore.install(camera,actual);
    settings.fov=97;
    draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    if(window.auditBudget){
      const tests=[],codes=[];
      const buf=new Uint8Array(960*1080*4);
      for(const budget of [512,8192,32768]){
        settings.debug=5;settings.budget=budget;
        draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
        gl.readPixels(0,0,960,1080,gl.RGBA,gl.UNSIGNED_BYTE,buf);
        const hist={},cols=new Uint32Array(960),status=new Uint8Array(960*1080);
        for(let j=0;j<status.length;j++){const t=status[j]=buf[4*j];hist[t]=(hist[t]||0)+1;if(t===2)cols[j%960]++;}
        tests.push({budget,hist,cols:Array.from(cols).map((v,i)=>[i,v]).filter(x=>x[1])});codes.push(status);
      }
      let resolved=0,remaining=0,other=0;
      for(let j=0;j<codes[0].length;j++)if(codes[0][j]===2){if(codes[2][j]===0)resolved++;else if(codes[2][j]===2)remaining++;else other++;}
      window.rayCheck={n,state:actual.state,E:actual.E,tests,resolved,remaining,other};
      settings.debug=0;settings.budget=32768;draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    }
    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);
    const data=trace(actual,97,n), rec=data.receiver;
    const flip=Math.PI*ease(n/205);
    const follow=ease(n/216), close=ease((n-270)/90)*(1-ease((n-465)/72));
    const point=[rec[0],rec[1],-rec[2]];
    const startEye=[point[0]-4.55,point[1]-.53,-4.2];
    const startAim=[.70*point[0],.60*point[1],0];
    const normalZ=point[2];
    const sheetFacing=2*ease((distance-entry)/innerLen)-1;
    // A side view through a moving longitudinal cutaway reveals both sheets
    // and the half-cylinder in between when their exterior slot closes.
    const eyeOnPaper=[mix(startEye[0],point[0]-mix(4.5,2.95,close),follow),
      mix(startEye[1],point[1]+mix(-1.2,-.92,close),follow),
      mix(startEye[2],mix(3.3*sheetFacing,normalZ+.48*sheetFacing,close),follow)];
    const lookAt=[mix(startAim[0],.76*point[0]+.16,follow),
      mix(startAim[1],mix(.55*point[1],point[1]*.85,close),follow),normalZ*.78*follow];
    desk.nearCut=mix(-10,-.58,close)/.6;
    desk.pageFlip=flip;
    desk.followCamera={eye:spinWorld(world(eyeOnPaper),flip),target:spinWorld(world(lookAt),flip),fov:62};
    desk.eyeOnPaper=eyeOnPaper;desk.flowTime=(3580+759+n)/60;desk.activeSide=eyeOnPaper[2]<0?1:0;
    desk.markOpacity=1;desk.quiet=0;
    desk.setRayGeometry(data);
    ctx.drawImage(desk.paintDiameter(desk.flowTime),960,0);
    ctx.fillStyle='#f5f5f0';ctx.fillRect(958,0,4,1080);
    window.frameDiagnostics={n,a,h,flip,distance,side,chart:actual.state.chart,position:actual.state.q,eye:desk.followCamera.eye,rays:data.rays.length,rayAudit:desk.rayAudit};
    return output.toDataURL('image/jpeg',.973).split(',')[1];
  };
  return {R,a,h:g.h,frames};
};



