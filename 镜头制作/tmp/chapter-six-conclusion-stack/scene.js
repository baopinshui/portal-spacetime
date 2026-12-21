window.beginRecap=async function(width){
  const {cfg,last,prev}=/* CONFIG */;
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
    transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,
    step:.08,fogDistance:0,exposure:1.5,debug:0,fov:89};
  cancelAnimationFrame(raf);paused=true;const height=width*9/16;
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();
  cancelAnimationFrame(raf);paused=true;resize();
  const {add,sub,mul,dot}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v));
  const mix=(a,b,u)=>add(a,mul(sub(b,a),u));
  const ease=(v,a,b)=>{const t=Math.max(0,Math.min(1,(v-a)/(b-a)));return t**3*(10+t*(-15+6*t));};
  const up=[0,1,0],A=cfg.mouths[0].center,oldEye=last.state.q,delta=sub(oldEye,prev.state.q);
  const oldRest=last.E.map(e=>sub(e.slice(1),mul(last.U.slice(1),e[0]/(1+last.U[0]))));
  const beta=mul(last.U.slice(1),1/last.U[0]);
  const d=sub(oldEye,A),r=Math.hypot(d[0],d[2]),az=Math.atan2(d[2],d[0]);
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const hold=new Image();hold.src='../chapter-six-b-fork/delivery/f1258.jpg';await hold.decode();
  function pose(k){
    const decay=22*(-Math.expm1(-k/22)),travel=k-46*(-Math.expm1(-k/46));
    const angle=az+.00213*travel;
    const range=r-2.15*ease(k,51,354);
    const eye=add(add(A,[range*Math.cos(angle),d[1]+1.18*ease(k,30,255),range*Math.sin(angle)]),mul(delta,decay));
    const aim=add(A,[0,.23*ease(k,25,155),0]);
    return {eye,aim};
  }
  window.recapFrame=k=>{
    const split=ease(k,0,84), lw=Math.round(width*.5*(1-split));
    const {eye,aim}=pose(k),restore=ease(k,0,72);
    const f=unit(mix(oldRest[2],unit(sub(aim,eye)),restore));
    camera.reset({chart:0,pair:0,q:eye},f,unit(mix(oldRest[1],up,restore)));
    const v=mul(beta,1-restore),speed=Math.hypot(...v);
    camera.mode=speed>1e-12?'free':'static';
    if(speed>1e-12)camera._boost(camera.E.map(e=>dot(e.slice(1),v)/speed),Math.atanh(speed));
    camera.coordinateTime=last.T+(last.T-prev.T)*k;camera.properTime=camera.coordinateTime;
    settings.fov=Math.atan(960/(635+305*split))*360/Math.PI;
    draw({rect:[lw,0,width-lw,height],size:[width,height],origin:[lw/2,0]},true);
    if(lw>0)ctx.drawImage(hold,960-lw*1920/width,0,lw*1920/width,1080,0,0,lw,height);
    ctx.drawImage(canvas,lw,0,width-lw,height,lw,0,width-lw,height);
    if(lw>0){ctx.fillStyle='#f5f5f0';ctx.fillRect(lw-2*width/1920,0,4*width/1920,height);}
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  let clearance=Infinity;
  for(let k=0;k<1294;k++){
    const {eye}=pose(k);
    for(const o of cfg.objects){
      const d=sub(eye,o.position);
      if(o.type==='sphere')clearance=Math.min(clearance,Math.hypot(...d)-o.size[0]);
      if(o.type==='box'||o.type==='clock')clearance=Math.min(clearance,Math.hypot(...d.map((x,i)=>Math.max(0,Math.abs(x)-o.size[i]))));
    }
  }
  if(clearance<.6)throw Error('Orbit obstruction '+clearance);
  return {clearance,renderer:getState().render.renderer};
};
