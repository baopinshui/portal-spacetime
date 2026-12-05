
  const stage=structuredClone(targetScene);
  const original=structuredClone(S);
  const tStart=start+530*dt+dt*2749+.060*(2749-165)-.128*(2749-820-60);

  const yaw=Math.atan2(stage.mouths[0].basis[2][0]*-1,stage.mouths[0].basis[2][2]*-1);
  const endFrame=756, cameraAim=C.add(A,[0,.27,0]), baseAngle=-.42+.00062*(2749-1579-112-56);
  const clamp01=x=>Math.max(0,Math.min(1,x));
  const ease=x=>{x=clamp01(x);return x*x*x*(10+x*(-15+6*x));};
  const mix=(a,b,u)=>a+(b-a)*u;
  const turn=(v,ang)=>[Math.cos(ang)*v[0]+Math.sin(ang)*v[2],v[1],-Math.sin(ang)*v[0]+Math.cos(ang)*v[2]];
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  window.returnFrame=i=>{
    const k=i+1,u=k/endFrame,motion=ease((k-14)/700);
    const angle=yaw*ease((k-34)/580);
    const t=mix(tStart+.028*k,0,motion);
    const b=.8*(1-ease((k-112)/568));
    const properFactor=Math.sqrt(1-b*b);
    const obj=structuredClone(original);
    obj.mouths[0].basis=original.mouths[0].basis.map(v=>turn(v,angle));
    obj.mouths[1].velocity=[0,0,-b];
    const rim=obj.objects.find(o=>o.id==='A-rim-clock');
    rim.position=C.add(A,turn([.79,-.42,-1.12],angle));
    for(const o of obj.objects){
      if(o.id==='ground'||o.id.startsWith('pass-'))continue;
      o.proper=offset*(1-motion);
      if(o.id==='B-rim-clock'){
        o.position=C.add(B,[.85,.27,-1.22*properFactor]);
        o.velocity=[0,0,-b];o.proper-=b*1.22;
      }
    }
    if(k<128){
      const shrink=1-ease(k/128);
      for(const o of obj.objects.filter(o=>o.id.startsWith('pass-')))o.size=o.size.map(v=>v*shrink);
    }else obj.objects=obj.objects.filter(o=>!o.id.startsWith('pass-'));
    setScene(obj);
    const aim=C.mix(cameraAim,[.25,-.10,4.0],ease(k/704));
    const radius=mix(7.21,34,ease(k/733));
    const rise=mix(1.55,8.25,ease(k/724));
    const bearing=baseAngle+.00062*k+(-.00084-.00062)*k*u*.5-.48*ease(k/720);
    const eye=[aim[0]+Math.sin(bearing)*radius,aim[1]+rise,aim[2]-Math.cos(bearing)*radius];
    camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
    camera.coordinateTime=t;camera.properTime=t;settings.fov=mix(60.4,57,ease(k/695));
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
    ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:endFrame,yaw,startTime:tStart};
};

