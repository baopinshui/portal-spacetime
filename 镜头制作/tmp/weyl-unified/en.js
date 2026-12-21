const data=JSON.parse(fs.readFileSync('examples/weyl-v33/wave.json'));
console.log(await ev(m=>{
 const t=new ProperPortal.Track(m,2.299,{R:2.2,a:.099});
 return {support:t.accelSupport,delta:t.drift,en:JSON.stringify(ProperPortal.envelopes(t,2.299)),renderer:portalDebug.getState().render.renderer,timer:!!portalDebug.gl.getExtension('EXT_disjoint_timer_query_webgl2')}
},data.mouths[1]));
