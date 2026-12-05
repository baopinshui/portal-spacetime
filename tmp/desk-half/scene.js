(() => {
 const pi=Math.PI,rad=pi/180,R=1.55,h=.41,Y=2.32,bend=pi*h,perimeter=4*R+2*pi;
 const ease=(a,b,t)=>{const u=Math.min(1,Math.max(0,(t-a)/(b-a)));return u*u*(3-2*u);};
 const travel=(a,b,t,r=.18)=>{const x=Math.min(1,Math.max(0,(t-a)/(b-a)));return x<r?x*x/(2*r*(1-r)):x>1-r?1-(1-x)**2/(2*r*(1-r)):(x-r/2)/(1-r);};
 const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k),mix=(a,b,w)=>add(a,mul(sub(b,a),w));
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>mul(a,1/Math.hypot(...a));
 const polar=(p,az,alt,d)=>add(p,mul([Math.sin(az)*Math.cos(alt),-Math.cos(az)*Math.cos(alt),Math.sin(alt)],d));
 const shot=(eye,target,fov)=>({eye,target,fov});
 const blend=(a,b,u)=>shot(mix(a.eye,b.eye,u),mix(a.target,b.target,u),a.fov+(b.fov-a.fov)*u);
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
   let eye=[0,0,0],aim=[0,0,0];
   for(const [i,w] of [[-2,.075],[-1,.24],[0,.37],[1,.24],[2,.075]]){
     const u=growth(k-6+i*4),[p,n]=rim(u+.045+.015*Math.sin(u*2*pi-.5));
     const [q,m]=rim(growth(k+1+i*2));
     eye=add(eye,mul(add(p,mul(n,1.37+.28*Math.cos(2*pi*u))),w));
     aim=add(aim,mul(add(q,mul(m,-.16)),w));
   }
   const u=growth(k);eye[2]=.045+.12*Math.cos(u*2*pi);aim[2]=.04+.10*(1-2*ease(317,382,k))*(1-u);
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
   cam=blend(cam,gate,ease(213,311,k));
   cam=blend(cam,orbit(k),ease(295,341,k));
   // Exit the inter-sheet gap at the open edge before climbing above the sheet.
   cam=blend(cam,gate,ease(624,656,k));
   const high=shot([-.85,-3.05,3.9],[-.47,-.96,.19],53);
   cam=blend(cam,high,ease(651,695,k));
   const head=stroke(k),behind=stroke(k-6);
   const inward=add(behind.p,[-.92,.28+.65*behind.n[1],1.37*behind.n[2]]);
   const look=mix(behind.p,head.p,.76);look[0]+=.035;
   cam=blend(cam,shot(inward,look,63),ease(698,756,k));
   // Pull back below the stock first; cross its height only beyond the free edge.
   cam=blend(cam,shot([-1.25,-4.7,-1.42],[.25,-1.2,-.31],53),ease(875,912,k));
   const open=ease(963,1103,k),wideFocus=mix([0,.70,.24],[0,Y+bend/2,h+.045],open);
   wideFocus[1]+=.56*rise;wideFocus[2]-=1.62*rise;
   // Round the free edge before rising; frame both openings from above and to one side.
   cam=blend(cam,shot(polar(wideFocus,az-.90,(34+14*open)*rad,13.4+1.1*open),wideFocus,37),ease(909,959,k));
   // Keep the free corners in frame during both hinge swings.
   const fit=ease(1,32,k)*(1-ease(183,212,k))+ease(912,958,k)*(1-ease(1099,1123,k));
   if(fit>0){
     const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),up=[-r[1]*f[2],r[0]*f[2],r[1]*f[0]-r[0]*f[1]];
     const dist=Math.hypot(...sub(cam.eye,cam.target)),slope=Math.tan(cam.fov*.5*rad),angle=pi*fold;let required=dist;
     for(const s of [-2*Y,...Array.from({length:17},(_,i)=>bend*i/16),bend+2*Y]){
       const arc=Math.max(0,Math.min(bend,s)),half=angle*arc/(2*bend),l=arc*(half<1e-6?1:Math.sin(half)/half);
       const y=Y+l*Math.cos(half)+(s-arc)*Math.cos(2*half),z=.045+(k>=955?-1:1)*(-h+l*Math.sin(half)+(s-arc)*Math.sin(2*half));
       for(const x of [-3.6,3.6]){const q=sub([x,y,z],cam.target);required=Math.max(required,Math.abs(dot(q,up))/(slope*.88)-dot(q,f),Math.abs(dot(q,r))/(slope*16/9*.93)-dot(q,f));}
     }
     cam.eye=sub(cam.eye,mul(f,(required-dist)*fit));
   }
   cam.eye[2]+=lift;cam.target[2]+=lift;
   const origin=[0,Y+bend/2,.045-h],view=sub(cam.eye,cam.target);
   const aim=mix(cam.target,mix(origin,cam.target,.5),ease(0,36,k));
   const entry=1-ease(160,316,k),exit=ease(895,965,k);
   cam.target=aim;
   cam.eye=add(aim,view.map((v,i)=>v*(.5+.5*entry+.24*exit)));

   return {cam,fold,lift};
 }
 window.drawNext=k=>{
   const {cam,fold,lift}=camera(k);
   window.showPaper=true;window.filmCamera=cam;
   window.paperState={fold,lift,downward:k>=955,cut:ease(221,288,k),arc:travel(318,384,k),sweep:growth(k),guide:1-ease(634,663,k),ink:ink(k)};
   return portalEmbedding.renderFrame(0,1920,1080);
 };
})();
