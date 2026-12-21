window.startZoom=function(source){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{unit,mix}=C;
 setScene(source.scene);settings.debug=0;settings.rayMix=1;settings.rayMode=1;
 const start=source.camera,g=start.U[0],velocity=start.U.slice(1).map(x=>x/g);
 const home=unit(PortalMotion.boost(start.E[2],velocity.map(x=>-x)).slice(1));
 const step=g*source.lap,fps=60;
 const axes=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
 const smooth=x=>x*x*x*(10+x*(-15+6*x));
 const ramp=(k,a,b)=>smooth(Math.max(0,Math.min(1,(k-a)/(b-a))));

 // The integral of a quintic speed ramp. Blending signed speeds lets the lens
 // reverse continuously, including its acceleration at the tightest framing.
 function speedIntegral(k,a,b){
  if(k<=a)return 0;
  if(k>=b)return k-(a+b)/2;
  const t=(k-a)/(b-a);
  return (b-a)*t**4*(2.5+t*(-3+t));
 }
 function zoomTravel(k){
  const turn=speedIntegral(k,151,276);
  return [speedIntegral(k,-1,52)-turn,turn-speedIntegral(k,295,413.2)];
 }
 const [maxIn,maxOut]=zoomTravel(582),outAtCut=zoomTravel(355)[1];
 const pullSpeed=Math.log(Math.tan(104*Math.PI/360))/(maxOut-outAtCut);
 const pushSpeed=pullSpeed*outAtCut/maxIn;
 function lens(k){
  const [inward,outward]=zoomTravel(k);
  return 360/Math.PI*Math.atan(Math.exp(outward*pullSpeed-inward*pushSpeed));
 }
 // The control points are all inside the aperture. Only the lateral and
 // vertical position in the comoving frame change during this reframing.
 const begin=start.state.q.slice(0,2),high=[-.84,1.80],rest=[-.975,.32];
 function transverse(k){
  const u=ramp(k,-1,198),v=1-u,returning=ramp(k,206,380);
  const q=begin.map((x,i)=>v**3*x+3*v*v*u*[-1.40,.95][i]+3*v*u*u*[-1.23,1.57][i]+u**3*high[i]);
  return mix(q,rest,returning);
 }
 function sample(k){
  const tau=(k+1)/fps,xy=transverse(k),entry=[...xy,start.state.q[2]];
  if(Math.hypot(...xy)>=geometry.R)throw Error('camera outside aperture '+k);
  const travelled=geometry.advance4({...start.state,q:entry},start.coordinateTime,start.U,tau,axes);
  if(!travelled.ok)throw Error('worldline '+k+' '+travelled.reason);
  const transport=f=>[0,1,2,3].map(j=>f.reduce((s,x,i)=>s+x*travelled.vectors[i][j],0));
  function face(j){return unit([-xy[0]-.04,-xy[1],source.gap+j*step-.42]);}
  let sight=mix(home,face(1),ramp(k,-1,104));
  sight=mix(sight,face(2),ramp(k,95,156));
  sight=mix(sight,face(3),ramp(k,144,209));
  sight=mix(sight,home,ramp(k,222,366));
  // Track the floor in the developed frame even while the camera is in the
  // throat. Sampling the next exterior view here avoids a turn at the splice.
  const trackedFrame=k-speedIntegral(k,509,581);
  const z=start.state.q[2]+start.U[3]*(trackedFrame+1)/fps-2*source.lap;
  const toward=(x,s)=>unit([x-xy[0],-3.10-xy[1],(s-z)/g]);
  const arrowCenter=unit(mix(mix(toward(5.65,.15),toward(.15,5.65),.52),toward(.2,.2),.31));
  const ground=unit(mix(arrowCenter,unit([.42,-.65,.63]),.20*ramp(k,432,565)));
  sight=unit(mix(sight,ground,ramp(k,324,457)));
  camera.reset({chart:0,pair:0,q:entry},sight,[0,1,0]);const p=C.snapshot(camera);
  p.U=travelled.k;p.state=travelled.state;p.E=p.E.map(e=>transport(PortalMotion.boost(e,velocity)));
  p.coordinateTime=travelled.time;p.properTime=start.properTime+tau;p.mode='free';
  return {p,fov:lens(k),xy,sight};
 }
 const film=document.createElement('canvas');film.width=1920;film.height=1080;
 const ctx=film.getContext('2d');
 window.zoomFrame=k=>{
  const {p,fov,sight}=sample(k);window.currentHandoff={scene:source.scene,camera:p,fov,sight,lap:source.lap,gap:source.gap};C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);ctx.drawImage(canvas,0,0);
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 const samples=[];
 for(let k=-1;k<582;k++){
  const {p,fov,xy,sight}=sample(k);
  if(Math.abs(p.coordinateTime-start.coordinateTime-g*(k+1)/fps)>2e-6)throw Error('world time '+k);
  samples.push({k,fov,xy,sight,chart:p.state.chart});
 }
 if(Math.abs(lens(-1)-source.fov)>1e-8||Math.abs(lens(355)-90)>1e-8||Math.abs(lens(581)-104)>1e-8)throw Error('lens endpoints');
 return {samples};
};
