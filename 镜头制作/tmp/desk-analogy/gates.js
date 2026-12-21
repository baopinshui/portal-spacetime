  window.gateMesh=function(state){
    const original=data;data=[];
    try{
      const {gates,radius,cube,half}=state;
      if(radius>.004){
        const colors=[[.98,.53,.17],[.16,.78,.91]];
        for(let i=0;i<2;i++){
          const g=gates[i],tint=colors[i];
          function ring(r,minor,depth,col,mat){
            const point=(a,b)=>{
              const outward=add(mul(g.u,Math.cos(a)),[0,0,Math.sin(a)]);
              const n=add(mul(outward,Math.cos(b)),mul(g.n,Math.sin(b)));
              return [add(add(g.c,mul(g.n,depth)),add(mul(outward,r),mul(n,minor))),n];
            };
            for(let j=0;j<80;j++)for(let k=0;k<8;k++){
              const a=tau*j/80,b=tau*k/8,da=tau/80,db=tau/8;
              const P=point(a,b),Q=point(a+da,b),R=point(a+da,b+db),S=point(a,b+db);
              for(const [p,n] of [P,Q,R,P,R,S])vertex(p,n,plain,col,mat);
            }
          }
          ring(radius,.052*state.open,0,tint,M.metal);
          ring(radius*.976,.021*state.open,.029*state.open,tint,M.ceramic);
        }
      }
      if(half>.002){
        const g=gates[0],Z=[0,0,1],axes=[g.u,g.n,Z],N=4;
        const distance=p=>dot(sub(p,g.c),g.n);
        function cut(poly,sign){
          const kept=[];
          for(let i=0;i<poly.length;i++){
            const p=poly[i],q=poly[(i+1)%poly.length],a=sign*distance(p),b=sign*distance(q);
            if(a>=0)kept.push(p);
            if((a<0&&b>0)||(a>0&&b<0))kept.push(add(p,mul(sub(q,p),a/(a-b))));
          }
          return kept;
        }
        for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
          const normal=mul(axes[axis],sign),p0=add(cube,mul(normal,half));
          const horizontal=axes[(axis+1)%3],vertical=axes[(axis+2)%3];
          const pos=(j,k)=>add(p0,add(mul(horizontal,half*(2*j/N-1)),mul(vertical,half*(2*k/N-1))));
          for(let j=0;j<N;j++)for(let k=0;k<N;k++){
            const face=[pos(j,k),pos(j+1,k),pos(j+1,k+1),pos(j,k+1)];
            const color=(j+k)%2?[.99,.79,.35]:[.57,.37,.115];
            for(const side of [1,-1]){
              let poly=cut(face,side),n=normal;
              if(side<0){poly=poly.map(p=>state.map(p,0));n=sub(state.map(add(g.c,normal),0),gates[1].c);}
              for(let h=2;h<poly.length;h++)for(const p of [poly[0],poly[h-1],poly[h]])vertex(p,n,plain,color,M.matte);
            }
          }
        }
      }
      const solid=data.length/12;
      if(radius>.004)for(let i=0;i<2;i++){
        const g=gates[i],p=a=>add(g.c,add(mul(g.u,radius*Math.cos(a)),[0,0,radius*Math.sin(a)]));
        for(let j=0;j<96;j++)for(const q of [g.c,p(tau*j/96),p(tau*(j+1)/96)])vertex(q,g.n,plain,white,21+i);
      }
      return {solid,all:new Float32Array(data)};
    }finally{data=original;}
  };
