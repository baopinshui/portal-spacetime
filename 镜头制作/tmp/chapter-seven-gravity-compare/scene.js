window.makeComparisonFrames = async function(width) {
  cancelAnimationFrame(raf);
  paused = true;
  const height = width*9/16;
  studioExportSize = [width,height];
  resize();
  const view = {rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  const film = document.createElement('canvas');
  film.width=width;
  film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  window.comparisonFrame = async function(p) {
    studioTransition = true;
    try { setScene(p); } finally { studioTransition=false; }
    await prepareProperRenderer();
    cancelAnimationFrame(raf);
    paused=true;
    draw(view,true);
    if (!settings.colorShift || !settings.doppler) throw Error('Frequency shift is disabled');
    if (!window.shiftUniformsVerified) {
      const prog=gl.getParameter(gl.CURRENT_PROGRAM);
      const enabled=['uColorShift','uDoppler'].map(name=>{
        const uniform=gl.getUniformLocation(prog,name);
        return uniform!==null && Number(gl.getUniform(prog,uniform))===1;
      });
      if(!enabled.every(Boolean)) throw Error('GPU frequency uniforms '+enabled.join(','));
      window.shiftUniformsVerified=true;
    }
    ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.976).split(',')[1];
  };
  return getState().render;
};
