{
 const Z=[0,0,1], deskRight=unit([.08,-1.13,0]),deskAway=[-deskRight[1],deskRight[0],0];
 const deskZ=-h-.032;
 const onDesk=(x,y,z)=>add([0,Y+bend/2,deskZ],add(mul(deskRight,x),add(mul(deskAway,y),[0,0,z])));
 const source=add(wideAim,[0,0,deskZ+.026+1.20-wideAim[2]]);
 const gateYaw=243*rad, normal=[Math.sin(gateYaw),-Math.cos(gateYaw),0],axis=[-normal[1],normal[0],0];
 const exit=onDesk(7.9,3.9,1.65), direction=unit(add(mul(deskRight,.49),mul(deskAway,.87)));
 const twist=Math.atan2(-direction[1],-direction[0])-Math.atan2(normal[1],normal[0]);
 const rotate=v=>[Math.cos(twist)*v[0]-Math.sin(twist)*v[1],Math.sin(twist)*v[0]+Math.cos(twist)*v[1],v[2]];
 const warp=p=>add(exit,rotate(sub(p,source)));
 const radius=1.13, tube=.032;
 const circle=Array.from({length:153},(_,i)=>{const a=2*pi*i/152;return add(source,add(mul(axis,radius*Math.cos(a)),[0,0,radius*Math.sin(a)]))});
 function projector(cam){
   const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),u=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],fl=540/Math.tan(cam.fov*rad/2);
   return p=>{const d=sub(p,cam.eye),z=dot(d,f);return [960+fl*dot(d,r)/z,540-fl*dot(d,u)/z,z]};
 }
 function path(g,ps){g.beginPath();ps.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath()}
 function render(cam,pass,w=1920,hh=1080){
    window.filmCamera=cam;window.chPass=pass;
    return PortalPaperRender.frame(w,hh,window.chapterFrame);
 }
