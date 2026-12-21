await ev(()=>portalDebug.setPaused(true));
for(const key of ['showProbe','showPairs','showWeyl']){
 console.log(key,JSON.stringify(await ev(id=>{const d=portalDebug,t=performance.now();document.getElementById(id).click();const dur=performance.now()-t,s=d.getState();d.renderOnce();return {err:document.querySelector('#scaleHint').textContent,dt:dur,p:s.passage,c:d.geometry.proper.cuts,gl:d.gl.getError(),time:s.camera.coordinateTime}},key)));
 await save(f+key,true);
 console.log(await ev(()=>{const d=portalDebug,g=d.gl,pix=new Uint8Array(4*g.drawingBufferWidth*g.drawingBufferHeight);
 d.setSettings({debug:5});d.renderOnce();g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pix);
 const cnt=[0,0,0,0,0];let steps=0;for(let j=0;j<pix.length;j+=4){cnt[pix[j]]++;steps+=pix[j+1];}d.setSettings({debug:0});return [cnt,steps*4/pix.length,g.getError()]}))
}
