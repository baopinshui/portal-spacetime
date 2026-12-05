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
 window.chapterBind=prog=>{const active=gl.getUniformLocation(prog,'chapterOn');if(active===null)return;gl.uniform1i(active,1);gl.uniform1i(gl.getUniformLocation(prog,"chapterTitleVisible"),window.chapterTitleVisible?1:0);
  for(const [i,name] of ['chapterSky','chapterType'].entries()){gl.activeTexture(gl.TEXTURE0+18+i);gl.bindTexture(gl.TEXTURE_2D,textures[i]);gl.uniform1i(gl.getUniformLocation(prog,name),18+i);}gl.activeTexture(gl.TEXTURE0);};
 const base=structuredClone(previous.scene),moving=structuredClone(base),B=moving.mouths[1],v=.92,dist=60,source=[1100,25,0];
 B.center=[1100,25,-dist];B.basis=[[1,0,0],[0,1,0],[0,0,1]];B.velocity=[0,0,v];
 for(const scene of [base,moving])Object.assign(scene.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
 moving.camera={...base.camera,mode:'free',state:{chart:0,pair:0,q:source},properTime:0,coordinateTime:0};
 moving.objects=moving.objects.filter(o=>!JSON.stringify(o).includes('worldtube'));
 setScene(moving);
 const frames=311, poses=[], events=[];
 const smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
 const approach=dist/v-1.4,slowAt=5.05,slowRate=.026,fastRate=.18;
 const stopZ=base.camera.state.q[2],brakeZ=stopZ-1.25,turnBegin=237,turnEnd=301;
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
 for(let n=0;n<frames;n++){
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
       dt=slowRate+(.0033-slowRate)*smooth((n-65)/10)+(.052-.0033)*smooth((n-202)/12);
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
   if(n>=turnBegin){
     if(Math.hypot(...ss.U.slice(1))>1e-8)throw Error('turn before stop');
     const angle=Math.PI*smooth((n-turnBegin)/(turnEnd-turnBegin)),c=Math.cos(angle),s=Math.sin(angle);
     ss.E=[[0,-c,0,-s],[0,0,1,0],[0,-s,0,c]];
   }
   poses.push(ss);
 }
 // Uniform 60 fps sampling of the approved shot up to its original overcrank cue.
 const duration=slowFrame+60;
 if(slowFrame!==61)throw Error("The reference slow-motion boundary changed");
 const clock=t=>{const u=t*564/(frames-1);return approach*(1-(1-u/95)**2)+.018*u;};
 window.orbitFrame=n=>{
   const sourceTime=n*slowFrame/duration;
   const frame=Math.floor(sourceTime),fraction=sourceTime-frame;
   PortalStudioCore.install(camera,poses[frame]);
   const delta=frame<exitAt?clock(sourceTime)-clock(frame):
      fraction*(poses[frame+1].properTime-poses[frame].properTime);
   if(delta>0)camera.properTime+=camera._drift(delta);
   if(camera.frozen)throw Error(camera.lastError);
   window.chapterTitleVisible=true;settings.fov=base.settings.fov;
   draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
   return canvas.toDataURL('image/jpeg',.969).split(',')[1];
 };
 return {frames:duration,sourceFrames:slowFrame};
};
