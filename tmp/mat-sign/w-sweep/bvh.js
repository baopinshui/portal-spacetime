function bindDesk(sg,shellProgram){const {data,scale:worldScale,cy}=window.shellEnvironment;const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const tris=[],co=.08/Math.hypot(.08,1.13),si=-1.13/Math.hypot(.08,1.13);
 for(let j=0;j<data.length;j+=36){
   const pos=[],uv=[];
   for(let k=0;k<3;k++){const t=j+k*12,x=data[t]/worldScale,y=(data[t+1]-cy)/worldScale;
     pos.push([data[t],data[t+1],data[t+2]+deskZ]);uv.push([data[t+6],data[t+7]]);
   }
   const edge1=sub(pos[1],pos[0]),edge2=sub(pos[2],pos[0]);if(Math.hypot(...cross(edge1,edge2))<1e-8)continue;
   const lo=[0,1,2].map(k=>Math.min(...pos.map(p=>p[k]))),hi=[0,1,2].map(k=>Math.max(...pos.map(p=>p[k])));
   tris.push({lo,hi,ctr:mix(lo,hi,.5),pixels:[...pos[0],uv[0][0],...edge1,uv[0][1],...edge2,0,data[j+8],data[j+9],data[j+10],data[j+11],...sub(uv[1],uv[0]),...sub(uv[2],uv[0])]});
 }
 const nodes=[],leaf=[];
 function build(idx){
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(const i of idx)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],tris[i].lo[k]);hi[k]=Math.max(hi[k],tris[i].hi[k]);}
  const n=nodes.length;nodes.push(null);let a,b;
  if(idx.length<=6){a=-(leaf.length+1);b=idx.length;leaf.push(...idx);}
  else{const ext=sub(hi,lo),k=ext.indexOf(Math.max(...ext));idx.sort((i,j)=>tris[i].ctr[k]-tris[j].ctr[k]);let m=idx.length>>1;a=build(idx.slice(0,m));b=build(idx.slice(m));}
  nodes[n]=[...lo,a,...hi,b];return n;
 }
 build(tris.map((_,i)=>i));
 function bind(slot,name){sg.activeTexture(sg.TEXTURE0+slot);sg.bindTexture(sg.TEXTURE_2D,sg.createTexture());sg.uniform1i(sg.getUniformLocation(shellProgram,name),slot);
 sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,slot===2?sg.LINEAR:sg.NEAREST);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,slot===2?sg.LINEAR:sg.NEAREST);}
 for(const [slot,name,values] of [[0,'nodes',nodes.flat()],[1,'tri',leaf.flatMap(i=>tris[i].pixels)]]){
  bind(slot,name);const h=Math.ceil(values.length/4096),buf=new Float32Array(h*4096);buf.set(values);
  sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA32F,1024,h,0,sg.RGBA,sg.FLOAT,buf);
 }
 bind(2,'art');sg.texImage2D(sg.TEXTURE_2D,0,sg.RGB,sg.RGB,sg.UNSIGNED_BYTE,window.shellAtlas);

 for(const [slot,name,canvas] of [[3,"contacts",window.contactImg],[4,"fibres",window.fibreImg],[5,"signatureInk",window.signatureTextureImage]]){
  bind(slot,name);sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA,sg.RGBA,sg.UNSIGNED_BYTE,canvas);
  sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,sg.LINEAR);sg.generateMipmap(sg.TEXTURE_2D);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,sg.LINEAR_MIPMAP_LINEAR);
 }
}