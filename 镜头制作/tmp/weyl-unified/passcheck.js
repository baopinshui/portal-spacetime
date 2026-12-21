const reports={};
await ev(()=>portalDebug.setPaused(true));
for(const key of ['probe','pairs','weyl','twow','pulse','tilt','skew']){
 const r=await ev(key=>{
  const d=portalDebug,g=d.gl;
  document.getElementById(key==='probe'?'showProbe':key==='weyl'?'showWeyl':'showPairs').click();
  const base=d.getState(),m=base.mouths;
  if(key==='pulse')m[0].pulse=m[1].pulse={amplitude:.08,period:15,phase:0};
  if(key==='tilt'){m[0].motion={mode:'loop',keys:[0,1,0,-1,0].map((v,i)=>({tau:2*i,a:[0,0,0],omega:[0,.075*v,0]}))};m[1].motion=structuredClone(m[0].motion);}
  if(key==='twow'){m[1].weylScale=.7;m[2].weylScale=.36;}
  if(key==='skew')m[2].velocity=[.04,0,.18];
  const s=d.setScene(base);
  if(!s.passage)throw Error('not selected '+key);
  const stats=[],pix=new Uint8Array(4*g.drawingBufferWidth*g.drawingBufferHeight);
  const t=s.camera.coordinateTime;
  d.setSettings({debug:5});
  for(const [i,delta] of [-8,-4,0,4,8,12,16,24].entries()){
   d.camera.coordinateTime=t+delta;d.renderOnce();g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pix);
   const cnt=[0,0,0,0,0];let steps=0,first=-1;
   for(let j=0;j<pix.length;j+=4){cnt[pix[j]]++;steps+=pix[j+1];if(pix[j]===3&&first===-1)first=j/4}
   stats.push([t+delta,...cnt.slice(1),+(steps*4/pix.length).toFixed(3),first,g.getError()]);
  }
  d.setSettings({debug:0});d.camera.coordinateTime=t+8;
  return {stats,c:s.passage,gl:g.getError()};
 },key);
 const counts=r.stats.reduce((a,v)=>a.map((x,j)=>x+v[j+1]),[0,0,0,0]);
 console.log(key,counts,JSON.stringify(r.stats.filter(s=>s[3]>0||s[4]>40||s.at(-1)).slice(0,4)));reports[key]=r;
 await save(f+'-pc-'+key,true);
}
fs.writeFileSync(path.join(__dirname,f+'-checks-pass.json'),JSON.stringify(reports,null,2));
