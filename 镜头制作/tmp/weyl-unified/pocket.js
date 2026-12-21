const q=await ev(()=>{
 const d=portalDebug,gl=d.gl;d.setPaused(true);
 let frames=[];
 for(const [opt,mode] of [[true,0],[false,0],[true,1]]){
  d.setSettings({shiftCutoff:opt,shiftTraceLimit:16,shiftDisplayLimit:2,rayMode:mode,colorShift:true,doppler:true});
  d.renderOnce();let sum=0,b=new Uint8Array(4*96*54);gl.readPixels(900,500,96,54,gl.RGBA,gl.UNSIGNED_BYTE,b);for(let i=0;i<b.length;i+=4)sum+=b[i];frames.push([opt,mode,sum,gl.getError()]);
 }
 d.setSettings({rayMode:0,colorShift:false,doppler:false});
 return {frames,state:d.getState().weyl,info:document.getElementById('shiftInfo').innerText};
});console.log(q);await save(f+'pocket')
