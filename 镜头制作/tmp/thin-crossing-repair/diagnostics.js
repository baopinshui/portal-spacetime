  window.frameSetup=k=>{
    const a=shape(k); if(params.a!==a)setParameters({R:2,a,h:2*a/Math.PI},false);
    pose(k);
  };
  window.testPixels=(k,dbg)=>{
    frameSetup(k);settings.debug=dbg;draw(view,true);ctx.drawImage(canvas,0,0);settings.debug=0;
    return film.toDataURL('image/png').split(',')[1];
  };
  window.benchShot=async k=>{
    frameSetup(k);settings.debug=0;
    const timer=gl.getExtension('EXT_disjoint_timer_query_webgl2');
    if(!timer)throw Error('No GPU timer');
    const times=[],wall=[],sleep=ms=>new Promise(r=>setTimeout(r,ms));
    for(let i=0;i<13;i++){
      const query=gl.createQuery(),batch=12;
      const t=performance.now();
      gl.beginQuery(timer.TIME_ELAPSED_EXT,query);
      for(let j=0;j<batch;j++)draw(view,true);
      gl.endQuery(timer.TIME_ELAPSED_EXT);gl.flush();
      while(!gl.getQueryParameter(query,gl.QUERY_RESULT_AVAILABLE))await sleep(1);
      if(gl.getParameter(timer.GPU_DISJOINT_EXT))throw Error('Disjoint timer');
      if(i>=3){times.push(gl.getQueryParameter(query,gl.QUERY_RESULT)/batch/1e6);wall.push((performance.now()-t)/batch);}
      gl.deleteQuery(query);
    }
    return {gpuMs:times,wallMs:wall,renderer:getState().render.renderer,width,height,transfer:settings.transferEnabled};
  };
