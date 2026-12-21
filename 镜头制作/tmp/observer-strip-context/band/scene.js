(() => {
 const pi=Math.PI,rad=pi/180,R=1.55,h=.41,Y=2.32,bend=pi*h,perimeter=4*R+2*pi;
 const ease=(a,b,t)=>{const u=Math.min(1,Math.max(0,(t-a)/(b-a)));return u*u*(3-2*u);};
 const travel=(a,b,t,r=.18)=>{const x=Math.min(1,Math.max(0,(t-a)/(b-a)));return x<r?x*x/(2*r*(1-r)):x>1-r?1-(1-x)**2/(2*r*(1-r)):(x-r/2)/(1-r);};
 const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k),mix=(a,b,w)=>add(a,mul(sub(b,a),w));
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>mul(a,1/Math.hypot(...a));
 const polar=(p,az,alt,d)=>add(p,mul([Math.sin(az)*Math.cos(alt),-Math.cos(az)*Math.cos(alt),Math.sin(alt)],d));
 const shot=(eye,target,fov)=>({eye,target,fov});
 function blend(a,b,u){
   if(u<=0)return a;if(u>=1)return b;
   const va=sub(a.eye,a.target),vb=sub(b.eye,b.target);
   const da=Math.hypot(...va),db=Math.hypot(...vb);
   const yaw=v=>Math.atan2(v[0],-v[1]),aa=yaw(va),delta=yaw(vb)-aa;
   const az=aa+u*Math.atan2(Math.sin(delta),Math.cos(delta));
   const el=(1-u)*Math.asin(va[2]/da)+u*Math.asin(vb[2]/db);
   const target=mix(a.target,b.target,u),fov=a.fov+(b.fov-a.fov)*u;
   const frameA=da*Math.tan(a.fov*rad/2),frameB=db*Math.tan(b.fov*rad/2);
   const dist=frameA*Math.pow(frameB/frameA,u)/Math.tan(fov*rad/2);
   return shot(polar(target,az,el,dist),target,fov);
 }
 // The stadium is parameterized by arc length. Ease the camera around the ends
 // by averaging nearby poses independently for the position and gaze.
 function rim(turn){
   let s=((turn%1+1)%1)*perimeter;
   if(s<R)return [[s,-1,0],[0,-1,0]];
   s-=R;if(s<pi){const a=s-pi/2;return [[R+Math.cos(a),Math.sin(a),0],[Math.cos(a),Math.sin(a),0]];}
   s-=pi;if(s<2*R)return [[R-s,1,0],[0,1,0]];
   s-=2*R;if(s<pi){const a=s+pi/2;return [[-R+Math.cos(a),Math.sin(a),0],[Math.cos(a),Math.sin(a),0]];}
   return [[-R+s-pi,-1,0],[0,-1,0]];
 }
 const growth=k=>travel(384,644,k,.16), ink=k=>travel(700,871,k,.21);
 function orbit(k){
   const u=growth(k),theta=2*pi*u+.16;
   let aim=[0,0,0];
   for(const [i,w] of [[-2,.075],[-1,.24],[0,.37],[1,.24],[2,.075]]){
     const [p,n]=rim(growth(k+1+i*4));aim=add(aim,mul(add(p,mul(n,-.12)),w));
   }
   aim[2]=.04+.10*(1-2*ease(317,382,k))*(1-u);
   const eye=add(aim,[(1.76+.12*Math.cos(theta))*Math.sin(theta),-(1.76+.12*Math.cos(theta))*Math.cos(theta),.08*Math.cos(theta)]);
   return shot(eye,aim,59);
 }
 function stroke(k){
   const sigma=-1.12+ink(k)*(2.24+bend),a=Math.max(0,Math.min(pi,sigma/h));
   return {p:[.64*(sigma-bend/2),sigma<0?-1+sigma:sigma>bend?-1-(sigma-bend):-1+h*Math.sin(a),h*Math.cos(a)+.045],n:[0,Math.sin(a),Math.cos(a)]};
 }
 function camera(k){
   const fold=ease(14,205,k)*(1-ease(963,1103,k)),lift=6.2*ease(16,210,k)-1.38*ease(874,960,k)-5.27*ease(1031,1110,k);
   const az=(-4+2.15*716/60+.64*(3735+k)/60+1.51*1.8)*rad+Math.atan2(-1.13,.08);
   const flat=[0,Y+bend/2,-h-.112],rise=Math.sin(pi*fold),focus=mix(flat,[0,.68,1.15],ease(6,208,k));
   focus[1]+=.34*rise;focus[2]+=2.48*rise;
   const u=ease(6,208,k);
   let cam=shot(polar(focus,az,(45-13*u)*rad,17.8-4.5*u),focus,37);
   const gate=shot([.4,-3.65,.19],[.04,-.89,0],52);
   cam=blend(cam,gate,ease(179,314,k));
   cam=blend(cam,orbit(k),ease(286,350,k));
   // Exit the inter-sheet gap at the open edge before climbing above the sheet.
   cam=blend(cam,gate,ease(624,656,k));
   const high=shot([-.85,-3.05,3.9],[-.47,-.96,.19],53);
   cam=blend(cam,high,ease(643,703,k));
   const head=stroke(k),behind=stroke(k-6);
   const inward=add(behind.p,[-.92,.28+.65*behind.n[1],1.37*behind.n[2]]);
   const look=mix(behind.p,head.p,.76);look[0]+=.035;
   cam=blend(cam,shot(inward,look,63),ease(689,759,k));
   // Pull back below the stock first; cross its height only beyond the free edge.
   cam=blend(cam,shot([-1.25,-4.7,-1.42],[.25,-1.2,-.31],53),ease(870,930,k));
   const open=ease(963,1103,k),wideFocus=mix([0,.70,.24],[0,Y+bend/2,h+.045],open);
   wideFocus[1]+=.56*rise;wideFocus[2]-=1.62*rise;
   // Round the free edge before rising; frame both openings from above and to one side.
   cam=blend(cam,shot(polar(wideFocus,az-.90,(34+14*open)*rad,13.4+1.1*open),wideFocus,37),ease(899,982,k));
   // Keep the free corners in frame during both hinge swings.
   // Leave a fixed headroom margin while swinging the hinge.
   const margin=.085*ease(3,100,k)*(1-ease(160,240,k))+.14*ease(903,989,k)*(1-ease(1048,1123,k));
   cam.eye=add(cam.target,mul(sub(cam.eye,cam.target),1+margin));
   cam.eye[2]+=lift;cam.target[2]+=lift;
   const origin=[0,Y+bend/2,.045-h],view=sub(cam.eye,cam.target);
   const aim=mix(cam.target,mix(origin,cam.target,.5),ease(0,36,k));
   const entry=1-ease(62,288,k),exit=ease(869,985,k);
   cam.target=aim;
   cam.eye=add(aim,view.map((v,i)=>v*(.5+.5*entry+.24*exit)));

   return {cam,fold,lift};
 }

 // Monotone cubic retiming in sequence frames. Slower sections borrow time
 // from the opening sentence about developing the cylinder.
 const timeKeys=[[0,0],[165,178],[347,289],[495,404],[702,620],[825,704],[998,869],[1158,964],[1284,1123]];
 function sourceTime(frame){
   let j=0;while(j<timeKeys.length-2&&frame>timeKeys[j+1][0])j++;
   const speed=i=>(timeKeys[i+1][1]-timeKeys[i][1])/(timeKeys[i+1][0]-timeKeys[i][0]);
   function slope(i){if(i===0)return 1;if(i===timeKeys.length-1)return 0;return 2/(1/speed(i-1)+1/speed(i));}
   const [a,x]=timeKeys[j],[b,y]=timeKeys[j+1],u=(frame-a)/(b-a),v=1-u;
   return x*v*v*(1+2*u)+y*u*u*(3-2*u)+(b-a)*u*v*(v*slope(j)-u*slope(j+1));
 }
 const origin=[0,Y+bend/2,.045-h],model=(p,lift)=>mix(origin,add(p,[0,0,lift]),.5);
 const sectionStart=1284,home=camera(1123).cam;
 function demonstrate(frame){
   // Replay the downward hinge in reverse; both mouth halves meet on the original seam.
   const recover=ease(1290,1500,frame),k=1123-160*recover;
   const fold=1-ease(963,1103,k),lift=6.2-1.38*ease(874,960,k)-5.27*ease(1031,1110,k);
   const isolate=ease(1456,1586,frame),flatten=ease(1574,1786,frame);
   const rest=1-.967*isolate, approach=ease(1335,1593,frame);
   const wide=model([0,.63,-.08-1.4*Math.sin(pi*fold)],lift);
   const patch=model([0,-1+h+.14*flatten,.045+.14*flatten],lift);
   const target=mix(wide,patch,approach);
   const yaw=(-96-82*ease(1290,1625,frame)-4*ease(1660,1885,frame))*rad;
   const alt=(42-22*approach+14*flatten)*rad;
   const dist=(8.9*Math.pow(2.15/8.9,approach))*(1+.085*flatten);
   const dest=shot(polar(target,yaw,alt,dist),target,40);
   const cam=blend(home,dest,ease(sectionStart,1410,frame));
   return {cam,state:{fold,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:1,ghost:rest,flatten}};
 }
 const composite=document.createElement('canvas');
 composite.width=1920;composite.height=1080;
 const ctx=composite.getContext('2d',{alpha:false});
 const last=demonstrate(1944);
 const lift=last.state.lift-3.53;
 const startAim=model([.62,.14,.175],lift),endAim=model([.68,-.55,-.05],lift);
 const viewTurn=ease(104,963,962);
 const startCam=shot(polar(startAim,(-250+4.5*viewTurn)*rad,(46+4*viewTurn)*rad,6.38),startAim,38);
 const direction=unit([.21,.94,.53]),distance=2.58,fov=36;
 const finalCam=shot(add(endAim,mul(direction,distance)),endAim,fov);

 window.drawNext=k=>{
   const u=k+5,restore=.30+(ease(85,187,u)-.30)*ease(121,145,u),reveal=ease(293,365,k),unroll=ease(372,452,k);
   const aim1=model([.52,.04,.10],lift);
   const wide=shot(polar(aim1,96*rad,60*rad,6.15),aim1,39);
   const aim2=model([.5,-1.06+.71*unroll,.045+.25*unroll-.91*Math.sin(Math.PI*unroll)],lift);
   const side=shot(polar(aim2,(105-13*unroll)*rad,(22+17*unroll)*rad,2.28+.30*unroll+.58*Math.sin(Math.PI*unroll)),aim2,38);
   const cam=blend(blend(finalCam,wide,ease(106,277,u)),side,ease(279,373,k));
   const mark=ease(192,260,u)*(1-ease(527,566,k));
   const slide=-.84*ease(452,484,k)+1.83*ease(484,526,k)-.99*ease(526,561,k);
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,observer:[unroll,mark,slide,ease(299,359,k)]};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   if(restore<1){
     state.focusOnly=true;state.gridStrength=1-ease(90,177,u);
     const cut=portalEmbedding.renderFrame(0,1920,1080);
     if(restore===0)return cut;
     ctx.globalAlpha=1;ctx.drawImage(cut,0,0);state.focusOnly=false;
     const whole=portalEmbedding.renderFrame(0,1920,1080);
     ctx.globalAlpha=restore;ctx.drawImage(whole,0,0);ctx.globalAlpha=1;return composite;
   }
   if(reveal<1){const full=portalEmbedding.renderFrame(0,1920,1080);if(reveal<=0)return full;ctx.globalAlpha=1;ctx.drawImage(full,0,0);}
   state.stripOnly=true;const strip=portalEmbedding.renderFrame(0,1920,1080);
   if(reveal<1){ctx.globalAlpha=reveal;ctx.drawImage(strip,0,0);}else{ctx.globalAlpha=1;ctx.drawImage(strip,0,0);}
   const mystery=ease(543,577,k);
   if(mystery>0){
     const p=model([.5,-1+Math.PI*h/2,.045+h],lift);
     const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),v=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],rel=sub(p,cam.eye);
     const scale=540/Math.tan(cam.fov*rad/2)/dot(f,rel);
     ctx.globalAlpha=mystery;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 90px "Microsoft YaHei"';ctx.fillStyle='#302e2c';ctx.fillText('?',960+dot(rel,r)*scale,540-dot(rel,v)*scale);ctx.globalAlpha=1;
   }
   return composite;
 };
})();
