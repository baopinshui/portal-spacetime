window.beginGateShot=async function(ground){
  cancelAnimationFrame(raf);paused=true;
  const {add,sub,mul,unit,dot}=PortalStudioCore;
  const W=1920,H=1080, full={rect:[0,0,W,H],size:[W,H],origin:[0,0]};
  studioExportSize=[W,H];resize();
  const R=1.72,beta=.30,gamma=1/Math.sqrt(1-beta*beta),om=beta/R;
  const period=2*Math.PI/(gamma*om), turn=gamma*gamma*om, accel=turn*beta;
  const railAmp=1.92, railPeriod=2*Math.PI/om*(1.78/2.22), railYaw=-.38;
  const simRate=(2*Math.PI*.60/2.22)/om;
  const up=[0,1,0],axis=t=>[Math.cos(t),0,-Math.sin(t)],normal=t=>[Math.sin(t),0,Math.cos(t)];
  // Shift the entire A orbit parallel to the final camera's screen, at fixed depth.
  const phi=0, pivot=[-3.560881,-.38,2.228166], railMid=[6.65,-.12,-2.75];
  const endAim=[-1.26,.02,-.15],endEye=[1.34,2.25,15.5];
  const rail=normal(railYaw),zero=[0,0,0];
  const mouthA={center:add(pivot,mul(axis(phi),R)),basis:[axis(phi),up,normal(phi)],
    velocity:mul(normal(phi),-beta),clock:0,gluing:{twist:0,handedness:'preserve'},
    motion:{mode:'loop',reference:0,keys:[0,period].map(tau=>({tau,a:[-accel,0,0],omega:[0,turn,0]}))}};
  const mouthB={center:add(railMid,mul(rail,-railAmp)),basis:[axis(railYaw),up,rail],velocity:zero,clock:0,
    motion:{mode:'loop',reference:0,harmonic:{tau:0,amplitude:railAmp,period:railPeriod}}};
  const cfg={params:{R:2,a:.27,h:2*.27/Math.PI},mouths:[mouthA,mouthB],objects:[ground],
    settings:{...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,transferEnabled:false,
      brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,debug:0,exposure:1.5,dynamicScale:1,fov:67}};
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const tracks=geometry.proper.tracks;
  for(const t of [0,4,13,37,81]){
    const exact=[add(pivot,mul(axis(phi+om*t),R)),add(railMid,mul(rail,-railAmp*Math.cos(t*2*Math.PI/railPeriod)))];
    for(let m=0;m<2;m++)if(Math.hypot(...sub(tracks[m].centerAt(t).z.slice(1),exact[m]))>.0001)throw Error('Worldline mismatch '+m+' '+t);
  }
  if(!settings.doppler||!settings.colorShift||settings.rayMix!==0||!tracks.every(tr=>tr.active))throw Error('Optical scene is incomplete');
  const film=document.createElement('canvas');film.width=W;film.height=H;
  const brush=film.getContext('2d',{alpha:false});
  const cutFrame=19;
  const incoming=await Promise.all(Array.from({length:cutFrame},async (_,k)=>{
    const image=new Image();
    image.src=k===0?'../chapter-five-comoving-charts/delivery/f1215.jpg':'lead-in/f'+(1215+k)+'.jpg';
    await image.decode();return image;
  }));
  const eased=(k,a,b)=>{let u=Math.min(1,Math.max(0,(k-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));};
  // Integrated velocity ramp. Source parameters and their proper-time histories are independent of playback speed.
  const settledFrame=252, sequenceStart=72404;
  const slowBegin=(20*60+17)*60+28-sequenceStart;
  const lastFrame=(20*60+42)*60+8-sequenceStart;
  const slowEnd=slowBegin+20,slowRate=.085;
  const checkpoints=new Set([38,159,160,178,194,206,228,251,252,315,376,slowBegin-1,slowBegin,slowEnd,900,1500,lastFrame]);
  window.gateSampledStates=[];
  function sceneTime(k){
    const n=slowEnd-slowBegin,u=Math.min(1,Math.max(0,(k-slowBegin)/n));
    const integral=n*(u**6-3*u**5+2.5*u**4)+Math.max(0,k-slowEnd);
    return 7+simRate*(k-(1-slowRate)*integral)/60;
  }
  function mix3(a,b,u){return a.map((v,i)=>v+(b[i]-v)*u);}
  function renderView(m,k,t,join,view){
    const height=14.4;
    const gate=tracks[m].centerAt(t),U=gate.F[0],velocity=mul(U.slice(1),1/U[0]);
    // This vertical offset is simultaneous with the mouth centre in its own
    // tetrad. The initial spacelike central ray reaches that same event.
    const restOrigin=gate.z.slice(1);
    const v=sub(endEye,endAim);
    const aim=mix3(restOrigin,endAim,join),distance=height+(Math.hypot(...v)-height)*join;
    const el=(1-join)*Math.PI/2+join*Math.atan2(v[1],Math.hypot(v[0],v[2]));
    const heading0=m===0?1.5*Math.PI-phi-om*t:-Math.PI/2-railYaw;
    const heading=heading0+(Math.atan2(-v[0],v[2])-heading0)*join;
    const h=[Math.sin(heading),0,-Math.cos(heading)];
    const forward=add(mul(h,Math.cos(el)),mul(up,-Math.sin(el)));
    const screenUp=add(mul(h,Math.sin(el)),mul(up,Math.cos(el)));
    const eye=sub(aim,mul(forward,distance));
    camera.reset({chart:0,pair:0,q:eye},forward,screenUp);
    const boost=mul(velocity,1-join);
    camera.U=PortalMotion.boost([1,0,0,0],boost);
    camera.E=camera.E.map(e=>PortalMotion.boost(e,boost));
    camera.coordinateTime=t;camera.properTime=t;
    settings.fov=67+6*join;draw(view,true);
    if(checkpoints.has(k))window.gateSampledStates.push({k,m,eye:camera.state.q.slice(),center:gate.z.slice(1),velocity:camera.U.slice(),
      mouthU:gate.F[0].slice(),up:camera.E[1].slice(),forward:camera.E[2].slice(),mix:settings.rayMix,
      radiometry:PortalStudioCore.rayVisual(settings.rayMix).radiometry,time:camera.coordinateTime,
      brightness:settings.doppler,color:settings.colorShift});
  }
  const titleFont='24px monospace';
  // Measured per-frame alpha of the film's 38-frame full-screen color glitch.
  const pulse=[0,8,14,17,0,25,29,19,10,23,47,90,109,87,133,171,184,193,193,193,193,181,166,127,82,105,89,58,28,13,12,21,11,0,8,11,4,0];
  function glitch(k){
    // Short scans inherit the two pictures' colors and displace the actual scene strips.
    const peak=pulse[k]/193;
    if(!peak)return;
    const snap=document.createElement('canvas');snap.width=W;snap.height=H;const copy=snap.getContext('2d');copy.drawImage(film,0,0);
    let seed=8917+Math.floor(k/2)*71;
    function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
    const hues=['#49ddff','#ee427e','#ffbe42','#715bfc','#36f4b0'];
    for(let j=0;j<22;j++){
      const y=Math.floor(random()*H),h=2+Math.floor(random()*32),x=(random()-.5)*142*peak;
      brush.drawImage(snap,0,y,W,h,x,y,W,h);
      if(j%3===0){brush.fillStyle=hues[j%5];brush.globalAlpha=.31*peak;brush.fillRect(random()*.35*W,y,W*(.16+.57*random()),h);brush.globalAlpha=1;}
    }
    brush.save();brush.font=titleFont;
    for(let i=0;i<28;i++){brush.globalAlpha=(.25+.45*random())*peak;brush.fillStyle=hues[i%5];
      brush.fillText(['▥▧▨','╫░╪','▤▒╳','▌▐█'][i%4],random()*W,random()*H);}
    brush.restore();
  }
  window.gateShot=k=>{
    const join=eased(k,160,settledFrame),t=sceneTime(k);
    settings.rayMix=1-join;
    settings.rayMode=k<160?1:0;
    if(k<cutFrame){
      brush.drawImage(incoming[k],0,0);
    }else{
      if(join===1)renderView(0,k,t,1,full);
      else for(let m=0;m<2;m++){
        const origin=(m===0?-185:185)*Math.sin(Math.PI*join);
        renderView(m,k,t,join,{rect:[960*m,0,960,H],size:[W,H],origin:[origin,0]});
      }
      brush.drawImage(canvas,0,0);
      if(join<1){
        const gap=246*(1-eased(k,160,207));
        brush.fillStyle='rgba(252,255,254,'+(1-join)+')';
        brush.fillRect(958,0,4,H/2-gap);brush.fillRect(958,H/2+gap,4,H/2-gap);
      }
    }
    if(k<pulse.length)glitch(k);
    return film.toDataURL('image/jpeg',.974).split(',')[1];
  };
  return {tracks:tracks.map(tr=>({active:tr.active,cycle:tr.cycleDelta,drift:tr.drift})),settings:cfg.settings,
    pivot,sequenceFrames:lastFrame+1,physicalSecondsPerFilmSecond:simRate,slowRate,slowBegin,slowEnd,cutFrame,glitchFrames:pulse.length,
    clock:[0,160,252,315,slowBegin,slowEnd,900,1500,lastFrame].map(k=>[k,sceneTime(k)]),
    rayMix:[cutFrame,159,160,180,206,228,251,252,lastFrame].map(k=>[k,1-eased(k,160,252)]),
    markers:bodySegments.filter(s=>String(s.id).startsWith('marker')).length};
};
