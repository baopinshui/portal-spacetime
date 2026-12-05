 const zCross=v=>[-v[1],v[0],0];
 const mouth=model([0,0,h+.045],lift);
 function paper(cam,c,alpha){
   if(alpha<=0)return;
   // Transform the camera into the original sheet's coordinates for a perspective-correct instance.
   const inv=p=>{const q=sub(p,c.center);return add(mouth,mul([dot(q,c.u),dot(q,c.v),q[2]],1/c.size));};
   window.showPaper=true;ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(render(shot(inv(cam.eye),inv(cam.target),cam.fov),'subject'),0,0);ctx.restore();
 }
 function ground(cam,c,opacity,door){
   if(opacity<.001)return;
   const scale=.5*c.size,P=projector(cam);
   const points=Array.from({length:81},(_,i)=>{const a=2*pi*i/80;
     const u=door?2.52*Math.cos(a):3.55*Math.sign(Math.cos(a))*Math.pow(Math.abs(Math.cos(a)),.25);
     const v=door?Math.sin(a):2.25*Math.sign(Math.sin(a))*Math.pow(Math.abs(Math.sin(a)),.25);
     const p=add(c.center,add(mul(c.u,scale*u),mul(c.v,scale*v))),dz=p[2]-deskZ;
     return P(add(p,[.21*dz,-.29*dz,-dz+.012]));});
   ctx.save();ctx.filter='blur(10px)';ctx.fillStyle='rgba(13,34,32,'+(.27*opacity)+')';path(ctx,points);ctx.fill();ctx.restore();
 }

 const line=unit(add(deskRight,mul(deskAway,-.28)));
 const yaw=-50*rad;
 const U=[Math.cos(yaw),Math.sin(yaw),0],V=zCross(U);
 const azimuth=(166+7+4.5+94.2+1.65+8.6+4.8+3)*rad;
 window.wProfile=[2.2,.33];
 const major=2.2,minor=.33,connection=h*minor;
 const pose=(yaw,size,center)=>{const u=[Math.cos(yaw),Math.sin(yaw),0];return {u,v:zCross(u),size,center};};
 function point(obj,x,y,z){
   return add(obj.center,mul(add(add(mul(obj.u,x),mul(obj.v,y)),[0,0,z]),obj.size*.5));
 }
 const red='#ff534f',blue='#64dbff',gold='#ffcd68';
 function stroke(pts,color,width,alpha=1){
   if(alpha<=0)return;
   ctx.save();ctx.globalAlpha=alpha;ctx.lineJoin='round';ctx.lineCap='round';
   ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
   ctx.strokeStyle='#302d30';ctx.lineWidth=width+2;ctx.stroke();
   ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.restore();
 }
 function dimension(P,from,to,text,color,opacity,dx,dy,bracket=false,offset=null){
   if(opacity<=0)return;
   const a=P(from),b=P(to);
   if(offset){
     for(const p of [a,b]){
       const q=[p[0]+offset[0],p[1]+offset[1]];
       stroke([p,q],color,2,opacity*.95);p[0]=q[0];p[1]=q[1];
     }
   }
   const ex=b[0]-a[0],ey=b[1]-a[1],length=Math.hypot(ex,ey);
   const x=ex/length,y=ey/length,nx=-y,ny=x;
   stroke([a,b],color,offset?6:3.4,opacity);
   for(const [p,sign] of [[a,1],[b,-1]]){
     const cap=offset?13:bracket?9:5,head=bracket?0:Math.min(10,length*.22);
     stroke([[p[0]+sign*x*head+nx*cap,p[1]+sign*y*head+ny*cap],p,[p[0]+sign*x*head-nx*cap,p[1]+sign*y*head-ny*cap]],color,offset?5:3.4,opacity);
   }
   ctx.save();ctx.globalAlpha=opacity;ctx.textAlign='center';ctx.textBaseline='middle';
   ctx.font=offset?'italic bold 72px Georgia':'italic bold 51px Georgia';ctx.lineJoin='round';ctx.lineWidth=4.5;ctx.strokeStyle='#373234';ctx.fillStyle=color;
   const lx=(a[0]+b[0])/2+dx,ly=(a[1]+b[1])/2+dy;ctx.strokeText(text,lx,ly);ctx.fillText(text,lx,ly);ctx.restore();
 }
 const lerp=(a,b,t)=>a+(b-a)*t;
 // Quintic progress gives zero velocity and acceleration at each reading pose.
 const smooth=(start,end,k)=>{const t=Math.min(1,Math.max(0,(k-start)/(end-start)));return t*t*t*(10+t*(-15+6*t));};
 function basis(cam){
   const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]);
   return {f,r,u:[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]]};
 }
 function followFraming(cam,first,last,start,end,t){
   const unpack=(shot,p)=>{const axes=basis(shot),q=sub(p,shot.eye),z=dot(q,axes.f);return [dot(q,axes.r)/z,dot(q,axes.u)/z,Math.log(z)];};
   const [x,y,lz]=mix(unpack(first,start),unpack(last,end),t),axes=basis(cam);
   return add(cam.eye,mul(add(axes.f,add(mul(axes.r,x),mul(axes.u,y))),Math.exp(lz)));
 }
 window.drawNext=k=>{
   if(k>=1657)return slidersShot(k-1657);
   const converge=smooth(0,232,k),push=.76*smooth(4,241,k)+.24*smooth(48,369,k);
   const turn=smooth(320,592,k),paperTurn=smooth(352,625,k),section=smooth(746,968,k),solo=smooth(1353,1608,k);
   const halfGap=3.88-2.32*converge,center=v=>add(mouth,mul(line,v*halfGap));
   const left=pose(yaw,.88,add(center(-1),[0,0,.95]));
   const right=pose(yaw-124*rad*paperTurn,.88+1.38*smooth(394,649,k)+1.70*section,center(1));
   const originR=center(1),pivot=pose(yaw,.88,originR);
   const sidePaper=pose(yaw-124*rad,2.26,add(originR,[0,0,.64]));
   sidePaper.center=sub(sidePaper.center,mul(sidePaper.u,(major-.30)*sidePaper.size*.5));
   const initialCap=point(pivot,major,0,0),settledCap=point(sidePaper,major,0,0);
   right.center=sub(mix(initialCap,settledCap,smooth(350,645,k)),mul(right.u,major*.5*right.size));
   if(section>0){
     const sectionPose=pose(yaw-124*rad,3.96,add(originR,[0,0,.64]));
     sectionPose.center=sub(sectionPose.center,mul(add(mul(sectionPose.u,.40),mul(sectionPose.v,-.42)),1.98));
     const anchor=(obj)=>point(obj,1.06,-minor,-connection);
     right.center=sub(mix(anchor(sidePaper),anchor(sectionPose),section),sub(anchor(right),right.center));
   }
   const target0=add(add(mouth,[0,0,.53-.17*push]),mul(line,.66-.43*push));
   const cam0=shot(polar(target0,azimuth,(35-4*push)*rad,10.12-3*push),target0,39);
   const finalCenter=add(mouth,[0,0,.95]),finalTarget=add(finalCenter,[0,0,-.005]);
   const cam1=shot(polar(finalTarget,azimuth,14*rad,3.64),finalTarget,39);
   const cam=blend(cam0,cam1,solo),axes=basis(cam0),closer=smooth(350,616,k);
   left.center=add(mix(left.center,cam0.eye,.43*closer),add(mul(axes.r,-.16*closer),mul(axes.u,-.33*closer)));
   if(solo>0)left.center=followFraming(cam,cam0,cam1,left.center,finalCenter,solo);
   const eyeOffset=sub(cam.eye,left.center);
   const edgeYaw=Math.atan2(eyeOffset[1],eyeOffset[0]);
   const toEdge=Math.atan2(Math.sin(edgeYaw-yaw),Math.cos(edgeYaw-yaw));
   const doorYaw=yaw+toEdge*turn*(1-solo)+10*rad*solo;
   left.u=[Math.cos(doorYaw),Math.sin(doorYaw),0];left.v=zCross(left.u);
   if(turn===1 && solo===0 && Math.abs(dot(unit(eyeOffset),left.v))>1e-8)throw Error('side view alignment');
   window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.wSlices=null;window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.dimensionBounds=null;window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   const remaining=1-smooth(1347,1509,k);
   ground(cam,right,(1-paperTurn)*remaining,false);
   // The exit stays at the other mouth when the enlarged paper is examined in section.
   const exitPose=pose(yaw,.88,center(1));
   optics(cam,left,[left,null,null,null,exitPose],0,1,10,1);
   const cutX=lerp(2.92,1.06,section);
   window.dimensionBounds=[lerp(-4,lerp(.94,-.35,section),paperTurn),lerp(4.4,cutX,paperTurn),lerp(-3,lerp(-.80,-.82,section),paperTurn),lerp(3,lerp(.80,-.08,section),paperTurn)];
   paper(cam,right,remaining);window.dimensionBounds=null;
   const P=projector(cam),L=(x,y,z)=>point(left,x,y,z),Q=(x,y,z)=>point(right,x,y,z);
   const face=dot(sub(cam.eye,left.center),left.v)>=0?1:-1;
   const rVis=ease(33,62,k)*(1-ease(362,380,k));
   dimension(P,L(0,face*minor,0),L(major,face*minor,0),'R',red,rVis,0,-32);
   dimension(P,Q(0,-minor,0),Q(major,-minor,0),'R',red,ease(150,184,k)*(1-ease(362,380,k)),0,35);
   const aLeft=smooth(480,558,k)*(1-ease(1366,1402,k)),aRight=smooth(545,623,k)*(1-ease(752,773,k));
   dimension(P,L(.45*major,0,Math.sqrt(1-.45*.45)*major),L(.45*major,minor,Math.sqrt(1-.45*.45)*major),'a','#8df2ff',aLeft,83,-15,true,[1,-20]);
   const rim=Array.from({length:65},(_,i)=>{const t=-Math.PI/2+i*Math.PI/64;return P(Q(major+minor*Math.cos(t),minor*Math.sin(t),0));});
   stroke(rim,blue,2.4,aRight*.8);
   dimension(P,Q(major,0,0),Q(major+minor,0,0),'a',blue,aRight,39,-4);
   const hVis=smooth(891,975,k)*(1-ease(1354,1374,k));
   const H=t=>Q(cutX,-minor+connection*Math.sin(t),connection*(Math.cos(t)-1));
   const trace=smooth(1049,1182,k);
   if(trace>0)stroke(Array.from({length:65},(_,i)=>P(H(Math.PI*i*trace/64))),gold,3.8,hVis);
   dimension(P,Q(cutX,-minor,-connection),H(trace*Math.PI/2),'h',gold,hVis,lerp(-32,-16,trace),lerp(-4,-36,trace),true);
   dimension(P,L(0,-minor,0),L(0,minor,0),'πh',gold,smooth(1497,1586,k),0,-39,true);
   return composite;
 };
 // One row of controls leaves both projected disks and the caption band clear.
 const controls=[
   {name:'R',lo:1.35,hi:2.65,color:'#ff857b'},
   {name:'a',lo:.20,hi:.67,color:'#74deed'},
   {name:'h',lo:.06,hi:.30,color:'#ffce77'}
 ];
 function sliderRow(values,alpha){
   if(alpha<=0)return;
   ctx.save();ctx.globalAlpha=alpha;
   const railWidth=208;
   controls.forEach((c,i)=>{
     const x=310+i*465,y=82,w=390;
     ctx.fillStyle='rgba(14,24,26,.83)';ctx.beginPath();ctx.roundRect(x-26,y-33,w,67,19);ctx.fill();
     ctx.textBaseline='middle';ctx.textAlign='left';ctx.fillStyle=c.color;ctx.font='italic bold 39px Georgia';ctx.fillText(c.name,x,y);
     const x1=x+49,x2=x1+railWidth,at=x1+(values[i]-c.lo)/(c.hi-c.lo)*railWidth;
     ctx.lineCap='round';ctx.lineWidth=5;
     ctx.beginPath();ctx.moveTo(x1,y);ctx.lineTo(x2,y);ctx.strokeStyle='#718282';ctx.stroke();
     ctx.beginPath();ctx.moveTo(x1,y);ctx.lineTo(at,y);ctx.strokeStyle=c.color;ctx.stroke();
     ctx.fillStyle=c.color;ctx.beginPath();ctx.arc(at,y,9,0,2*pi);ctx.fill();
     ctx.font='600 29px "Microsoft YaHei"';ctx.textAlign='right';ctx.fillStyle='#f6f5ef';ctx.fillText(values[i].toFixed(2),x+340,y);
   });ctx.restore();
 }
 function slidersShot(n){
   const reveal=smooth(0,130,n),arrival=smooth(12,143,n);
   const R=major-.64*smooth(94,158,n)+.83*smooth(160,229,n);
   const a=minor+.264*smooth(205,288,n)-.13*smooth(292,344,n);
   const hValue=.4*minor+.139*smooth(325,413,n)-.081*smooth(418,489,n);
   const values=[R,a,hValue];window.wProfile=values;
   const start=add(mouth,[0,0,.95]),delta=mul(deskRight,1.84);
   const left=pose(yaw+(10-16*arrival)*rad,.88,add(start,mul(delta,-arrival)));
   const oldExit=add(mouth,mul(line,1.56));
   const right=pose(yaw-52*arrival*rad,.88,mix(oldExit,add(add(start,delta),mul(deskAway,-.20)),arrival));
   right.center[2]=lerp(oldExit[2],start[2],smooth(0,105,n));
   const target0=add(start,[0,0,-.005]),cam0=shot(polar(target0,azimuth,14*rad,3.64),target0,39);
   const target1=add(start,[0,0,.30]),cam1=shot(polar(target1,azimuth+3*rad,23*rad,7.7),target1,39);
   const cam=blend(cam0,cam1,reveal),pair=[left,null,null,null,right],P=projector(cam);
   window.filmCamera=cam;window.dimensionBounds=null;window.wSlices=null;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,ink:0,guide:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   optics(cam,left,pair,0,1,10,1);optics(cam,right,pair,1,1,10,smooth(72,135,n));
   dimension(P,point(left,0,-minor,0),point(left,0,minor,0),'πh',gold,1-smooth(0,41,n),0,-39,true);
   sliderRow(values,smooth(43,99,n));
   return composite;
 }
}})();
