const config = /* CONFIG */;
window.beginOrbit = async function(width) {
  cancelAnimationFrame(raf);
  paused = true;
  const cfg = config.scene;
  cfg.settings = {...settings, lightSpeed:1, rayMode:0, rayMix:0, doppler:true, colorShift:true,
    transferEnabled:false, dynamicScale:1, brightnessMin:.25, brightnessMax:4, budget:768,
    step:.08, fogDistance:0, exposure:1.5, debug:0, fov:72};
  const height=width*9/16, W=1920, H=1080;
  const viewport={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  studioExportSize=[width,height];resize();
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const {add,sub,mul,cross}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v));
  const mix=(a,b,s)=>add(a,mul(sub(b,a),s));
  function ease(k,a,b) {
    const u=Math.min(1,Math.max(0,(k-a)/(b-a)));
    return u**3*(10+u*(-15+6*u));
  }
  const A=cfg.mouths[0].center, B=cfg.mouths[1].center, up=[0,1,0];
  const midpoint=mix(A,B,.5), endEye=add(add(B,mul(cfg.mouths[1].basis[2],6.05)),[0,.28,0]);
  const dx=endEye[0]-midpoint[0], dz=endEye[2]-midpoint[2];
  const azimuth=Math.atan2(dx,dz), lastRadius=Math.hypot(dx,dz);
  function rig(k) {
    const orbit=ease(k,330,876), land=ease(k,542,896);
    const a=azimuth-Math.PI*(1-orbit);
    const radius=18.4+(lastRadius-18.4)*orbit+1.8*Math.sin(Math.PI*orbit);
    const eye=[midpoint[0]+radius*Math.sin(a),7.1+(endEye[1]-7.1)*land+4.1*Math.sin(Math.PI*orbit),midpoint[2]+radius*Math.cos(a)];
    const aim=mix(mix(A,midpoint,.14+.52*ease(k,356,604)),add(B,[0,.51,0]),ease(k,497,846));
    const f=unit(sub(aim,eye)), right=unit(cross(f,up));
    return {eye,aim,f,screenUp:cross(right,f),azimuth:a,T:18+k*.035};
  }
  const matte=new Path2D(config.path);
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const desk=new Image();desk.src='../chapter-six-center-speed/delivery/f0557.jpg';await desk.decode();
  const focus=config.focus, home=[960,496];
  function mask(k) {
    const move=ease(k,128,282);
    const scale=(.92+.08*ease(k,0,28))*Math.exp(Math.log(78)*move);
    const tx=home[0]+(960-home[0])*move-scale*focus[0]*move;
    const ty=home[1]+(540-home[1])*move-scale*focus[1]*move;
    return {scale,tx,ty};
  }
  function applyMask(m) { ctx.translate(m.tx,m.ty);ctx.scale(m.scale,m.scale); }
  function nativeFrame(k){
    const c=rig(k);
    camera.reset({chart:0,pair:0,q:c.eye},c.f,c.screenUp);
    camera.coordinateTime=c.T;camera.properTime=c.T;settings.fov=72+17*ease(k,635,825);
    draw(viewport,true);
  }
  window.orbitFrame=k=>{
    ctx.setTransform(width/W,0,0,width/W,0,0);
    if(k>=282) {
      nativeFrame(k);ctx.drawImage(canvas,0,0,W,H);
    } else {
      ctx.drawImage(desk,0,0,W,H);
      const entry=ease(k,0,28), reveal=ease(k,60,116), m=mask(k);
      ctx.fillStyle='rgba(12,17,24,'+(.23*entry)+')';ctx.fillRect(0,0,W,H);
      ctx.save();applyMask(m);ctx.globalAlpha=entry;
      ctx.strokeStyle='#182029';ctx.lineJoin='round';ctx.lineCap='round';
      ctx.lineWidth=438*12/305/Math.sqrt(m.scale);ctx.stroke(matte);
      ctx.fillStyle='#fff';ctx.fill(matte);ctx.restore();
      if (reveal>0){
        nativeFrame(k);
        ctx.save();applyMask(m);ctx.clip(matte);
        ctx.setTransform(width/W,0,0,width/W,0,0);
        ctx.globalAlpha=reveal;ctx.drawImage(canvas,0,0,W,H);ctx.restore();
      }
    }
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  const m=mask(281);
  for(let y=0;y<=H;y+=H/12)for(let x=0;x<=W;x+=W/16)
    if(!ctx.isPointInPath(matte,(x-m.tx)/m.scale,(y-m.ty)/m.scale))throw Error('Incomplete final aperture');
  const poses=Array.from({length:938},(_,k)=>rig(k));
  let minClearance=Infinity;
  for(const {eye} of poses)for(const obj of cfg.objects){
    const delta=sub(eye,obj.position);
    if(obj.type==='box'||obj.type==='clock'){
      const d=delta.map((x,i)=>Math.max(0,Math.abs(x)-obj.size[i]));
      minClearance=Math.min(minClearance,Math.hypot(...d));
    }else if(obj.type==='sphere')minClearance=Math.min(minClearance,Math.hypot(...delta)-obj.size[0]);
  }
  if(minClearance<.55||Math.abs(poses[937].azimuth-poses[0].azimuth-Math.PI)>1e-8)
    throw Error('Airborne route clearance '+minClearance);
  return {minClearance,focus,aperture:m,params:cfg.params,mouths:cfg.mouths,
    poses:[0,330,475,605,755,896,937].map(k=>[k,poses[k]]),renderer:getState().render.renderer};
};
