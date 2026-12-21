// A contracting coaxial pair can have an infinite sequence of empty laps.
// Use the test only when all non-marker matter misses the entire cylinder.
function emptyPassageCone(){
 const p=geometry.proper,none=[0,0,0,0,0,0,0];
 if(!p.cuts||p.moving||geometry.pulsing||geometry.mouths.length!==2||elasticState.dataset)return none;
 const i=p.passage.host,j=i^1,C=p.cuts[i],E=p.cuts[j],k=geometry.scales[j].b/geometry.scales[i].b;
 if(!(k<1)||!C.grow||C.skew)return none;
 const P=ProperPortal,f=P.inertial(geometry.mouths[i],0),g=P.inertial(geometry.mouths[j],0);
 const U=P.invFour(f.F,g.F[0]),N=P.invFour(f.F,g.F[3]),D=P.invFour(f.F,P.sub(g.z,f.z));
 if(Math.hypot(U[1],U[2],N[1],N[2],D[1],D[2])>1e-12||C.sign*E.sign*N[3]<0)return none;
 const R=C.r,a=geometry.a*geometry.scales[i].b;
 for(const o of bodySegments){
  if(o.type==='portalLabel'||(o.type==='sphere'&&o.style===2&&[i,j].some(m=>o.id==='marker'+m)))continue;
  if(o.chart!==0||o.period||o.attachedMouth!==undefined)return none;
  if(o.type==='plane'){
   const n=o.E[1];
   if(Math.abs(P.md(n,f.F[0]))+Math.abs(P.md(n,f.F[3]))>1e-14||Math.abs(P.md(n,P.sub(f.z,o.O)))<=R)return none;
  }else{
   // Project a complete straight world tube onto a line perpendicular to
   // its transverse velocity. This includes simultaneity offsets of a box.
   const xy=v=>P.invFour(f.F,v).slice(1,3),q=xy(P.sub(o.O,f.z)),[x,y]=xy(o.U);
   const n=x||y?[-y,x]:q,d=P.norm(n);
   if(!d||Math.abs(P.dot(n,q))<=R*d+o.E.reduce((v,e,j)=>v+Math.abs(P.dot(n,xy(e)))*o.size[j],0))return none;
  }
 }
 const boost=C.sign*U[3],pPlus=k*(U[0]+boost),z=C.sign*D[3];
 if(boost<0||pPlus>=1)return none;
 const lower=Math.min(0,(D[0]+z)/(1-pPlus));
 const wMin=z+k*((U[0]-boost)*a+boost*lower);
 // Bound both the raised label and side spheres in the guest frame.
 const markers=bodySegments.some(o=>o.id==='marker'+j)?markerStyle(geometry.mouths[j]):null;
 const gap=markers?Math.min(markers.side-markers.radius,markers.top-markers.label[1]):0;
 const depth=markers?Math.max(markers.radius,markers.label[2]):0;
 const slope=Math.max(depth*R/(a+gap*R),(a-wMin)/((1-k)*R));
 // The power map below is valid only about a common origin and with
 // identity transverse gluing in the stationary host's development.
 const aligned=boost>0&&C.h===C.b&&C.h===a&&D.every(x=>x===0)&&f.z[0]===0&&
  f.F[0].slice(1).every(x=>x===0)&&[1,2].every(n=>{
   const v=[0,+(n===1),+(n===2),0];
   const w=geometry.gluingFour(j,geometry.gluingFour(i,v,true));
   return P.norm(P.sub(geometry.worldFour(j,w),f.F[n]))<1e-13;
  });
 // A 45 degree photon has axial rapidity asinh(1). Short runs of
 // fewer than four outward laps cost less in the regular kernel.
 const eta=Math.asinh(boost),batch=aligned&&4*eta<Math.asinh(1);
 return [i+1,lower,slope,batch?k:0,U[0],boost,eta*Math.LOG2E,markers,gap,depth];
}
function passageCone(){
 const p=geometry.proper;
 if(p.coneSegments!==bodySegments||!p.emptyCone||p.coneMaterial!==elasticState.dataset){
  p.coneSegments=bodySegments;p.coneMaterial=elasticState.dataset;p.emptyCone=emptyPassageCone();
 }
 return p.emptyCone;
}
function bindPassage(passLocations){
 const p=geometry.proper;
 const table=p.cutData??=new Float32Array(64);
 const tilt=p.cutTilt??=new Float32Array(64);
 const aperture=p.windows??=new Float32Array(16),clock=p.cutClock??=new Float32Array(16);
 const flags=p.passageFlags??=Int32Array.from({length:8},(_,j)=>{
  if(!p.cuts?.[2*j])return 0;
  return !geometry.scales[2*j].e&&p.tracks.slice(2*j,2*j+2).every(tr=>!tr.active||tr.keys.every(k=>!k.a[0]&&!k.a[1]&&!k.w.some(x=>x)))?3:1;
 });
 uniform('uPassageFlags[0]','uniform1iv',flags);
 const [source,lower,slope,k,ch,sh,rapidity,markers,gap=0,depth=0]=passageCone();
 if(passLocations.uMarkerBounds)uniform('uMarkerBounds','uniform2fv',[gap,depth]);
 if(passLocations.uCapFlow){
  const a=geometry.scales[source?source-1:0].b,R=geometry.R*a,h=geometry.a*a;
  bindReturnFlow(source,k,Math.asinh(sh),R,h,geometry.h*a,markers);
 }
 uniform('uEmptyCone','uniform3fv',[source,lower-unitsEpoch,slope]);
 uniform('uLap','uniform4fv',[k,ch,sh,rapidity]);
 if(p.cuts)for(let i=0;i<p.cuts.length;i++){
  const c=p.cuts[i];if(!c)continue;
  const j=4*i;
  table[j]=c.sign;table[j+1]=c.h;table[j+2]=c.grow?c.b+unitsEpoch:-1e30;table[j+3]=c.low;
  if(c.skew)tilt.set([c.skew[0],c.skew[1],c.start],j);
  tilt[j+3]=c.base*geometry.scales[i].b;
  aperture[i]=c.inset?c.r:0;clock[i]=unitsEpoch*(geometry.scales[i^1].b/geometry.scales[i].b-1);
 }
 uniform('uCut[0]','uniform4fv',table);
 uniform('uCutTilt[0]','uniform4fv',tilt);
 uniform('uWindow[0]','uniform1fv',aperture);
 uniform('uCutClock[0]','uniform1fv',clock);
 const c=camera.state.cutContact;
 uniform('uCutContact','uniform2iv',[c?.i??-1,c?.kind??0]);
}
function passagePreset(kind){
 const doc=scaleScene(),I=[[1,0,0],[0,1,0],[0,0,1]],flip=[[-1,0,0],[0,1,0],[0,0,-1]];
 const mouth=(center,basis=I,weylScale=1,v=0)=>({center,basis,weylScale,velocity:[0,0,v],clock:0});
 doc.params={R:2,a:.07,h:.14/Math.PI};
 doc.settings={...doc.settings,shiftCutoff:true,shiftTraceEnabled:false,shiftTraceLimit:4096,shiftBWLimit:64,shiftDisplayLimit:2};
 doc.objects=doc.objects.slice(0,1);
 doc.objects[0].position=[0,-2.8,0];
 function view(eye,target,t){
  doc.camera={...doc.camera,state:{chart:0,q:eye},forward:target.map((v,j)=>v-eye[j]),coordinateTime:t,speed:1.2};
 }
 if(kind==='probe'){
  const B=[[0,0,-1],[0,1,0],[1,0,0]];
  const motion=sign=>({mode:'loop',keys:[0,1,0,-1,0,-1,0,1,0].map((x,j)=>({tau:2*j,a:[0,0,.076*x*sign],omega:[0,0,0]}))});
  doc.mouths=[{...mouth([0,0,0]),motion:motion(1)},{...mouth([.28,0,2.26],B),motion:motion(-1)}];
  view([6.65,1.4,6.7],[0,.12,1.7],14);
 }else if(kind==='pairs'){
  doc.mouths=[mouth([-2.6,0,0]),mouth([2.6,0,0],flip),mouth([-2.6,0,0],I,.46,.18),mouth([0,0,-3.5],flip,.46)];
  view([2.4,2.1,-10.8],[0,0,.1],7);
 }else{
  doc.mouths=[mouth([0,0,0]),mouth([0,0,0],flip,.5,.1)];
  view([6.7,1.2,-4.15],[0,.18,-.28],-4);
 }
 return doc;
}
function updatePassageStatus(){
 if(!$('passageStatus'))return;
 const p=geometry.proper?.passage,id=i=>(1+(i>>1))+(i%2?'B':'A');
 $('passageStatus').textContent=p?'已重选 '+p.groups.map(({host:i})=>id(i)+' / '+id(i^1)).join('、')+' 的切面，逐像素直接追踪。':'';
}
