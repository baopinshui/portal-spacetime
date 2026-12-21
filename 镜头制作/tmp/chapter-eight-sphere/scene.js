(async()=>{
 const image=new Image();
 image.src='data:image/png;base64,METRIC_IMAGE';
 const flat=new Image();flat.src='data:image/png;base64,FLAT_IMAGE';
 await Promise.all([image.decode(),flat.decode()]);
 const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
 const geo=PortalPaperFilm.geometry(options.params);
 const scl=Math.max(1,geo.X/3.6),alpha=Math.atan2(-1.13,.08);
 const {cos,sin}=Math;
 const basis=([x,y,z])=>[x*cos(alpha)-y*sin(alpha),x*sin(alpha)+y*cos(alpha),z];
 const world=vec=>{const [x,y,z]=basis(vec);return [scl*x,geo.Y+Math.PI*geo.h/2+scl*y,-geo.h-.032+scl*z]};
 window.sphereFilm=(k,width=1920)=>{
   window.blockState=[];window.showPaper=false;window.blockScale=0;
   const o=Octant.model(k);
   window.metricInk=o.s>0?image:flat;
   o.axes=[...basis(o.A),...basis(o.B),...basis(o.C)];
   window.sphereState=o;
   window.diagramSheet=o.s>0?null:{x:.65,y:1,w:Octant.W,h:Octant.H,angle:0};
   window.filmCamera={eye:world(o.eye),target:world(o.mid),up:basis(o.cameraUp),fov:40};
   return PortalPaperRender.frame(width,width*9/16,options);
 };
})().catch(e=>window.failure=String(e));