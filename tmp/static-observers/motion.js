 const wideAim=model([.05,.13,.12],lift);
 const canvasPoint=(p,cam)=>{
   const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],v=sub(model(p,lift),cam.eye);
   const scale=540/Math.tan(cam.fov*rad/2)/dot(f,v);
   return [960+dot(v,r)*scale,540-dot(v,up)*scale];
 };
 const clamp=x=>Math.max(0,Math.min(1,x));
 const pigment=['#ed414b','#f2af2e','#259dec'],speeds=[.5,1,1.5],speedText=['v = 0.5c','v = c','v = 1.5c'];
 function dotMark(p,mark,good,alpha){
   ctx.save();ctx.globalAlpha=alpha;
   const [x,y]=p,color=good?'#8ae977':'#ff6769';
   ctx.lineCap='round';ctx.lineJoin='round';
   ctx.beginPath();ctx.arc(x,y,14,0,2*pi);ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='#223030';ctx.lineWidth=4;ctx.stroke();
   const gx=mark[0]+41,gy=mark[1]-34;ctx.translate(gx,gy);ctx.scale(1.55,1.55);ctx.translate(-gx,-gy);
   const path=()=>{ctx.beginPath();if(good){ctx.moveTo(gx-10,gy);ctx.lineTo(gx-3,gy+7);ctx.lineTo(gx+12,gy-10);}else{ctx.moveTo(gx-8,gy-8);ctx.lineTo(gx+8,gy+8);ctx.moveTo(gx+8,gy-8);ctx.lineTo(gx-8,gy+8);}};
   path();ctx.strokeStyle='#253231';ctx.lineWidth=9;ctx.stroke();path();ctx.strokeStyle=color;ctx.lineWidth=5;ctx.stroke();
   ctx.restore();
 }
 function speedTag(i,t,cam,alpha){
   const length=pi*h,s=length+.84+t*(.32-length-.84);
   const y=s>length?-1-(s-length):-1+h*Math.sin(s/h);
   const z=s>length?h:-h*Math.cos(s/h);
   const [x,yp]=canvasPoint([.36+.72*t,y,z+.045],cam);
   const [dx,dy]=[[38,-48],[56,11],[-39,40]][i],left=dx<0;
   const edge=x+dx,cy=yp+dy;
   ctx.save();ctx.globalAlpha=alpha;ctx.lineCap='round';
   ctx.beginPath();ctx.moveTo(x,yp);ctx.lineTo(edge,cy);
   ctx.strokeStyle=pigment[i];ctx.lineWidth=2.5;ctx.stroke();
   ctx.font='italic bold 32px Georgia';ctx.textAlign=left?'right':'left';ctx.textBaseline='middle';
   ctx.lineJoin='round';ctx.lineWidth=2.7;ctx.strokeStyle='#f8f3e8';
   const tx=edge+(left?-5:5);
   ctx.strokeText(speedText[i],tx,cy);
   ctx.fillStyle=['#922432','#855908','#125e87'][i];ctx.fillText(speedText[i],tx,cy);ctx.restore();
 }
 window.drawNext=k=>{
   const az=(143+21*travel(0,790,666+k,.16))*rad;
   const wide=shot(polar(wideAim,az,35*rad,6.25),wideAim,39);
   const slide=.09*k/464;
   const eye=model([-.63+slide,1.90,1.52],lift),aim=model([.03,-.60,.12],lift);
   const inside=shot(eye,aim,48);
   const cam=blend(wide,inside,ease(0,118,k));
   const start=264, elapsed=(k-start)/(463-start);
   const progress=speeds.map(speed=>k<start?-1:clamp(elapsed*speed/1.5));
   window.showPaper=true;window.filmCamera=cam;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:.38*ease(40,126,k),ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[...progress,k<start?0:1]};
   ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);
   const show=ease(118,138,k)*(1-ease(248,264,k));
   if(show>0){
     const center=.57,theta=center+.57*Math.sin(2*pi*(k-118)/82);
     const point=(x,t)=>[x,-1+h*Math.cos(t),.045+h*Math.sin(t)];
     // The sign is fixed in the settled shot while the point sweeps the meridian.
     const signCam=shot(model([-.63+.09*118/464,1.90,1.52],lift),aim,48);
     const red=canvasPoint(point(.08,theta),cam),mark=canvasPoint(point(.08,center),signCam);
     const green=canvasPoint(point(-.90,.43),cam);
     dotMark(red,mark,false,show);dotMark(green,green,true,show);
   }
   if(k>=start)progress.forEach((t,i)=>speedTag(i,t,cam,.65+.35*ease(start,start+8,k)));
   return composite;
 };
})();
