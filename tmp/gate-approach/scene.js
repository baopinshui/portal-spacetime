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
 window.drawNext=k=>{
   // Start from the final layout of the section shot. Distances are in desk coordinates.
   const converge=travel(0,151,k,.31);
   const push=.85*ease(0,165,k)+.15*ease(80,375,k);
   const halfGap=3.88-2.32*converge;
   const center=v=>add(mouth,mul(line,v*halfGap));
   const left={center:add(center(-1),[0,0,.95]),size:.88,u:U,v:V};
   const right={center:center(1),size:.88,u:U,v:V};
   const target=add(add(mouth,[0,0,.53-.17*push]),mul(line,.66-.43*push));
   const cam=shot(polar(target,azimuth,(35-4*push)*rad,10.12-3.00*push),target,39);
   window.filmCamera=cam;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.wSlices=null;
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   ground(cam,right,1,false);
   optics(cam,left,[left,null,null,null,right],0,1,10,1);
   paper(cam,right,1);
   return composite;
 };
}})();

