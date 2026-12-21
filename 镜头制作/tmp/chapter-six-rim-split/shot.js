  const old=route.at(-1),previous=route[0],A=cfg.mouths[0].center,B=cfg.mouths[1].center;
  const scale=width/1920,half=width/2,normal=cfg.mouths[1].basis[2],up=[0,1,0];
  const mix=(a,b,f)=>add(mul(a,1-f),mul(b,f));
  const ease=(v)=>{const s=Math.max(0,Math.min(1,v));return s**3*(10+s*(-15+6*s));};
  const angle=Math.atan2(old.q[0]-A[0],old.q[2]-A[2]);
  const clock=k=>old.T+(old.T-previous.T)*(k+1);
  const left=k=>add(A,[7.3*Math.sin(angle-.00027*(k+1)),old.q[1]-A[1],7.3*Math.cos(angle-.00027*(k+1))]);
  const target=add(add(B,mul(normal,-6.8)),[0,1.12,0]);
  const state=k=>{
    const eye=left(k),split=ease((k-23)/79),u=ease((k-29)/139);
    const pos=mix(eye,target,u);pos[1]+=2.0*Math.sin(Math.PI*u);
    const point=mix(aim,add(B,[0,.12,0]),ease((k-29)/110));
    return {k,T:clock(k),eye,split,pos,point};
  };
  function reset(q,focus,T){camera.reset({chart:0,pair:0,q},unit(sub(focus,q)),up);camera.setMode('static');camera.coordinateTime=T;}
  function pane(side,k,st){
    const {eye,split,T,pos,point}=st;
    reset(side?pos:eye,side?point:aim,T);
    settings.fov=Math.atan(960/(1164-110*split))*360/Math.PI;
    draw({rect:[side*half,0,half,height],size:[width,height],origin:[(side?1:-1)*width*.25*split,0]},true);
    ctx.drawImage(canvas,side*half,0,half,height,side*half,0,half,height);
  }
  const tr=geometry.proper.tracks[0];
  function overlay(k){
    const {eye,T}=state(k);reset(eye,aim,T);
    const basis=camera._restDirections(),dot=(v,f)=>v.reduce((a,n,i)=>a+n*f[i],0);
    function project(p){const z=sub(p,eye),d=dot(z,basis[2]);return [960+1164*dot(z,basis[0])/d,540-1164*dot(z,basis[1])/d];}
    const residual=t=>{const s=tr.at(t),p=sub(s.z.slice(1),mul(s.F[1].slice(1),2));return s.z[0]+norm(sub(p,eye))-T;};
    let t=old.tau;
    for(let j=0;j<8;j++){const f=residual(t);if(Math.abs(f)<1e-10)break;t-=f/((residual(t+.00001)-residual(t-.00001))/.00002);}
    const s=tr.at(t),x=mul(s.F[1].slice(1),-1),z=s.F[3].slice(1);
    const points=Array.from({length:33},(_,i)=>{const a=.8*i/32;return project(add(A,mul(add(mul(x,Math.cos(a)),mul(z,Math.sin(a))),2)));});
    return {axis:[project(A),project(add(A,mul(up,2.82)))],arc:points,actual:1.16,speed:2.32,error:residual(t)};
  }
  window.compoundFrame=k=>{
    const st=state(k);
    if(st.split===0){reset(st.eye,aim,st.T);settings.fov=Math.atan(960/1164)*360/Math.PI;draw(view,true);ctx.drawImage(canvas,0,0);}
    else {pane(0,k,st);pane(1,k,st);ctx.save();ctx.globalAlpha=ease((k-23)/33);ctx.fillStyle='#f5f5f0';ctx.fillRect(958*scale,0,4*scale,height);ctx.restore();}
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {first:state(-1),last:state(656),overlay:Array.from({length:24},(_,k)=>overlay(k)),renderer:getState().render.renderer};
