await ev(()=>portalDebug.setPaused(true));
for(const name of (f==='base'?['equal']:['equal','fixed','wave'])){
 const data=JSON.parse(fs.readFileSync('examples/weyl-v33/'+name+'.json','utf8'));
 const s=await ev(data=>{const d=portalDebug,s=d.setScene(data),g=d.geometry,T=g.proper.tracks[1];d.renderOnce();
  const h=Array.from({length:601},(_,i)=>T.centerAt(i*23.72326711694756/600));
  return {error:d.gl.getError(),cycle:T.cycleDelta,center:T.centerAt(0).z,n:T.samples.length,fov:s.settings.fov,summary:s.sceneSummary,max:Math.max(...h.map((s,i)=>{const t=i*2*Math.PI/600;return Math.hypot(s.z[1]-2.715-.18*(Math.cos(2*t)-1),s.z[2],s.z[3]-.14*(Math.cos(3*t)-1))}))}},data);
 console.log(name,s);
 await save(f+name,true);
 const rows=await ev(()=>{
 const d=portalDebug,g=d.gl,cam=d.camera,pix=new Uint8Array(4*g.drawingBufferWidth*g.drawingBufferHeight);
 const stats=[];
 for(let i=0;i<8;i++){
  cam.coordinateTime=i*23.723/8;d.setSettings({debug:5});const t=performance.now();d.renderOnce();g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pix);
  const cnt=[0,0,0,0,0],ms=performance.now()-t;for(let j=0;j<pix.length;j+=4)cnt[pix[j]]++;
  stats.push([i,Math.round(ms),...cnt.slice(1),g.getError()]);
 }
 d.setSettings({debug:0});cam.coordinateTime=4;return stats;
 });console.log(name,JSON.stringify(rows));await save(f+name+'4',true);
}

