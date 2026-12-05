window.deskFrame=k=>{
  const time=filmTime(k);
  const {add,sub,mul}=PortalStudioCore;
  const unit=1.13/(Math.max(1,PortalPaperFilm.geometry({R:2,a:1,h:.45}).X/3.6)*2);
  const map=([x,y,z])=>[unit*(x-1.4),1.1-unit*z,.026+unit*(y+3.5)];
  const a=map(railCenter(middleA,time)),b=map(railCenter(middleB,time));
  const midpoint=mul(add(a,b),.5),join=ease(k,deskIn+72,deskIn+260);
  const lerp=(p,q,u)=>add(p,mul(sub(q,p),u));
  const first=lerp(a,midpoint,join),other=lerp(b,midpoint,join);
  // The second mouth loses synchrony first, emerging from exact coincidence.
  const depart=ease(k,apart+9,apart+161);
  const second=add(other,[2.70*depart,.46*depart,.10*depart]);
  const yawA=railYaw+Math.PI,yawB=railYaw+.63*depart;
  const radius=15.45,az=(8+.83*(k-deskIn)/60)*Math.PI/180,el=35*Math.PI/180;
  const focus=[0,1.08,1.26],eye=add(focus,[radius*Math.sin(az)*Math.cos(el),-radius*Math.cos(az)*Math.cos(el),radius*Math.sin(el)]);
  window.coincident=join===1 && depart===0;
  return drawDeskDoors([first,second],[yawA,yawB],eye,focus,0).toDataURL('image/jpeg',.973).split(',')[1];
};
