async ({w,h,ss,cfg,cube,job})=>{
 const d=portalDebug,gl=d.gl,C=cfg.settings.lightSpeed,A=cfg.mouths[0],B=cfg.mouths[1];
 const make=()=>{let a=document.createElement('canvas');a.width=w;a.height=h;return a;};
 const out=make(),c=out.getContext('2d',{alpha:false}); c.imageSmoothingQuality='high';
 const basis=A.basis,axis=basis[2],xyz=z=>A.center.map((x,j)=>x+z*axis[j]);
 const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
 let state='';
 function draw(o,side,vis){
    const pulse=side==='A' && o.sec>0;
    const tag=pulse?'dynamic':'still';
    if(tag!==state){
        const mouths=pulse?[{...A,weylScale:.87,pulse:{amplitude:.13/.87,period:o.period,phase:0}},{...B,clock:o.offset*C}]:cfg.mouths;
        d.setScene({...cfg,mouths,camera:{...cfg.camera,coordinateTime:0}});
        d.setSettings({scale:1});d.setPaused(true);
        state=tag;
    }
    const z=side==='B'?o.fromB:o.z;
    let epoch=0;
    if(!vis)d.rebuildObjects(cfg.objects);
    else if(side==='B'){
        // Synchronize the incoming worldline and its image on the two visible
        // exterior epochs. Here B sees A at 2k-386, at most the exit slice.
        const dt=o.epoch, rate=(o.z-o.fromB)/dt;
        epoch=dt*C;
        const rest=Math.abs(rate)<1e-6;
        const dust={...cube,position:xyz(rest?o.z:2.97),time:rest?0:C*(dt+(o.z-2.97)/rate),velocity:axis.map(x=>-x*rate/C)};
        d.rebuildObjects([...cfg.objects,dust]);
    }else{
        // Only unentered dust is on the exterior input sheet. Its back and side
        // surfaces are seen directly, and the moving portal masks the immersed part.
        d.rebuildObjects(cfg.objects);
        epoch=o.epoch*C;
        const t=pulse?o.sec*C:epoch;
        const v=pulse?o.speed:(o.z-o.later)/(-.5*o.epoch);
        const clip={n:[0,...axis],c:-dot(A.center,axis)-.09*o.rad};
        const frame=ClockWorldlines.makeInitial({...cube,position:xyz(z),time:t,velocity:axis.map(x=>-x*v/C)});
        d.segments.push({...cube,...frame,clipPlanes:[clip],properMin:-1.e18,properMax:1.e18});
        d.packScene();
    }
    d.shade(o.fov);
    d.setCamera({...o.camera,coordinateTime:pulse?o.sec*C:epoch});d.renderOnce();
    if(gl.getError()||gl.isContextLost())throw Error('Context failed '+o.k);
    if(gl.canvas.width!==w*ss||gl.canvas.height!==h*ss)throw Error('viewport');
 }
 window.stage=o=>{
   if(job.id==='clear'){
     d.setScene({...cfg,mouths:cfg.mouths.map(m=>({...m,center:[m.center[0],m.center[1]+50,m.center[2]]})),camera:o.camera});
     d.setSettings({scale:1});d.setPaused(true);d.shade(o.fov);d.setCamera(o.camera);d.renderOnce();
     c.drawImage(gl.canvas,0,0,w,h);
     return {png:out.toDataURL().split(',')[1]};
   }
   for(const side of ['A','B']){
     c.save();
     if(side==='B'){c.beginPath();c.rect(Math.round(.60*w),0,w,h);c.clip()}
     if(o.fade<1){draw(o,side,false);c.globalAlpha=1;c.drawImage(gl.canvas,0,0,w,h)}
     if(o.fade>0){draw(o,side,true);c.globalAlpha=o.fade;c.drawImage(gl.canvas,0,0,w,h)}
     c.restore();
   }
   return {png:out.toDataURL().split(',')[1],info:o.info?[o.z,o.fromB,o.rad,o.center]:null};
 };
 return [w,h,ss,typeof ClockWorldlines];
}
