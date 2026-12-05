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

 const labels={};
 window.loadLabels=async data=>{await Promise.all(Object.entries(data).map(async([k,url])=>{const img=new Image();img.src=url;await img.decode();labels[k]=img;}));};
 function glyph(name,x,y,align=.5){
   if(['cyl','cap1','cap2'].includes(name))return;const im=labels[name];ctx.save();ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;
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
 function notes(P,visibility,detail,rise){
   const cyl=(x,t)=>P([x,-1+h*Math.cos(t),.045+h*Math.sin(t)]);
   const cap=(b,t)=>{const rho=1-h*Math.cos(t);return P([-R-rho*Math.sin(b),-rho*Math.cos(b),.045+h*Math.sin(t)]);};
   function lead(from,via,to,col){line([from,via,to],'#243136',6);line([from,via,to],col,3.3);ctx.fillStyle=col;ctx.beginPath();ctx.arc(...to,5,0,2*pi);ctx.fill();}
   function mark(key,path,t,dx,dy,double=false){
     line(path,'rgba(44,44,36,.92)',6.8);line(path,gold,3.3);
     if(double){for(const idx of [0,path.length-1]){const p=path[idx],q=path[idx?idx-1:1],u=unit(sub(p,q)),n=[-u[1]*7,u[0]*7];line([sub(p,n),add(p,n)],gold,3);}}
     else arrow(path.at(-3),path.at(-1),gold);
     const p=path[Math.round(t*(path.length-1))];glyph(key,p[0]+dx,p[1]+dy);
   }
   ctx.globalAlpha=visibility;glyph('general',960,129);
   ctx.globalAlpha=visibility;
   lead([286,329],[424,329],cyl(.42,1.35+.16*rise),green);glyph('cyl',261,267);
   ctx.globalAlpha=visibility;
   lead([1658,320],[1497,320],cap(.54,1.48+.045*rise),red);glyph('cap1',1450,205,0);glyph('cap2',1450,262,0);
   ctx.globalAlpha=detail;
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
   ctx.globalAlpha=detail;
   // The azimuth is measured in the equatorial plane. Both rays end on the
   // actual waist (rho=a-h), and the terminal meridian is the visible cut.
   const a=1,cutBeta=1.52,zMid=.045;
   const radial=(beta,r,z=zMid)=>P([-R-r*Math.sin(beta),-r*Math.cos(beta),z]);
   const axis=radial(0,0),center=radial(cutBeta,a);
   const waist=(beta,f)=>radial(beta,f*(a-h));
   const waistCurve=sample(t=>waist(cutBeta*t,1));
   line(waistCurve,'rgba(61,39,65,.82)',5);line(waistCurve,purple,2.4);
   angle('beta',axis,waist,cutBeta,purple,'rgba(152,75,197,.32)',[-9,57]);
   ctx.globalAlpha=detail;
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

 // Compose the typeset fragments on the same baselines as the preceding cut.
 function segment(im,l,r,x,y){ctx.save();ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;ctx.drawImage(im,l,0,r-l,im.height,x,y,r-l,im.height);ctx.restore();}
 function metric(oldKey,newKey,x,y){
   const old=labels[oldKey],fresh=labels[newKey];
   segment(fresh,0,70,x,y);segment(old,88,126,x+75,y);
   segment(old,130,old.width,x+337,y);segment(fresh,122,334,x+122,y);
 }
 const closeAim=model([-.48,-.63,.045],lift);
 const close=shot(add(closeAim,mul(unit([1.03,.89,.45]),2.98)),closeAim,36);
 const wideAim=model([.05,.13,.12],lift);
 window.drawNext=k=>{
   const pull=ease(5,233,k),restore=ease(57,182,k);
   const visibility=1-ease(642,666,k),detail=1-ease(12,90,k);
   // The moving wide pose is the destination of the pullback, so angular
   // velocity carries straight through the subtitle boundary.
   const orbitFrame=k;
   const az=(143+21*travel(0,790,orbitFrame,.16))*rad;
   const wide=shot(polar(wideAim,az,35*rad,6.25),wideAim,39);
   const slide=.09*(orbitFrame-667)/540;
   const eye=model([-.63+slide,1.90,1.52],lift),aim=model([.03,-.60,.12],lift);
   const inside=shot(eye,aim,48);
   const cam=blend(wide,inside,ease(505,729,orbitFrame));
   const fw=unit(sub(cam.target,cam.eye)),rr=unit([fw[1],-fw[0],0]);
   const vv=[rr[1]*fw[2],-rr[0]*fw[2],rr[0]*fw[1]-rr[1]*fw[0]];
   const P=p=>{const rel=sub(model(p,lift),cam.eye),sc=540/Math.tan(cam.fov*rad/2)/dot(fw,rel);return [960+sc*dot(rr,rel),540-sc*dot(vv,rel)];};
   const state={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,observer:[0,0,0,1],gridStrength:visibility};
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   function pass(focus,alpha){
     state.focusOnly=focus;ctx.globalAlpha=alpha;ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);
   }
   if(restore<1)pass(true,1);
   if(restore>0)pass(false,restore);
   if(visibility>0){
     // The desk stationery crosses behind the white equations during the orbit.
     ctx.globalAlpha=pull*visibility;
     const shade=ctx.createLinearGradient(0,0,0,385);
     shade.addColorStop(0,'rgba(10,15,17,.34)');shade.addColorStop(.63,'rgba(10,15,17,.29)');shade.addColorStop(1,'rgba(10,15,17,0)');
     ctx.fillStyle=shade;ctx.fillRect(0,0,1920,385);
     notes(P,visibility,detail,pull);
     ctx.globalAlpha=visibility;
     metric('cyl','newcyl',65,267-labels.cyl.height/2);
     metric('cap1','newcap',1370,205-labels.cap1.height/2);
     segment(labels.cap2,0,labels.cap2.width,1370,262-labels.cap2.height/2);
   }
   ctx.globalAlpha=1;return composite;
 };
})();
