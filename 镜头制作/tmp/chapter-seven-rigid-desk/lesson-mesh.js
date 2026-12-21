      function halfSpace(poly,plane,sgn){
        const out=[];
        for(let i=0;i<poly.length;i++){
          const a=poly[i],b=poly[(i+1)%poly.length],d=sgn*dot(sub(a,plane.c),plane.n),e=sgn*dot(sub(b,plane.c),plane.n);
          if(d>=0)out.push(a);
          if((d<0)!==(e<0))out.push(add(a,mul(sub(b,a),d/(d-e))));
        }
        return out;
      }
      function polygon(poly,n,col,mat=0){
        for(let j=2;j<poly.length;j++)tri3(poly[0],poly[j-1],poly[j],n,col,mat);
      }
      function pupil(g,r,material){
        for(let j=0;j<96;j++){
          const pt=t=>add(g.c,add(mul(g.u,r*Math.cos(t)),mul(Z,r*Math.sin(t))));
          tri3(g.c,pt(tau*j/96),pt(tau*(j+1)/96),g.n,orange,material);
        }
      }
      function torus(g,r){
        function pt(a,b){
          const radial=add(mul(g.u,Math.cos(a)),mul(Z,Math.sin(a)));
          const n=add(mul(radial,Math.cos(b)),mul(g.n,Math.sin(b)));
          return [add(g.c,add(mul(radial,r),mul(n,.027))),n];
        }
        for(let j=0;j<96;j++)for(let l=0;l<10;l++){
          const a=tau*j/96,b=tau*l/10,da=tau/96,db=tau/10;
          const p=pt(a,b),v=pt(a+da,b),r1=pt(a+da,b+db),s=pt(a,b+db);
          for(const [pos,n] of [p,v,r1,p,r1,s])vert(pos,n,[1,.57,.10],M.ceramic);
        }
      }
      function specimen(body){
        const {h,c,field}=body,{n,sign,node,peak}=field;
        const lattice=[];
        for(let z=0;z<=n;z++)for(let x=0;x<=n;x++){
          const [dx,dz,g]=node(x,z);
          lattice.push({x:c[0]+sign*h*(2*(x/n+dx)-1),z:c[2]+h*(2*(z/n+dz)-1),sample:[g/peak,0,0],uv:[sign>0?x/n:1-x/n,z/n]});
        }
        const at=(x,z)=>lattice[z*(n+1)+x];
        function put(p,y,normal,uv){vertex(loc([p.x,c[1]+h*y,p.z]),normal,uv,p.sample,23);}
        for(const side of [-1,1]){
          const normal=[0,side,0];
          for(let z=0;z<n;z++)for(let x=0;x<n;x++){
            const a=at(x,z),b=at(x+1,z),d=at(x,z+1),e=at(x+1,z+1);
            for(const p of [a,b,e,a,e,d])put(p,side,normal,p.uv);
          }
        }
        for(let i=0;i<n;i++){
          for(const [a,b,target] of [[at(i,n),at(i+1,n),[0,0,1]],[at(n,i),at(n,i+1),[sign,0,0]],[at(0,i),at(0,i+1),[-sign,0,0]]]){
            let normal=unit([b.z-a.z,0,a.x-b.x]);
            if(dot(normal,target)<0)normal=mul(normal,-1);
            for(const [p,y,t] of [[a,-1,i],[b,-1,i+1],[b,1,i+1],[a,-1,i],[b,1,i+1],[a,1,i]])put(p,y,normal,[target[2]&&sign<0?1-t/n:t/n,(y+1)/2]);
          }
        }
      }
      function cube(body,gate){
        const {c,h}=body;
        for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
          const n=[0,0,0];n[axis]=sign;
          function pos(j,k){
            const p=add(c,mul(n,h));p[(axis+1)%3]+=h*(j/2-1);p[(axis+2)%3]+=h*(k/2-1);return p;
          }
          for(let j=0;j<4;j++)for(let k=0;k<4;k++){
            const face=[pos(j,k),pos(j+1,k),pos(j+1,k+1),pos(j,k+1)];
            const color=(j+k)%2?[.99,.79,.35]:[.57,.37,.115];
            polygon(halfSpace(face,gate,1),n,color,24);
            polygon(halfSpace(face,gate,-1).map(p=>add(p,gate.remoteOffset)),n,color,24);
          }
        }
      }
      if(state.bodies){
        state.bodies.forEach((body,i)=>body.field?specimen(body):cube(body,gates[i]));
        if(state.lessonRings)for(const g of gates)torus(g,state.r);
        const solid=data.length/12;
        if(state.lessonRings)gates.forEach((g,i)=>pupil(g,state.r-.013,21+i));
        return {solid,all:new Float32Array(data)};
      }
