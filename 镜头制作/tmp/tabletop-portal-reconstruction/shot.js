function setup(source,variant={}){
 const size=variant.size??1.05,spin=variant.spin??-1.65,pivot=variant.pivot||[.75,-1.0];
 const rotate=p=>[p[0]*Math.cos(spin)-p[1]*Math.sin(spin),p[0]*Math.sin(spin)+p[1]*Math.cos(spin),p[2]];
 const q={...source,axis:rotate(source.axis),gateA:rotate(source.gateA),upper:rotate(source.upper),phase:source.phase+spin,start:source.start+spin,angleA:source.angleA+spin};
 const {unit,add,sub,mul,dot}=PortalStudioCore;
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const Z=[0,0,1],axis=q.axis,place=[pivot[0]-size*axis[0],pivot[1]-size*axis[1],.026],crop=1120,center=[899,568];
 const params={R:2,a:1,h:.45},geom=PortalPaperFilm.geometry(params),sc=Math.max(1,geom.X/3.6);
 const cos=.08/Math.hypot(.08,1.13),sin=-1.13/Math.hypot(.08,1.13);
 const desk=p=>add(place,mul(p,size));
 const world=p=>[sc*(p[0]*cos-p[1]*sin),geom.Y+Math.PI*geom.h/2+sc*(p[0]*sin+p[1]*cos),-geom.h-.032+sc*p[2]];
 const eye=[0,0,q.eyeH],fw=rotate([0,Math.cos(q.p),-Math.sin(q.p)]),story={params,local:0,shot:{duration:54}};
 const fov=360/Math.PI*Math.atan(crop*9/16/(2*q.f));
 window.showPaper=false;window.depthAudit={max:0,truncated:0};
 window.sensorShift=[2*(960-center[0])/crop,2*(center[1]-540)/(crop*9/16)];
 const makeGate=(a,c)=>({c,u:[Math.cos(a),Math.sin(a),0],n:[Math.sin(a),-Math.cos(a),0]});
 function build(k){
  const theta=q.start+k*q.rate;
  const A=makeGate(q.angleA,q.gateA),B=makeGate(theta,axis);B.c=add(axis,mul(B.u,q.arm+q.side/2));
  const gates=[A,B];
  function vector(v,i){
   const a=gates[i],b=gates[1-i];
   return add([0,0,v[2]],add(mul(b.u,-dot(v,a.u)),mul(b.n,-dot(v,a.n))));
  }
  function map(p,i){return add(gates[1-i].c,vector(sub(p,gates[i].c),i));}
  return {gates,theta,dimensions:q,place,size,vector,map,key:[k,size,spin,...place].join("/")};
 }
 function clip(poly,signed){
  const out=[];
  for(let j=0;j<poly.length;j++){
   const a=poly[j],b=poly[(j+1)%poly.length],da=signed(a),db=signed(b);
   if(da>=0)out.push(a);
   if((da<0)!==(db<0))out.push(add(a,mul(sub(b,a),da/(da-db))));
  }
  return out;
 }
 function rayWindow(cam,g,exit,box){
  if(dot(sub(cam.eye,g.c),g.n)<=0)return null;
  const r=unit(cross(cam.forward,Z)),up=cross(r,cam.forward);
  let poly=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([x,y])=>add(g.c,add(mul(g.u,x*q.side/2),mul(Z,y*q.height/2))));
  if(exit)poly=clip(poly,p=>dot(sub(p,exit.c),exit.n));
  poly=clip(poly,p=>dot(sub(p,cam.eye),cam.forward)-.001);
  if(!poly.length)return null;
  const px=poly.map(p=>{
   const d=sub(p,cam.eye),k=q.f/dot(d,cam.forward);
   return [960+k*dot(d,r),540-k*dot(d,up)];
  });
  const b=[Math.max(box[0],Math.min(...px.map(p=>p[0]))),Math.max(box[1],Math.min(...px.map(p=>p[1]))),
   Math.min(box[2],Math.max(...px.map(p=>p[0]))),Math.min(box[3],Math.max(...px.map(p=>p[1])))];
  return b[2]-b[0]>.25&&b[3]-b[1]>.25?b:null;
 }
 window.renderDeskShot=(k,W)=>{
  const state=window.tabletopRig=build(k),H=W*9/16;
  const setCam=cam=>{window.filmCamera={eye:world(desk(cam.eye)),target:world(desk(add(cam.eye,cam.forward))),fov};};
  const screen=[center[0]-crop/2,center[1]-crop*9/32,center[0]+crop/2,center[1]+crop*9/32];
  for(let i=0;i<2;i++){
   const g=state.gates[i],exit=state.gates[1-i];
   let cam={eye,forward:fw},b=screen;const views=[];
   while((b=rayWindow(cam,g,views.length?exit:null,b))&&views.length<14){
    cam={eye:state.map(cam.eye,i),forward:state.vector(cam.forward,i)};views.push(cam);
   }
   window.depthAudit.max=Math.max(window.depthAudit.max,views.length);if(b&&views.length===14)window.depthAudit.truncated++;
   const plane=desk(exit.c);
   for(let d=views.length-1;d>=0;d--){
    setCam(views[d]);window.exitCut=[...exit.n,-dot(exit.n,plane)];window.skipMouth=21+(1-i);
    window.lastPass=d===views.length-1;window.copyMouth=i;
    PortalPaperRender.frame(W,H,story);
   }
  }
  window.lastPass=false;window.copyMouth=null;window.skipMouth=0;window.exitCut=null;setCam({eye,forward:fw});
  return PortalPaperRender.frame(W,H,story).toDataURL('image/jpeg',.985).split(',')[1];
 };
}
