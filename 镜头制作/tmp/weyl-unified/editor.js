const results=await ev(()=>{
 const d=portalDebug,$=id=>document.getElementById(id),results=[];
 d.setPaused(true);
 const status=key=>{
  d.renderOnce();const q=d.getState();
  results.push([key,d.gl.getError(),d.geometry.scaled,d.geometry.pulsing,q.mouths.map(m=>[m.weylScale,m.pulse?.amplitude,m.motion?.keys?.length]),q.scale?.ruler,q.render.transferResolution,$('scalePair').value,$('sr0').value,$('sr1').value,$('scaleHint').textContent]);
 };
 const click=(id)=>{$(id).click();status(id)};
 status('init');click('scaleReset');$('sr0').value=1.9;$('sr1').value=1.37;$('se1').value=12;click('scaleApply');
 const json=JSON.parse(JSON.stringify(d.getState()));d.setScene(json);status('roundTrip');
 $('sr1').value='-1';click('scaleApply');$('sr1').value='7';click('scaleApply');
 $('sr1').value=1;click('scaleApply');click('addPortalPair');
 $('scalePair').value='1';$('scalePair').onchange();$('sr0').value=1.25;$('sr1').value=1.7;click('scaleApply');
 for(const id of ['benchEqual','benchFixed','benchWave']){
  click(id);
  d.setSettings({transferEnabled:true});status('reuse');
  d.setSettings({transferEnabled:false,rayMode:1,rayMix:1});status('space');
  d.setSettings({rayMode:0,rayMix:0,doppler:true,colorShift:true});status('color');
 }
 click('scaleDemo');return results;
});console.log(JSON.stringify(results));await save(f+'ui');
