window.beginFollow=async function(width,probe){
  cancelAnimationFrame(raf);paused=true;
  const {add,sub,mul,dot,cross}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v)),mix=(a,b,u)=>a.map((x,i)=>x+(b[i]-x)*u);
  const up=[0,1,0],axis=a=>[Math.cos(a),0,-Math.sin(a)],normal=a=>[Math.sin(a),0,Math.cos(a)];
  /* ease */
  /* incoming rig */
  const cfg=/* existing scene */;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
    transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,
    step:.08,fogDistance:0,exposure:1.5,debug:0,fov:67};
  studioExportSize=[width,height];resize();
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const A=geometry.proper.tracks[0],origin=cfg.mouths[0].center,omega=.16;
  const r=5.55,finalFov=95.5,delay=r-cfg.params.a;
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const approach=122,frame0=1053,lastFrame=592,slowRate=.025,speedRamp=18;
  const incomingTime=18+(tau(frame0)-assembly)*.074;
  // Integrate a smooth change in playback speed. Both the mouth motion and
  // photon frequencies are evaluated using the original v3.3 worldlines.
  const sceneTime=k=>{
    const playback=k<=0?k:k<speedRamp?k-(1-slowRate)*area(k,0,speedRamp):
      (1+slowRate)*speedRamp/2+slowRate*(k-speedRamp);
    return incomingTime+.074*playback;
  };
  const mid=(approach+lastFrame)/2;
  const normalAtMid=A.centerAt(sceneTime(mid)-delay).F[3].slice(1);
  const parkedEye=add(origin,mul(normalAtMid,r));
  const parkedForward=mul(normalAtMid,-1);
  function rig(k){
    const T=sceneTime(k),join=ease(k,0,approach);
    if(k>=approach)return {T,eye:parkedEye,aim:origin,f:parkedForward,screenUp:up,join:1,fov:finalFov};
    // Push directly to one fixed mark, carrying the incoming pan velocity
    // for the first few frames so the adjoining shots share a tangent.
    const carry=k<=0?k:12*(-Math.expm1(-k/12));
    const incoming=pose(tau(frame0+carry));
    const eye=mix(incoming.eye,parkedEye,join),aim=mix(incoming.aim,origin,join);
    const f=unit(sub(aim,eye)),right=unit(cross(f,up)),screenUp=cross(right,f);
    return {T,eye,aim,f,screenUp,join,fov:incoming.fov+(finalFov-incoming.fov)*join};
  }
  window.followFrame=k=>{
    const c=rig(k);camera.reset({chart:0,pair:0,q:c.eye},c.f,c.screenUp);
    camera.coordinateTime=c.T;camera.properTime=c.T;
    settings.fov=c.fov;settings.debug=probe?60:0;
    if(camera.U.some((x,i)=>x!==(i===0?1:0)))throw Error('Camera must sample the lab rest frame');
    view.origin[1]=-44*width/1920*c.join;draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL(probe?'image/png':'image/jpeg',.977).split(',')[1];
  };
  const middle=rig(mid),entry=rig(approach),last=rig(lastFrame);
  const emitted=add(origin,mul(normalAtMid,cfg.params.a));
  const residual=Math.abs(Math.hypot(...sub(middle.eye,emitted))-delay);
  const normalError=Math.hypot(...add(middle.f,normalAtMid));
  const pillar=cfg.objects.find(o=>o.id==='box1');
  const pillarDistance=p=>Math.hypot(...sub(p,pillar.position).map((v,i)=>Math.max(0,Math.abs(v)-pillar.size[i])));
  let approachClearance=Infinity,cameraDrift=0,angleDrift=0;
  for(let k=0;k<=lastFrame;k++){
    const c=rig(k);
    approachClearance=Math.min(approachClearance,pillarDistance(c.eye));
    if(k>=approach){
      cameraDrift=Math.max(cameraDrift,Math.hypot(...sub(c.eye,entry.eye)));
      angleDrift=Math.max(angleDrift,Math.hypot(...sub(c.f,entry.f)));
    }
  }
  const angle=(a,b)=>{const x=A.centerAt(a).F[3].slice(1),y=A.centerAt(b).F[3].slice(1);
    return Math.atan2(Math.hypot(...cross(x,y)),dot(x,y))*180/Math.PI;};
  const heldTurn=angle(entry.T,last.T),totalTurn=angle(incomingTime,last.T);
  if(cameraDrift||angleDrift||normalError>1e-8||residual>1e-7||heldTurn>9||totalTurn>17||approachClearance<.5)
    throw Error('Fixed camera/scene checks failed: '+[cameraDrift,angleDrift,normalError,residual,heldTurn,totalTurn,approachClearance]);
  return {approachClearance,delay,normalError,residual,cameraDrift,angleDrift,heldTurn,totalTurn,slowRate,radius:r,
    settings:cfg.settings,samples:[0,44,96,122,245,270,357,406,475,592].map(k=>[k,rig(k)])};
};

