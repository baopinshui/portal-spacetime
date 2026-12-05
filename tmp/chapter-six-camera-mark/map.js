function drawMap(ctx,project,sheet,frame){
 const U=800,V=900,co=Math.cos(sheet.angle),si=Math.sin(sheet.angle);
 const xy=(u,v)=>{
   const x=(u/U-.5)*sheet.w,y=(.5-v/V)*sheet.h;
   return project([sheet.x+co*x-si*y,sheet.y+si*x+co*y,.056]);
 };
 const p=xy(0,0),r=xy(U,0),d=xy(0,V);
 ctx.save();ctx.setTransform((r[0]-p[0])/U,(r[1]-p[1])/U,(d[0]-p[0])/V,(d[1]-p[1])/V,p[0],p[1]);
 const unit=a=>[Math.cos(a),Math.sin(a)],at=(p,d,t)=>[p[0]+d[0]*t,p[1]+d[1]*t];
 const clamp=x=>Math.max(0,Math.min(1,x)),fade=(a,b)=>{const t=clamp((frame-a)/(b-a));return t*t*(3-2*t)};
 const A=[403,267],B=[468,646],len=162,omega=.009,hitR=121;
 // Pull screen vertical back into paper coordinates, including the sheet's tilt.
 const hitAngle=Math.atan2((r[0]-p[0])/U,-(d[0]-p[0])/V);
 const impact=367+(.81-hitAngle)/omega;
 const angle=0.81-omega*(frame-367),beta=Math.PI/2-.052;
 const ca=unit(angle),cb=unit(beta),na=unit(angle+Math.PI/2),nb=unit(beta+Math.PI/2);
 const gold='#ae6a0b',blue='#16779d',ink='#243338';
 function stroke(p,q,color,width){
   ctx.beginPath();ctx.moveTo(...p);ctx.lineTo(...q);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke();
 }
 function gate(c,t,clr,phase){
   if(!phase)return;ctx.save();ctx.globalAlpha=phase;const h=len*(.3+.7*phase);
   stroke(at(c,t,-h),at(c,t,h),clr,8.5);ctx.restore();
 }
 gate(A,ca,gold,fade(72,108));gate(B,cb,blue,fade(78,114));
 function curved(a){
   const rad=178,from=a+.34,to=a-.27;
   ctx.beginPath();ctx.arc(...A,rad,from,to,true);ctx.strokeStyle=gold;ctx.lineWidth=4.6;ctx.stroke();
   const head=at(A,unit(to),rad),dir=unit(to-Math.PI/2),norm=unit(to);
   const root=at(head,dir,-15);ctx.beginPath();ctx.moveTo(...head);ctx.lineTo(...at(root,norm,7));ctx.lineTo(...at(root,norm,-7));ctx.closePath();ctx.fillStyle=gold;ctx.fill();
 }
 ctx.save();ctx.globalAlpha=.92*fade(99,129);curved(angle);curved(angle+Math.PI);ctx.restore();
 const watch=at(A,unit(hitAngle),hitR),alt=at(B,cb,hitR),speed=omega*hitR;
 const escape=at(alt,nb,speed*(frame-impact));
 function half(c,t,n,sign){
   const lo=at(c,t,-1500),hi=at(c,t,1500);
   ctx.beginPath();ctx.moveTo(...lo);ctx.lineTo(...hi);ctx.lineTo(...at(hi,n,sign*1800));ctx.lineTo(...at(lo,n,sign*1800));ctx.closePath();ctx.clip();
 }
 // Optical centre, screen-space size and mesh from the earlier paper camera.
 const size=110*U/Math.hypot(r[0]-p[0],r[1]-p[1]);
 const outer=[[0, 0], [-0.21, 0.18], [0.21, 0.18]],inner=[[0, 0.04], [-0.143, 0.155], [0.143, 0.155]];
 function triangle(eye,heading){
   const along=unit(heading),side=unit(heading+Math.PI/2);
   function contour(pts){
     pts.forEach(([x,y],j)=>{const v=at(at(eye,along,-size*y),side,size*x);
       if(!j)ctx.moveTo(...v);else ctx.lineTo(...v);});
     ctx.closePath();
   }
   ctx.beginPath();contour(outer);contour(inner);
   ctx.fillStyle='rgb(14,18,20)';ctx.fill('evenodd');
   ctx.beginPath();contour(inner);ctx.fillStyle='rgba(250,237,199,.88)';ctx.fill();
 }
 // Place the projected flight camera direction in the diagram at the stationary eye.
 const yaw=Math.atan2(.145,.974)-Math.atan2(-Math.sin(.40),Math.cos(.40));
 const heading=hitAngle+Math.PI+yaw;
 ctx.save();ctx.globalAlpha=fade(100,127);
 if(frame<impact+55){half(A,ca,na,-1);triangle(watch,heading);}
 ctx.restore();
 if(frame>=impact-55){
   ctx.save();half(B,cb,nb,1);
   const opacity=fade(impact+11,impact+33);
   for(const [dy,start,end] of [[-9,21,42],[0,27,58],[9,19,36]]){
     ctx.globalAlpha=opacity*.8;const base=at(escape,cb,dy);
     stroke(at(base,nb,-start),at(base,nb,-end),ink,3.4);
   }
   ctx.globalAlpha=1;triangle(escape,heading+beta-hitAngle);ctx.restore();
 }
 ctx.restore();
}
