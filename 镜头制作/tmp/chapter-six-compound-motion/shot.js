window.beginCompound=async function(width){
  const {cfg,previous,specs}=/* CONFIG */;
  const P=ProperPortal,{add,sub,mul,norm}=P,unit=x=>mul(x,1/norm(x));
  const mix=(a,b,t)=>add(a,mul(sub(b,a),t));
  function ease(k,a,b){const x=Math.max(0,Math.min(1,(k-a)/(b-a)));return x**3*(10+x*(-15+6*x));}
  function area(k,a,b){const x=Math.max(0,Math.min(1,(k-a)/(b-a)));return (b-a)*x**4*(2.5+x*(-3+x))+Math.max(0,k-b);}
  function lab(k){return previous.T+.043*(k+1)+.075*area(k+1,0,95);}
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  const aperture=k=>.3*ease(k,1,62);
  cfg.params={R:2,a:0,h:0};
  cfg.settings={...settings,...cfg.settings};
  // The original fixed pedestal has only 4 cm of clearance beneath B.
  // Certify its separating faces in laboratory coordinates using the same
  // Hermite center curves and a projected bound for the whole rounded disk.
  const nativeCheck=P.checkBody;
  function separated(tr,o,r){
    function outsideTail(s,dir){
      let lo=0,hi=Infinity;
      for(let j=1;j<4;j++){
        const v=s.F[0][j]*dir,p=s.z[j]-o.position[j-1],b=o.size[j-1]+r*Math.hypot(1,v);
        if(v===0){if(Math.abs(p)>b)return true;continue;}
        const a=(-b-p)/v,c=(b-p)/v;
        lo=Math.max(lo,Math.min(a,c));hi=Math.min(hi,Math.max(a,c));
      }
      return hi<lo;
    }
    const S=tr.samples,h=tr.dt,amax=Math.max(...tr.keys.map(key=>norm(key.a)));
    if(!outsideTail(S[0],-1)||!outsideTail(S.at(-1),1))return false;
    for(let i=1;i<S.length;i++){
      const p=S[i-1],q=S[i];
      let clear=false;
      for(let j=1;j<4&&!clear;j++){
        const v=Math.max(Math.abs(p.F[0][j]),Math.abs(q.F[0][j]));
        const extent=r*Math.cosh(Math.asinh(v)+h*amax);
        const hull=[p.z[j],q.z[j],p.z[j]+h*p.F[0][j]/3,q.z[j]-h*q.F[0][j]/3];
        clear=Math.min(...hull)-extent>o.position[j-1]+o.size[j-1]+1e-5||
              Math.max(...hull)+extent<o.position[j-1]-o.size[j-1]-1e-5;
      }
      if(!clear)return false;
    }
    return true;
  }
  P.checkBody=(g,o,result)=>{
    if(o.id==='platformB'&&o.type==='box'&&o.fixed&&o.angles.every(x=>x===0)&&o.velocity.every(x=>x===0)&&
       result.segments.every(s=>s.chart===0)&&g.proper.tracks.every(tr=>separated(tr,o,g.R+g.a)))return;
    nativeCheck(g,o,result);
  };
  cancelAnimationFrame(raf);paused=true;studioExportSize=[width,height];resize();
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  function pose(k){
    const q=mix(previous.q,[2.6,6.55,14.2],ease(k,44,390));
    const aim=mix(previous.aim,[-1.2,1.3,-3.2],ease(k,75,394));
    camera.reset({chart:0,pair:0,q},unit(sub(aim,q)),[0,1,0]);camera.setMode('static');
    camera.coordinateTime=lab(k);settings.fov=360/Math.PI*Math.atan(960/1164);
    return {q,aim,T:camera.coordinateTime};
  }
  window.compoundFrame=k=>{
    const a=aperture(k);
    if(Math.abs(params.a-a)>1e-12)setParameters({R:2,a,h:2*a/Math.PI},false);
    pose(k);draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  const samples=[-1,0,35,62,140,215,303,375,450,525,600,646].map(k=>{
    const p=pose(k);
    return {k,...p,a:aperture(k),mouths:geometry.proper.tracks.map(tr=>{
      const s=tr.centerAt(p.T);return {tau:s.tau,center:s.z.slice(1),frame:s.F,control:tr.controls(s.tau)};
    })};
  });
  return {samples,specs,renderer:getState().render.renderer};
};

