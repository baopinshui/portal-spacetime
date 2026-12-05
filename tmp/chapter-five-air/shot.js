window.startSweep=async function(source){
 const previous=openPreviousShot(source), C=PortalStudioCore,{add,sub,mul,dot}=C;
 const start=previous.pose(639),p0=start.p,eye0=p0.state.q;
 const up=[0,1,0],ground=-3.5,last=421,rad=Math.PI/180;
 const clamp=t=>Math.max(0,Math.min(1,t));
 const ease=(k,a,b)=>{const u=clamp((k-a)/(b-a));return u**3*(10+u*(-15+6*u));};
 const f0=p0.E[2].slice(1),yaw0=Math.atan2(f0[0],f0[2]),pit0=Math.asin(f0[1]);
 const peakYaw=164*rad,peakPitch=-88*rad,endpoint=[-5.7,1.15,9.35],landTarget=[-8.9,.40,0.];
 const endVector=sub(landTarget,endpoint),endYaw=2*Math.PI+Math.atan2(endVector[0],endVector[2]);
 const endPitch=Math.atan2(endVector[1],Math.hypot(endVector[0],endVector[2]));
 const peakH=113,high=[33,ground+peakH,24],overLanding=[6.5,high[1],13.5];
 const right=[Math.cos(peakYaw),-Math.sin(peakYaw)],top=[Math.sin(peakYaw),Math.cos(peakYaw)];
 const textWidth=110,textHeight=textWidth/2;
 const plane=[high[0]+top[0]*peakH/Math.tan(-peakPitch),high[2]+top[1]*peakH/Math.tan(-peakPitch),textWidth,textHeight];
 const image=new Image();image.src=window.airTypeURL;await image.decode();
 const tex=gl.createTexture();gl.activeTexture(gl.TEXTURE0+19);gl.bindTexture(gl.TEXTURE_2D,tex);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,image);
 gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
 for(const flag of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,flag,gl.CLAMP_TO_EDGE);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.activeTexture(gl.TEXTURE0);
 let atmosphere=[0,0,0,0];
 window.airBind=program=>{
  const loc=gl.getUniformLocation(program,'uAir');if(loc===null)return;
  gl.uniform4fv(loc,atmosphere);gl.uniform4fv(gl.getUniformLocation(program,'uTypeAxes'),[...right,...top]);
  gl.uniform4fv(gl.getUniformLocation(program,'uTypePlane'),plane);
  gl.activeTexture(gl.TEXTURE0+19);gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.uniform1i(gl.getUniformLocation(program,'uAirType'),19);gl.activeTexture(gl.TEXTURE0);
 };
 function sample(k){
  if(k<0)return {p:p0,fov:start.fov,air:[0,0,0,0]};
  const a=ease(k,-1,40),b=ease(k,46,77),c=ease(k,84,119);
  const slide=ease(k,215,293),drift=ease(k,109,281);
  const e=ease(k,288,321),g=ease(k,329,361),h=ease(k,368,418);
  const hs=[eye0[1]-ground,16.8,45,peakH,46,17.8,endpoint[1]-ground];
  const moves=[a,b,c,e,g,h];
  let height=hs[0];for(let j=0;j<6;j++)height*=Math.pow(hs[j+1]/hs[j],moves[j]);
  const rise=.34*a+.4*b+.26*c,drop=.26*e+.42*g+.32*h;
  const eye=eye0.map((v,i)=>v+(high[i]-v)*rise+(overLanding[i]-high[i])*slide+(endpoint[i]-overLanding[i])*drop);
  eye[1]=ground+height;
  // Less than a tenth of a floor tile of drift per second during the title read.
  eye[0]+=.33*(drift-slide);eye[2]-=.24*(drift-slide);
  const yaw=yaw0+(88*rad-yaw0)*a+38*rad*b+(peakYaw-126*rad)*c+
   (endYaw-peakYaw)*(.23*e+.41*g+.36*h);
  const pitch=pit0+(-56*rad-pit0)*a-19*rad*b+(peakPitch+75*rad)*c+
   (-73*rad-peakPitch)*e+25*rad*g+(endPitch+48*rad)*h;
  if(k<119){
   const targetWeight=.025*a+.17*b+.805*c;
   const target=previous.poleAim;
   const targetY=target[1]+(ground-target[1])*targetWeight;
   const distance=(eye[1]-targetY)/Math.tan(-pitch);
   eye[0]=target[0]+(plane[0]-target[0])*targetWeight-Math.sin(yaw)*distance+.33*(drift-slide);
   eye[2]=target[2]+(plane[1]-target[2])*targetWeight-Math.cos(yaw)*distance-.24*(drift-slide);
  }
  const bank=ease(k,231,291),nativeRight=bank>=1?-1:1;
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const r=[nativeRight*cy,0,-nativeRight*sy],u=[-sy*sp,cp,-cy*sp],f=[sy*cp,sp,cy*cp];
  const p={...p0,state:{chart:0,pair:0,q:eye},mode:'static',U:[1,0,0,0],E:[r,u,f].map(v=>[0,...v]),
   properTime:p0.properTime+(k+1)/60,coordinateTime:p0.coordinateTime+(k+1)/60};
  const density=ease(height,6,80)*(1-ease(k,379,416));
  return {p,fov:start.fov+6*a-4*c+3*e+(69-start.fov-5)*h,
   air:[density,bank,ease(k,97,119)*(1-ease(k,215,235)),(k+1)/60]};
 }
 const surface=document.createElement('canvas');surface.width=1920;surface.height=1080;const ctx=surface.getContext('2d');
 window.sweepFrame=k=>{
  previous.setup(640+k);const {p,fov,air}=sample(k);
  atmosphere=air;C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
  ctx.drawImage(canvas,0,0);return surface.toDataURL('image/jpeg',.965).split(',')[1];
 };
 const handed=p=>{const [r,u,f]=p.E.map(e=>e.slice(1));return dot([r[1]*u[2]-r[2]*u[1],r[2]*u[0]-r[0]*u[2],r[0]*u[1]-r[1]*u[0]],f);};
 const samples=[-1,0,40,77,119,170,215,243,262,292,321,361,418,last].map(k=>{const {p,fov,air}=sample(k);
  return {k,eye:p.state.q,fov,parity:handed(p),air};});
 const landing=sample(last);camera.reset(landing.p.state,endVector,up);
 const defaultE=C.snapshot(camera).E;
 if(Math.max(...defaultE.flat().map((v,i)=>Math.abs(v-landing.p.E.flat()[i])))>1.e-8||
  Math.abs(handed(p0)-1)>1.e-8||Math.abs(handed(landing.p)+1)>1.e-8)throw Error('Camera parity or landing frame');
 return {samples,landing:{scene:source.scene,camera:landing.p,fov:landing.fov},plane};
};
