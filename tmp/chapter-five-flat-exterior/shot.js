window.limitFrame=(()=>{
  const radians=Math.PI/180,scale=4.05/3.6,height=1.13/scale+.32;
  const centers=[[-3.36,1.34,height],[.68,-.50,height]];
  const yaw=[-.35,.26+2*Math.PI],distance=15.45*.87;
  const travel=t=>.64*t+1.51*1.8*(-Math.expm1(-t/1.8));
  const az0=-4+2.15*476/60-travel(296/60);
  const ease=(k,a,b)=>{const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));};
  const mix=(a,b,t)=>a+(b-a)*t;
  return k=>{
    const side=ease(k,529,691);
    const az=(az0+travel((151+408+422+2591+k)/60)+43*side)*radians;
    const pitch=(36-10*side)*radians;
    const target=[mix(-.48,-1.25,side),mix(.69,.42,side),mix(1.34,1.22,side)];
    const eye=[target[0]+distance*Math.cos(pitch)*Math.sin(az),
      target[1]-distance*Math.cos(pitch)*Math.cos(az),target[2]+distance*Math.sin(pitch)];
    const phase={
      face:ease(k,273,312)*(1-ease(k,393,424)),
      check:ease(k,329,350)*(1-ease(k,394,413)),
      bend:ease(k,397,458)*(1-ease(k,530,588)),
      grid:ease(k,405,447)*(1-ease(k,530,564)),
      cross:ease(k,446,466)*(1-ease(k,530,550))
    };
    return drawDeskDoors(centers,yaw,eye,target,1,phase).toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
