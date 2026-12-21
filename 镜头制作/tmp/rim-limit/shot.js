window.startOrbit=async function(previous){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const textures=[];
 for(const [index,url] of window.chapterAssets.entries()){
   const im=new Image();im.src=url;await im.decode();
   const tex=gl.createTexture();gl.activeTexture(gl.TEXTURE0+index+18);gl.bindTexture(gl.TEXTURE_2D,tex);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
   for(const a of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,a,index?gl.CLAMP_TO_EDGE:gl.REPEAT);
   for(const a of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,a,gl.LINEAR);
   textures.push(tex);
 }
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.activeTexture(gl.TEXTURE0);
 window.chapterBind=prog=>{const field=gl.getUniformLocation(prog,"stressMix");if(field!==null)gl.uniform2f(field,window.ink||0,window.pressure||0);const active=gl.getUniformLocation(prog,'chapterOn');if(active===null)return;gl.uniform1i(active,1);gl.uniform1i(gl.getUniformLocation(prog,"chapterTitleVisible"),window.chapterTitleVisible?1:0);
  for(const [i,name] of ['chapterSky','chapterType'].entries()){gl.activeTexture(gl.TEXTURE0+18+i);gl.bindTexture(gl.TEXTURE_2D,textures[i]);gl.uniform1i(gl.getUniformLocation(prog,name),18+i);}gl.activeTexture(gl.TEXTURE0);};
 const base=structuredClone(previous.scene),moving=structuredClone(base),B=moving.mouths[1],v=.92,dist=60,source=[1100,25,0];
 B.center=[1100,25,-dist];B.basis=[[1,0,0],[0,1,0],[0,0,1]];B.velocity=[0,0,v];
 for(const scene of [base,moving])Object.assign(scene.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
 moving.camera={...base.camera,mode:'free',state:{chart:0,pair:0,q:source},properTime:0,coordinateTime:0};
 moving.objects=moving.objects.filter(o=>!JSON.stringify(o).includes('worldtube'));
 setScene(moving);
 const frames=311, poses=[], events=[];
 const smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
 const quintic=t=>{t=Math.max(0,Math.min(1,t));return t*t*t*(10+t*(-15+6*t));};
 const approach=dist/v-1.4,slowAt=5.05,slowRate=.026,fastRate=.18;
 const stopZ=base.camera.state.q[2],brakeZ=stopZ-1.25;
 const properSpeed=beta=>beta/Math.sqrt(1-beta*beta),cruiseU=properSpeed(v);
 // Set the readable pass by distance; the remainder still stops at the default A view.
 const brakingStages=[[.27,v,.72],[.63,.72,.62],[stopZ-brakeZ-.90,.62,0]].map(([distance,initial,final])=>{
   const u0=properSpeed(initial),u1=properSpeed(final);
   return {u0,u1,duration:2*distance/(u0+u1)};
 });
 let stage=0,stageTime=0,atBrake=false,stopFrame=-1,brakeFrame=-1;
 function setAxialU(uz){
   const speed=Math.hypot(...camera.E.map(e=>e[0]));
   if(speed>1e-12)camera._boost(camera.E.map(e=>e[0]/speed),Math.asinh(uz)-Math.asinh(speed));
 }
 // Integral of the smooth velocity profile 1-3x²+2x³.
 const brakeIntegral=x=>x-x*x*x+.5*x*x*x*x;
 let lastKey='',exitAt=-1,slowFrame=-1;
 for(let n=0;n<500;n++){
   const i=n*564/(frames-1),lastI=Math.max(0,(n-1)*564/(frames-1));
   const approachClock=u=>approach*(1-(1-u/95)**2)+.018*u;
   let dt=approachClock(i)-approachClock(lastI);
   if(exitAt>=0){
     // Change the sampling clock at the actual title approach, without touching the observer velocity.
     if(slowFrame<0){
       const toCue=(slowAt-camera.state.q[2])/camera.U[3];
       dt=fastRate;
       if(toCue<=fastRate){dt=Math.max(0,toCue)+slowRate*(1-Math.max(0,toCue)/fastRate);slowFrame=n;}
     }else{
       dt=slowRate+(.0033-slowRate)*smooth((n-65)/10)+(.015-.0033)*quintic((n-202)/44);
     }
   }
   if(i<60){camera.coordinateTime+=dt;camera.properTime+=dt;}
   else if(dt>0){
     const steps=Math.ceil(dt/.02);
     for(let k=0;k<steps;k++){
       let span=dt/steps;
       if(exitAt>=0&&!atBrake){
         const toBrake=(brakeZ-camera.state.q[2])/cruiseU;
         if(toBrake<=span){
           if(toBrake>0){camera.properTime+=camera._drift(toBrake);span-=toBrake;}
           atBrake=true;brakeFrame=n;
         }
       }
       if(!atBrake){camera.properTime+=camera._drift(span);continue;}
       while(span>1e-12&&stage<brakingStages.length){
         const {u0,u1,duration}=brakingStages[stage],h=Math.min(span,duration-stageTime);
         const a=stageTime/duration,b=Math.min(1,(stageTime+h)/duration);
         setAxialU(u1+(u0-u1)*(brakeIntegral(b)-brakeIntegral(a))/(b-a));
         camera.properTime+=camera._drift(h);
         setAxialU(u1+(u0-u1)*(1-smooth(b)));
         span-=h;stageTime+=h;
         if(stageTime>=duration-1e-12){stageTime=0;stage++;}
       }
       if(stage===brakingStages.length&&stopFrame<0)stopFrame=n;
       if(span>0)camera.properTime+=camera._drift(span);
     }
   }
   if(camera.frozen)throw Error(camera.lastError);

   const ss=PortalStudioCore.snapshot(camera),key=ss.state.chart+':'+(ss.state.q[0]>500);
   if(key!==lastKey||[64,70,85,130,160,180,192,225,233,310].includes(n)){events.push({n,state:ss.state,U:ss.U,time:ss.coordinateTime});lastKey=key;}
   if(exitAt<0&&ss.state.chart===0&&ss.state.q[0]<500)exitAt=n;
   poses.push(ss);
   if(stopFrame>=0)break;
 }
 if(stopFrame<0)throw Error('camera did not stop');
 const stop=poses[stopFrame],durationTurn=136,turnRamp=36,enterOrbit=stopFrame+durationTurn;
 const gate=base.mouths[0].center,initialRadius=stop.state.q[2]-gate[2];
 if(Math.abs(initialRadius-stopZ)>1e-6||Math.hypot(...stop.U.slice(1))>1e-7)throw Error('incorrect end of brake');
 // Integral of a C² velocity ramp: no acceleration step at either end.
 function rampIntegral(t,length){
   if(t<=0)return 0;
   if(t>=length)return t-length/2;
   const x=t/length;return length*x**4*(2.5-3*x+x*x);
 }
 const start=30884-28008,firstFrame=28008+start,endExclusive=31427;
 let normal=false;
 function trajectory(n){
   if(n<=stopFrame)return poses[n];
   const elapsed=n-stopFrame,turnDelta=Math.min(elapsed,durationTurn);
   const progress=(rampIntegral(turnDelta,turnRamp)-rampIntegral(turnDelta-durationTurn+turnRamp,turnRamp))/(durationTurn-turnRamp);
   const t=Math.max(0,n-enterOrbit)/60;
   const elapsedShot=Math.max(0,(28008+n-30077)/60);const lift=quintic(t/3.8),orbitAngle=Math.PI/180*(9.1*rampIntegral(t,1.9)-13.6*rampIntegral(elapsedShot,2.2));
   const push=quintic(elapsedShot/3.5);const radius=initialRadius-.5*lift-1.05*push,height=1.72*lift+.22*push;
   const co=Math.cos(orbitAngle),si=Math.sin(orbitAngle);
   const q=[gate[0]-radius*si,gate[1]+height,gate[2]+radius*co];
   const yaw=Math.PI*progress+orbitAngle,pitch=-Math.atan2(height,radius);
   const sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
   const E=[[0,-cy,0,-sy],[0,sp*sy,cp,-sp*cy],[0,-sy*cp,sp,cy*cp]];
   const clock=elapsed*.015+(1/60-.015)*rampIntegral(elapsed,30);
   return {state:{chart:0,pair:0,q},mode:t>0?'static':'free',U:[1,0,0,0],E,
     coordinateTime:stop.coordinateTime+clock,properTime:stop.properTime+clock};
 }
 const thinFrame=window.limitShapes.findIndex(shape=>shape.a===0&&shape.h===0);
 if(thinFrame<0)throw Error('Thin portal frame missing');
 window.orbitFrame=k=>{
   const n=start+k,restore=n>stopFrame;
   window.chapterTitleVisible=!restore;
   if(restore!==normal){setScene(restore?base:moving);normal=restore;}
   const shape=window.limitShapes[k]; if(params.a!==shape.a || params.h!==shape.h)setParameters(shape); if(params.a!==shape.a||params.h!==shape.h||params.R!==2)throw Error("Camera and geometry parameters diverged");
   window.ink=1;window.pressure=0;
   const recovery=quintic((k-thinFrame+24)/24);
   settings.exposure=base.settings.exposure*Math.pow(.11,1-recovery);
   PortalStudioCore.install(camera,trajectory(n));settings.fov=base.settings.fov;
   draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
   return canvas.toDataURL('image/jpeg',.969).split(',')[1];
 };
 const framesOut=endExclusive-firstFrame;
 const sample=n=>({n,frame:28008+n,pose:trajectory(n)});
 return {frames:framesOut,firstFrame,endExclusive,stopFrame,enterOrbit,
   samples:[start,stopFrame,enterOrbit,enterOrbit+120,enterOrbit+400,start+framesOut-1].map(sample)};
};




