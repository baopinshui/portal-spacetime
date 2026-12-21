async ({w,h,ss,base,cube,cfg})=>{
 const d=portalDebug,gl=d.gl;
 d.setSettings({scale:1,clockShift:true});d.setPaused(true);
 const out=document.createElement('canvas');out.width=w;out.height=h;
 const c=out.getContext('2d',{alpha:false});c.imageSmoothingQuality='high';
 let lastGate='',lastCube=null;
 function draw(v,show,weight){
  const key=JSON.stringify(v.mouths);
  if(key!==lastGate){
   d.setScene({params:cfg.params,mouths:v.mouths,objects:base,settings:cfg.settings,camera:v.camera});
   d.setSettings({scale:1,clockShift:true}); d.setPaused(true);
   lastGate=key;lastCube=false;
  }
  if(show!==lastCube){
    d.rebuildObjects(show?[...base,cube]:base);
    if(show){d.segments.find(x=>x.id===cube.id).unit=.5;d.packScene()}
    lastCube=show;
  }
  d.shade(v.fov);d.setCamera(v.camera);d.renderOnce();
  if(gl.getError()||gl.isContextLost())throw Error("Render "+v.k);
  if(gl.canvas.width!==w*ss||gl.canvas.height!==h*ss)throw Error("Viewport "+gl.canvas.width+"x"+gl.canvas.height);
  c.globalAlpha=weight;c.drawImage(gl.canvas,0,0,w,h);
 }
 window.stage=o=>{
  let count=0;
  for(const v of o.samples||[o]){
   for(const [on,a] of [[false,1-v.fade],[true,v.fade]]){
    if(a<=0)continue;
    count+=a;draw(v,on,a/count)
   }
  }
  return {png:out.toDataURL().split(',')[1],info:o.info?[d.camera.state,d.geometry.mouths.map(x=>x.center),d.getState().settings.lightSpeed]:null};
 };
 return [gl.canvas.width,gl.canvas.height,d.getState().settings.clockShift]
}
