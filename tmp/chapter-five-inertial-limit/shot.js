window.limitFrame=(()=>{
  const rad=Math.PI/180, T=239/60;
  const params={R:2,a:1,h:.45}, g=PortalPaperFilm.geometry(params);
  const scale=Math.max(1,g.X/3.6), cy=g.Y+Math.PI*g.h/2, floor=-g.h-.032;
  const basis=Math.atan2(-1.13,.08), co=Math.cos(basis),si=Math.sin(basis);
  const world=([x,y,z])=>[scale*(co*x-si*y),cy+scale*(si*x+co*y),floor+scale*z];
  const travel=t=>.64*t+1.51*1.8*(-Math.expm1(-t/1.8));
  const az0=-4+2.15*476/60-travel(296/60);
  const smooth=u=>u*u*u*(10+u*(-15+6*u));
  const ease=(k,a,b)=>smooth(Math.max(0,Math.min(1,(k-a)/(b-a))));
  const height=1.13/scale+.32, fixed=[-3.36,1.34,height], omega=.57;
  const canvas=document.createElement('canvas');
  canvas.width=1920;canvas.height=1080;
  const ctx=canvas.getContext('2d',{alpha:false}), opts={params,local:0,shot:{duration:54}};
  const sprites=/* ORIGINAL_MATH */;
  const ready=Promise.all(sprites.map(async sprite=>{
    sprite.image=new Image();sprite.image.src=sprite.src;await sprite.image.decode();
  }));

  function motion(k){
    const t=(k-212)/60, u=Math.min(1,Math.max(0,t/T)), turn=smooth(u);
    // Hermite interpolation gives zero initial speed and the prescribed exit
    // angular speed. The transverse displacement has zero final curvature.
    const phase=2*Math.PI*turn+omega*T*u*u*u*(-4+u*(7-3*u));
    const drift=Math.max(0,t-T)*omega, along=Math.sin(phase)+drift;
    const across=.5*(1-Math.cos(phase))**2;
    return {centers:[fixed,[.08+.85*across+.17*along,-1.25+.96*along,height]],
      yaw:[-.35,.26+2*Math.PI*turn]};
  }
  function camera(k){
    const az=(az0+travel((151+408+422+k)/60))*rad;
    const push=ease(k,163,238), distance=15.45*(1-.13*push);
    const target=[-.48*push,1.1-.41*push,1.27+.07*push];
    return {target,eye:[target[0]+distance*Math.cos(36*rad)*Math.sin(az),
      target[1]-distance*Math.cos(36*rad)*Math.cos(az),target[2]+distance*Math.sin(36*rad)]};
  }
  function deskPlate(cam){
    window.exitCut=null;window.showPaper=false;window.paperCopies=[];
    window.filmCamera={eye:world(cam.eye),target:world(cam.target),fov:37};
    return PortalPaperRender.frame(1920,1080,opts);
  }

  function glyph(i,x,baseline,alpha){
    if(alpha<=0)return;
    const s=sprites[i];ctx.save();ctx.globalAlpha=alpha;
    ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;
    ctx.drawImage(s.image,x,baseline-s.ascent);ctx.restore();
  }
  function callout(k,index,pixel){
    const shown=ease(k,215+index*5,231+index*5);
    if(!shown)return;
    const reveal=ease(k,451,468);
    const cx=index?1570:822, baseline=index?164:235, rhs=index?3:2;
    const w=sprites[0].image.width+8+(1-reveal)*sprites[1].image.width+reveal*sprites[rhs].image.width;
    const x=cx-w/2, rhsX=x+sprites[0].image.width+8;
    const lineY=index?294:275;
    const color=index?'#ff6360':'#ade34a';
    ctx.save();ctx.globalAlpha=shown;ctx.lineCap='round';ctx.lineJoin='round';
    const [px,py]=pixel;
    ctx.beginPath();ctx.moveTo(index?cx:cx-62,lineY);ctx.lineTo(index?1350:876,lineY);ctx.lineTo(px,py);
    ctx.strokeStyle='#243136';ctx.lineWidth=6;ctx.stroke();
    ctx.strokeStyle=color;ctx.lineWidth=3.3;ctx.stroke();
    ctx.beginPath();ctx.arc(px,py,5,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
    const base=baseline+(index?73*(1-reveal):0);
    glyph(0,x,base,shown);glyph(1,rhsX,base,shown*(1-reveal));glyph(rhs,rhsX,base,shown*reveal);
    if(index){
      glyph(4,rhsX,base+53,shown*reveal);
      glyph(5,rhsX,base+100,shown*reveal);
    }
    ctx.restore();
  }

  return async k=>{
    await ready;
    const cam=camera(k), paper=1-ease(k,128,163), gates=ease(k,167,211);
    ctx.globalAlpha=1;
    if(paper>0)ctx.drawImage(foldFrame(422+k),0,0);
    if(paper<1&&gates<1){
      ctx.globalAlpha=1-paper;ctx.drawImage(deskPlate(cam),0,0);ctx.globalAlpha=1;
    }
    if(gates>0){
      const state=motion(k),rig=drawDeskDoors(state.centers,state.yaw,cam.eye,cam.target);
      ctx.globalAlpha=gates;ctx.drawImage(rig.canvas,0,0);ctx.globalAlpha=1;
      callout(k,0,rig.face);
      callout(k,1,rig.rim);
      window.lastAnchors=[rig.face,rig.rim];
    }
    return canvas.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
