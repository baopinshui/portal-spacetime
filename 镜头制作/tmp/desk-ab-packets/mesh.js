  window.abMesh=function(frame){
    const original=data;
    data=[];
    try{
      const ease=(a,b)=>{const u=Math.max(0,Math.min(1,(frame-a)/(b-a)));return u*u*(3-2*u);};
      const field=[.30,.92,.70], blue=[.20,.81,1.0], violet=[.85,.59,1.0];
      const thinBlue=[.24,.66,.75],thinViolet=[.62,.48,.77];
      const mat=12;
      // Sweep round tubes along smooth 3D curves, using transported radial frames.
      function sweep(points,r,col,sides=8){
        if(r<.0006||points.length<2)return;
        let prev=null,ref=null;
        for(let j=0;j<points.length;j++){
          const axis=unit(sub(points[Math.min(j+1,points.length-1)],points[Math.max(0,j-1)]));
          if(!ref)ref=Math.abs(axis[2])<.8?[0,0,1]:[1,0,0];
          ref=unit(sub(ref,mul(axis,dot(ref,axis))));
          const ortho=cross(axis,ref);
          const ring=Array.from({length:sides},(_,k)=>{
            const t=tau*k/sides,n=add(mul(ref,Math.cos(t)),mul(ortho,Math.sin(t)));
            return [add(points[j],mul(n,r)),n];
          });
          if(prev)for(let k=0;k<sides;k++){
            const l=(k+1)%sides;
            for(const [p,n] of [prev[k],prev[l],ring[l],prev[k],ring[l],ring[k]])vertex(p,n,plain,col,mat);
          }
          prev=ring;
        }
      }
      function arrow(p,dir,size,col){
        const d=unit(dir);
        tube(sub(p,mul(d,size)),p,size*.37,.001,col,mat,16,true);
      }
      const showB=ease(6,65);
      if(showB>.001){
        for(let k=0;k<4;k++){
          const angle=.45+k*tau/4, ux=Math.cos(angle),uy=Math.sin(angle);
          const point=t=>{
            const flare=Math.max(0,(t-.69)/.31);
            const r=.31+.78*flare*flare;
            return [r*ux,r*uy,.30+t*6.08-.26*flare*flare];
          };
          const pts=Array.from({length:44},(_,i)=>point(showB*i/43));
          sweep(pts,.026,field);
          for(const at of [.28,.56,.79,1]){
            if(showB>at-.04){
              const t=Math.min(at,showB);
              arrow(point(t),sub(point(t),point(t-.016)),.195*Math.min(1,(showB-at+.04)/.04),field);
            }
          }
        }
      }
      const z=2.45, x0=-3.85,x1=3.85,depth=2.12;
      function guide(u,side){
        return [x0+(x1-x0)*u,side*depth*Math.sin(Math.PI*u)**2,z];
      }
      const u=ease(292,570);
      // In the exterior azimuthal gauge A_phi = Phi/(2*pi*r), integrate from
      // the common starting point. Here q*Phi/hbar = pi/2.
      const rear=guide(u,1),front=guide(u,-1);
      const sweepAngle=Math.atan2(Math.abs(rear[1]),-rear[0]);
      const increment=sweepAngle/4;
      window.abReadings={front,rear,increment};
      function packet(side,col,weight){
        if(weight<.004)return;
        const centre=guide(u,side),slope=side*depth*Math.PI*Math.sin(tau*u)/(x1-x0);
        const dir=unit([1,slope,0]), lateral=[-dir[1],dir[0],0];
        const coast=Math.min(40,Math.max(0,frame-558));
        const carrierTick=Math.min(frame,558)+coast-coast*coast/80;
        const phase=.27+.035*(578-carrierTick)+(side<0?increment:-increment);
        const points=[];
        for(let i=0;i<=124;i++){
          const dist=(i/124-.5)*2.80,amp=.47*Math.exp(-2.2*dist*dist);
          const angle=dist*8.8+phase;
          const p=add(centre,mul(dir,dist));
          points.push(add(add(p,mul(lateral,amp*Math.cos(angle))),[0,0,amp*Math.sin(angle)]));
        }
        sweep(points,.049*weight,col,10);
      }
      if(u>.002){
        for(const [side,col] of [[-1,thinBlue],[1,thinViolet]]){
          const pts=Array.from({length:60},(_,i)=>guide(i*u/59,side));
          sweep(pts,.014*Math.min(1,u*22),col);
        }
      }
      packet(1,violet,ease(300,342));
      packet(-1,blue,1);
      return new Float32Array(data);
    }finally{data=original;}
  };
