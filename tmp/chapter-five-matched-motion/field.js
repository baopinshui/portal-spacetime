window.startMatched=async function(mode,ground){
  cancelAnimationFrame(raf);paused=true;
  const {add,sub,mul,unit,dot,cross}=ProperPortal;
  const norm=v=>Math.hypot(...v), unit3=v=>mul(v,1/norm(v)), mix=(a,b,u)=>a.map((x,j)=>x+(b[j]-x)*u);
  const axis=a=>[Math.cos(a),0,-Math.sin(a)], normal=a=>[Math.sin(a),0,Math.cos(a)], up=[0,1,0];
  const R=1.72,beta=.30,gamma=1/Math.sqrt(1-beta**2),omega=beta/R,turn=gamma**2*omega;
  const pivot=[-3.560881,-.38,2.228166];
  const oldA={center:add(pivot,mul(axis(0),R)),basis:[axis(0),up,normal(0)],velocity:mul(normal(0),-beta),clock:0,
    gluing:{twist:0,handedness:'preserve'},motion:{mode:'loop',reference:0,keys:[0,2*Math.PI/(gamma*omega)].map(tau=>({tau,a:[-turn*beta,0,0],omega:[0,turn,0]}))}};
  const B={center:railCenter(middleB,0),basis:[axis(railYaw),up,rail],velocity:[0,0,0],clock:0,motion:{mode:'loop',reference:0,harmonic:{tau:0,amplitude:1.92,period}}};
  const shape={R:2,a:.27,h:2*.27/Math.PI};
  let A=oldA;
  if(mode==='sync'){
    // Opposite-facing mouths, half a proper period apart in local oscillator phase.
    // The minus normal then gives the same lab trajectory and the same unfolded acceleration.
    const probe=new ProperPortal.Track(B,2.27,shape);
    const start=-probe.period/2;
    A={...B,center:railCenter(middleA,-period/2),clock:(period-probe.period)/2,
      basis:[mul(axis(railYaw),-1),up,mul(rail,-1)],gluing:{twist:0,handedness:'preserve'},
      motion:{...B.motion,reference:start,harmonic:{...B.motion.harmonic,tau:start}}};
  }
  studioExportSize=[1920,1080];resize();
  setScene({params:shape,mouths:[A,B],objects:[ground],settings:{...settings,lightSpeed:1,rayMode:0,rayMix:0,
    doppler:true,colorShift:true,transferEnabled:false,brightnessMin:.25,brightnessMax:4,budget:768,step:.08,
    fogDistance:0,debug:0,exposure:1.5,dynamicScale:1,fov:73}});
  await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const tracks=geometry.proper.tracks;
  if(mode==='sync'){
    for(const t of [0,3.2,12,38,filmTime(600),filmTime(1700)]){
      const a=tracks[0].centerAt(t),b=tracks[1].centerAt(t),[m,n]=ProperPortal.data(geometry,0,b.tau).map(ProperPortal.unfold);
      if(norm(sub(a.z.slice(1),railCenter(middleA,t)))>1e-5 || norm(sub(a.F[0],b.F[0]))>1e-5 ||
          norm(sub(m.a,n.a))>1e-5 || norm(sub(m.w,n.w))>1e-7)throw Error('Mouth histories not matched at '+t);
    }
  }
  const full={rect:[0,0,1920,1080],size:[1920,1080],origin:[0,0]};
  const film=document.createElement('canvas');film.width=1920;film.height=1080;const ink=film.getContext('2d',{alpha:false});
  const symbols={};
  for(const s of ['a','depth','eq']){const im=new Image();im.src=s+'.png';await im.decode();symbols[s]=im;}
  function apparent(t,eye,local){
    // Retarded emission event on B's surface at a fixed point in its own frame.
    let tau=tracks[1].centerAt(t).tau;
    for(let j=0;j<6;j++){
      const body=tracks[1].at(tau),x=tracks[1].event(tau,local),d=sub(x.slice(1),eye),v=unit3(d);
      const lapse=1+dot(body.a,local);
      tau-=(x[0]+norm(d)-t)/(lapse*(body.F[0][0]+dot(v,body.F[0].slice(1))));
    }
    return tracks[1].event(tau,local).slice(1);
  }
  function annotations(k,anchor){
    const alpha=ease(k,142,180)*(1-ease(k,551,591));
    if(!alpha)return;
    ink.save();ink.globalAlpha=alpha;ink.lineJoin='round';ink.lineCap='round';
    const shade=ink.createLinearGradient(890,0,1780,0);
    shade.addColorStop(0,'rgba(12,20,24,0)');shade.addColorStop(.65,'rgba(12,20,24,.29)');shade.addColorStop(1,'rgba(12,20,24,.32)');
    ink.fillStyle=shade;ink.fillRect(880,0,1040,1080);
    function line(points,color,width){
      for(const [style,w] of [['rgba(18,27,29,.8)',width+3],[color,width]]){
        ink.strokeStyle=style;ink.lineWidth=w;ink.beginPath();points.forEach(([x,y],j)=>j?ink.lineTo(x,y):ink.moveTo(x,y));ink.stroke();
      }
    }
    const white='#fffef4',gold='#ffda81',mint='#a9ffed',cx=1400,cy=535,half=152,h=2*half/Math.PI;
    const glyph=(name,x,y)=>{const im=symbols[name];ink.drawImage(im,x-im.width/2,y-im.height/2);};
    line([anchor,[1195,cy],[cx-half+h-7,cy]],'#b0dbbc',2.5);
    ink.fillStyle=mint;ink.beginPath();ink.arc(...anchor,4,0,2*Math.PI);ink.fill();
    for(const sign of [-1,1]){
      const path=[];for(let j=0;j<=64;j++){const q=-Math.PI/2+Math.PI*j/64;path.push([cx+sign*(half-h*Math.cos(q)),cy+h*Math.sin(q)]);}
      for(const sy of [-1,1])line([[cx+sign*(half+52),cy+sy*h],[cx+sign*half,cy+sy*h]],white,3);
      line(path,sign===1?mint:white,4);
    }
    const y=cy+h+36;
    ink.setLineDash([7,9]);line([[cx,cy-h-18],[cx,y]],'rgba(255,255,255,.7)',1.5);ink.setLineDash([]);
    line([[cx,y],[cx+half,y]],gold,3);
    for(const x of [cx,cx+half])line([[x,y-9],[x,y+9]],gold,3);
    glyph('a',cx+half/2,y+39);
    line([[cx+half-h+4,cy],[cx+half+16,cy-30],[cx+half+51,cy-30]],mint,2.5);
    glyph('depth',cx+half+95,cy-33);
    ink.globalAlpha=alpha*ease(k,239,263);glyph('eq',cx,cy-201);
    ink.restore();
  }
  window.fieldFrame=k=>{
    const t=filmTime(k),center=railCenter(middleB,t);
    const approach=ease(k,0,202),back=ease(k,556,795);
    const oldEye=[1.34,2.25,15.5],oldAim=[-1.26,.02,-.15];
    const closeEye=add(center,[6.0,1.95,5.45]);
    const closeAim=add(apparent(t,closeEye,[0,0,0]),[1.35,.20,-.77]);
    const az=.26+.015*(k-560)/60, focus=[.15,-.12,-.25];
    const wideEye=add(focus,[16.1*Math.sin(az),3.2+.3*Math.sin(az),16.1*Math.cos(az)]);
    const eye=mix(mix(oldEye,closeEye,approach),wideEye,back),aim=mix(mix(oldAim,closeAim,approach),focus,back);
    const f=unit3(sub(aim,eye)),right=unit3(cross(f,up)),screenUp=cross(right,f);
    camera.reset({chart:0,pair:0,q:eye},f,screenUp);camera.coordinateTime=t;camera.properTime=t;
    settings.fov=73-12*approach*(1-back);draw(full,true);ink.drawImage(canvas,0,0);
    if(k>=140 && k<592){const point=apparent(t,eye,[1.73,.99,0]),v=sub(point,eye),factor=960/Math.tan(settings.fov*Math.PI/360)/dot(v,f);
      annotations(k,[960+factor*dot(v,right),540-factor*dot(v,screenUp)]);}
    return film.toDataURL('image/jpeg',.973).split(',')[1];
  };
  return {mode,settings:[settings.doppler,settings.colorShift,settings.rayMix],time0:filmTime(0),pivot};
};
