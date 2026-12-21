window.startZoom=function(source){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{unit,mix}=C;
 setScene(source.scene);settings.debug=0;settings.rayMix=1;settings.rayMode=1;
 const start=source.camera,g=start.U[0],step=g*source.lap;
 const reach=(k,a,b)=>Math.max(0,Math.min(1,(k-a)/(b-a)));
 const smooth=x=>x*x*x*(10+x*(-15+6*x)),ramp=(k,a,b)=>smooth(reach(k,a,b));
 const film=document.createElement('canvas');film.width=1920;film.height=1080;
 const ctx=film.getContext('2d'),v=start.U.slice(1).map(x=>x/g);
 const home=unit(PortalMotion.boost(start.E[2],v.map(x=>-x)).slice(1));
 const move=.50,groundFrame=356,rewind=273;
 // Interpolate optical magnification in focal-length space. The zoom slows
 // slightly at each face so both ends of its numeral strip can be read.
 const zoomKeys=[[-1,90],[74,16.0],[115,13.1],[154,8.7],[190,7.1],[230,5.35],[273,4.45]];
 function lens(k){
  if(k<=rewind){
   let i=1;while(i<zoomKeys.length-1&&k>zoomKeys[i][0])i++;
   const [a,fa]=zoomKeys[i-1],[b,fb]=zoomKeys[i],x=reach(k,a,b),t=.65*x+.35*smooth(x);
   const angle=2*Math.atan(Math.tan(fa*Math.PI/360)**(1-t)*Math.tan(fb*Math.PI/360)**t);
   return angle*180/Math.PI;
  }
  const t=ramp(k,rewind,groundFrame-1);
  return 2*Math.atan(Math.tan(4.45*Math.PI/360)**(1-t)*Math.tan(90*Math.PI/360)**t)*180/Math.PI+14*ramp(k,groundFrame,416);
 }
 const axes=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
 function sample(k){
  const tau=(k+1)/60,release=ramp(k,rewind,groundFrame-1);
  const side=move*ramp(k,-1,99)*(1-.49*release)-.38*ramp(k,142,215)*(1-release);
  const entry=start.state.q.slice();entry[0]-=side;entry[1]+=(1.18*ramp(k,2,127)+.30*ramp(k,143,218))*(1-ramp(k,rewind,groundFrame-1));
  if(Math.hypot(entry[0],entry[1])>=geometry.R)throw Error("Outside aperture at frame "+k);
  const travelled=geometry.advance4({...start.state,q:entry},start.coordinateTime,start.U,tau,axes);
  if(!travelled.ok)throw Error('camera worldline '+k+' '+travelled.reason);
  const transport=f=>[0,1,2,3].map(j=>f.reduce((s,x,i)=>s+x*travelled.vectors[i][j],0));
  // On a comoving simultaneous slice each successive image is gamma*L further.
  // The scene shader follows its ray through each actual gluing, including reflections.
  function face(j){const distance=source.gap+j*step;return unit([-entry[0]-.04,-entry[1],distance-.42]);}
  let sight=mix(home,face(1),ramp(k,-1,68));
  sight=mix(sight,face(2),ramp(k,102,152));
  sight=mix(sight,face(3),ramp(k,176,228));
  sight=mix(sight,home,ramp(k,rewind,groundFrame-1));
  if(k>=groundFrame){
   const groundY=-3.10,eye=travelled.state.q;
   const toward=(x,z)=>unit([x-eye[0],groundY-eye[1],(z-eye[2])/g]);
   const center=unit(mix(mix(toward(5.65,.15),toward(.15,5.65),.52),toward(.2,.2),.31));
   sight=mix(home,unit(mix(center,unit([.42,-.65,.63]),.25*ramp(k,435,561))),ramp(k,groundFrame,415));
  }
  camera.reset({chart:0,pair:0,q:entry},unit(sight),[0,1,0]);const p=C.snapshot(camera);
  p.U=travelled.k;p.E=p.E.map(e=>transport(PortalMotion.boost(e,v)));p.state=travelled.state;
  p.coordinateTime=travelled.time;p.properTime=start.properTime+tau;p.mode='free';
  return {p,fov:lens(k),side,sight};
 }
 window.zoomFrame=k=>{
  const {p,fov}=sample(k);C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);ctx.drawImage(canvas,0,0);
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 const samples=[];
 for(const k of [-1,25,74,110,155,187,232,260,310,355,400,445,500,581]){
  const {p,fov,side,sight}=sample(k);samples.push({k,fov,side,sight,eye:p.state,t:p.coordinateTime,proper:p.properTime});
 }
 let prev=source.fov;
 for(let k=0;k<582;k++){
  const {p,fov}=sample(k);
  if(Math.abs(p.coordinateTime-start.coordinateTime-g*(k+1)/60)>2e-6)throw Error('world time at '+k);
  if(k<=rewind&&fov>prev+1e-7||k>rewind&&k<356&&fov<prev-1e-7)throw Error('lens at '+k);
  prev=fov;
 }
 if(Math.abs(lens(355)-90)>1e-7||Math.abs(lens(356)-90)>1e-7)throw Error('subtitle boundary lens');
 return {step,samples};
};
