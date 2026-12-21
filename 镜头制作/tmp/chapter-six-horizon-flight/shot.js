  const data=/* ROUTE */,last=/* LAST */,w0=width/1920,half=width/2,A=cfg.mouths[0].center;
  const old=route.at(-1),dT=old.T-route[0].T,theta=Math.atan2(last.eye[0]-A[0],last.eye[2]-A[2]);
  const smooth=t=>{t=Math.max(0,Math.min(1,t));return t**3*(10+t*(-15+6*t));};
  function drawPane(lo,hi,center){
    draw({rect:[lo,0,hi-lo,height],size:[width,height],origin:[center-half,0]},true);
    ctx.drawImage(canvas,lo,0,hi-lo,height,lo,0,hi-lo,height);
  }
  window.compoundFrame=k=>{
    const st=data.rows[k+1],t=smooth((k+1)/70),edge=Math.round(half*(1-t));
    settings.fov=360*Math.atan(960/1054)/Math.PI;
    if(edge>0){
      const ang=theta-.00027*(k+1),p=add(A,[7.3*Math.sin(ang),last.eye[1]-A[1],7.3*Math.cos(ang)]);
      camera.reset({chart:0,pair:0,q:p},unit(sub(aim,p)),[0,1,0]);camera.setMode('static');camera.coordinateTime=st.T;
      drawPane(0,edge,edge-half*.5);
    }
    camera.state=structuredClone(st.state);camera.U=st.U.slice();camera.E=st.E.map(e=>e.slice());
    camera.coordinateTime=st.T;camera.properTime=st.tau;camera.mode='free';
    drawPane(edge,width,(width+edge)*.5);
    if(edge>0){ctx.save();ctx.globalAlpha=smooth(edge/(10*w0));ctx.fillStyle='#f5f5f0';ctx.fillRect(edge-2*w0,0,4*w0,height);ctx.restore();}
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {audit:data.audit,endpoint:data.rows.at(-1),renderer:getState().render.renderer};
