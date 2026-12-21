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
 window.drawNext=k=>{
   const converge=travel(0,151,k,.31),push=.85*ease(0,165,k)+.15*ease(80,375,k);
   const turn=ease(376,484,k),section=ease(765,893,k),solo=ease(1366,1498,k);
   const halfGap=3.88-2.32*converge,center=v=>add(mouth,mul(line,v*halfGap));
   const left=pose(yaw,.88,add(center(-1+solo),[0,0,.95]));
   const right=pose(yaw-124*rad*turn, .88+1.38*turn+1.70*section,add(center(1),[0,0,.64*turn]));
   // Keep the part enlarged on the right centered on its own measurement.
   const focusX=lerp(major-.30,.40,section)*turn,focusY=-.42*section;
   right.center=sub(right.center,mul(add(mul(right.u,focusX),mul(right.v,focusY)),right.size*.5));
   const target0=add(add(mouth,[0,0,.53-.17*push]),mul(line,.66-.43*push));
   const target=mix(target0,add(left.center,[0,0,-.005]),solo);
   const cam=shot(polar(target,azimuth,(35-4*push-17*solo)*rad,10.12-3*push-3.48*solo),target,39);
   const closer=turn*(1-solo);
   const view=unit(sub(cam.target,cam.eye)),screenR=unit([view[1],-view[0],0]);
   const screenUp=[screenR[1]*view[2],-screenR[0]*view[2],screenR[0]*view[1]-screenR[1]*view[0]];
   left.center=add(mix(left.center,cam.eye,.43*closer),add(mul(screenR,-.16*closer),mul(screenUp,-.33*closer)));
   const eyeOffset=sub(cam.eye,left.center);
   const edgeYaw=Math.atan2(eyeOffset[1],eyeOffset[0]);
   const toEdge=Math.atan2(Math.sin(edgeYaw-yaw),Math.cos(edgeYaw-yaw));
   const doorYaw=yaw+toEdge*turn*(1-solo)+10*rad*solo;
   left.u=[Math.cos(doorYaw),Math.sin(doorYaw),0];left.v=zCross(left.u);
   if(turn===1 && solo===0 && Math.abs(dot(unit(eyeOffset),left.v))>1e-8)throw Error('side view alignment');
   window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.wSlices=null;window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.dimensionBounds=null;window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   const remaining=1-ease(1366,1446,k);
   ground(cam,right,(1-turn)*remaining,false);
   // The exit stays at the other mouth when the enlarged paper is examined in section.
   const exitPose=pose(yaw,.88,center(1));
   optics(cam,left,[left,null,null,null,exitPose],0,1,10,1);
   const cutX=lerp(2.92,1.06,section);
   window.dimensionBounds=[lerp(-4,lerp(.94,-.35,section),turn),lerp(4.4,cutX,turn),lerp(-3,lerp(-.80,-.82,section),turn),lerp(3,lerp(.80,-.08,section),turn)];
   paper(cam,right,remaining);window.dimensionBounds=null;
   const P=projector(cam),L=(x,y,z)=>point(left,x,y,z),Q=(x,y,z)=>point(right,x,y,z);
   const face=dot(sub(cam.eye,left.center),left.v)>=0?1:-1;
   const rVis=ease(33,62,k)*(1-ease(362,380,k));
   dimension(P,L(0,face*minor,0),L(major,face*minor,0),'R',red,rVis,0,-32);
   dimension(P,Q(0,-minor,0),Q(major,-minor,0),'R',red,ease(150,184,k)*(1-ease(362,380,k)),0,35);
   const aLeft=ease(451,485,k)*(1-ease(1366,1402,k)),aRight=ease(533,573,k)*(1-ease(752,773,k));
   dimension(P,L(.45*major,0,Math.sqrt(1-.45*.45)*major),L(.45*major,minor,Math.sqrt(1-.45*.45)*major),'a','#8df2ff',aLeft,83,-15,true,[1,-20]);
   const rim=Array.from({length:65},(_,i)=>{const t=-Math.PI/2+i*Math.PI/64;return P(Q(major+minor*Math.cos(t),minor*Math.sin(t),0));});
   stroke(rim,blue,2.4,aRight*.8);
   dimension(P,Q(major,0,0),Q(major+minor,0,0),'a',blue,aRight,39,-4);
   const hVis=ease(864,898,k)*(1-ease(1354,1374,k));
   const H=t=>Q(cutX,-minor+connection*Math.sin(t),connection*(Math.cos(t)-1));
   const trace=ease(1049,1143,k);
   if(trace>0)stroke(Array.from({length:65},(_,i)=>P(H(Math.PI*i*trace/64))),gold,3.8,hVis);
   dimension(P,Q(cutX,-minor,-connection),H(trace*Math.PI/2),'h',gold,hVis,lerp(-32,-16,trace),lerp(-4,-36,trace),true);
   dimension(P,L(0,-minor,0),L(0,minor,0),'πh',gold,ease(1470,1513,k),0,-39,true);
   return composite;
 };
}})();


