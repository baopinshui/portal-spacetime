window.beginCompound=async function(width,hq){
  const old=await(await fetch('flip.json')).json(),height=width*9/16;
  cancelAnimationFrame(raf);paused=true;studioExportSize=[width,height];resize();
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false}),view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  const mix=(a,b,u)=>a+(b-a)*u, vec=(a,b,u)=>a.map((x,i)=>mix(x,b[i],u));
  window.gelMounted=true;window.motionLive=true;
  window.compoundFrame=async k=>{
    const q=k/53,u=q*q*q*(10+q*(-15+6*q));
    const p=JSON.parse(JSON.stringify(old)),gate=p.mouths[1],exit=p.mouths[0];
    const flip=.4*(1-u),g=1/Math.sqrt(1-flip*flip),roll=.25*u;
    const clock=mix(-2.65,-.95,u);
    gate.center=[3,0,1.15*u];gate.basis=[[-1,0,0],[0,1,0],[0,0,-1]];gate.velocity=[0,0,-flip];
    gate.motion={mode:'once',reference:0,keys:[-22,-21,0,9,10].map((tau,i)=>{
      const on=(i===0||i===4)?0:1;return {tau,a:[on*g*g*flip*flip/3,0,0],omega:[0,on*g*g*flip/3,on*roll]};
    })};
    const angle=Math.PI*u;
    exit.center=[3-mix(13,6,u)*Math.cos(angle),0,1.15*u+9*Math.sin(angle)];
    exit.basis=[ [Math.cos(angle),0,-Math.sin(angle)],[0,1,0],[Math.sin(angle),0,Math.cos(angle)] ];
    const speed=.5*u,dust=p.objects[1];
    dust.time=clock;dust.position=[3,0,.675*u];dust.velocity=[0,0,speed];
    window.staticVisual=p.mouths.slice().reverse();window.dustShape=p.dust;
    studioTransition=true;try{setScene(p);}finally{studioTransition=false;}
    const eye=vec(old.eye,[2.43,1.32,.32],u),f=vec(old.forward,[.57,-1.32,.39],u);
    camera.reset({chart:0,pair:0,q:eye},f,[0,1,0]);camera.setMode('free');
    const gamma=1/Math.sqrt(1-speed*speed);
    camera.E=camera.E.map(e=>[gamma*speed*e[3],e[1],e[2],gamma*e[3]]);
    camera.U=[gamma,0,0,gamma*speed];camera.coordinateTime=clock;
    await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
    const samples=hq?[[-.25,-.25],[.25,.25]]:[[0,0]];
    for(let i=0;i<samples.length;i++){view.origin=samples[i];draw(view,true);ctx.globalAlpha=1/(i+1);ctx.drawImage(canvas,0,0);}
    ctx.globalAlpha=1;return film.toDataURL('image/png').split(',')[1];
  };
  return {width};
};
