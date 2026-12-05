window.startSweep=async function(source){
 const previous=openPreviousShot(source), C=PortalStudioCore,{add,sub,mul,dot}=C;
 const start=previous.pose(639),p0=start.p,eye0=p0.state.q;
 const up=[0,1,0],ground=-3.5,last=421,rad=Math.PI/180;
 const clamp=t=>Math.max(0,Math.min(1,t));
 const ease=(k,a,b)=>{const u=clamp((k-a)/(b-a));return u**3*(10+u*(-15+6*u));};
 const f0=p0.E[2].slice(1),yaw0=Math.atan2(f0[0],f0[2]),pit0=Math.asin(f0[1]);
 const peakYaw=151*rad,peakPitch=-89.2*rad,endpoint=[-.9,1.5,13.40],landTarget=[-.2,-.32,.50];
 const mouths=[[-4.0,-.46,2.7],[4.2,.15,-2.45]];
 const orbitCenter=mul(add(mouths[0],mouths[1]),.5),fromEye=sub(orbitCenter,endpoint);
 const oldRadius=Math.hypot(...fromEye),orbitRadius=2.5*oldRadius,orbitPitch=-30*rad;
 const frontYaw=Math.atan2(fromEye[0],fromEye[2]);
 // Integral of a quintic change from zero to unit speed.
 function rampDistance(t,span){
  if(t<=0)return 0;
  if(t>=span)return t-span/2;
  const u=t/span;return span*u**4*(2.5-3*u+u*u);
 }
 const entryStep=9/44, carryStep=6.4/60, transitionStart=24;
 // The outgoing steady motion reaches the original 9-degree bearing nine
 // frames after the cut. Centre the speed blend at the two tangents' crossing.
 const tangentCross=(9+5*entryStep-63*carryStep)/(entryStep-carryStep);
 const blendFrames=2*(tangentCross-transitionStart);
 const closeHeight=7.25,heights=[closeHeight,closeHeight*20,closeHeight*20*5.5,closeHeight*20*5.5*1.8];
 const peakH=heights[3],right=[Math.cos(peakYaw),-Math.sin(peakYaw)],top=[Math.sin(peakYaw),Math.cos(peakYaw)];
 const panStart=232,panEnd=267,panCut=(panStart+panEnd)/2;
 const viewportWidth=2*peakH*Math.tan(start.fov*rad/2),panTravel=2.9*viewportWidth;
 const near=[previous.poleAim[0]-1.12,previous.poleAim[2]+.19],dest=[landTarget[0],landTarget[2]];
 // Only the last wide cut recentres slightly to make room for the ground lettering.
 const high=[near[0]-.061*peakH*right[0]+.021*peakH*top[0],near[1]-.061*peakH*right[1]+.021*peakH*top[1]];
 const textWidth=peakH*.95,plane=[...high,textWidth,textWidth/2];
 const image=new Image();image.src=window.airTypeURL;await image.decode();
 const tex=gl.createTexture();gl.activeTexture(gl.TEXTURE0+19);gl.bindTexture(gl.TEXTURE_2D,tex);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,image);
 gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
 for(const flag of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,flag,gl.CLAMP_TO_EDGE);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.activeTexture(gl.TEXTURE0);
 const floor=source.scene.objects.find(o=>o.id==='ground');
 const cloudCutAxis=.5*((high[0]+dest[0])*right[0]+(high[1]+dest[1])*right[1]+panTravel);
 let atmosphere=[0,0,0,0],cloudMatch=0;
 window.airBind=program=>{
  const loc=gl.getUniformLocation(program,'uAir');if(loc===null)return;
  gl.uniform4fv(loc,atmosphere);gl.uniform2fv(gl.getUniformLocation(program,'uAirFloor'),[floor.position[1],floor.size[0]]);gl.uniform4fv(gl.getUniformLocation(program,'uTypeAxes'),[...right,...top]);
  gl.uniform2f(gl.getUniformLocation(program,'uPanCloud'),cloudCutAxis,cloudMatch);
  gl.uniform4fv(gl.getUniformLocation(program,'uTypePlane'),plane);
  gl.activeTexture(gl.TEXTURE0+19);gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.uniform1i(gl.getUniformLocation(program,'uAirType'),19);gl.activeTexture(gl.TEXTURE0);
 };
 const beats=[0,44,90,134,278,322,367];
 const tier=[0,1,2,3,2,1,0];
 function sample(k){
  if(k<0)return {p:p0,fov:start.fov,air:[0,0,0,0],fx:[0,0,0,0]};
  let j=0;while(j+1<beats.length&&k>=beats[j+1])j++;
  const dt=k-beats[j],level=tier[j],returning=j>3;
  const tail=Math.exp(-dt/8.3),flash=(1-ease(dt,1,18)),direction=returning?-1:1;
  const slide=ease(k,panStart,panEnd),arrival=k>=panCut,land=ease(k,367,400);
  const nativeRight=arrival?-1:1;
  const rScale=returning?(.025*tail-.010*Math.exp(-((dt-16)**2)/49)):.055*tail;
  let height=heights[level]/(1+rScale);
  const focus=returning?dest.slice():near.slice();
  if(j===2){for(let i=0;i<2;i++)focus[i]+=.10*(high[i]-near[i]);}
  if(j===3){
   // The second scene has reversed screen handedness. Reverse the world-space
   // translation there so the image keeps travelling left across the splice.
   const offset=panTravel*(arrival?1-slide:slide);
   for(let i=0;i<2;i++)focus[i]=high[i]+(dest[i]-high[i])*slide+right[i]*offset;
  }
  let yaw=j===0?yaw0:peakYaw,pitch=peakPitch;
  if(j===0)pitch=(-87.0+4.6*tail)*rad;
  if(j===6){
   const arc=entryStep*rampDistance(dt,10)+(carryStep-entryStep)*rampDistance(dt-transitionStart,blendFrames);
   yaw=frontYaw+(-4.5+arc)*rad;pitch=orbitPitch;
  }
  const kick=j===0?1.40:j===6?.65:.14;
  const roll=direction*kick*rad*tail*Math.cos(dt*.26);
  if(j!==6)yaw+= (j===0?3.8:.18)*rad*tail;
  const jitterX=(j===0?.012:.0020)*height*tail*Math.sin(.25*dt+.35);
  const jitterZ=(j===0?.016:.0018)*height*tail*Math.cos(.24*dt);
  focus[0]+=jitterX*Math.cos(yaw)+jitterZ*Math.sin(yaw);
  focus[1]+=-jitterX*Math.sin(yaw)+jitterZ*Math.cos(yaw);
  let eye;
  if(j===6){
   const horizontal=orbitRadius*Math.cos(orbitPitch);
   eye=sub(orbitCenter,[horizontal*Math.sin(yaw),orbitRadius*Math.sin(orbitPitch),horizontal*Math.cos(yaw)]);
  }else{
   const distance=height/Math.tan(-pitch);
   eye=[focus[0]-Math.sin(yaw)*distance,ground+height,focus[1]-Math.cos(yaw)*distance];
  }
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const r0=[nativeRight*cy,0,-nativeRight*sy],u0=[-sy*sp,cp,-cy*sp],f=[sy*cp,sp,cy*cp];
  const appliedRoll=roll*(1-land),cr=Math.cos(appliedRoll),sr=Math.sin(appliedRoll);
  const r=add(mul(r0,cr),mul(u0,sr)),u=add(mul(u0,cr),mul(r0,-sr));
  const p={...p0,state:{chart:0,pair:0,q:eye},mode:'static',U:[1,0,0,0],E:[r,u,f].map(v=>[0,...v]),
   properTime:p0.properTime+(k+1)/60,coordinateTime:p0.coordinateTime+(k+1)/60};
  const focusInk=ease(k,134,143)*(1-ease(k,241,249));
  const fog=level>0?.90:0;
  return {p,fov:start.fov+(69-start.fov)*land,air:[fog,arrival?1:0,focusInk,(k+1)/60],
   fx:[flash*(j===0?.65:1),direction*flash*(j===0?.70:1),0,returning?1:0]};
 }
 const film=makeSwitchFinish(canvas);
 const emptyScene=structuredClone(source.scene);
 emptyScene.mouths=emptyScene.mouths.slice(0,2);
 emptyScene.mouths.forEach((mouth,i)=>{mouth.center=mouths[i];});
 emptyScene.objects=emptyScene.objects.filter(o=>o.id==='ground');
 let atDestination=false;
 function setDestination(on){
  if(atDestination===on)return;
  atDestination=on;setScene(on?emptyScene:source.scene);
  Object.assign(settings,{debug:0,rayMix:1,rayMode:1,budget:512});
  if(on){
   if(geometry.mouths.length!==2||bodySegments.length!==7||bodySegments.filter(o=>o.id==='ground').length!==1)throw Error('Unexpected arrival scenery');
   for(const id of ['marker0','marker1']){
    const parts=bodySegments.filter(o=>o.id===id);
    if(parts.filter(o=>o.type==='portalLabel').length!==1||parts.filter(o=>o.type==='sphere').length!==2)throw Error('Missing '+id);
   }
  }
 }
 function drawAt(k){
  setDestination(k>=panCut);if(k<panCut)previous.setup(640+k);else window.sweepSetup=null;
  const {p,fov,air,fx}=sample(k);
  atmosphere=air;cloudMatch=k<panCut?0:1-ease(k,253,265);C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
  return fx;
 }
 let shutter;
 window.sweepFrame=k=>{
  if(k>panStart&&k<panEnd){
   const span=.94;
   const width=1920*panTravel/viewportWidth*(ease(k+span/2,panStart,panEnd)-ease(k-span/2,panStart,panEnd));
   if(width>2){
    if(!shutter)shutter=makePanShutter(canvas);
    return shutter(k,span,Math.max(3,Math.ceil(width/5)),drawAt);
   }
  }
  return film(drawAt(k));
 };
 const handed=p=>{const [r,u,f]=p.E.map(e=>e.slice(1));return dot([r[1]*u[2]-r[2]*u[1],r[2]*u[0]-r[0]*u[2],r[0]*u[1]-r[1]*u[0]],f);};
 const samples=[-1,0,43,44,89,90,133,134,180,240,270,277,278,321,322,366,367,385,414,last].map(k=>{const {p,fov,air}=sample(k);
  return {k,eye:p.state.q,fov,parity:handed(p),air};});
 const orbit=Array.from({length:55},(_,i)=>{const {p}=sample(367+i);return {eye:p.state.q,forward:p.E[2].slice(1)};});
 const landing=sample(last);camera.reset(landing.p.state,landing.p.E[2].slice(1),up);
 const defaultE=C.snapshot(camera).E;
 if(Math.max(...defaultE.flat().map((v,i)=>Math.abs(v-landing.p.E.flat()[i])))>1.e-8||
  Math.abs(handed(p0)-1)>1.e-8||Math.abs(handed(landing.p)+1)>1.e-8)throw Error('Camera parity or landing frame');
 return {samples,orbit:{center:orbitCenter,oldRadius,frames:orbit},landing:{scene:emptyScene,camera:landing.p,fov:landing.fov,orbitStep:carryStep*rad},plane};
};
