// Camera and compositing in desk-local units, matching the preceding shot.
 const {PI,tan,atan,atan2,sin:sn,cos:cs,hypot}=Math;
 const {add,mul,dot,unit,cross,ramp}=Octant;
 const deg=PI/180;
 const D={bearing:247.5,radius:5.86,unit:.17};
 const localAngle=(D.bearing-90)*deg;
 const roomLocal=([x,y,z])=>[(x*cs(localAngle)+y*sn(localAngle))/D.unit,
     (-x*sn(localAngle)+y*cs(localAngle)-D.radius)/D.unit,z/D.unit-8.84];
 const finalView=TITLE_VIEW,phi=199.7*deg,end=roomLocal([7.03*cs(phi),7.03*sn(phi),2.52]);
 const start=Octant.model(657);
 const axis=unit(add(start.mid,start.eye,-1));
 const az=atan2(axis[1],axis[0]),el=atan2(axis[2],hypot(axis[0],axis[1]));
 const F0=2*atan(tan(20*deg)*16/9)/deg;
 function camera(k){
   const q=ramp(k,0,101),t=1-q;
   const eye=add(add(mul(start.eye,t*t*t),mul([3.15,-6.6,12.3],3*q*t*t)),
             add(mul([19.25,-12.7,8.3],3*q*q*t),mul(end,q*q*q)));
   const a=az+(finalView[0]-localAngle+2*PI-az)*ramp(k,3,98);
   const b=el+(finalView[1]-el)*ramp(k,0,94);
   const f=[cs(a)*cs(b),sn(a)*cs(b),sn(b)],r=[sn(a),-cs(a),0];
   const roll=finalView[2]*q,up=add(mul(cross(r,f),cs(roll)),r,-sn(roll));
   const y=2*atan(tan((F0+(123-F0)*ramp(k,2,96))*deg/2)*9/16)/deg;
   return {eye:world(eye),target:world(add(eye,f,8)),up:basis(up),fov:y};
 }
 window.vortexFilm=(k,width=1920)=>{
   window.blockState=[];window.showPaper=false;window.blockScale=0;
   const o={...start};
   o.k=624+k;
   o.slide*=1-ramp(k,0,72);
   o.vis=1-ramp(k,5,31);
   if(k>22){
      const unfolded=Octant.model(Math.max(0,68-1.37*(k-22)));
      for(const p of ['s','m','f','u','pole','xdir'])o[p]=unfolded[p];
   }
   window.diagramSheet=o.s>0?null:{x:.65,y:1,w:Octant.W,h:Octant.H,angle:0};
   o.near=1;
   o.axes=[...basis(o.A),...basis(o.B),...basis(o.C)];
   o.flow=ramp(k,467,588);
   o.opacity=1-ramp(k,661,701);
   o.light=ramp(k,6,96);
   o.key=k<72?k:72;
   o.cache=String(o.key)+'/'+(o.flow*o.opacity);
   window.metricInk=image;window.sphereState=o;
   window.filmCamera=camera(k);
   return PortalPaperRender.frame(width,width*9/16,options);
 };
})().catch(e=>window.failure=String(e));