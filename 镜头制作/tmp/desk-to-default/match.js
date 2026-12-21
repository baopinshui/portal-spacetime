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
 const radian=Math.PI/180,unitScale=.44;
 const smooth=(start,end,n)=>{const t=Math.min(1,Math.max(0,(n-start)/(end-start)));return t*t*t*(10+t*(-15+6*t));};
 const X=[Math.cos(-33*radian),Math.sin(-33*radian),0],Z3=[X[1],-X[0],0];
 const mapVector=([x,y,z])=>add(add(mul(X,x),mul(Z3,z)),[0,0,y]);
 const mouth=model([0,0,h+.045],lift),ref=add(mouth,[0,0,deskZ-mouth[2]]);
 const [A,B]=defaultPair.mouths;
 const originMid=[(A.center[0]+B.center[0])/2,-(defaultPair.params.R+defaultPair.params.a+1.2),(A.center[2]+B.center[2])/2];
 const point=p=>add(ref,mul(mapVector(sub(p,originMid)),unitScale));
 const initial=add(mouth,[0,0,.95]),offset=mul(deskRight,1.84);
 const left0=sub(initial,offset),right0=add(add(initial,offset),mul(deskAway,-.20));
 const startTarget=add(initial,[0,0,.30]),az=(166+7+4.5+94.2+1.65+8.6+4.8+3+3)*rad;
 const startCam=shot(polar(startTarget,az,23*rad,7.7),startTarget,39);
 const yaw=v=>Math.atan2(v[1],v[0]),deltaAngle=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
 function door(a,b,t,c){const angle=a+deltaAngle(a,b)*t,u=[Math.cos(angle),Math.sin(angle),0];return {center:c,u,v:[-u[1],u[0],0],size:.88};}
 window.drawMatch=n=>{
   const t=smooth(4,290,n),look=smooth(0,278,n);
   const endA=point(A.center),endB=point(B.center);
   const d0=sub(right0,left0),d1=sub(endB,endA),angle=yaw(d0)+deltaAngle(yaw(d0),yaw(d1))*t;
   const radius=.5*((1-t)*Math.hypot(...d0.slice(0,2))+t*Math.hypot(...d1.slice(0,2)));
   const mid=mix(mix(left0,right0,.5),mix(endA,endB,.5),t);
   const diff=[radius*Math.cos(angle),radius*Math.sin(angle),.5*(d0[2]*(1-t)+d1[2]*t)];
   const left=door(-56*rad,yaw(mapVector(A.basis[0])),smooth(18,285,n),sub(mid,diff));
   const right=door(-102*rad,yaw(mapVector(B.basis[0])),smooth(6,279,n),add(mid,diff));
   const [r,a,hh]=[defaultPair.params.R,defaultPair.params.a,defaultPair.params.h];
   window.wProfile=mix([2.39,.464,.19],[r,a,hh],smooth(26,229,n));
   const dest=matchCamera(n),endCam=shot(point(dest.eye),point(dest.target),dest.verticalFov);
   const cam=blend(startCam,endCam,look),pair=[left,null,null,null,right];
   window.filmCamera=cam;window.dimensionBounds=null;window.wSlices=null;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,ink:0,guide:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   optics(cam,left,pair,0,1,10,1);optics(cam,right,pair,1,1,10,1);
   sliderRow(window.wProfile,1-smooth(0,54,n));
   return composite;
 };
}})();
