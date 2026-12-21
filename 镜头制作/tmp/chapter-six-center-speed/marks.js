      if(state.pointSize){
        const center=gates[0].c,ink=[1,.88,.56];
        const direction=unit(sub(cube,center)),distance=Math.hypot(...sub(cube,center));
        const reach=distance*state.connect,spacing=.087;
        for(let offset=.045;offset<reach-.0001;offset+=spacing){
          const end=Math.min(offset+.050,reach);
          tube(add(center,mul(direction,offset)),add(center,mul(direction,end)),.011,.011,ink,33,10,false);
        }
        const surface=(latitude,longitude)=>[Math.cos(latitude)*Math.cos(longitude),
          Math.cos(latitude)*Math.sin(longitude),Math.sin(latitude)];
        for(let i=0;i<16;i++)for(let j=0;j<32;j++){
          const a=(i/16-.5)*Math.PI,b=((i+1)/16-.5)*Math.PI,c=j*Math.PI/16,d=(j+1)*Math.PI/16;
          for(const n of [surface(a,c),surface(a,d),surface(b,d),surface(a,c),surface(b,d),surface(b,c)])
            vertex(add(center,mul(n,state.pointSize)),n,plain,ink,32);
        }
      }
