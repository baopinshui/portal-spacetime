from pathlib import Path
w=Path(__file__).resolve().parent;p=w.parent/'chapter-six-local-choice'
s=(p/'scene.html').read_text('utf8')
i=s.rindex('  const samples=');j=s.index('\n};',i)
s=s[:i]+'''  const reference=pose(881);
  const status=geometry.proper.tracks.map(tr=>tr.centerAt(reference.T));
  const staticCfg=JSON.parse(JSON.stringify(cfg));
  staticCfg.mouths=staticCfg.mouths.map((m,j)=>{
    const {F,z,tau}=status[j],U=F[0];
    const basis=F.slice(1).map(E=>E.slice(1).map((v,i)=>v-E[0]*U[i+1]/(1+U[0])));
    const out={...m,center:z.slice(1),velocity:[0,0,0],clock:tau-reference.T,basis};delete out.motion;return out;
  });
  P.checkBody=nativeCheck;setScene(staticCfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  window.compoundFrame=k=>{
    pose(881);camera.coordinateTime=reference.T+k/60;
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/png').split(',')[1];
  };
  return {reference,mouths:staticCfg.mouths,checks:[0,3.55,7.10].map(dt=>geometry.proper.tracks.map(tr=>{
    const s=tr.centerAt(reference.T+dt);return {center:s.z.slice(1),frame:s.F,w:tr.controls(s.tau).w,active:tr.active};})),renderer:getState().render.renderer};''' +s[j:]
(w/'scene.html').write_text(s,'utf8');(w/'render.cjs').write_text((p/'render.cjs').read_text('utf8'),'utf8')

