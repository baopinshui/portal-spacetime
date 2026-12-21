      const construction=data.length/12;
      let projected=construction;
      if(state.axis && state.axis.draw>0){
        const {radius:r,direction:u,draw,arrow}=state.axis, origin=gates[0].c;
        const gold=[1,.78,.29],fine=[1,.81,.42],ink=25;
        const point=(d,z)=>[origin[0]+u[0]*d,origin[1]+u[1]*d,z];
        const reach=r*draw, splice=22.5;
        const levels=[origin[2]-radius,origin[2]+radius];
        for(const z of levels){
          for(let i=0;i*.225+.06<Math.min(reach,splice);i++){
            const a=i*.225+.06, b=Math.min(a+.119,reach,splice);
            tube(point(a,z),point(b,z),.020,.020,fine,ink,8,false);
          }
        }
        function drawAxis(transform,scale){
          const low=.07,high=3.43;
          const at=(x,y,z)=>transform([x,y,z]);
          tube(at(0,0,low),at(0,0,low+(high-low)*draw),.033*scale,.033*scale,gold,ink,12);
          if(arrow>.002){
            const end=Math.PI*.38, span=5.03*arrow, h=2.91, rad=.43;
            const loop=a=>[rad*Math.cos(a),rad*Math.sin(a),h];
            const parts=Math.max(2,Math.ceil(span*8));
            for(let i=0;i<parts;i++){
              const a=end-span+span*i/parts, b=end-span+span*(i+1)/parts;
              tube(transform(loop(a)),transform(loop(b)),.028*scale,.028*scale,gold,ink,8,false);
            }
            const dir=[-Math.sin(end),Math.cos(end),0];
            tube(transform(loop(end)),transform(add(loop(end),mul(dir,.23*arrow))),.092*arrow*scale,.002*scale,gold,ink,12);
          }
        }
        if(r<=splice)drawAxis(p=>add(point(r,0),p),1);
        projected=data.length/12;
        // Project homogeneous points onto a finite plane along the actual
        // camera rays. At inverse radius zero both heights give precisely u.
        const view=state.view,E=view.eye,F=unit(sub(view.target,E)),plane=22;
        function atDepth(inverse,offset){
          const offsetFromEye=sub(add([origin[0],origin[1],0],offset),E);
          const ray=add(u,mul(offsetFromEye,inverse));
          return add(E,mul(ray,plane/dot(ray,F)));
        }
        if(reach>splice){
          for(const z of levels){
            const inkAt=d=>atDepth(1/d,[0,0,z]);
            for(let i=100;i*.225+.06<Math.min(reach,36);i++){
              const a=i*.225+.06,b=Math.min(a+.119,reach,36);
              tube(inkAt(a),inkAt(b),.015,.015,fine,ink,8,false);
            }
            if(reach>36){
              tube(inkAt(36),inkAt(reach),.015,.015,fine,ink,10);
            }
          }
          if(r<2000){
            const scale=plane/dot(sub(point(r,origin[2]),E),F);
            drawAxis(p=>atDepth(1/r,p),scale);
          }
        }
      }
