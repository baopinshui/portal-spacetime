  window.apparatusMesh=function(state){
    const saved=data;data=[];
    const {gates,dimensions:q,theta,place,size}=state, Z=[0,0,1];
    const loc=p=>add(place,mul(p,size));
    const vert=(p,n,c,m)=>vertex(loc(p),n,plain,c,m);
    function tri3(a,b,c,n,col,material){for(const p of [a,b,c])vert(p,n,col,material);}
    function rect(g,x,z,d){return add(g.c,add(mul(g.u,x),add(mul(g.n,d),[0,0,z])));}
    function square(g,w,h,d){return [[-w,-h],[w,-h],[w,h],[-w,h]].map(([x,z])=>rect(g,x,z,d));}
    const orange=[.99,.53,.105],blue=[.10,.77,.88],graphite=[.045,.056,.060];
    function frame(g,index){
      const col=index?orange:blue,w=q.side/2,h=q.height/2;
      // Mitred front rim, fine dark inner lip and the thin colored return on the back.
      const shape=[[.002,-.009],[0,-.005],[0,.005],[.004,.009],[.026,.009],[.031,.005],[.034,.005],[.034,-.009]];
      for(let j=0;j<shape.length;j++){
        const [r,d]=shape[j],[r1,d1]=shape[(j+1)%shape.length];
        const a=square(g,w-r,h-r,d),b=square(g,w-r1,h-r1,d1);
        for(let k=0;k<4;k++){
          const l=(k+1)%4,n=unit(cross(sub(a[l],a[k]),sub(b[k],a[k]))),tint=j===5?graphite:col;
          tri3(a[k],a[l],b[l],n,tint,M.metal);tri3(a[k],b[l],b[k],n,tint,M.metal);
        }
      }
    }
    try{
      frame(gates[0],0);frame(gates[1],1);
      const axis=q.axis,u=gates[1].u,post=.089,bend=.108;
      function rail(a,b,r,cap=true){tube(loc(a),loc(b),r*size,r*size,orange,M.ceramic,56,cap);}
      const low=[axis[0],axis[1],0],knee=sub(axis,mul(Z,bend)),end=add(axis,mul(u,bend));
      rail(low,knee,post);rail(end,add(axis,mul(u,q.arm+.003)),post);
      // The cylinder normals follow the continuous ninety-degree elbow.
      const origin=add(knee,mul(u,bend)),across=gates[1].n;
      function elbow(t,v){
        const radial=add(mul(u,-Math.cos(t)),mul(Z,Math.sin(t)));
        const c=add(origin,mul(radial,bend)),n=add(mul(radial,Math.cos(v)),mul(across,Math.sin(v)));
        return [add(c,mul(n,post)),n];
      }
      for(let j=0;j<18;j++)for(let i=0;i<56;i++){
        const p=elbow(j*Math.PI/36,i*tau/56),b=elbow((j+1)*Math.PI/36,i*tau/56),c=elbow((j+1)*Math.PI/36,(i+1)*tau/56),d=elbow(j*Math.PI/36,(i+1)*tau/56);
        for(const [pos,n] of [p,b,c,p,c,d])vert(pos,n,orange,M.ceramic);
      }
      const B=gates[1],D=q.upper,rad=q.radius;
      function clip(poly,sign){
        const out=[];
        for(let i=0;i<poly.length;i++){
          const a=poly[i],b=poly[(i+1)%poly.length],da=sign*dot(sub(a,B.c),B.n),db=sign*dot(sub(b,B.c),B.n);
          if(da>=0)out.push(a);
          if((da<0)!==(db<0))out.push(add(a,mul(sub(b,a),da/(da-db))));
        }
        return out;
      }
      function diskFace(poly,n,col,mat){
        for(const sign of [1,-1]){
          const points=clip(poly,sign);if(points.length<3)continue;
          const m=sign>0?points:points.map(p=>state.map(p,1)),normal=sign>0?n:state.vector(n,1);
          for(let j=2;j<m.length;j++)tri3(m[0],m[j-1],m[j],normal,col,mat);
        }
      }
      const point=(r,t,d)=>add(D,[r*Math.cos(t),r*Math.sin(t),d]),thick=.0031;
      for(let i=0;i<256;i++){
        const a=q.phase+tau*i/256,b=a+tau/256,m=(a+b)/2;
        const shade=.032+.928*(q.whiteAfter?1-(i+.5)/256:(i+.5)/256),col=[shade,shade,shade];
        for(const sign of [1,-1]){
          const normal=[0,0,sign],z=thick*sign,core=add(D,[0,0,z]);
          diskFace([core,point(rad*.963,a,z),point(rad*.963,b,z)],normal,col,0);
          diskFace([point(rad*.963,a,z),point(rad,a,z),point(rad,b,z),point(rad*.963,b,z)],normal,graphite,0);
        }
        diskFace([point(rad,a,thick),point(rad,b,thick),point(rad,b,-thick),point(rad,a,-thick)],[Math.cos(m),Math.sin(m),0],graphite,0);
      }
      const solid=data.length/12;
      for(let i=0;i<2;i++){
        const g=gates[i],poly=square(g,q.side/2-.033,q.height/2-.033,-.002);
        for(const j of [0,1,2,0,2,3])vert(poly[j],g.n,i?orange:blue,21+i);
      }
      return {solid,all:new Float32Array(data)};
    }finally{data=saved;}
  };
