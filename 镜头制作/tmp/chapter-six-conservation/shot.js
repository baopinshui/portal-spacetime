window.beginLaws=async function(width){
  const {cfg,last,prev}=/* CONFIG */;
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
    transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,
    step:.08,fogDistance:0,exposure:1.5,debug:0,fov:89};
  cancelAnimationFrame(raf);paused=true;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();
  cancelAnimationFrame(raf);paused=true;resize();
  const {add,sub,mul}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v));
  const cap=t=>Math.max(0,Math.min(1,t));
  const ease=(k,a,b)=>{const t=cap((k-a)/(b-a));return t**3*(10+t*(-15+6*t));};
  const area=(k,a,b)=>{const t=cap((k-a)/(b-a));return (b-a)*t**4*(2.5+t*(-3+t))+Math.max(0,k-b);};
  const A=cfg.mouths[0].center,d=sub(last.state.q,A),delta=sub(last.state.q,prev.state.q);
  const az=Math.atan2(d[2],d[0]),radius=Math.hypot(d[0],d[2]),stepTime=last.T-prev.T;
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  function rig(k){
    const whole=1294+k,travel=whole-46*(-Math.expm1(-whole/46)),angle=az+.00213*travel;
    const push=ease(k,8,100),relax=ease(k,270,437);
    const range=radius-2.15-2.04*push+.62*relax;
    const eye=add(add(A,[range*Math.cos(angle),d[1]+1.18-1.18*push+.35*relax,range*Math.sin(angle)]),mul(delta,22*(-Math.expm1(-whole/22))));
    const aim=add(A,[0,.23-.43*push+.21*relax,0]);
    const a=.30-(.30-.022)*(ease(k,107,165)-ease(k,220,290));
    const T=last.T+whole*stepTime-(stepTime-.017)*(area(k,100,138)-area(k,235,285));
    return {eye,aim,T,a};
  }
  window.lawsFrame=k=>{
    const {eye,aim,T,a}=rig(k);
    if(Math.abs(params.a-a)>1e-10)setParameters({R:2,a,h:2*a/Math.PI},false);
    camera.reset({chart:0,pair:0,q:eye},unit(sub(aim,eye)),[0,1,0]);camera.setMode('static');
    camera.coordinateTime=T;camera.properTime=T;
    settings.fov=Math.atan(960/940)*360/Math.PI;
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  let clearance=Infinity;
  for(let k=0;k<2014;k++){
    const {eye}=rig(k);
    for(const o of cfg.objects){
      const v=sub(eye,o.position);
      if(o.type==='sphere')clearance=Math.min(clearance,Math.hypot(...v)-o.size[0]);
      if(o.type==='box'||o.type==='clock')clearance=Math.min(clearance,Math.hypot(...v.map((x,i)=>Math.max(0,Math.abs(x)-o.size[i]))));
    }
  }
  if(clearance<.5||Math.abs(rig(300).a-.3)>1e-9)throw Error('Camera or restoration '+clearance);
  return {clearance,samples:[0,60,107,140,180,220,260,290,451,1200,2013].map(k=>[k,rig(k)]),renderer:getState().render.renderer};
};
