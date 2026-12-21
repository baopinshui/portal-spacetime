const out={};
for(const name of ['equal','fixed','wave']){
 const sc=JSON.parse(fs.readFileSync('examples/weyl-v33/'+name+'.json','utf8'));
 const metrics=await ev(sc=>{
   const d=portalDebug;d.setPaused(true);d.setScene(sc);d.renderOnce();
   const gl=d.gl,t=d.proper,W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,T=t.tracks[1],normal=t.controlSpan[1],cycle=T.cycleDelta[0];
   const n=W*H,view={size:[W,H],rect:[0,0,W,H],origin:[0,0]};
   const read=(i=0)=>{const b=new Uint8Array(4*n);d.setSettings({debug:i});d.renderOnce();gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b);return b};
   const stats=a=>{let counts=[0,0,0,0,0],steps=0;for(let i=0;i<4*n;i+=4){counts[a[i]]++;steps+=a[i+1];}return [counts.slice(1),steps/n]};
   const diff=(a,b)=>{let err=0,m=0,v=0;for(let i=0;i<4*n;i+=4){const x=Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2]));err+=x;if(x>8)v++;if(x>64)m++;}return [err/n,v/n,m/n]};
   let rows=[];
   const slabs=k=>{const z=t.packed.data.slice(52,56);z[3]=k;gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,t.texture);gl.texSubImage2D(gl.TEXTURE_2D,0,13,0,1,1,gl.RGBA,gl.FLOAT,z);gl.activeTexture(gl.TEXTURE0)};
   for(let i=0;i<6;i++){
    d.camera.coordinateTime=cycle*i/6;
    const stat=stats(read(5)),r=read(),k=t.packed.data[55];slabs(0);const a=read();slabs(k);
    t.controlSpan[1]=T.dt*2;d.setSettings({budget:4096});const statRef=stats(read(5)),ref=read();t.controlSpan[1]=normal;d.setSettings({budget:512});
    rows.push({phase:i,slab:k,stat,statRef,slabDiff:diff(r,a),stepDiff:diff(r,ref),err:gl.getError()})
   }
   return {W,H,normal,dt:T.dt,rows};
 },sc);out[name]=metrics;console.log(name,JSON.stringify(metrics));
}
fs.writeFileSync(path.join(__dirname,f+'-diff.json'),JSON.stringify(out,null,2));
