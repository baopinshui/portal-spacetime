for(const name of ['fixed','wave','equal']){
 const sc=JSON.parse(fs.readFileSync('examples/weyl-v33/'+name+'.json','utf8'));
 const metrics=await ev(sc=>{
  const d=portalDebug;d.setPaused(true);d.setScene(sc);d.renderOnce();const gl=d.gl,t=d.proper,W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,cycle=t.tracks[1].cycleDelta[0];
  const ext=gl.getExtension('EXT_color_buffer_float'),tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1920,1080);
  let fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
  d.camera.coordinateTime=cycle*2/3;
  let data=[];
  for(let b of [1,4,20,40,80,128,200,300,512,1024]){
   let row=[b];for(let i of [5,6,7,1]){
   const x=sc.mouths[1].pulse?530:1120,y=540;const a=new Float32Array(4);d.setSettings({debug:i,budget:b});d.renderOnce({rect:[x,y,1,1],size:[W,H],origin:[0,0]});gl.readPixels(x,y,1,1,gl.RGBA,gl.FLOAT,a);row.push([...a].map(x=>+x.toPrecision(5)));}
   data.push(row);
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(tex);d.setSettings({debug:0,budget:512});return [data,gl.getError()];
 },sc);console.log(name,JSON.stringify(metrics));
}
