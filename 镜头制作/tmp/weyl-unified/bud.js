for(const name of ['fixed','wave','equal']){
 const sc=JSON.parse(fs.readFileSync('examples/weyl-v33/'+name+'.json','utf8'));
 const metrics=await ev(sc=>{
  const d=portalDebug;d.setPaused(true);d.setScene(sc);d.renderOnce();const gl=d.gl,t=d.proper,W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,cycle=t.tracks[1].cycleDelta[0];
  d.camera.coordinateTime=cycle*2/3;
  let data=[];
  for(let b of [512,1024,2048,4096]){
   let start=performance.now();let a=new Uint8Array(4*W*H);d.setSettings({debug:5,budget:b});d.renderOnce();gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,a);let counts=[0,0,0,0,0];for(let j=0;j<a.length;j+=4)counts[a[j]]++;
   data.push([b,Math.round(performance.now()-start),counts,gl.getError()]);
  }
  d.setSettings({debug:0,budget:512});return data;
 },sc);console.log(name,JSON.stringify(metrics));await save('budget'+name,true);
}
