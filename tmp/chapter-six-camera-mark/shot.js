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

async function setupDesk(assets){
 const {add,sub,mul,dot,unit}=PortalStudioCore;
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const mix=(a,b,h)=>a.map((v,i)=>v+(b[i]-v)*h);
 const ease=(x,a,b)=>{let u=Math.max(0,Math.min(1,(x-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));};
 const integrated=u=>u**6-3*u**5+2.5*u**4;
 const integral=u=>u**6-3*u**5+2.5*u**4;
 const readImage=async src=>{const im=new Image();im.src=src;await im.decode();return im;};
 const flat=await readImage(assets.flat),acc=await readImage(assets.acc),force=await readImage(assets.force);
 const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
 const g=PortalPaperFilm.geometry(options.params),scale=Math.max(1,g.X/3.6),theta=Math.atan2(-1.13,.08);
 const world=([x,y,z])=>[scale*(x*Math.cos(theta)-y*Math.sin(theta)),g.Y+Math.PI*g.h/2+scale*(x*Math.sin(theta)+y*Math.cos(theta)),-g.h-.032+scale*z];
 const W=1920,H=1080,canvas=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c};
 const desk=canvas(),film=canvas(),ctx=desk.getContext('2d',{alpha:false}),final=film.getContext('2d',{alpha:false});
 const C=18,alpha=.30,brakeAt=3.55,brakeEnd=4.50,steadyAt=(brakeAt+brakeEnd)/2;
 function poses(t){
   const u=Math.max(0,Math.min(1,(t-brakeAt)/(brakeEnd-brakeAt)));
   const uTime=t<brakeAt?t:brakeAt+(brakeEnd-brakeAt)*(u-integral(u));
   const dt=Math.max(0,t-brakeEnd),q=alpha*dt/C,gamma=Math.hypot(1,q);
   return {b:[-2.35+1.02*uTime,-.12],o:[1.72-.92*uTime+alpha*dt*dt/(1+gamma),1.82],
     vb:1.02*(1-ease(t,brakeAt,brakeEnd)),vo:-.92*(1-ease(t,brakeAt,brakeEnd))+alpha*dt/gamma,gamma};
 }
 const yNeutral=.86;
 function state(k){
   const {b,o,vb,vo,gamma}=poses(k/60),center=[0,yNeutral];
   let look=mix(b,o,ease(k,103,149));
   look=mix(look,center,ease(k,202,251));
   look=mix(look,b,ease(k,266,316));
   const h=ease(k,410,468);
   look=mix(look,o,h);
   // A lab-stationary worldline on the accelerated observer's simultaneous slice.
   const bx=b[0]+h*(b[0]-o[0])*(1/gamma-1);
   return {b:[bx,b[1]],o,vb,vo,gamma,h,look};
 }
 const vCol='#f9dd9a',aCol='#a8ecf1',forceCol='#f4bdde';
 function text(value,x,y,size,color,face='italic 500',align='center',font='Cambria Math'){
   ctx.save();ctx.textAlign=align;ctx.textBaseline='middle';ctx.font=face+' '+size+'px "'+font+'","Microsoft YaHei",serif';
   ctx.lineJoin='round';ctx.lineWidth=5.5;ctx.strokeStyle='rgba(17,42,44,.92)';ctx.strokeText(value,x,y);ctx.fillStyle=color;ctx.fillText(value,x,y);ctx.restore();
 }
 function annot(proj,p,entries,opacity){
   if(opacity<=.002)return;
   const [cx,cy]=proj([p[0],p[1],1.116]);
   ctx.save();ctx.globalAlpha=opacity;
   for(let j=0;j<entries.length;j++){
     const [signed,label,color,len]=entries[j],sg=Math.sign(signed)||1;
     const yy=cy+(j-(entries.length-1)/2)*73;
     const tail=cx+sg*68,tip=tail+sg*len*1.47;
     ctx.beginPath();ctx.moveTo(tail,yy-5);ctx.lineTo(tip-sg*25,yy-5);ctx.lineTo(tip-sg*25,yy-15);ctx.lineTo(tip,yy);ctx.lineTo(tip-sg*25,yy+15);ctx.lineTo(tip-sg*25,yy+5);ctx.lineTo(tail,yy+5);ctx.closePath();
     ctx.lineWidth=3;ctx.lineJoin='round';ctx.strokeStyle='#24403f';ctx.stroke();ctx.fillStyle=color;ctx.fill();
     const align=sg<0?'right':'left';
     if(label==='force'){
       const x=tip+sg*16-(sg<0?force.width:0);
       ctx.drawImage(force,x,yy-force.height/2);
     }
     else text(label,tip+sg*16,yy-2,70,'#fff9e5','italic 500',align);
   }ctx.restore();
 }
 window.showPaper=false;
 window.splitDesk=async(j,leftImage)=>{
   const coast= Math.min(j,40)/40;
   const k=633+40*(coast-integrated(coast));
   const s=state(k);
   // The camera has constant pose relative to each selected block during the holds.
   const home=[.65,1,.50],center=mix([s.look[0],.86+.37*(s.look[1]-yNeutral),.50],home,ease(j,7,92)),eye=add(center,[0,0,10.4]);
   window.blockScale=1-ease(j,7,48);
   const sheet={x:home[0],y:home[1]+7.95*(1-ease(j,29,98)),w:5.76,h:6.48,angle:-.026};
   window.diagramSheet=j<28?null:sheet;
   const fw=unit(sub(center,eye)),rt=unit(cross(fw,[0,1,0])),up=cross(rt,fw);
   const fov=40,focal=540/Math.tan(fov*Math.PI/360);
   const project=p=>{const d=sub(p,eye),n=focal/dot(d,fw);return [960+n*dot(d,rt),540-n*dot(d,up)];};
   window.filmCamera={eye:world(eye),target:world(center),up:[-Math.sin(theta),Math.cos(theta),0],fov};
   const relative=(s.vo-s.vb)/(1-s.vo*s.vb/(C*C));
   window.blockState=[[...s.b,1],[...s.o,1]];
   ctx.globalAlpha=1;ctx.drawImage(PortalPaperRender.frame(W,H,options),0,0);
   const shade=ctx.createLinearGradient(0,0,0,275);shade.addColorStop(0,'rgba(12,26,29,.46)');shade.addColorStop(1,'rgba(12,26,29,0)');ctx.globalAlpha=1-ease(j,2,33);ctx.fillStyle=shade;ctx.fillRect(0,0,W,275);ctx.globalAlpha=1;
   function equation(im,factor){if(factor<=0)return;ctx.globalAlpha=factor*(1-ease(j,2,33));ctx.drawImage(im,(W-im.width)/2,112-im.height/2);}
   const metric=ease(k,450,468);
   equation(flat,(1-ease(k,417,439))*ease(k,10,36));equation(acc,metric);
   ctx.globalAlpha=1;
   annot(project,s.o,[[relative,'v',vCol,124]],ease(k,20,43)*(1-ease(k,102,121)));
   annot(project,s.b,[[-relative,'v',vCol,124]],ease(k,128,148)*(1-ease(k,203,220)));
   const speed=s.vo, coordA=alpha/s.gamma**3;
   annot(project,s.o,[[speed,'v',vCol,55+48*Math.abs(speed)],[1,'a',aCol,104*coordA/alpha]],ease(k,277,303)*(1-ease(k,409,435)));
   const rho=1+alpha*((-2.35+1.02*steadyAt)-(1.72-.92*steadyAt))/(C*C);
   const vprime=-rho*speed/s.gamma,aprime=-alpha*rho/s.gamma*(1-2*(speed/C)**2);
   annot(project,s.b,[[vprime,'v′',vCol,55+48*Math.abs(vprime)],[aprime,'a′',aCol,104*Math.abs(aprime)/alpha],[-1,'force',forceCol,104]],ease(k,446,468)*(1-ease(j,2,29)));
   if(j>=72)drawMap(ctx,project,sheet,j);
   const edge=Math.round(960*ease(j,0,71));
   final.globalAlpha=1;final.drawImage(desk,edge/2,0);
   if(edge){const img=await readImage('data:image/jpeg;base64,'+leftImage);
     final.drawImage(img,edge-960,0,960,1080);
     final.fillStyle='rgba(38,47,47,.68)';final.fillRect(edge-2,0,4,1080);
     final.fillStyle='#f5f1df';final.fillRect(edge-1,0,2,1080);}
   return film.toDataURL('image/jpeg',.975).split(',')[1];
 };
}

