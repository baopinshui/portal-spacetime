const r=await ev(()=>{
 const d=portalDebug;d.setPaused(true);const gl=d.gl,doc=d.getState();
 doc.objects=[];doc.settings.transferEnabled=false;doc.settings.shiftCutoff=false;
 doc.camera={mode:'static',state:{chart:0,q:[-1.85,0,.5]},coordinateTime:0,forward:[0,0,-1],up:[0,1,0]};
 const ext=gl.getExtension('EXT_color_buffer_float'),tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1920,1080);
 let fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
 const sample=i=>{
   const a=new Float32Array(4);d.setSettings({debug:i});d.renderOnce({size:[1921,1081],rect:[960,540,1,1],origin:[0,0]});gl.readPixels(960,540,1,1,gl.RGBA,gl.FLOAT,a);return [...a];};
 const rows=[];
 for(const w of [false,true]){
  if(w)doc.mouths[1].pulse={amplitude:.1,period:8,phase:-90};
  d.setScene(doc);d.renderOnce();
  const g=d.geometry;
  for(const T of [-35.5,0,6.2,43.4]){
   d.camera.coordinateTime=T;
   const X=sample(6),K=sample(7),st=sample(5);
   const delta=g.advance4({chart:0,q:[-1.85,0,.5]},T,[-1,0,0,-1],1,[[1,0,0,0]]);
   const expectedX=delta.state.q,expectedT=delta.time+Math.abs(expectedX[2]-X[3]);
   const c0=PortalScale.local(g.scales[1],T+X[0]),onPlane=X[3]-.09*c0.l;
   rows.push({w,T,X,K,st,expectedX,expectedT,delayErr:T+X[0]-expectedT,onPlane,gl:gl.getError(),ok:delta.ok,dt:delta.reason})
  }
 }
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(tex);return rows;
});console.log(JSON.stringify(r));fs.writeFileSync(path.join(__dirname,f+'-optics.json'),JSON.stringify(r,null,2));
