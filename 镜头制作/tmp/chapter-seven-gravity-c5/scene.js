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
  let activeSide;
  window.comparisonFrame = async function(p) {
    if(p.side!==activeSide){
      studioTransition = true;
      try {setScene({...p,objects:[]});} finally {studioTransition=false;}
      activeSide=p.side;
    }else{
      for(let j=2;j<4;j++)Object.assign(geometry.mouths[j],p.mouths[j]);
      setCamera(p.camera);settings.fov=p.settings.fov;
    }
    const histories=new Map(p.history);
    sceneObjects=p.objects;
    bodySegments=[];
    for(const obj of sceneObjects){
      const segments=histories.get(obj.id);
      if(!segments){bodySegments.push({...obj,...simpleSegment(obj)});continue;}
      for(const {lo,hi,...segment} of segments){
        const planes=[];
        if(lo!==null)planes.push({n:[1,0,0,0],c:-lo});
        if(hi!==null)planes.push({n:[-1,0,0,0],c:hi});
        bodySegments.push({...obj,...segment,chart:0,pair:0,clipPlanes:planes,properMin:-1e18,properMax:1e18});
      }
    }
    bodySegments.push(...markerSegments());
    packScene();
    if(!window.rindlerAudit){
      const [a,b]=ProperPortal.setup(geometry).tracks;
      const at=2.5*5,eta=(2.5-.2)/5;
      const A=a.at(at),B=b.at(at+8*eta);
      const d=B.z.map((x,i)=>x-A.z[i]);
      const gap=Math.sqrt(d[2]*d[2]-d[0]*d[0]);
      const acc=[a,b].map(tr=>Math.hypot(...tr.controls(at).a)*25);
      if(Math.abs(gap-8)>.003 || Math.abs(acc[0]-1)>1e-8 || Math.abs(acc[1]-25/33)>1e-8)throw Error('native Born motion audit '+JSON.stringify({gap,acc}));
      window.rindlerAudit={gap,acc};
    }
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
