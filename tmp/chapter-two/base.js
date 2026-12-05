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
 const mark=new Image();mark.src='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAXwAAAF8CAYAAADM5wDKAAAZyElEQVR4nO3dT4xkR2HH8V/V654/C9bsP8fexVgCK4vi5OYcDFISkHFQHIhJcku8WJHsIIThwAVxQuREIuVMIogBeyFcosghJiAT4RDZ8cXKBZmwwrZw7F3iZD2eXdkz0/1eVQ7dvdsz0z3Tf96fqlffjzSHVb9+r3a1+nbN6+4qCQAAAAAAAJExCz7PDn8mccMfAMDiGu9sptleJMzwWADAfCrr7Kwz/NFxXpLO3nTqfbbj7nJO9xnjVwaPmJ6x+p7L7fOXrl352aTnAQCmqryzswTfavirw9mNjQ8bYz9vpd/OjFnpae/vFKuSnPc9J/3Ye/eXl7a2frj/HACAA2rp7FHBN5L8mTM6prdPfKVrzSe8pKveqeeV32yMjhkjeS8n6ZL38lJnw1p1JfWcf0zHNj91+bLeHp1r7n8GAGi32jp7WPCtJH/7xsZ7cmO+2zX2zre8d4X3/reyzH6k0zG/m3V083AghaRnXKF/zgv/VJG7//XenLLW9r1/oePdx17Z2np5eD1m+gAwUGtnpwXfSDJ3Sdml4yd+smLMuS3n+meN7f7F6or+uNMdHOX3vZCYwekuukKf393VD4uif8rabs/7i+fe3Pz1f7sxCKIPIHVGkr1LsmV19uybm7/xvFRoMMs/MNOf9pEfK8ld2jjx1RVjzl11rv9ea7vfX1/XH3e6ct6rGP564cd+Cu+Ve69zxuof14/pwU63+7pz/VVjzl3cOPF1DUJvtPjHQQGgLTqSijI7e2njxFc16OzEtk8KbyapeNfGxgetzX607Vx+s7WdH6yt693WKvdenSP+FqMBZsbooZ1tfTvP8zPWdradv3B5a/P88BqjwwAgNV1J/VuPH39wxdhvvO1cftrazlNr67ptwc5+J8/z09Z2cld86LWtrac1bPn4c6bN8I0z9ouSfG5k/qq7MnPsRyc1krz3+vLqqn7N2s4V5/pr1jxwZuPE48NBjA4DgJSMYn++a+w3cu/znpT99crqzLGX9nV2ZVV3GGt2JG8G7Z7Y1v3Bt5KKszedOpdJH7jqvf8d28k+2u2qmHEQ4yfykk7L6om1dd1hbfcNog8gbaPYP9A19rHC++It77Ovr62Z+zqdmWM/YjUI6Wlr9dmVbnbVe2+lD5y96dQ53WjsnuMP/jnzd3eMWdn13t3XyRa+7zIYjNdtlugDSN547B8fxt4+urZm/qjTnTv2I1aDWf49NtNJ711hzIoyf/fYw3uOPcj4e3uSbjFGH8kyGe8XLnKmwZsMRB9AwiqJvXTjbsrt1ur9Waa3vFdm/L3Tjj3I+1Un6R2STg87vEyNiT6AhFUW+xEvyRqjXzFGuSTrtTrpuGlv2koavAtcHHbAHIg+gARVHvtxhY7+Nu1BxuxK5QZfIvoAklJr7KWx4A8bvt+UWzrmqVVJl73XM66QN6a0r8YSfQAJqC32XoNgbjqnZ4tCx4yR83pq0rH7gz/oemGec973nDH2ybwovbxEH0CL1Tqzd5KMMXrOFfqFZLve94rCPDf28HWTgp9dunblYiE9u2GM+X6RFy8VxfWvxpaF6ANooVpjP77cwt/1+0V30MtnL127clE6mO1pb9p6492XupK54r3/XK8nGSO//9lLIvoAWqT2e/Z9SR1j9Gje15NF4TeMMc67L2nKsjWTgl9Iyl7b2nq65/w3T1rb+dci7z+ys6PMmNJ3MiH6AFqg9pm9k7RijP6h39cXdnvDdXT8N6etoyMdvkGuPbu1+XDP+4unrO0+mvfzh3a29Ut5WWP49A4ADNQee2kQxL/t9/TJ3m6+ak3He3/x1q3Nh3XIzldTb+lI0vNS3vXu9/rev3CLtZ1v53n++9vbetU5ZUQfABq5Z2+M0SO9XX16dzc/ZkzHeP9y37vfe/7GrH7mWzojTpJe2dp6yb5z8zd3nb9wxtrOi871798h+gCS10jsrTF6ZHdHX+v389ut7TjvX869u+f1ra2XhodOves+1ybmZzZOPL5mzQNvONe/w9ruE8O1mwvvlS3917mh0GCN51ed0/0723rRuf5Ja7s7rKcPIAyNx/6MtZ2e9y8X3t3zP4OtDTuS8sPOM+tMeTSrLog+gMRFGXtpvlsjRsMVj4k+gERFG3vpiMXTJlzbScoub22e33H+wklru9zTB5CIqGMvzRf80RiIPoDURB97af7gj8ZC9AGkohWxlxYL/mhMRB9A27Um9tLiwR+NjegDaKtWxV5aLvijMRJ9AG3TuthLywd/NFaiD6AtWhl7qZzgS0QfQDu0NvZSecGXiD6AuLU69lK5wZeIPoA4tT72UvnBl4g+gLgkEXupmuBLRB9AHJKJvVRd8CWiDyBsScVeqjb4EtEHEKbkYi9VH3yJ6AMIS5Kxl+oJvkT0AYQh2dhL9QVfIvoAmpV07KV6gy8RfQDNSD72Uv3Bl4g+gHoR+6Emgi8RfQD1IPZjmgq+RPQBVIvY79Nk8CWiD6AaxH6CpoMvEX0A5SL2U4QQfInoAygHsT9EKMGXiD6A5RD7I4QUfInoA1gMsZ9BaMGXiD6A+RD7GYUYfInoA5gNsZ9DqMGXiD6AwxH7OYUcfInoA5iM2C8g9OBLRB/AXsR+QTEEXyL6AAaI/RJiCb5E9IHUEfslxRR8iegDqSL2JYgt+BLRB1JD7EsSY/Alog+kgtiXKNbgS0QfaDtiX7KYgy8RfaCtiH0FYg++RPSBtiH2FWlD8CWiD7QFsa9QW4IvEX0gdsS+Ym0KvkT0gVgR+xq0LfgS0QdiQ+xr0sbgS0QfiAWxr1Fbgy8RfSB0xL5mbQ6+RPSBUBH7BrQ9+BLRB0JD7BuSQvAlog+Egtg3KJXgS0QfaBqxb1hKwZeIPtAUYh+A1IIvEX2gbsQ+ECkGXyL6QF2IfUBSDb5E9IGqEfvApBx8iegDVSH2AUo9+BLRB8pG7ANF8AeIPlAOYh8wgn8D0QeWQ+wDR/D3IvrAYoh9BAj+QUQfmA+xjwTBn4zoA7Mh9hEh+NMRfeBwxD4yBP9wRB+YjNhHiOAfjegDexH7SBH82RB9YIDYR4zgz47oI3XEPnIEfz5EH6ki9i1A8OdH9JEaYt8SBH8xRB+pIPYtQvAXR/TRdsS+ZQj+cog+2orYtxDBXx7RR9sQ+5Yi+OUg+mgLYt9iBL88RB+xI/YtR/DLRfQRK2KfAIJfPqKP2BD7RBD8ahB9xILYJ4TgV4foI3TEPjEEv1pEH6Ei9gki+NUj+ggNsU8Uwa8H0UcoiH3CCH59iD6aRuwTR/DrRfTRFGIPgt8Aoo+6EXtIIvhNIfqoC7HHdQS/OUQfVSP22IPgN4vooyrEHgcQ/OYRfZSN2GMigh8Goo+yEHtMRfDDQfSxLGKPQxH8sBB9LIrY40gEPzxEH/Mi9pgJwQ8T0cesiD1mRvDDRfRxFGKPuRD8sBF9TEPsMTeCHz6ij/2IPRZC8ONA9DFC7LEwgh8Pog9ij6UQ/LgQ/XQReyyN4MeH6KeH2KMUBD9ORD8dxB6lIfjxIvrtR+xRKoIfN6LfXsQepSP48SP67UPsUQmC3w5Evz2IPSpD8NuD6MeP2KNSBL9diH68iD0qR/Dbh+jHh9ijFgS/nYh+PIg9akPw24voh4/Yo1YEv92IfriIPWpH8NuP6IeH2KMRBD8NRD8cxB6NIfjpIPrNI/ZoFMFPC9FvDrFH4wh+eoh+/Yg9gkDw00T060PsEQyCny6iXz1ij6AQ/LQR/eoQewSH4IPol4/YI0gEHxLRLxOxR7AIPkaI/vKIPYJG8DGO6C+O2CN4BB/7Ef35EXtEgeBjEqI/O2KPaBB8TEP0j0bsERWCj8MQ/emIPaJD8HEUon8QsUeUCD5mQfRvIPaIFsHHrIg+sUfkCD7mkXL0iT2iR/AxrxSjT+zRCgQfi0gp+sQerUHwsagUok/s0SoEH8toc/SJPVqH4GNZbYw+sUcrEXyUoU3RJ/ZoLYKPsrQh+sQerUbwUaaYo0/s0XoEH2WLMfrEHkkg+KhCTNEn9kgGwUdVYog+sUdSml5THO1nNIhscWbjxONr1jzwhnP9O6ztPrG2rtusVeG9shIvWEjKjNGrzun+nW296Fz/pLXdHecvXN7aPD8cT0dSj9gjJQQfdQgp+o9f3tr8hCTdevz4+a6xjxF7pILgoy5hRD/Lujuu+FsZ828dmW8X3ru3vDfEHikg+KhTCNF3x621hQb3+9/23hN7pILgo26NR/8l59w7jdG1wW0cEXukguCjCY1F/7+H0f8v5/SttTX9IbFHQgg+mtJY9C8WhV7wTh8n9kgMwUeTao++1+g/vZGTL/WLKMQeoSP4aFrt0XcahLnsFxJij9ARfISg9uiXidgjFiytgBDUvgxDWYg9YkLwEYrook/sERuCj5BEE31ijxgRfIQm+OgTe8SK4CNEwUaf2CNmBB+hCi76xB6xI/gIWTDRJ/ZoAz6Hjxjs/Zx+Zh94oyjce621/zT8nL7z5X5rdtz1b+cao0d2dvS1vO/OWGuJPWLDDB8xGJ/pP7jjir85bq1/2Tl3/862flIUMsODqriwl3RN0id3dvT1vO9utdb0vf/PsdhnIvaIAMFHLEarITjjzNOF5N9pjP+pc/q5czLGVBJ8aTC7v+q9nnGFVo28kUzh9dNh7LsavBgBwSP4iEVXgz1oz2eZ+Y7z3l7z3n57bU0f73Yru6Uz+s3hXdbqB2vreo+x2aZzxbo1f3LrxokLkvrauzE6ECyCjxh0JfWHG44/Nr4t4WiJ4yr/I1tJznu9y1o9sbauO6zN3nAuX7fmT89snHhcg5WXiT6CR/ARuvHYPz7ccLyyPWinsRpsiXjbjeh33nCuv2bNA0QfsSD4CNmk2Nu6Yz+S6UD0u0QfMSH4CFVQsR8h+ogZwUeIgoz9CNFHrAg+QhN07EeIPmJE8BGSKGI/QvQRG4KPUEQV+xGij5gQfISg1tiPlksoC9FHLPgPiKY1NrO/vihaSQpJmTF61Tndv7OtF53rn7S2u+P8hctbm+c1XBpC1Sz7AxyJGT6aVPvMXhqshfC69zIypS6Cw0wfoSP4aEozt3GM0ad3d/WhnW295p1syevpE32EjOCjCY3EfrR5ybfyvrvsXPEHFW2iQvQRKoKPujUa+6/1++5ma+2GtdnPh+vpE32kguCjTk3HPj9jre0795Md5/7+pLX2Redyoo9UEHzUJYTYd3rev+yMPvrLrTf/pOf8t05a26lyj1yij5AQfNQhmNgX3t3zyzff/IWkzqWtzQfq2Bid6CMUBB9VCyr2Y3vQFhrskXue6CMVBB9VCjH2HQ3iOr4xOtFHEgg+qhJq7PN9TyP6SAbBRxViiP3404k+kkDwUbaYYj9+GqKP1iP4KFOMsR8/HdFHqxF8lCXm2I+fluijtQg+ytCG2I+fnuijlQg+ltWm2I9fhuijdQg+ltHG2I9fjuijVQg+FtXm2I9fluijNQg+FpFC7McvT/TRCgQf80op9uPDIPqIHsHHPFKM/fhwiD6iRvAxq5RjPz4soo9oEXzMgtjvHR7RR5QIPo5C7CcPk+gjOgQfhyH20xF9RIfgYxpifzSij6gQfExC7GdH9BENgo/9iP38iD6iQPAxjtgvjugjeAQfI8R+eUQfQSP4kIh9mYg+gkXwQezLR/QRJIKfNmJfHaKP4BD8dBH76hF9BIXgp4nY14foIxgEPz3Evn5EH0Eg+Gkh9s0h+mgcwU8HsW8e0UejCH4aiH04iD4aQ/Dbj9iHh+ijEQS/3Yh9uIg+akfw24vYh4/oo1YEv52IfTyIPmpD8NuH2MeH6KMWBL9diH28iD4qR/Dbg9jHj+ijUgS/HYh9exB9VIbgx4/Ytw/RRyUIftyIfXsRfZSO4MeL2Lcf0UepCH6ciH06iD5KQ/DjQ+zTQ/RRCoIfF2KfLqKPpRH8eBB7EH0sheDHgdhjhOhjYQQ/fMQe+xF9LITgh43YYxqij7kR/HARexyF6GMuBD9MxB6zIvqYGcEPD7HHvIg+ZkLww0LssSiijyMR/HAQeyyL6ONQBD8MxB5lIfqYiuA3j9ijbEQfExH8ZhF7VIXo4wCC3xxij6oRfexB8JtB7FEXoo/rCH79iD3qRvQhieDXjdijKUQfBL9GxB5NI/qJI/j1IPYIBdFPGMGvHrFHaIh+ogh+tYg9QkX0E0Twq0PsETqinxiCXw1ij1gQ/YQQ/PIRe8SG6CeC4JeL2CNWRD8BBL88xB6xI/otR/DLQezRFkS/xQj+8og92obotxTBXw6xR1sR/RYi+Isj9mg7ot8yBH8xxB6pIPotQvDnR+yRGqLfEgR/PsQeqSL6LUDwZ0fskTqiHzmCPxtiDwwQ/YgR/KMRe2Avoh8pgn84Yg9MRvQjRPCnI/bA4Yh+ZAj+ZMQemA3RjwjBP4jYA/Mh+pEg+HsRe2AxRD8CBP8GYg8sh+gHjuAPEHugHEQ/YASf2ANlI/qBSj34xB6oBtEPUMrBJ/ZAtYh+YFINPrEH6kH0A5Ji8Ik9UC+iH4jUgk/sgWYQ/QCkFHxiDzSL6DcsleATeyAMRL9BKQSf2ANhIfoNaXvwiT0QJqLfgDYHn9gDYSP6NWtr8Ik9EAeiX6M2Bp/YA3Eh+jVpW/CJPRAnol+DNgWf2ANxI/oVa0vwiT3QDkS/Qm0IPrEH2oXoVyT24BN7oJ2IfgViDj6xB9qN6Jcs1uATeyANRL9EMQaf2ANpIfoliS34xB5IE9EvQUzBJ/ZA2oj+kmIJPrEHIBH9pcQQfGIPYBzRX1DowSf2ACYh+gsIOfjEHsBhiP6cQg0+sQcwC6I/hxCDT+wBzIPozyi04BN7AIsg+jMIKfjEHsAyiP4RQgk+sQdQBqJ/iBCCT+wBlInoT9F08Ik9gCoQ/QmaDD6xB1Alor9PU8En9gDqQPTHNBF8Yg+gTkR/qO7gE3sATSD6qjf4xB5Ak5KPfl3BJ/YAQpB09OsIPrEHEJJko1918Ik9gBAlGf0qg0/sAYQsuehXFXxiDyAGSUW/iuATewAxSSb6ZQef2AOIURLRLzP4xB5AzFof/bKCT+wBtEGro19G8Ik9gDZpbfSXDT6xB9BGrYz+MsEn9gDarHXRXzT4xB5ACloV/UWCT+wBpKQ10Z83+MQeQIpaEf1ZDzTD6+e3Hj9+vmvsY8QeQIKMBpEtzmyceHzNmgfecK5/h7XdJ9bWdZu1KrxXVuIFC0mZMXrVOd2/s60XneuftLa74/yFy1ub5zVo8+gF6cjBH8WOTnT2+PEHM2O/QewBJCzE6EtjrT5s4Ec97s+c0TG9feIrXWs+kRN7AAgi+qes7W47fyG7afPPX31V28Nx+cMGPY2V5G/f2HhPbsx3u8be+Zb3rj+IvYg9gMQ1Hv2fOpffMmjkCx3vPvbKoJFGU2b60960NZJ0l9TpG/svXWPvvOpc/2YZ+9jaOrEHgADeyL03yzr/51zeNebOvrH/cpeuZ3niZH5a8K0kd2njxFdXjDl31bn+e6zt/mB9XX/Q6RB7ABhoJPrOe91mjJ5YP6YHO93O6871V405d2njxFeH45nY9kmvApmk4l0bGx+0NvvRtnP5zdZ2frC2rndbS+wB4KDab+84DdqZGaOHdrb1nTzPT1vbyV3xode2tp7WsOXjz5l6S8cZ+0VJPjcyf9VdIfYAMF3tM/3RB/C99/ryyqruMNbsSN4M2j3TLR0rqTh706lzmfSBq97737Gd7KPdrgpiDwCHaST6haTT1uqzK93sqvfeSh84e9Opc7rxxaw9xx/8c+bv7hizsuu9u6+TTf+Mz4KIPYCWaiT63nvdYzOd9N4Vxqwo83ePPbzn2IOMv7cn6RZj9JEsk/G+tD22iD2Alqs1+nZ4wdut1fuzTG95r8z4e6cdO2G4ftVJeoek08PUlxF8Yg8gEbVGf9TVXzFGuSTrtTrpuEMXT3NSqQMi9gASUvvtnUJHf5v2IGN2pfKCT+wBJKrW6F8P/rDh+025pWOeWpV02Xs94wp5Y45ehm0KYg8gcZVG32sQ8k3n9GxR6Jgxcl5PTTp2f/AHXS/Mc877njPGPpkXC9+/H326h9gDSNxM0V9kYu0kGWP0nCv0C8l2ve8VhXlu7OHrJgU/u3TtysVCenbDGPP9Ii9eKorB13nn/NsVw+d8htgDwKHRf8W56aueHXJCr8H6On/X7xfdwR2dZy9du3JROpjtaW/aeuPdl7qSueK9/1yvJxkz2wr7Q31JHWP0aN7XV/r9/CyxB4AD0T9lbfenzuWf2d2VWaKzTxaF3zDGOO++pClLJE8KfiEpe21r6+me8988aW3nX4u8/8jOjjJjZDWo9KQBjc/qV4zRP/T7+sLuLrEHgBv2RH/b+Qu3WNv50XKd7Q/W0fHfnLaOjjR9hu8k2bNbmw/3vL94ytruo3m//9DOti7LqzMc0OjCox8jXR/s3/R7+uTubr5qbcd5/3JO7AFg5PrnWc5tbf7ZrvcXTy7e2f6qtV3v/cVbtzYf1iE7X824AYr97ooxd77unPtVY/0nV7r2niwz5+ze/XM3ndO/O+cfy/vuyTw3p6218v6FvncfJfYAcEBpne1597HXj9gAZa4tDles+cSOpGvO6bgx+d3W6rSxMvLKJf1H4fSKd52OMdowRn3nH/PHNj91+bLe1gz7LQJAgsrs7MJbHI7c2MR8Y+PD1tjPW+m3C2NW3tLg3eGRdxijrvc9I/049+4vL21t/XD/OQAAB9TS2Vk/Yj86zkvS2ZtOvc923F3G6T5rzMrgEd+T1ff6uX3+0rUrP5v0PADAVMF1NtNsLxJmeCwAYD6VdXbRL9FaHf4JH27fAMBy6CwAAAAAAAD+H6p18TH8X1o5AAAAAElFTkSuQmCC';window.markReady=mark.decode();
