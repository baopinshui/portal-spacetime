      if(state.clockHalf>.001){
        const g=gates[0],Z=[0,0,1],h=state.clockHalf;
        const bands=[[.887,.133],[.911,.156],[.95,.153],[1,.083],[1,-.083],[.95,-.153],[.911,-.156],[.887,-.133]];
        const bronze=[.79,.53,.26],gold=[1,.78,.38],edge=[.42,.29,.17],face=[1,.95,.79];
        const rimColors=[edge,gold,gold,bronze,gold,gold,edge],segments=96;
        for(const [idx,r] of state.radii.entries()){
          const C=add(g.c,mul(g.u,r));
          const radial=a=>add(mul(g.u,Math.cos(a)),mul(Z,Math.sin(a)));
          const point=(radius,depth,a)=>add(C,add(mul(radial(a),h*radius),mul(g.n,h*depth)));
          for(let j=0;j<segments;j++){
            const a=2*Math.PI*j/segments,b=2*Math.PI*(j+1)/segments;
            for(let p=1;p<bands.length;p++){
              const [ra,za]=bands[p-1],[rb,zb]=bands[p],dz=za-zb,dr=rb-ra;
              const normal=t=>unit(add(mul(radial(t),dz),mul(g.n,dr)));
              for(const [rr,zz,t] of [[ra,za,a],[rb,zb,a],[rb,zb,b],[ra,za,a],[rb,zb,b],[ra,za,b]]){
                vertex(point(rr,zz,t),normal(t),[0,0],rimColors[p-1],M.metal);
              }
            }
            for(const side of [1,-1]){
              const n=mul(g.n,side),depth=side*.133;
              for(const [rr,t] of [[0,a],[.887,side>0?a:b],[.887,side>0?b:a]]){
                const uv=[side*rr/.887*Math.cos(t),rr/.887*Math.sin(t)];
                vertex(point(rr,depth,t),n,uv,face,26+idx);
              }
            }
          }
        }
      }
