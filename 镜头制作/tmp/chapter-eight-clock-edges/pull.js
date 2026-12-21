async ({w,h,ss,base:full,cube,arrivalAngles,plain})=>{
 const d=portalDebug,gl=d.gl;
 d.setSettings({scale:1,clockShift:true});d.setPaused(true);
 let base=full;
 d.rebuildObjects(base);
 const out=document.createElement('canvas');out.width=w;out.height=h;
 const c=out.getContext('2d',{alpha:false});c.imageSmoothingQuality='high';
 let state=null;
 const draw=(o,vis,opacity)=>{
  if(!vis){
   if(state!=='none')d.rebuildObjects(base);state='none';
  }else if(o.rest){
   if(state!==o.rest){
    const small=o.rest==='B',unit=small?.5:1;
    d.rebuildObjects([...base,{...cube,position:o.location,velocity:[0,0,0],size:cube.size.map(v=>v*unit),angles:small?arrivalAngles:cube.angles,time:0,proper:12*299792458}]);
    if(small){d.segments.find(x=>x.id===cube.id).unit=.5;d.packScene()}
    state=o.rest;
   }
  }else{
   d.rebuildObjects([...base,{...cube,velocity:o.velocity,time:o.t0*299792458,proper:(o.t0+12)*299792458}]);state=null;
  }
  d.shade(o.fov);d.setCamera(o.camera);d.renderOnce();
  if(gl.getError()||gl.isContextLost())throw Error('Context failed '+o.k);
  if(gl.canvas.width!==w*ss||gl.canvas.height!==h*ss)throw Error('size '+gl.canvas.width+'x'+gl.canvas.height+' vs '+w*ss+'x'+h*ss);
  c.globalAlpha=opacity;c.drawImage(gl.canvas,0,0,w,h);
 };
 window.stage=o=>{
  const views=o.samples||[o];
  let total=0;
  for(const v of views){
   const bg=v.background;
   for(const [scenery,weight] of [[plain,1-bg],[full,bg]]){
    if(!weight)continue;
    if(base!==scenery){state=null;base=scenery}
    for(const [show,strength] of [[false,1-v.fade],[true,v.fade]]){
     if(!strength)continue;
     const dw=weight*strength;
     total+=dw;
     draw(v,show,dw/total);
    }
   }
  }
  const png=out.toDataURL().split(',')[1];
  return {png,info:o.info?[d.camera.state,d.segments.filter(x=>x.id===cube.id).map(x=>[x.chart,x.unit,x.size[0]])]:null};
 };
 return [gl.canvas.width,gl.canvas.height,d.getState().settings.clockShift,d.getState().sceneSummary.map(o=>o.id)];
}
