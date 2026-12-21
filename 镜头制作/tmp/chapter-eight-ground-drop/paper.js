window.renderPaper=function(f) {
  const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  const geo=PortalPaperFilm.geometry(options.params);
  const scale=Math.max(1,geo.X/3.6),theta=Math.atan2(-1.13,.08),cs=Math.cos(theta),sn=Math.sin(theta);
  const basis=([x,y,z])=>[x*cs-y*sn,x*sn+y*cs,z];
  const world=vec=>{const [x,y,z]=basis(vec);return [scale*x,geo.Y+Math.PI*geo.h/2+scale*y,-geo.h-.032+z*scale]};
  const fov=40, focal=540/Math.tan(fov*Math.PI/360), zoom=138;
  const sheet={x:.65,y:1,w:848/zoom,h:936/zoom,angle:0};
  window.diagramSheet=sheet;
  window.showPaper=false;window.blockScale=0;window.blockState=[];
  const u=Math.max(0,1-f/222), blend=x=>x*x*x*(10+x*(-15+x*6)),a=blend(u),arc=u**3*(6-8*u+3*u*u);
  const {sin,cos}=Math;
  const phi=.97*a,psi=-.43*arc,r=focal/zoom+3.1*a;
  const target=[sheet.x-.34*a,sheet.y+.34*a,.055];
  const right=[cos(psi),sin(psi),0],up=[-sin(psi)*cos(phi),cos(psi)*cos(phi),sin(phi)];
  const outward=[sin(psi)*sin(phi),-cos(psi)*sin(phi),cos(phi)];
  const eye=target.map((x,i)=>x+r*outward[i]);
  window.filmCamera={eye:world(eye),target:world(target),up:basis(up),fov};
  const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
  function proj(x,y){
    const d=[sheet.x+x/zoom,sheet.y-y/zoom,.055].map((x,i)=>x-eye[i]);
    const k=-focal/dot(outward,d);
    return [960+k*dot(right,d),540-k*dot(up,d)];
  }
  const surface=PortalPaperRender.frame(1920,1080,options);
  return {uv:[proj(-424,-468),proj(424,-468),proj(424,468),proj(-424,468)],
    img:surface.toDataURL('image/png').split(',')[1]};
};

