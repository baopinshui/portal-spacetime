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
 const scaleBar=new Image();scaleBar.src='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAOoAAAGVCAYAAADwl23uAAAAOXRFWHRTb2Z0d2FyZQBNYXRwbG90bGliIHZlcnNpb24zLjkuMiwgaHR0cHM6Ly9tYXRwbG90bGliLm9yZy8hTgPZAAAACXBIWXMAAA9hAAAPYQGoP6dpAAA+d0lEQVR4nO3dd3xT5R7H8U/3pAXasil7NEADYW8EJ6g4EJEhAgIKDi7uvfVeRRAZ7oEMAREHoKKCLAEZgTBSpGwoZbVQ2kJXmvvHSU6Ttklb2sYT/L1fr96bnJ3IN89znvOc5/hYrVaEENrm+08fgBCiZBJUIbyABFUILyBBFcILSFCF8AISVCG8gARVCC/g76kd6Qz6QCDAYVKO2WjKdbN8TdvLFLPRlFfOfVcF8s1G08XybKey6Az6ECAWyAMOmY0mj17c1hn0AUAD4KLZaDrjyX2L0vGp7A4Ptn+EXwG34fzDkA18CUw0G00Wh+XDgRVAL9skK5AKnLAtP70s/5B1Bv1jwP8AP2A98AWwxGw0pRez7GhgEhBV6DiXA4+5+2Epw/FEAGOAbijhaADUcFhkATC8ssKqM+h9gGuBm4Fmtr+GFPy3+QwY6+kfC+GeJ0rUYcCgYqYHAeOB74FfHKa/CPQKCAjAYrGQn5/vgxKcKGAakIgS5BLpDPoBwBQfHx98fHzIz8/vCfQEZugM+s+BJ81GU5Zt2RYo/0iL8zCwH5hpW7YZ0Bs4bDaaVpXmWBzMQfnRchIeHk52dja5ublDbfvZVMbtltbDwPTCE0OCQ7DkW8jJyRkDLAV+qqT9iytQ4SWqzqD3B+4F4m2THgUYfs9QJj30iLrcsy8+z6+rfgfIB2aglJxHgTeBkA/fn0mPbt25kHaB1NTzPP/KS+zasxsgBZht20wqSul4opjjiAb2ADXvG34vI4eP4McVy/l+2Q8cPnLEvthZYAqwEOgMLG6ta8WrL7yobmfpjz8w7+sFoIT4JeBlYDQF5/fvAZOB5ig/SBElfEVPAkwc/wBxLVpSp3ZtateuQ2REBI89/RQ//6r+Zr1dwnYALgCLzUbTQZ1B3wnoAPiUsM5MgOv69qNHt+40iI2lQWwDataowf/encKc+XPtyz1UwnZygbVmo+nvUhynKKfKKFHfBR4pPNHfz5/QkBD1va+fn/oSW5jt2rRqTa8ePQGoXq06qann2WPea58dBbzgsPjjOoO+tdloumCfoDPo/YDPgZpNmzRl0kMPExgYyNhRoxk7ajRvTXmbuQvmA8SgVIsfA94BCA0NpWWLlurGY6I32l+OQakdBAN06tCRrdu3YbVaJ6H82IwGqpb89Shq16pN3z7XOE3r3LGjY1CfLOWmJusM+unAa6XdN0BISAh33XGn07Q7Bt7mGNSZpdhMrs6gv95sNK0py75F2VVGUO8AGHznIKpVrapONLRt57TQdX370aB+ffV98qlT/LhiOX5+fjz/9DNOyx48fIghdw0usqPVa/7g1OnTdVGqs8scZv0XuCUoKIj/vfYGgYGB6gzjzh0s/GYxADHRMURGRHDg0MEa2IJaguD2BgOTH36Udvq2fPHVHN55byooJSoNGzTgml69S7EZCA4OLjKtZ7fujBpxb6nWB/ht9SpOJCVFYwtp546dqBoZWap1rUBeXh7+/gX/BJo1bcrwIUM5e+5siesfTzqBOSEhABgJrCn1QYsrY7VaK/Qvrl38ubh28dYDBw9Yy2Lr9m3WuHbx1v9OeafU64waf781rl28Na5d/BCH/d8f1y7eqjPorT+t/MVp+ZMnT1p79Otj7dCjq/WDTz6yXrp0yXr02DFr++5d7Nuxjhw7xmmdjz//zBrXLt567/2jrX9u2ljkGF5+4zV13f88+XiZPnN5jX94orrvuHbx1m1Go8f2vfCbxfb9LrVW8L8h+Sv6p6nrqPXq1uWRCROveH2dQX8n8AHAxPEPctP1N6jzLl2+zMT/PEpKaip9evbigfvHERISQmz9+jz7xFMut9kqLo75X8xhzief0a1L1yLzH35wAjViahSzphAVpzKqvlEAw0ffh6+veh7KPYMH89ADE9T3L772Cqv++EN97+fny/QpUwlxOI9d9cdqTpxMApRzqsF3FDQe5+fnc+5civ3tjbZW25cBbr6pPxPGjXc6qKdfeI59+5V2jxW//Mwt/Qeo58F3DLyNtevX8dvqog24xYUTIPHAAeYv+pplK1ZwOeuyyy8jN9f1FR0/Pz98fX1LXM4uICCgxGXE1akygroG6NOsaTPuvO12dWLTJk2cFrp1wM20b2dQ30dGRtJO31Z9v3X7Nh594jHy8/MBmPTQw07rf7VgPgcOHbS/Ham+GDaCyY84tU2xN8FMndq1GT9mLCEhwYQEh1DYi88+zzaj0e0Hy87O5rdVv/P98mXs2rObjIwMt8uvXvMHD02eVOy8wXcO4sn/PEZoaCi5ubmMHDuGnbtM6vzY+vVpGNuAdX9uUKd99sFHdO3cxe0+HXXq1Z3MzEwA/P38uH3gbeq8lNRUVq/5w8WacH2/a4l0ON/9Zum3rhY9VOoDElesMoL6K9Antn4sA2++xeVCHQzt6WBor76f/NQTZF2+zI3X30Bubi6Lv11Cx/YdAIioUoVRI9QskpGRwV9bt9C5YycAUs+nknjgAACdO3UqUvK0itPRKk7n9qCjqlfn+aefYdGSb4rM2/f3PpZ8/x3Lf1rBxfR04lq0ZPVPK/n2h+9YtOQbjhw96v4bKUZaWhqhoaGAUlJOe3sKd95zN6nnU4mMiOCD6TNp1LAhi5cu4e2p73Lp0qUy7yM4KEht0AsKCubl5woay/f9vY/9iftdrvvwgxNp3KiR+n7TX5ud5iedPIlVubTn6tqzqEAVGlRbr5f/AOTm5XIxvaDHXlBgEEFBQer7y5cvk5tXUN1LS0vjky8/58brbyAgIIB33vyvy/2Eh4fzwfQZ6vtfV/3OpCceA5Tqcp+evVyt6tZN19/A+QvnnabNX7SQN/73ltO0pk2bEh4ezshhIxg5bATTZkznky8+L7K9+NZtiG/dhl17dtNa14oHxo5T55l2mZi/aCHD7h4CQM0aNXjqscd59a03eP/daTRq2BCAwXcMIr51GwYPH1rmz9OhfQem/rf4y7EtW7Rk5Y+l6jcCUGTZTr2622sU5ereKUqnokvUa1CuTbJsxXKWrViuzrhv+L08Ofkx9f1zr7zEL7+udFo5rmVLymvNurXk5+er534ZGRmkXUwjLe0iaRfTuJCWRlpamjotODhYbcD65deV7Nq9m6GDh6jbC3b4cbGLb9Xa6f2x48cB2L5jBw888hD+fn4888ST1K1Tl7mffcE706ZyPOkEfXv3UdfJy8vj6Reeo3uXrjRs0IAl3y3lm6XfsnDOXJo0LjhNyM3N5Z2p7xIWGsqa9euYM3+eOm/PXvXasrjKVXRQDQC9evRkwljnxpyY6Gin95MmPsR9w0Y4TZu/6Gt27d7tNK1F8+ZqSZyRkcGhw4cBaNK4MWFhYUUOICU1lf6330pmZiZpFy+Sl1fyD35oaChrN6xju9FI0yZNnebdfutAkk8ls3nLFqxWK610Om4dcLM632KxsHnrFgDOnjvL2Q1nefWFl6hbpy6gVGsfGDuWaTPeL7LfrKwsnnr+WYKDgwkICODjWR8QGeHcsenpF57Hkp/Pd4uWEBkRwZgHxzudywL7gGpATcRVq6KD6gNQrWpV4tu0cbtgbP1YYus7T3tv1vsMGTncadryb79Xz5X2mPcy+gGl+jjnk8/Uc9jCatWsVebLPAn79gFw4OABkk4mqUHz9fXloQcmOLVYO9pq3E5aWpr6/vFJ/2HQ7Xeo73Nycnh48n+oUqVKsevv3ruHEUOH8eR/HsOvoLcWly9f5uU3XsOKlc8//FitIXzw/kxGjBnFgYMH7Iv2Q2nAKxLUzVv+okc/pfdTcHAwv6/4WZ23N8HM+Idcf0dzPvnUqWS3b8fO1kiVB5xyuRFRYSo6qFaA8xcuFCkZSyMjI7NCDqJqZGSRnlAl+W1VwaWZWR99yJuvlNwjLzc3l1kffaC+nzBuPKPvvc9pmRdefZkdpp3qpSBH7fRtmfzIJNq3cz7WI0ePMunJx9ifmEhoSAgHDh6kebNmAERGRPDxzNkMHjGUc+fOAXyIcmdQETk5OWojVOGeUD744OtX+svoqedTC0/KB14u7i4kUfEqOqhGgHUb1rP+zw34+xX776dY4eFV+HjW7CLT69Wtq75u06o138z/GoBGDRqq07t06sQ387/mnpEjSlXVLcn3y34kIzOToXcPoaOhvVNJB0ppZ9y5kw8//YjtO3ao07fv2EFmZqZaJX9rytss+6n4Bpue3bpzfb9ri0z/ddXvPP/KSzRr0pSY6BjOnjvLQ5MfZfHcBVS1teDWqlmTmVOnM3LsaLKzs9WmdX//0n/furg41v1a1ht/AOWuoRQgybF/tahcFR3UP1BuQ2t2Xd9+vPfOu6Ve8eHJk0q8hBIWFlbsMhFVItyu++uq3zE5n9fRqGEjpyqqXVBQENFR0STs28cLr7ystE7n5uJjuyclz2Ip7lLJYmDwX1u3MGr8WD6aMYuvFsyzd/wnKCiIpo0bO63g2LEDlMald6e/p3aKHzl8BH1792HNunX8sGIZTz7/DB++P0utAse3bs2br7zG4888Zb9MQoC/82Wp3Jwcl99JOeyTm8s9r0KDajaarDqDfhoFt6FpwqbNm1n0rfP10Z7duhcbVH2beL78+FP1/SdffM60Gc63b9avV4+xo8YwfdYMUlJTAdQ7BvaY9zL0vnuJiYlh/Jj76dypMwZ9W6cbAwpLPHCAV958HePOgtK5QWws/v7+XNu3L9f27UuX3j349MvPGTf6fnWZyIgIwsLC1I4XjvvIz88nt1DtoqQOGqX0ms6gf8RsNGVXxMZE6XhsKJadu0xkZBacg0ZVq+50OSbzUiavF7peCfDA/eOIjlIGXDhy9CjzFi4A4N6hw4itHwvAvv1/s+S7pWovpsImPvAgI4YOc5pm72xQFmFhYYwbfT8jhw0nMDCQJo0bM2r8WHJycoiJjuHZJ58irkVLYuvXL3ljwIGDB5n98Yes/P03tVQEJYBNHRpyEg8c4GJ6OjM//IDOHTuhaxnHezPf58t5c53WCwgo+M+Zne2co6ysLDr16l7mz1yMcUAmtjuGhGd4LKivvfUmCX/vU9/36dWb2e8VXLK4dPkyCxYtLLLe0MFD1KCeOn1KXeaGa69Tg3rs+PFi17WLjopSt3ElgoKCGDJoMGNHj6Z6terq9Hb6trz6wks8/cJznD13liaNGpc6pACm3buoX68eY0aOUqf5+/tzfb9+TufFGzb+CSjV4yeefZqIiAjMCQn22V8Ao0A5z7fLsVV7X33hpSLV7CuVeCCRjz//DAqGyREe4rGgvv/uVLKzC86ZirsGGhgYSN06dYpMswsJCVF77BR3P2dl6NyhI7f0H0CtmsVfpqxWtSrRUVGcS0lhzvy5vPbiy0WWyczMZPOWv+jWpatTaBz7Qrvzs0PHkBNJSZCUZH87EtgLjKpWtRpR1Qt+RLJzlBL1ur79nPrslsfGzVXtQfXYvxuh8NgXbr8u6U6Txo35dsEil/P1beJZsfSHMu/7rSlv8+13S52mdevajfenTC1x3eKuB+fm5vLTyl/4Yu4c9icmqtNX/PIzjz0yCX9/f3bv3cPOXbvY9NdmTLtM5OblMfyeoTz5n8ecbtYuybKfVjiOblFYd2zXru2Xb+xOnTpd6n0I7fNYUNesX+fUMaBWzVp07tjRI/uuXas2ukKtwg1s1eaySEtL45vvlvL14oWcOXsWi8XiND8rK4uBgwcRGRlJgEMY/f0DyM3LY97XC9iybSujRoykZs2atGoZ59QR4lxKCoePHCYrK4vkU6dYv/FPVq/5g25duvLIhIIhjEy7TLw15W1QeoKlgzI6g6PDR48AsHjpt4SGhHDzTf2dStYdpp3sNZtdftbAwEAG3nyLU//s1FT1Wqr07/UwjwV1xuxZRc5RCwc1Ly+P5ORkp2kxMTFqCZSTk0NKinIPalRUlNuWVEf3DR/BfcNHlLygC/sTE5m3cAHLf/6JrKwsqoRXYdVPv/Dt99+z9IfvSTqpVkU5e+4sX3z0idOdJ0PuHW4fmI39iYk88+LzAHz16edOdxCt/3MDz71cMLCaXWREJPGtC/oXp6VdsL/0AdoANG/qXKIePqJ0tbS3WP/y+698Nvsj9TtrFadj4ZJvnPpj29WsUYP33nnXKaSm3bt4+c3X7W9Xu/iqRCXxWFC/+vRz8hxKoOJugk48cIB+A250mubYhdC4c0epuhBWpMXfLuHlN5x7KdWrV5caMTV4cOw4Hhw7ji/nfsXb00p1zfgrlA4DDSrwEF0E9YjT++1GI8+9/KJ6V1JgYCD/e+0N2rdtx/RZMzl/4Ty+vr4MvPkW/vPwo06Nbwn79jH+oQn268erUIZ0FR7ksaAW13hUHpv++ovTp5XzsN2uz+EA2LVnD8eOOd8zGhNTo1RV74vpRXvINYh1zllpRmewKf3IZaVTE6jt4+NT5MZ8h6DeDkQDn6z45Wd8/fx4/cWX1R/KwXcO4sbrr2fBooX06dWbls1bOG1nw6aNPP70k47fwybgPp1BfwHYUNxQraLieSyo3y/7kZRUdegUYuvHcl3ffiWu52PvElTIh59+XNzk0xTTOf27H74v0uGh3zV9iw2qJd/5vLNZoQAAdCs0yoJ5X0KRZRzp4+OJiCjaKT8ywrk1tmaNGvTo1q3Ici1btCgyzaYegK5lnNN1YYvFwtHjx+xvv3NcYdmK5ZxMPsmMKdPULokRVSJ44P5xFPbFV3OYOmN64XPx5x1eW3QG/X1mo2keolJ5LKhzF8x3Oke9tm+/YoMaVb06GZmZ5Obm0qhBQ2q6uCyCMpKEvVe5BeVxFReBoveToVxL1cfrycnOJjg4mPsKDcuZk6tcOjpzxrl3XO+evfjf62+ya/dufP18adKosdPIFfn5+Rh37nT9wYFnHi/dEL3dunR1OUaTO/cMvtvp/d6EBKdSPigoiFo1atKieXNaxemIi4srVYf8O2+/nY4dOnDs+HFOJJ3g/PkLpGekczE9nVOnTrHHvNcPeByQoFYyj14P63/DjfTs3gOLxVLk7hZ797b5X3zlstPAhQsX7C//NBtNNxSerzPoH3S1b4sln+nvvKv2lS3MHtDjJ07wd+J+WjRrrs67pf8Abuk/oNj1thm328fBvYDyEKyKreOXICwsjP43OJ/X/7TyZ95+/U1a6VoRHRXl8ha7kkRUiaC1rhWtda2KzHt3+nv2y0ZJRWaKCufR4UKzc3IYePMt3DHwNho2KDjPS7t4UbmQjzKomStbCuaV+TEK5y+cd1lFzcjIYNOWv9T3b73zNpcuux5Z0C7t4kXeeFsdMmYRUCm94N3JzMxkyvRp6l1DFouFn1b+wvJffqZRw4ZuQ5qZmcmqP1bzypuvc/eIYbwz7V227zCqvZpcOX/+PF8vVnuCaapf99XKoyXq9h1FR/mzWCxMmzFd/cdh3pfAnRTtsbPil58dOy18dSX7/2vrliKlQ3JyMq+8+bq9RTMPuLxl29YqQ+4dzu233Ernjp0IDw9Xz5Xz8y2cS0nFuMPIgsULOa2UxKdQnkvTB6j20ORHS33pqDR6duvBY49Ocjl/waKFHD5yhBnvTmPzlr84d+6ceqthz+491OXOnD2Ded8+zAkJbN7yl9oRw2733j18MfcrAvz9ad6sOW1at1bHfWoQG6t2a5y38Gv7D9l25GFSHlEZD4kaBsyrXauW0/Cff27aSNrFi9x4/Q34+fpisVhIu3iRQ4cP2f+xA1Cndh169+xJXl4eubm5pKamcvDwYcdrlV+ajaZRFENn0N8NLKxerbpTK+iRo0c5c/YMkZGR1K5ZC1BaatPSL5KSkmLv2J4F3GD7/+XYxn4qhf3AnWajaY/OoB+B8rS2kh7UVCax9evTpVNn9f2pU6fsw4iuRXnWzwIgvFWcjuzsbHUY1RbNmtOnV28S9iVg/nuf/UbzwhKBlcBOlB+aGyjmswcEBFC3Th1i68eyY+dO0jPSQfncSwsvKypeZQQ1BuWXtvS90+Ec8BTwBlDLxTKZKE9ee83xeaqF9l0V5fJBWUdJ+x3l+ae7bNupBtyDcmmjNeBYf8wHzqBUv5cCC8xGk1pP1hn0tWzrVIS6KM+EdWWc2Wj6RGfQdwB+RrkMA8qT1izYHmjlIB8wo9zgvwlYaTaaDjsuYBtJMhbo5PDXASh8u9EvwACz0VT8LUuiQlXKg4x1Bn0N4CbA8frDWZSSpjZKFdMCpKE8oHiT2WjK0hn09VDu7YxE+ceWgxLiEyjX7Eoc3FZn0IehPDTKcd8ZwJ8oD+2thu0ZScB54JjZaCoyzohW6Az6hsCtOH+efJTvbHWh5Z5Eee7s/2yTH0QJ2E6UcO4uzXdYzDH4ovxoNAWaoPy3/NXxB0pUrkp/4rgQovw09ZAoIUTxJKhCeAEJqhBeQIIqhBeQoArhBSSoQngBCaoQXkCCKoQXkKAK4QUkqEJ4AQmqEF5AgiqEF5CgCuEFJKhCeAEJqhBeQIIqhBf41zw+T2fQRwGDKBigOwVYajaakl2vdXXRGfR1gTtQRrkASAaWmI2m8//cUYnS8OoRHnQGfTBwI2AfSj4NWGY2mpIKLRcAmIC4Qps4CsSbjaaLlX2s/zTbD9UuoE6hWSbAIGMfaZvXlqi2QbjmAXcWmvW6zqBvW+iZKO2AuMjISG687noAVq9Zw9lzZxugPGP0Z08c8z+sD1Cndq1a9OrRE1CGYM3IyNADrYDd/+CxiRJ4bVBRnmJ2Z3BwsDpS/OYtWziZfDIK6Ivz2L9hADHRMbz0rPLolIOHDtlHuA/35EH/g8JAeVi0/TvYuHmT/QkF/5bvwGt5c1AHAnTv0pXXX3oFgH791adcnP2HjkmISuHNrb4DAfr2uQYAc0ICyadOgTL+7x//3GEJUfE8WqLqDPpQoAvKgM7VUX4o0oDjKAND7zYbTdml2E59oL2vry+9eyrnW6vXqtlcaTaasirwmCOBbkBboKpt8nngGLAXMJuNplI/IFWIK+GRoOoM+q7AC8B1JewzW2fQ/wI8bDaajrtZ7laAdno91atVB5TGIZsfynu8ADqD/kbgWZTGJnc1j0s6g34p8Ihc5hCVpVKDamuZfQ14zj7N/kyamOgYfH19SLuYzsnkJPYnHiD1fGoQSpU2H+V6nytKtbe3Uu1NOpnEvv1/gzL6/opyHnMgMAu43z4ttn592sYX/ChcSLvA8aQTJCYmcjE9PRQYjlLKPlKefQvhSmWXqE9iC+kdA29j7KjRNIht4HLhZT+t4KnnnwXlsQnFslVF+wD07dMHgD/WrrXPXm82mlKKW68M3gXu9/X1ZcQ9wxg5fAS1XD9Mmc/mfMG7099ze8xClFelBVVn0DdAeRQhLz7zHEPuGqzOy8zMVJ/gFhMdrT7DMyVFzViim03fBAQ0adRYDb3D+Wm5qr22hy1NBJgx9T2u6dVbnXcx/SJnz57F19ePmjVqEBqqPDPpbMET0twdsxDlUpkl6otASKcOHdWQ7k0wM3X6e2zeugXHHlG1atakg6E9x5PUPgo73WzX1trbB1AeJrzNqD53tbznp28CPrcMuFkN6eatW5g+awamXbucFoytX58Ohg6Ydpnsk3aUc99CuFSZQe0L8ODY8QCcS0lh7MQHuXDhgn3+RZRz0aqnTp9m+c/q83DzUZ7eXYTt/LE/FFyWWbdhvf1p27sLP0KwLHQGvR+2KvXEccoxHzx8iAcfeYjsbLUh+jzgB0QcO36cY8fV9q4MlGeqVgidQe8PTEM5Tw8B0oHPgVfNRpP39vkUV6wygxoNULuWcn6XsC/BMaTZwD7b69MoD9KtBdQA5puNJlfVyN5ARHR0NPo28QCsXlMx1V6UZ6AGANSsoRyzcccOx5CeAw7ZXp9EedJ2U9t6H1XAubGjEcBDDu+rAS+jPDry9wrcj/ASlRnU40Dcrj17iK0fS+eOnejbuw+r164B5RmenRyWjQcalaK0GAio1dKcnBzWb/zTPq+8QU1DKeUjdu/dQwdDe66/9jp+WL4M484doPzwRDssH2M2mnqUc5+utAEYfOcgRg4bwZT3pvLHurWgfE8S1H+hygzqSiDujbf/S/Vq1ejWpSszp00n6WQSx5OSyMrKIjc3l0cfnwzQAKW/abqrjdku9dguy/QB4K+tW7h06RJAEspTzq+Y2Wiy6gz6DUD/p55/lulTptJa14p5n3/JkaNHST6VTHZODufOnePF114BW5gqU2REBI0aNiQ8XLri/ttVSlB1Bn0dlCeHk56eztffLCY0NJS28Xrq1qlL3Tp1AUjYZ6/9ch7lPM8dA1AvNCSELp06A06dHH4s77mbzqCPA24A5Xz6q/nzGDf6fpo2aULDBg1o2EBpYbaVbKDcIue4fleUc8pQlKq9L1AP5bJNPkrPqy9Qujf2AO5DuWslHDgIzAF+MBtNFuAywDajkemzZtivEQNYdAb9BNt62Jaz2r6bWig1gjXAJ2ajyV5NF1eByipR5wF16terxztv/Jf4Nkrhs824nYR9+0hJTSHPYuHoUfXf+s7SVnu7d+1GUFAQgL0aDeW/LOMPLAX84lq25O033qJJo8ZYLBY2bNrIgYMHOX8+FUt+PuYEs3rMDusbgLXYznFdMKB0jChOK5TeVlt1Bv0tQCrADtNOdph2Oi73OEr43ekCPKEz6F8wG01vlbCs8BIVHlSdQd8FuCYwMJDPPviYenXrcuz4cR59fDJ/J+53tdrnpdi0Uyf8XXv22G9TS0cpRcrjNqBl9WrV+fyDj4mMjMSckMCkJx/jRFJScctbgS8d3vcHAuLbtKFnt+6sXb+eEyeTGHb3EOJbtyHPYmHT5s0sWrKY3Lw8AgICuP3WgXTv2o0q4eFs2baNr79ZRFpaWkfgW2ADQPt27ejSqTO/rV7F/sREsIV0xNBhhIWG8eGnH6OPj2fQbXdQt25dUlJS+GH5j2zYuNEPeFNn0J80G01zyvndCA2ojBJ1PMCAG2+iXl2livvMi8/bQ5qJcu56AsgF8oC1ZqPJ7Y3bOoO+ERDv5+dHn569APijoJPDz6XpyF+CBwDuHnQXkZGR5OTk8NgzT9lDmgr8BpyyHW+2bZ8bHNYPBohv3YaJ4x8kICCAW24aQLVq1Thz9ix1atfmml69aW8w8PQLz/HxzNm0b2fgRNIJasTUoEunztx2yy3cOXQImZmZ3bENF2No246J4x/k2PHj9qACMOKeYdSIieH8+fO88MyznL9wgdzcXLp07MSAG29i9scfMfPD2aCEda6M3uD9KiOo7QF1JIWkk0mO1bfRwBLAB+WcqiMwXGfQz0W5/DHCbDRtLWabtwK0b2cgMjISgFUV2wnf4HjMu/fu5egxtVp+G0oJ5wfUpaBquRzl3PLuwhsbNWIki79dwvuzZ5GekU7NGjX48uNPueHa66herRoWi4Ubbr2ZpJNJBAcHM+1/79C7Zy/uGHgbcxfMB+Wyj1uBgYE8PGECD02exNr167BarRjatuPjWR8wbvQY5sybS3pGeh2U/x7FfafCi1TG/ajhgNotsEZMDaKjouzzFqGUSnkopep3wFAgCmXcoxkutunUG+nY8eMcOHgA23Z+crFOmY/Z3rraqGEDtYsgsM62n1zgCLAQ5YcjEiXg/y28sSNHj/LWlLdJz1AasU+fOcOX8+YC0KZVa5558XmSTipV6qysLKbPmgkoN8GXxYzZs1mzbq3ay8u4cwc/LPsRf39/unRSr371KdNGhSZVRlCPAOy0dbkLCAjg09kf0atHT/s/fh8Af39/mjZuwvB7hvLM40/a140qvDGdQV8d6AUFd8s4NCKtNRtNFyrgmI8CanfA6tWq89GM2XTu2MnecOVr/yxxLVoyZuQoJo5/wOUxr1m/jvz8fICN2O7COXzkCKB0o7T1c05HqVFw6IjSoap+vfplOuiVq36zvxyE0pOJ/QeUKnL9+uq2XN9RILxGZVR95wPXzJn3Fbf0H0BU9eo0b9aMD9+fSV5eHhfS0vD19SGiSgT+/sruv1owz77unmK21x/wa96smXrOu2rNavu8Crn31HbML3342SfqD0r7du344qNPyM3NJS0tDX9/f6pUqYKfnx8A70x71+Uxn7HdcIByKSYZlBsRAE6dPm2ftw04AErHjZycHAIC3DUaO8vNzXXs6bUKqA/Yx0AiwF/dVuk3KjSrMkrU+UDi6TNnGDT0bhYt+Uat5vn7+xMdFUX1atXx9/cnIyODPzdt4pdff7Wvayxme073np4/f56dJrUj/I8VdMwzgHP7ExMZNGwIPyxfxtmzyrBLAQEBREdHU7VqVfz8/EhLS+OPdWtZu2G9fd0iHS0s+Rb7y1yUFmKVraQtdl5ZFBrmNb882xLaV+ElqtloytIZ9P2BFafPnGn+ypuvA1Cvbl1q16pNcFAQl7Iuk5x8iuRTyY7/4HKBuY7bchi3Vz0/XbN+HRaLBZRrr06dDspxzCk6g/4m4McjR4/WfuZFZZS+Rg0bEhMdQ1BgIBmZmSSfSnYsEUHpqPE9yvVNISpNpXR4MBtNB3QGvR6YgNJbp/OJpCR/F9ckj6BUEaeajaYjheb1BcJr1qhBa53SGaeiOjkUc8zbbL2TJgE3A+0PHzniYz+3LGQ/Sp/bd8xG0wWdQV+RhyJEEZXW19c2wNhUYKrOoK+C0nASjXLb1iWU/rn7zUbTOddbUUZNiImOYeE3iwHYuGmTfV6FBtV2zGnAK8ArOoO+mu2Yq6HcRJCJ0lK9z7acEB7jkcHNzEZTOrC6xAWL2gbk7zHv9d1j3us4fR3uby4vN9tAZb+WuKAQHqDpAbjNRtMmnUF/M0oH/yq2yXuADzV2A7UFlOu7K3/7leMnTjhOt4AylMvK335l9549ReYB/LZ6FWkXnQvqQ0eOsPK3Xzl5yvk5Vuv+XE9kRKTjpEj7tk6dPsXK337l0GG1T74F4fU0HVQAW/dCrT8bZh0oo02sK2gNtk/fC1w+fuJEyH+eesJpntloytAZ9DuAdk88+3SRja76YzWr/lArIlaUe2arvv7fIn3tj6E8nc66fccOn+07nEaFWVt4YeF9NB/UCmIFyMq6zDajcjXFfr0R5dJGuZiNplU6g34kSnfCMJRb9haYjaZ1ADqD/gaUoURjUHo5rQHesa1+O8qYx/Zug3tRxpu6g4Lb5pqjdLms6uYwolBu1t8JRKDcArfUbDTZz+WtABcvpqvfQXZ2jn1d6QuscV792MXSsvVuOkXRi/9WoEl5xlqqbLbb3n4MDAykVZxO+dMp/9+wQQN8fHw4feY01w64CSDbbDQFu9hOHMo9sYVloYxWUdL9wOIf9K8oUc1GU6rOoB8IPIXzg4ynazmkNrUBenbvwYx3pxW7gI9Pyf1WzEZTgs6gH44yHKrjg4zflJBq378iqOA157olSk9Px7xvH3sT9tK9azdaNGte6nXNRtN8lJ5jwsv8a4LqxVIBdpp2ctPAWzh24rjam6thbIMyBVV4L29+7OK/xW/AgZTUVI4eP2YPqTT+/MtIUDXO1guqI0q3xutRenf99Y8elPA4qfp6Ads9t+pT6qRv8b+PBLUC2R6LoUPpG1weR0roAy3+Zf7xoOZknpgLxHlyn75+Ie38g6Py3CxS5qDpDPpYlI4Mja70uBxYdQb9Y2ajqfjrMeJf5x8PKhCXe+ly+3P7PPPUwuiWzQgMD6iMXh5jgUZVwqsQHh5Wrg0lnzrlA7yqM+hnmo2m3Ao5OuHVtBBUUvYlMq/XAI/sa8S6FdQyxBuBDhW86ToA948azdhRo694IxaLhTYdDaAMuFYF2+UZ8e+miaD64LmBfXw8tB8hKpJmguqpA6nEoB4H+OCTj/h8zhcVsb2Ltj8htBHUq8RHwKCsrKxWWVlZ5d1WLvCk2Why1+Al/kU0EdSroeprNpqSdQZ9G6Ah5b88c9xsNGU6TrA9dtL+NbnqqOJjeyo7QJ48yuLqoYmggoYOpBxso05U+N04OoP+WuBTlOfIuhOI8mwcgBSdQf+i2WiaXdHHIzxPE10I7UWFJ/68rTHJVpKWJqSFRQGzdAZ9dIlLCs3TREF2lTQmVZYAbCFdteIXwhyu0YaGKM/HqV2rFpvXOg0Bw533DLEPfN4M5QFcwotpJqjefo7qCeHh4erDtwqLqBLh9N7X15s/qShMM0GVEtWlPJQHSlWZMOlhfH39SrXSGdsjOVBGshBeTjNBlRK1eGajKV9n0L8HvFBodMHSWAF4pm+mqFQSVO/wEvAtymiEpZUMbNbY+MfiCmkmqFL1dc0WNpPtT/wLaSaoUqIK4ZpmgiolqhCuaSaoUqIK4ZpmgiolqhCuaaILoRDCPc2UqFL1FcI1TQQVNHQgQmiQJvIhJaoQ7mkmqNKYJIRrmgmqlKhCuCZBFcILaCaoUvUVwjVtBNUHAjx0JD6SVOGFNBNUfwmqEC5pI6hAQOkGLqiQfQnhbbQRVA+WqFZJqvBCmgmqp85Rc31AhjwQ3kYTQcUH8FDVV+q+whvJ3TNCeAFtlKigpSMRQnO0EQ/p8SCEWxJUIbyAdoIqjUlCuKSNoIKWjkQIzdFGPKTqK4Rb2gmqVH2FcEk7QZUSVQiXtBFU0NKRCKE52oiHVH2FcEs7QZWqrxAuSVCF8ALaCCpo6UiE0By5e0YIL6CNckwak4RwSztBlXNUIVySoArhBbQRVPBc1VcIL6SNoEqJKoRbElQhvIB2giqtvkK4pI2ggpaORAjN0UY8pOorhFsSVCG8gHaCKueoQrikjaCClo5ECM3RRjyk6iuEW9oJqlR9hXBJbnMTwgtop0SVqq8QLmkjqKClIxFCc7QRDylRhXBLO0GVxiQhXNJOUKVEFcIlbQQVtHQkQmiONuIhVV8h3NJOUKXqK4RLElQhvIA2ggoyuJkQbmgjqFKiCuGWBFUILyBBFcILyN0zQngBbZSoII1JQrihjaBK1VcItySoQngB7QRVuhAK4ZI2ggpaOhIhNEcb8ZCqrxBuaSeoUvUVwiXtBFVKVCFc0kZQQUtHIoTmaCMeUqIK4ZZ2girnqEK4pJ2gSokqhEvaCCpo6UiE0By5e0YIL6CNckzOUYVwSztBlXNUIVySoArhBbQRVNDSkQihOdqIhw9Y5RxVCJc0EVSrD1g8dCRWCarwQv+6oGKVQlV4H20EFbD4eeaSrl+eBFV4H00EFR8fLP6eORQ/i4/yyyCEF9FEUK0+YPHzTGuS1QcJqvA6mggq+GCRrklCuKSJoFrxIc9DQbVKUIUX0khQweKhQ5Far/BGcveMEF5AEyWqnKMK4Z4mgmr1YFDlHFV4I40EFQ8GVQjvo4mg4sFWX6n6Cm+kiaAqVV9PtfpKUIX30UhQpeorhDuaCKq0+grhniaCagUP9kwSwvtoJKhyjiqEO5oIqlR9hXBPE0GVxiQh3NNEUKVEFcI9TQRVbnMTwj25e0YIL6CRElXuRxXCHU0EVc5RhXBPE0GV29yEcE8jQZWeSUK4o4mg4sGeSVL1Fd5IE0GVqq8Q7mkkqNIzSQh3NBJU6fAghDuaCKqco5aNzqDvAtwBNASCgGRgA7DYbDTlXOE2Q4A+QI1SrnIE2GA2mixXsj9RNpoIqlR9S0dn0BuA14Gbipk9HnhVZ9C/AswrS4B0Br0/sAroWsZDmgPcV8Z1xBXQRFClw0PJdAb9RGAG4BPg78/N/QcQ16IlgUGBJCcns/SHHzh77mwj4EtgqM6gv9VsNGWXcvPtgK5hYWG0b9uuVCts2LSR/Pz8ETqD/lGz0ZR2JZ9JlJ4mgiqtvu7pDPr+2EJ68039efjBidSvV89pmfFjxrJg8UI+/PQTMjIyrgc+ovSlXTWA+nXr8eGMWaVaQd+5A/n5+b5ABCBBrWQaCap0eHBFZ9AHAR8APkPuGsyLzzwHQNrFiyxe8g0ZmRlc27cfbVq1ZvS996FrGce4hyaQl5c3UmfQf2E2mtZeyX4vXLhAXl5eBX4SUR6aCKo0Jrl1LxBbs0YNnpr8OAA7d5l45PHJnDt3DoDP5nzJhHEPMGHceLp06sxdd9zJ14sXAbwE9L2SnY6ZMJ6EfftKWiwNpSFLVDK5zU37bgYYNmQoQUFB5Ofn88wLz9tDehxYk5+fz8wPZ7NzlwmA+0eOsq/bS2fQh5dz/1Ygv5i/g8AIs9Ekxa4HaKJElXPU4ukMeh+gG0DH9u0B2LJ9G0ePHwM4D+jNRtN5nUE/Dxi25LvvaBuvp3bt2tSpXYeTySf9gM4oLbpXygfYAhwGvgeWmY2mS+XYnrgCmihR7ZdnPPHnZeeozYHooKAgdC3jANhr3muft9JsNJ23vV4EYE4wqysa2ra1v+xeAcfRGRgCLATO6Az62TqDPqICtitKSRMlqjx7xqUuAK1btSIgIACAAwcP2uftcVhuD8ChI4exWCz4+fnRTt+W5T//BLYSuazuHnQX0dWjqFKlCukZGezes5ufVv7C8RMnwoAHgWt1Bv21ZqPp2JV9NFEWmgjq1TKur86gbw9cj9JbqDwOAYuBugANYxuoMw4fPWJ/meCw/FHgck5OTkjSyZPE1q9Po4YN7fPqXMkBDL5jkNP7vr378OjEh/lr61aee/kFTiYnNwNW6Az6zlIVrnwaCapneyb5+AYYAHedAcocNJ1B3wvlXLCivtNbgf0AoaGh6sRLmWomUu0vzEZTvs6gvwCEXLqUCUBISIh9dpkak/Lz8zHt3sWuPbs5ffoMvr4+tGjegmt69SY8PJzOHTsy7/M5DLl3OGfOnmmN0iNq2hV9QlFqmgjqVdIzaRDgr4+PV88nr4TVamXhN4sBbgc+BggKLPjdyC24tplbaNUcx/mBAYH26aX50bkAcDL5JNcOuJFTp08XWSA4OJhnn3iKQbffQa2aNZkwbjwvv/EawFidQf+e2WjystN/76KJoHq6RLXm5xqBDhW86TCAvr2vYeyo0Ve8EYvFYg+qL8plEC5fvqzODwwMsL8MLrRqMBSE+lLBOpml2O02YNfF9PT4i+npoAT3D5RLMIFA/6ysrKYvvf4qLZo3p02r1gy48SbenjqFS5cvx6E0Nm0u0wcVZaKRoF4Vt7lZQSmVjDt3XPlGrE4FUxrAxYx0dUL1atXtL9VzT1vvpWiAqlUjAcjMzLDPVl+4Yqs6dwFus+1zlWM/YZ1BPwn4zmq1Dly05BvatGpNWFgY3bp24/fVq0CCWuk0EdSrpGfSdmDMoiXfsGjJNxWxvUPAX4BTD6EmjRvz19YtAK0clm0B+EVGRFAjRrlLzbxPbWv6uzQ7MxtNl4GvXcyz6gz6L4GBjscSEx1tfxldzGqiAmkiqFfJbW4fA7HALZS/1fcA8DS27nkHDx3kYvpFIqpE0KxJU/syjre5tANo2qSJOmHHzp32l38C6Az6FkAPwF53Pgn8ZgsoOoM+GsgyG02uSuD6AKGhaiMV2dnqra+Xi1leVCBNBPVqaEyy3f/5jO2vwugM+kSr1drMtGsXPbv3oIOthxLKdcw+wE7gcYCO7Tuq65l277K//FNn0F8DrKQgpHardQb9tcBEYCoQoDPoVwKfA+uBUyj/Rm4EngW4tm8/deUDBw/YXyaV/5MKdzQR1KvkHLWybACard2wnp7de9CkUWP69OrNmnVrfVEafAAICwvj7kF3AbB9xw5sjUIZwG7gMyBAFxdH3drKqe36jX+SlZXVF2gJvAYE+Pn5YbFYbgBusG3WgvLL5gsQW78+t986EID9iYns2rMbIA/lR0BUIo10IVTOUT3x54VBnQew5LulJJ1UCq43X36VG6+/QV2gQWwDPpoxi5o1lPPT92fPtM/62tZpPhLg7jvvYvqUqUyfMpVqVaval2kIVAX4+ftl3H/faJo2aYqfnx+AH+AbHR3NsLvvYcGXXxFRRek5OG/hAvv635uNplMV/7GFI02UqMI1s9G0WmfQr8rJyen3yOOT+eqTz6latSpT//s2E8c/QGbmJVo0a0ZQkHJa/P7sWWzdvg0gC2XYllKrV7cukx95lMmPPEpOTg5pacr94FFRUfj6Fvymz10wnyXfLbW/nV7+TylKopmgeu4c1SuNAbYk7NtX46bbbmHc6PsZfOcgmjRqrC7w19atvD97JjtMO+2TJhTuh5uTm0tmpnJZ1eEyUBa2Dls/rlhO546dqFmjBoGBgcTExKjrZmRksO7PDfyw7EfWb/zTPvk1s9G0ocI/rSjCp9B1O4/LyTyx7YhvWvvXQzZ6ZH/PX+5Gw/zI7YFh9Sq6w0Ol0hn0bYElQBOA6KgoGjdqTHBQECeTkzlwSO2sfxl4ymw0zXBY9x1sDU6F5KNcWvmagvNSoqOiqF+vPpGRkVitVi6kXcCckEBurtoZKhelceld6ZHkGZooUa+SyzOVymw07dQZ9HHAKOCFcykp9c6lpDgukosyTtKbZqOp8KgLbwMdgV4UNHunAs/Z7me9HXgMpcNDu3MpKb6Ftm23D/gO+MJsNCVWzCcTpaGJEvWQ78X2L4Vs9cj+Xrnckcb5EV5XojrSGfQBKMFrSMG4vlvNRlOx6XJYL4iCBsRss9GUX8wyoYDOtu1IlN+288Bes9G0v4I+gigjTZSoV0nPJI8xG025wEbbX1nWK3H4UNsta9tsf0IjNBFUqfoK4Z4mgno19EwSojJpIqjSM0kI9zQSVDw4FIsQ3kcTQZWqrxDuaSKoMq6vEO5pJKjy7Bkh3NFEUOU6qhDuaeI2NyGEe5ooUeUcVQj3NBJU6ZkkhDuaCKpcnhHCPU0EVVp9hXBPI0G9Oh4SJURl0URQpeorhHuaCKo0JgnhnkaCKnfPCOGOJoIqPZOEcE8TQZWqrxDuaSKo0pgkhHuaCKrV6oMl3zPdjv/pUReFuBLaCCqQl+epqm+eR/YjREWSu2eE8AKaKFGx+mDJ89ChWC1Ik5LwNpoIqtXqg8Xioaqvrw/4SFCFd9FIUMHiqXPUAKThV3gdjQTVh7xcDwXVX1IqvI8mgorVh3yLp85RJajC+2gjqAAeqvoK4Y20EVSrj+eCKiWq8EIaCSqQ56EASYOv8EIaCqoH9yWEl5GgCuEFtBFU8FxQhfBC2giqFcj14L6E8DLaCarFg/sSwsvI3TNCeAHtlKjSmCSESxJUIbyANoIK0uorhBvaCKqUqEK4JUEVwgtIUIXwAtoJqnR4EMIlbQQVPNfhQQgvpI2gStVXCLckqEJ4AQmqEF5AgiqEF5CgCuEFtBFUkC6EQrght7kJ4QW0UaJKhwch3NJOUGWEByFc0k5QpTFJCJckqEJ4AW0EFaTVVwg3tBFUaUwSwi3tBFUak4RwSTtBlXNUIVySoArhBbQTVDlHFcIlbQQVZIQHIdzQRlCl6iuEWxJUIbyA3D0jhBfQTokqjUlCuKSdoEqHByFc0kZQQfr6CuGGNoIqjUlCuKWdoMo5qhAuaSeoco4qhEvaCapUfYVwSRtBBWlMEsINbQRVzlGFcEs7QZVzVCFc0k5Q5RxVCJckqEJ4Ae0EVc5RhXBJ7p4Rwgtoo0QFGeFBCDe0EVQ5RxXCLQmqEF5AO0GVxiQhXNJGUEHOUYVwQxtBlaqvEG5JUIXwAtoJqpyjCuGSdoIqnfKFcEkbQQUJkBBuSBdCIbyABFUILyBBFcILSFCF8AIaaUyS6zNCuKOhoEqPByFc0VBQpUQVwhWNBBVkYF8hXNNIUKVEFcKdf2FQhfA+Ggqqpzr7+gE+HtqXEBVDQ0H1VInqiwRVeBsNBdVTjUmBHtqPEBVHQ0GVxiQhXNFQUKXDgxCuaCioUqIK4YqGgiolqhCuyN0zQngBDZWoUvUVwhUNBVWqvkK4oqGgSokqhCsaCSpczXfP6Ax6HwCz0SS/EuKKaCSoV1+JqjPo6wBPAQOA+oCvzqA/CawC3jIbTYkeORBxVZCgVjCdQR8GvAJMBIILzY4FRgH36gz6L4FnzEbT2Uo9IHFV0FBQvb8xSWfQhwC/AV0B2hsMjBs1hiaNG+Pr68fxE8f5cu5X/LFurR8wBuitM+i7mo2mc5V2UOKqoKGgXhUl6vtA18jISN5+4y16duvuNLNWzZp0bN+BXbt38/izT3EiKakpsEBn0N8g56/CHY10eLCXqJ74q5w86Az6eGCMj48P7739rhrSFb/8zF3D7uH2u+9i3tcLyM/PJ75NGz54fybBwcEA1wE3VcpBiauGhoKa66G/Siu4JgE+N1x3PZ07dgRgyvRpPPHs0+xNMPN34n7efOd/TH7qCQCaNGrM0LuH2Nd9rLIOSlwdNBRU7y5RgWsA7rr9DgCSTibx5dyv7POmAy8B/Lrqd7Zu34bjskB3nUEfVFkHJryfhoLqvSWq7VJMQz8/P/Rt4gH4bfVq8vPzAX43G02TzEbTq8DHACt//w2ABrENiKpeHSAIMFT4gYmrhoaC6tUlaneA5s2aERoaCkDiAfUy6TqH5dYD7E8suITaVt/W/rJbZRyYuDpoKKjeW6IC7QHaxuvVCYkHDthf7nVYbg/AgUMH1Qnt9Oo6HSrjwMTVQSNB9XrVAWKio9UJSSdP2l869kBKBLhw4QKZmZkAREep61Sv5GMUXkwT11HjWlZl47r+HtuXj2+AAch2s1hZG3bCAbXaC5CdnWV/meGw3CX7i6zsbMLCwggNUdepUsZ9in8RLQQ1ITTUn/aGGI/t0MfHv11Fb1L5n4JhSK2ua9hWwMdqW8DXV11HxjAVLv3jQQ0Mqzfinz6GCpAJcOmyWmASFBzE5azLAKEOywVjC2RwkFJoZ15S10mv/MMU3krOUSvGBYCU1FR1Qu2atewvmzgs1wSgSngVwsPDAUg9r65zoVKPUHg1CWrF2AGwa/dudULTJmo+Wzss1xqgSePG6gTTrl1O2xCiOBLUivEnQMK+BLKylEakZk2b2ec5Xh/tBsr1Vjvjzp1O2xCiOBLUinEUOJmbl8fuvXsA6NfnGvu8ATqD/jmdQT8OeNBxXtLJJM6cPQNKT4ytHj5m4UUkqBXAdovaGoAfVywHoFHDhtwx8Hb7Iq8DHwH+XTp1omf3HijLrrDP32I2mi577oiFt5GgVpwZAN8v+xFzQgIAr77wIs88/iS1atYkOjqa8WPG8uH7swBITk527LT//j9xwMJ7qNfzRPnpDPpvgEE1a9Rg1rT30cXFFbvcsePHeOTxyfY+v1uArmajKd+Dhyq8jAS1AukM+khgI6Dz8fHhur79GDf6fho3aoSfnx/HbEOx/LB8GXl5eQCngE5mo+n4P3rgQvMkqBVMZ9BHA9OAYbjvbbQceNhsNB3xxHEJ7yZBrSQ6g74V8DxwM7a+wEAWynChb5iNpk3/1LEJ7yNBrWS2wbcjURruzssgZuJKSFCF8AJyeUYILyBBFcILSFCF8AISVCG8gARVCC8gQRXCC0hQhfACElQhvIAEVQgvIEEVwgtIUIXwAhJUIbyABFUILyBBFcIL/B/30NsOymgkzgAAAABJRU5ErkJggg==';window.stressLegendReady=scaleBar.decode();
 window.drawNext=k=>{
   const drift=ease(0,1066,k);
   const aim=model([.03,-.60,.12],lift);
   const inside=shot(model([-.54+.000167*Math.min(k,24),1.90,1.52],lift),aim,48);
   const target=add(wideAim,[0,0,.62]);
   const wide=shot(polar(target,(166+7*drift)*rad,38*rad,5.65),target,39);
   const cam=blend(inside,wide,ease(0,140,k)), trails=1-ease(0,52,k);
   // Carry the preceding clip's actual head positions and velocities into its fade.
   const coast=12*(1-Math.exp(-(k+1)/12));
   const progress=[.5,1,1.5].map(speed=>Math.min(1,(276+coast)*speed/(244*1.5)));
   window.showPaper=true;window.filmCamera=cam;
   window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:.38*(1-ease(12,110,k)),ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[...progress,trails],stressGain:ease(459,549,k)*(1-ease(737,811,k))};
   ctx.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);
   if(trails>0)progress.forEach((v,i)=>speedTag(i,v,cam,trails));
   ctx.save();
   const g=ctx.createLinearGradient(0,0,0,395);
   g.addColorStop(0,'rgba(7,13,16,.95)');g.addColorStop(.60,'rgba(7,13,16,.85)');g.addColorStop(1,'rgba(7,13,16,0)');
   ctx.globalAlpha=ease(42,95,k)*(1-ease(740,805,k));ctx.fillStyle=g;ctx.fillRect(0,0,1920,395);ctx.restore();
   ctx.save();ctx.globalAlpha=window.paperState.stressGain;ctx.drawImage(scaleBar,1576,371);ctx.restore();
   ctx.save();ctx.globalAlpha=ease(1021,1066,k);ctx.fillStyle='#000';ctx.fillRect(0,0,1920,1080);ctx.restore();
   return composite;
 };
})();
