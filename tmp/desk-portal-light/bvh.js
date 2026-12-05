  function bakeDeskBVH(desk,zShift){
    const nodes=[],tris=[];
    function tree(buffer,counts){
      const list=[];
      for(const [start,end] of counts)for(let j=start*12;j<end*12;j+=36){
        const p=[0,1,2].map(i=>[buffer[j+12*i],buffer[j+12*i+1],buffer[j+12*i+2]+zShift]);
        const e1=C.sub(p[1],p[0]),e2=C.sub(p[2],p[0]);
        const lo=p[0].map((_,a)=>Math.min(p[0][a],p[1][a],p[2][a]));
        const hi=p[0].map((_,a)=>Math.max(p[0][a],p[1][a],p[2][a]));
        list.push({p:p[0],e1,e2,lo,hi,c:lo.map((v,i)=>(v+hi[i])*.5)});
      }
      function walk(items){
        const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
        for(const t of items)for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],t.lo[j]);hi[j]=Math.max(hi[j],t.hi[j]);}
        const id=nodes.length;nodes.push(null);let leaf=-1;
        if(items.length<=5){
          leaf=tris.length;
          items.forEach((t,j)=>tris.push([...t.p,+(j===items.length-1),...t.e1,0,...t.e2,0]));
        }else{
          const ext=hi.map((v,j)=>v-lo[j]),axis=ext.indexOf(Math.max(...ext));
          items.sort((a,b)=>a.c[axis]-b.c[axis]);const mid=items.length>>1;walk(items.slice(0,mid));walk(items.slice(mid));
        }
        nodes[id]=[...lo,leaf,...hi,nodes.length];return id;
      }
      return walk(list);
    }
    const start=desk.casters[0],end=start+desk.casters[1];let last=start;
    while(last<end&&desk.data[last*12+11]===20)last++;
    tree(desk.data,[[0,start],[last,end]]);
    const coil=tree(desk.data,[[start,last]]);
    const ring={c:[0,0,.026],n:[0,-1,0],u:[1,0,0]};
    const mesh=window.gateMesh({gates:[ring,ring],radius:1.21,half:0,open:1});
    const rim=tree(mesh.all,[[0,mesh.rings/2]]);
    function upload(slot,uniform,rows,stride){
      const width=2048,h=Math.ceil(rows.length*stride/(width*4));
      const buf=new Float32Array(h*width*4);
      rows.forEach((r,i)=>buf.set(r,i*stride));
      gl.activeTexture(gl.TEXTURE0+slot);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,h,0,gl.RGBA,gl.FLOAT,buf);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
      gl.uniform1i(U[uniform],slot);
    }
    upload(10,'boundsTex',nodes,8);upload(11,'trisTex',tris,12);
    gl.uniform1i(U.coilRoot,coil);gl.uniform1i(U.rimRoot,rim);gl.activeTexture(gl.TEXTURE0);
  }
