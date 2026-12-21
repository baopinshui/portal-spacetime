(()=>{
 const opts={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
 const g=PortalPaperFilm.geometry(opts.params),sc=Math.max(1,g.X/3.6),angle=Math.atan2(-1.13,.08),co=Math.cos(angle),si=Math.sin(angle);
 const world=([x,y,z])=>[sc*(x*co-y*si),g.Y+Math.PI*g.h/2+sc*(x*si+y*co),-g.h-.032+sc*z];
 window.showPaper=false;window.blockScale=0;window.blockState=[];
 window.diagramSheet={x:.65,y:1,w:12.9,h:7.25,angle:-.008};
 window.filmCamera={eye:world([.65,1,10.9]),target:world([.65,1,.5]),up:[-si,co,0],fov:40};
 return PortalPaperRender.frame(1920,1080,opts).toDataURL('image/png').split(',')[1];
})()
