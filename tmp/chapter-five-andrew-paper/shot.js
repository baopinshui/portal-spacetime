window.paperFrame=(()=>{
  const p={R:2,a:1,h:.45}, geo=PortalPaperFilm.geometry(p);
  const scale=geo.X/3.6,cy=geo.Y+Math.PI*geo.h/2,deskZ=-geo.h-.032;
  const angle=Math.atan2(-1.13,.08),rad=Math.PI/180;
  const C=PortalStudioCore;
  const travel=t=>.64*t+1.51*1.8*(-Math.expm1(-t/1.8));
  const az0=-4+2.15*476/60-travel(296/60);
  const ease=(k,a,b)=>{const u=Math.min(1,Math.max(0,(k-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));};
  function pose(k){
    const az=(az0+travel((151+408+422+1180+k)/60))*rad+angle;
    const radius=15.45*.87*scale;
    const center=[scale*(-.48*Math.cos(angle)-.69*Math.sin(angle)),
      cy+scale*(-.48*Math.sin(angle)+.69*Math.cos(angle)),deskZ+scale*1.34];
    const over=ease(k,230,436)*(1-ease(k,1055,1172));
    const aim=C.mix(center,[0,cy,-.425],over);
    const paperBearing=-Math.PI/2+(k-685)*.22*rad/60;
    const bearing=az+(paperBearing-az)*over;
    const pitch=(36+50.5*over)*rad,dist=radius+(7.34-radius)*over;
    return {target:aim,eye:[aim[0]+dist*Math.cos(pitch)*Math.sin(bearing),
      aim[1]-dist*Math.cos(pitch)*Math.cos(bearing),aim[2]+dist*Math.sin(pitch)],fov:37};
  }
  // A moving mouth with a differentiable onset. Position, velocity and
  // acceleration are derivatives of the same trajectory, in paper units.
  function trajectory(k){
    const duration=1.10,t=(k-686)/60;
    if(t<=0)return [1.32,0,0];
    const u=Math.min(1,t/duration),s=u**3*(10+u*(-15+6*u));
    const sp=30*u*u*(1-u)**2/duration,spp=60*u*(1-u)*(1-2*u)/duration**2;
    const omega=2*Math.PI/3.85,amp=.61,c=2.8,delta=1.08;
    const sn=Math.sin(omega*t),cs=Math.cos(omega*t);
    return [1.32+amp*s*sn,amp*(sp*sn+s*omega*cs)/c,
      delta*amp*(spp*sn+2*sp*omega*cs-s*omega**2*sn)/(c*c)];
  }
  const opts={params:p,local:0,shot:{duration:54}};
  return k=>{
    window.filmCamera=pose(k);window.exitCut=null;window.showPaper=true;
    window.paperState={fold:0,cut:0,arc:0,sweep:0,guide:0,ink:0,softPaper:1,lift:-.065};
    window.portalInk=[...trajectory(k),ease(k,613,624)];
    window.bandKey=ease(k,686,713);
    return PortalPaperRender.frame(1920,1080,opts).toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
