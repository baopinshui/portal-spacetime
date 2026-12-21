// One affine chart transform per saved proper time. The time component stores
// the difference from the frame tick so SI light-time survives a moving epoch.
function materialFrames(d){
 const m=d.meta, tracks=ProperPortal.setup(geometry).tracks;
 const table=new Float32Array(2*m.frames*20);
 for(let ch=0;ch<2;ch++){
  const track=tracks[2*(m.pair||0)+ch];
  for(let f=0;f<m.frames;f++){
   const tau=(m.start+f*m.dt)*m.c, frame=track.at(tau), at=(ch*m.frames+f)*20;
   table.set([...frame.z.slice(1),(frame.z[0]-tau)/(m.c*m.dt)],at);
   for(let k=1;k<=3;k++){
    const e=frame.F[k];
    table.set([...e.slice(1),e[0]/(m.c*m.dt)],at+4*k);
   }
   const u=frame.F[0];
   table.set(u.slice(1).map(v=>v/(u[0]*m.c*m.dt)),at+16);
  }
 }
 d.frameTable=table;return solidTexture(table);
}
function materialVertexWindow(d){
 const m=d.meta,frames=d.frameTable,count=m.vertices,width=Math.min(4096,gl.getParameter(gl.MAX_TEXTURE_SIZE)),rows=Math.ceil(count/width),slots=6;
 const time=(camera.coordinateTime/m.c-m.start)/m.dt;
 gl.activeTexture(gl.TEXTURE8);
 let cache=d.worldVertices;
 if(!cache){
  const pixels=new Float32Array(width*rows*4);
  const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,width,2*slots*rows);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  cache=d.worldVertices={texture,pixels,keys:new Array(2*slots),starts:[0,0]};
 }
 gl.bindTexture(gl.TEXTURE_2D,cache.texture);
 const offset=m.a-Math.PI*m.h/2;
 for(let ch=0;ch<2;ch++){
  let lo=0,hi=m.frames;
  while(lo<hi){const mid=(lo+hi)>>>1;if(mid+frames[(ch*m.frames+mid)*20+3]<time)lo=mid+1;else hi=mid;}
  const start=Math.max(0,Math.min(m.frames-slots,lo-3));cache.starts[ch]=start;
  const reflect=ch===1&&PortalGluing.forMouth(geometry.mouths,2*(m.pair||0)+ch)?.handedness==='preserve'?-1:1;
  for(let f=start;f<Math.min(start+slots,m.frames);f++){
   const slot=ch*slots+f%slots;if(cache.keys[slot]===f)continue;
   const at=20*(ch*m.frames+f),q=d.arrays.qstrain,dst=cache.pixels;
   for(let id=0;id<count;id++){
    const i=4*id,j=4*f*count+i,x=q[j]*reflect,y=q[j+1],z=offset+Math.abs(q[j+2]);
    for(let k=0;k<4;k++)dst[i+k]=frames[at+k]+x*frames[at+4+k]+y*frames[at+8+k]+z*frames[at+12+k];
   }
   gl.texSubImage2D(gl.TEXTURE_2D,0,0,slot*rows,width,rows,gl.RGBA,gl.FLOAT,dst);cache.keys[slot]=f;
  }
 }
 uniform('uWorldNodes','uniform1i',8);uniform('uWorldWindow','uniform4iv',[...cache.starts,slots,rows*width]);
}
