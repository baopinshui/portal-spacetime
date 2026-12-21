(async()=>{
  const m=new Image();
  m.src='data:image/png;base64,INK_DATA';
  await m.decode();
  window.metricInk=m;
  const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  const geo=PortalPaperFilm.geometry(options.params);
  const scl=Math.max(1,geo.X/3.6),alpha=Math.atan2(-1.13,.08);
  const {cos,sin}=Math;
  const basis=([x,y,z])=>[x*cos(alpha)-y*sin(alpha),x*sin(alpha)+y*cos(alpha),z];
  const world=vec=>{const [x,y,z]=basis(vec);return [scl*x,geo.Y+Math.PI*geo.h/2+scl*y,-geo.h-.032+scl*z]};
  const fov=40, dist=540/Math.tan(fov*Math.PI/360)/138;
  const sheet={x:.65,y:1,w:1288/138,h:936/138,angle:0};
  const ease=x=>x*x*x*(10+x*(-15+6*x));
  // 0 is the locked overhead shot. 1 is the normal dark desk at eye level.
  window.metricDesk=(t=0,width=1920)=>{
    window.showPaper=false;window.blockScale=0;window.blockState=[];
    window.diagramSheet=sheet;
    const v=ease(t),phi=1.345*v,psi=-.26*v;
    const r=dist+4.9*v;
    const center=[sheet.x-.48*v,sheet.y+1.02*v,.055+1.44*v];
    const up=[-sin(psi)*cos(phi),cos(psi)*cos(phi),sin(phi)];
    const outward=[sin(psi)*sin(phi),-cos(psi)*sin(phi),cos(phi)];
    const eye=center.map((c,i)=>c+r*outward[i]);
    window.filmCamera={eye:world(eye),target:world(center),up:basis(up),fov:fov+9*v};
    return PortalPaperRender.frame(width,width*9/16,options);
  };
})().catch(e=>{window.deskFailure=String(e);});