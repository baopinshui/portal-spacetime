window.startOrbit=function(previous){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const norm=v=>{const m=Math.hypot(...v);return v.map(i=>i/m);},crossv=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
 function renderView(state,yaw,pitch,fov,time,w,h){
  const f=[Math.cos(pitch)*Math.cos(yaw),Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch)];
  const right=norm(crossv(f,[0,0,1])),up=crossv(right,f);
  const E=[right,up,f].map(v=>[0,...v]);
  PortalStudioCore.install(camera,{state,side:0,E,mode:'static',coordinateTime:time,properTime:time,U:[1,0,0,0]});
  settings.fov=fov;
  draw({rect:[0,0,w,h],origin:[0,0],size:[w,h]},true);
 }
 function param(h){if(params.h!==h||params.a!==.36)setParameters({R:2,h,a:.36},false);}
 const out=document.createElement('canvas'),ctx=out.getContext('2d');

 const surface=boundSurface(),pi=Math.PI;
 const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*x*(10+x*(-15+6*x));};
 const mix=(x,y,t)=>x+(y-x)*t,blend=(p,q,t)=>p.map((v,i)=>mix(v,q[i],t));
 const a=.36,R=2,hFinal=2.28;
 const scale=.34/.3,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
 const origin=[1,2*15.34-16.36,2*7.8372-midZ];
 const toPrior=p=>p.map((v,i)=>origin[i]+scale*v);
 const folded=p=>toPrior([-p[0],p[1],-p[2]]);
 const coneCenter=[-2,0,.48];
 const cone=coneDemonstration(coneCenter,folded,.36,.6);
 const swap=document.createElement('canvas');swap.width=1920;swap.height=1080;const sc=swap.getContext('2d');
 out.width=1920;out.height=1080;
 param(hFinal);
 const period=4*R+2*pi*(hFinal-a),initial={chart:1,pair:0,q:[0,0,0]},closure=geometry.advance(initial,[1,0,0],period);
 if(!closure.ok||closure.state.chart!==1||Math.hypot(...closure.state.q)>3e-5||Math.hypot(closure.dir[0]-1,closure.dir[1],closure.dir[2])>3e-5)throw Error('bound orbit closure: '+JSON.stringify(closure));
 window.orbitFrame=n=>{
   const split=ease((n-203)/62),left=Math.round(960*split),w=1920-left;
   const h=mix(.6,hFinal,ease((n-32)/47));
   const pull=ease((n-15)/63),turn=ease((n-70)/419);
   const look=blend([2,0,-.48],[0,0,-.04],pull);
   const az=-1.25+.22*turn,elev=-.86-.07*turn,range=mix(.585,8.90+.6*split,pull);
   const dir=norm(blend(norm([.20,-.27,-.48]),[Math.cos(az)*Math.cos(elev),Math.sin(az)*Math.cos(elev),Math.sin(elev)],pull));
   const cam={target:look,eye:look.map((x,i)=>x+range*dir[i]),fov:mix(52,42,pull)};
   const tau=Math.max(0,n-79);
   const lap=tau<14?(tau*tau/(2*14))/115:(tau-7)/115;
   const z=ease((n-221)/255),yaw=mix(3.065,2.94,z),pitch=mix(-.16,-.32,z);
   if(left){
     const fov=Math.exp(mix(Math.log(78),Math.log(13),z));
     renderView({chart:1,pair:0,q:[1.38,0,.72*hFinal]},yaw,pitch,fov,350+n/60,960,1080);
     ctx.drawImage(canvas,Math.floor((960-left)/2),0,left,1080,0,0,left,1080);
   }
   ctx.drawImage(surface(n,w,cam,h,lap,ease((n-229)/27),yaw,pitch),left,0);
   if(n<59){
     sc.clearRect(0,0,1920,1080);
     const virtual=225-125*ease(n/49);
     cone(sc,virtual,{eye:toPrior(cam.eye),target:toPrior(cam.target),fov:cam.fov});
     ctx.globalAlpha=1-ease((n-28)/30);ctx.drawImage(swap,0,0);ctx.globalAlpha=1;
   }
   if(left){ctx.fillStyle='#f4f3e9';ctx.fillRect(left-2,0,4,1080);}
   if(n>=245){
     ctx.save();ctx.globalAlpha=ease((n-245)/25);ctx.font='italic 35px Cambria Math';ctx.textAlign='center';ctx.fillStyle='#d7e3df';ctx.fillText('h = 2.28 m  >  R = 2 m',left+w/2,100);ctx.restore();
   }
   window.frameDiagnostics={n,R,a,h,lap,left,closure:Math.hypot(...closure.state.q),period};
   return out.toDataURL('image/jpeg',.972).split(',')[1];
 };
  return {frames:490,period,closureError:Math.hypot(...closure.state.q)};
};

