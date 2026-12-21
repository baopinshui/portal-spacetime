 const labels={};
 window.loadLabels=async data=>{await Promise.all(Object.entries(data).map(async([k,url])=>{const img=new Image();img.src=url;await img.decode();labels[k]=img;}));};
 function glyph(name,x,y,align=.5){
   const im=labels[name];ctx.save();ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;
   ctx.drawImage(im,x-align*im.width,y-im.height/2);ctx.restore();
 }
 function line(points,color,width=3){
   ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.lineJoin='round';
   ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();
 }
 function arrow(p,q,color){
   const d=unit(sub(p,q)),n=[-d[1],d[0]];
   line([add(q,add(mul(d,11),mul(n,4))),q,add(q,sub(mul(d,11),mul(n,4)))],color,2.8);
 }
 const gold='#ffe185',green='#ade34a',red='#ff6360';
 const sample=(fn,n=42)=>Array.from({length:n},(_,i)=>fn(i/(n-1)));
 function notes(P,k){
   const cyl=(x,t)=>P([x,-1+h*Math.cos(t),.045+h*Math.sin(t)]);
   const cap=(b,t)=>{const rho=1-h*Math.cos(t);return P([-R-rho*Math.sin(b),-rho*Math.cos(b),.045+h*Math.sin(t)]);};
   function lead(from,via,to,col){line([from,via,to],'#243136',6);line([from,via,to],col,3.3);ctx.fillStyle=col;ctx.beginPath();ctx.arc(...to,5,0,2*pi);ctx.fill();}
   function mark(key,path,t,dx,dy,double=false){
     line(path,'rgba(44,44,36,.92)',6.8);line(path,gold,3.3);
     if(double){for(const idx of [0,path.length-1]){const p=path[idx],q=path[idx?idx-1:1],u=unit(sub(p,q)),n=[-u[1]*7,u[0]*7];line([sub(p,n),add(p,n)],gold,3);}}
     else arrow(path.at(-3),path.at(-1),gold);
     const p=path[Math.round(t*(path.length-1))];glyph(key,p[0]+dx,p[1]+dy);
   }
   ctx.globalAlpha=ease(291,327,k);glyph('general',960,129);
   ctx.globalAlpha=ease(329,364,k);
   lead([286,329],[424,329],cyl(.42,1.35),green);glyph('cyl',261,267);
   ctx.globalAlpha=ease(346,382,k);
   lead([1658,320],[1497,320],cap(.54,1.48),red);glyph('cap1',1450,205,0);glyph('cap2',1450,262,0);
   ctx.globalAlpha=ease(362,398,k);
   mark('x',sample(t=>cyl(.12+.94*t,-.36)),.50,0,25);
   function angle(key,center,point,end,color,fill,offset){
     const q=point(0,1),r=point(end,1),arc=sample(u=>point(u*end,.67));
     ctx.beginPath();ctx.moveTo(...center);arc.forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.fillStyle=fill;ctx.fill();
     for(const path of [[q,center,r],arc]){
       line(path,'rgba(20,33,35,.95)',8.2);line(path,color,4.5);
     }
     ctx.fillStyle=color;ctx.beginPath();ctx.arc(...center,5,0,2*pi);ctx.fill();
     const m=point(end*.5,.89);glyph(key,m[0]+offset[0],m[1]+offset[1]);
   }
   const cyan='#a2edff',purple='#eec0ff';
   // Theta uses the inward radial direction as its zero on both meridians.
   const sx=1.49;
   const section=(theta,r)=>P([sx,-1+r*h*Math.cos(theta),.045+r*h*Math.sin(theta)]);
   const h0=section(0,0),h1=section(0,1);
   angle('theta',h0,section,1.27,cyan,'rgba(24,169,211,.50)',[-10,-24]);
   const b=.0;
   const endSection=(theta,r)=>{const rho=1-r*h*Math.cos(theta);
     return P([-R-rho*Math.sin(b),-rho*Math.cos(b),.045+r*h*Math.sin(theta)]);};
   const rc=endSection(0,0);
   angle('theta',rc,endSection,1.27,cyan,'rgba(24,169,211,.50)',[22,-11]);
   ctx.globalAlpha=ease(375,410,k);
   // The azimuth is measured in the equatorial plane. Both rays end on the
   // actual waist (rho=a-h), and the terminal meridian is the visible cut.
   const a=1,cutBeta=1.52,zMid=.045;
   const radial=(beta,r,z=zMid)=>P([-R-r*Math.sin(beta),-r*Math.cos(beta),z]);
   const axis=radial(0,0),center=radial(cutBeta,a);
   const waist=(beta,f)=>radial(beta,f*(a-h));
   const waistCurve=sample(t=>waist(cutBeta*t,1));
   line(waistCurve,'rgba(61,39,65,.82)',5);line(waistCurve,purple,2.4);
   angle('beta',axis,waist,cutBeta,purple,'rgba(152,75,197,.32)',[-9,57]);
   ctx.globalAlpha=ease(383,422,k);
   // Mark the axis and center explicitly. The two dimensions share the
   // true center of the tube's meridional semicircle.
   ctx.save();ctx.setLineDash([9,8]);
   line([radial(0,0,zMid-.55),radial(0,0,zMid+.55)],'rgba(245,231,203,.76)',2.6);
   ctx.restore();
   const upper=radial(cutBeta,a,zMid+h);
   mark('a',[axis,mix(axis,center,.53),center],.5,5,-27,true);
   mark('h',[center,mix(center,upper,.5),upper],.5,28,0,true);
   mark('h',[h0,mix(h0,h1,.5),h1],.5,-10,30,true);
   for(const pt of [axis,center]){
     ctx.beginPath();ctx.arc(...pt,5.6,0,2*pi);ctx.fillStyle=gold;ctx.fill();ctx.lineWidth=2.5;ctx.strokeStyle='#332c21';ctx.stroke();
   }
   ctx.globalAlpha=1;

 }
 window.drawNext=k=>{
   const unroll=1-ease(13,91,k),rise=Math.sin(pi*unroll);
   const aim2=model([.5,-1.06+.71*unroll,.045+.25*unroll-.91*rise],lift);
   const side=shot(polar(aim2,(105-13*unroll)*rad,(22+17*unroll)*rad,2.28+.30*unroll+.58*rise),aim2,38);
   const wideAim=model([.12,.07,.105],lift);
   const wide=shot(polar(wideAim,145*rad,30*rad,6.65),wideAim,39);
   const closeAim=model([-.48,-.63,.045],lift);
   const close=shot(add(closeAim,mul(unit([1.03,.89,.45]),2.98)),closeAim,36);
   const cam=blend(blend(side,wide,ease(44,145,k)),close,ease(194,294,k));
   const fw=unit(sub(cam.target,cam.eye)),rr=unit([fw[1],-fw[0],0]),vv=[rr[1]*fw[2],-rr[0]*fw[2],rr[0]*fw[1]-rr[1]*fw[0]];
   const P=p=>{const rel=sub(model(p,lift),cam.eye),sc=540/Math.tan(cam.fov*rad/2)/dot(fw,rel);return [960+sc*dot(rr,rel),540-sc*dot(vv,rel)];};
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,observer:[unroll,0,0,1]};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   const restore=ease(59,109,k),hide=ease(295,337,k);
   function pass(flags,alpha){Object.assign(state,flags);ctx.globalAlpha=alpha;ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);}
   if(restore<1){
     pass({stripOnly:true},1);const amount=1-ease(0,22,k);
     if(amount){ctx.globalAlpha=amount;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 90px "Microsoft YaHei"';ctx.fillStyle='#302e2c';ctx.fillText('?',...P([.5,-1+Math.PI*h/2,.045+h]));}
   }
   if(restore>0&&hide<1)pass({stripOnly:false,focusOnly:false},restore);
   if(hide>0)pass({stripOnly:false,focusOnly:true,gridStrength:ease(313,365,k)},hide);
   if(k>291)notes(P,k);ctx.globalAlpha=1;return composite;
 };
})();
