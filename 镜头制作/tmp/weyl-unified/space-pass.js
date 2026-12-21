await ev(()=>{const d=portalDebug;d.setPaused(true);document.getElementById('showWeyl').click();d.setSettings({rayMix:1,debug:0});d.renderOnce()});
await save(f+'-space',true);
const rows=await ev(()=>{
 const d=portalDebug,g=d.gl,pix=new Uint8Array(g.drawingBufferWidth*g.drawingBufferHeight*4),stats=[];
 for(const rm of [0,.5,1])for(const T of [-4,0,6,20]){
  d.camera.coordinateTime=T;d.setSettings({rayMix:rm,debug:5});d.renderOnce();g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pix);
  const cnt=[0,0,0,0,0],fail={};for(let i=0;i<pix.length;i+=4){cnt[pix[i]]++;if(pix[i]===3)fail[pix[i+1]]=(fail[pix[i+1]]||0)+1;}
  stats.push([rm,T,cnt,Object.entries(fail).slice(0,7)]);
 }
 return stats;
});console.log(JSON.stringify(rows))
