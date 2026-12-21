function referenceStory(k,centerOnly=false){
  const {layout:prior,view:incoming}=flipStory(1333);
  const {add,sub,mul,dot,unit}=PortalStudioCore;
  const clamp=x=>Math.max(0,Math.min(1,x));
  const ease=(a,b)=>{const t=clamp((k-a)/(b-a));return t*t*t*(10+t*(-15+6*t));};
  // Ease into and out of the orbit while preserving a steady sweep between them.
  const ramp=60,span=610,s=Math.max(0,Math.min(k,span));
  const integral=x=>x*x*x*(1-.5*x);
  const distance=s<ramp?ramp*integral(s/ramp):s>span-ramp?
    span-ramp-ramp*integral((span-s)/ramp):s-.5*ramp;
  const pivot=prior.gates[0].c,offset=sub(incoming.eye,pivot);
  const horizontal=Math.hypot(offset[0],offset[1]),rad=Math.PI/180;
  const azimuth=Math.atan2(offset[0],-offset[1])+29*rad*distance/(span-ramp);
  const elevation=Math.atan2(offset[2],horizontal)+10.8*rad*ease(0,227);
  const length=Math.hypot(...offset)*(1+.105*ease(0,226));
  const eye=add(pivot,mul([Math.cos(elevation)*Math.sin(azimuth),-Math.cos(elevation)*Math.cos(azimuth),Math.sin(elevation)],length));
  const target=add(incoming.target,[-.13*ease(0,225)-.50*ease(453,611),0,.055*ease(0,225)]);
  const view={eye,target,fov:incoming.fov};
  const pulse=(a,b)=>ease(a,a+15)*(1-ease(b-17,b));
  const highlight=[pulse(229,300),pulse(299,374),pulse(373,448)];
  const remove=ease(550,604);
  const layout={...prior,view,highlight,dialCount:(centerOnly||remove===1)?1:3};
  const f=unit(sub(target,eye)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  function project(p){
    const q=sub(p,eye),d=540/Math.tan(view.fov*Math.PI/360)/dot(q,f);
    return [960+d*dot(q,right),540-d*dot(q,up)];
  }
  return {view,layout,meta:{eye,target,highlight,remove,labelAlpha:1-ease(12,75),
    times:layout.times,clocks:layout.radii.map(r=>project(add(pivot,mul(layout.gates[0].u,r))))}};
}
