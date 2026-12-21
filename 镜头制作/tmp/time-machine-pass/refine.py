from pathlib import Path
d=Path('tmp/time-machine-pass');p=d/'shot.js';s=p.read_text('utf-8-sig')
s=s.replace('[477,0],[641,10]','[620,0],[666,10]').replace('[1150,239.2],[1210,240.8]','[1140,240],[1220,240]')
i=s.index(' const delta=sub(eyeAt');j=s.index(' function view(',i)
s=s[:i]+''' const groundNear=eyeAt(fly),closestT=fly+dot(sub(waiting,groundNear),camV)/dot(camV,camV);
 const lateral=sub(add(waiting,[0,2.65,0]),eyeAt(closestT));
 const delta=sub(add(eyeAt(fly),lateral),at(fly)),dv=dot(delta,camV),v2=dot(camV,camV);
 const delay=(dv+Math.sqrt(dv*dv+(1-v2)*dot(delta,delta)))/(1-v2);
 const cameraFly=385+(fly+delay-anchor.coordinateTime)*.6;
 function follower(k,s){
  const p=ride(s+(cameraFly-sfly)*ramp(k,1730,1883));
  if(p.state.chart===0&&p.U[0]>1.2){
   const rise=ramp(k,1780,1888),arc=ramp(k,1810,1930);
   const eye=add(p.state.q,[lateral[0]*arc,lateral[1]*rise,lateral[2]*arc]),t=p.coordinateTime;
   const d=sub(at(t),eye),vv=dot(d,v),dt=dot(d,d)/(Math.sqrt(vv*vv+(1-dot(v,v))*dot(d,d))+vv);
   const moving=at(t-dt),past=waiting;
   const blend=.45*ramp(k,1800,1905)*(1-.75*ramp(k,2110,2230));
   const target=mix(moving,past,blend),look=unit(sub(target,eye));
   const ray=PortalMotion.boost([1,...mul(look,-1)],mul(camV,-1));
   const prior=unit(PortalMotion.boost(p.E[2],mul(camV,-1)).slice(1));
   const aim=unit(mix(prior,unit(mul(ray.slice(1),-1)),ramp(k,1770,1880)));
   return pose(eye,add(eye,aim),t,camV);
  }return p;
 }
'''+s[j:]
s=s.replace(' function panelName(',''' function lens(cameraPose,x,y,side,pair,col){
  const cx=x+side*93,cy=y-119,rr=79;
  view(cameraPose,47,0,230);
  const lensCanvas=document.createElement('canvas');lensCanvas.width=220;lensCanvas.height=220;
  lensCanvas.getContext('2d').drawImage(canvas,0,430,220,220,0,0,220,220);
  ctx.strokeStyle=col;ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,11,0,2*Math.PI);ctx.stroke();
  ctx.beginPath();ctx.moveTo(x,y-11);ctx.lineTo(cx,cy);ctx.stroke();
  ctx.save();ctx.beginPath();ctx.arc(cx,cy,rr,0,2*Math.PI);ctx.clip();ctx.drawImage(lensCanvas,cx-rr,cy-rr,2*rr,2*rr);ctx.restore();
  ctx.beginPath();ctx.arc(cx,cy,rr,0,2*Math.PI);ctx.stroke();
  tag(cx,cy-rr,pair,col);
 }
 function panelName(''')
s=s.replace("const zeroAlpha=ramp(k,246,300)*(1-ramp(k,479,530));","const zeroAlpha=ramp(k,246,300)*(1-ramp(k,479,519));")
s=s.replace("for(const [pos,pair,c] of [[A,['aa','ab'],leftCol],[B,['bb','ba'],rightCol]]){const xy=project(labels,pos,57);tag(xy[0],xy[1],pair,c);}","for(const [pos,pair,c,side,viewPose] of [[A,['aa','ab'],leftCol,1,aPose(710,0)],[B,['bb','ba'],rightCol,-1,pose(add(B,[2,1,8]),B,0)]]){const xy=project(labels,pos,57);lens(viewPose,xy[0],xy[1],side,pair,c);}")
# Render the lens from a square camera viewport so a small aperture covers the magnifier.
s=s.replace('view(cameraPose,47,0,230);',"C.install(camera,cameraPose);settings.fov=47;draw({rect:[0,0,220,220],origin:[0,0],size:[220,220]},true);").replace('drawImage(canvas,0,430,220,220','drawImage(canvas,0,860,220,220')
p.write_text(s,'utf8')
