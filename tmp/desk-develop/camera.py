from pathlib import Path
d=Path('tmp/desk-develop');p=Path('tmp/desk-half/scene.js');s=p.read_text(encoding='utf-8-sig')
a=s.index(' const blend=');b=s.index(' // The stadium',a)
s=s[:a]+''' function blend(a,b,u){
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
'''+s[b:]
# Avoid secondary tightening after the subject is already well framed.
s=s.replace('const entry=1-ease(160,316,k),exit=ease(895,965,k);','const entry=1-ease(62,288,k),exit=ease(869,985,k);')
s=s.replace('ease(213,311,k)','ease(179,314,k)').replace('ease(295,341,k)','ease(286,350,k)').replace('ease(651,695,k)','ease(643,703,k)').replace('ease(698,756,k)','ease(689,759,k)').replace('ease(875,912,k)','ease(870,930,k)').replace('ease(909,959,k)','ease(899,982,k)')
a=s.index('   let eye=[0,0,0]')
b=s.index('   return shot(eye,aim,59);',a)
s=s[:a]+'''   const u=growth(k),theta=2*pi*u+.16;
   let aim=[0,0,0];
   for(const [i,w] of [[-2,.075],[-1,.24],[0,.37],[1,.24],[2,.075]]){
     const [p,n]=rim(growth(k+1+i*4));aim=add(aim,mul(add(p,mul(n,-.12)),w));
   }
   aim[2]=.04+.10*(1-2*ease(317,382,k))*(1-u);
   const eye=add(aim,[(1.76+.12*Math.cos(theta))*Math.sin(theta),-(1.76+.12*Math.cos(theta))*Math.cos(theta),.08*Math.cos(theta)]);
'''+s[b:]
a=s.index('   const fit=')
b=s.index('   cam.eye[2]+=lift;',a)
s=s[:a]+'''   // Leave a fixed headroom margin while swinging the hinge.
   const margin=.085*ease(3,100,k)*(1-ease(160,240,k))+.14*ease(903,989,k)*(1-ease(1048,1123,k));
   cam.eye=add(cam.target,mul(sub(cam.eye,cam.target),1+margin));
'''+s[b:]
a=s.index(' window.drawNext=k=>')
s=s[:a]+'''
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
 window.drawNext=frame=>{
   let cam,state;
   if(frame<sectionStart){
     const k=sourceTime(frame),view=camera(k);
     cam=view.cam;state={fold:view.fold,lift:view.lift,downward:k>=955,cut:ease(221,288,k),arc:travel(318,384,k),sweep:growth(k),guide:1-ease(634,663,k),ink:ink(k)};
   }else({cam,state}=demonstrate(frame));
   window.showPaper=true;window.filmCamera=cam;window.paperState=state;
   return portalEmbedding.renderFrame(0,1920,1080);
 };
})();
'''
(d/'scene.js').write_text(s,encoding='utf8')


