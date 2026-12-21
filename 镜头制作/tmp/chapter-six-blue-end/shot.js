  const data=/* ROUTE */;
  window.compoundFrame=k=>{
    const r=data.rows[k+1];
    if(r.terminal||r.blank){ctx.fillStyle='#000';ctx.fillRect(0,0,width,height);}
    else{
      const u=Math.min(1,Math.max(0,(k-190)/210)),a=(window.viewYaw??-48)*Math.PI/180*(u*u*u*(10-15*u+6*u*u));
      function yaw(frame){
        const [R,Y,F]=frame,c=Math.cos(a),s=Math.sin(a);
        return [R.map((v,i)=>c*v-s*F[i]),Y,F.map((v,i)=>c*v+s*R[i])];
      }
      camera.state={chart:r.c,pair:0,q:r.q};camera.U=r.U.slice();camera.E=yaw(r.E);
      camera._restDirections=()=>yaw(r.rest);
      camera.mode='free';camera.coordinateTime=r.T;camera.properTime=r.tau;settings.fov=360*Math.atan(960/1054)/Math.PI;
      draw(view,true);ctx.drawImage(canvas,0,0);
    }
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {entry:data.entry,tauStar:data.tauStar,renderer:getState().render.renderer};
