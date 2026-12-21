for (const id of ['showProbe','showPairs','showWeyl']){
 await ev(id=>{const d=portalDebug;document.getElementById(id).click();d.setPaused(false)},id);await sleep(750);
 console.log(id,await ev(()=>{const d=portalDebug,s=d.getState();return [s.render.frameCount,s.camera.coordinateTime,s.camera.frozen,s.camera.lastError,s.render.stopped,s.render.errors,d.gl.getError()]}));
}
