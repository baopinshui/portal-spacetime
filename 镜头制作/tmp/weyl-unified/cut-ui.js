await ev(()=>portalDebug.setPaused(true));
const rows=await ev(()=>{
 const d=portalDebug;const load=id=>{document.getElementById(id).click();const s=d.getState();if(!s.passage)throw Error(document.querySelector('#scaleHint').textContent);d.renderOnce();return s};
 const w=load('showWeyl'),p=load('showPairs'),probe=load('showProbe');
 const bad=structuredClone(probe);delete bad.mouths[1].motion;
 let rejected=false;
 try{d.setScene(bad)}catch(e){rejected=e.message}
 const after=d.getState(),c=load('showPairs');
 const q=[-2.6+1.25,.1,-.5];d.setCamera({state:{chart:0,q},mode:'static',coordinateTime:-5,forward:[0,0,1],up:[0,1,0]});
 d.setSettings({timeScale:0});
 const g=d.geometry,r=g.advance4({chart:0,q},-5,[0,0,0,1],1,[[1,0,0,0],[0,0,0,1]]);
 d.setCamera({state:r.state,coordinateTime:r.time,mode:'static',forward:[0,0,1],up:[0,1,0]});d.renderOnce();
 const t=load('showWeyl'),m=d.geometry;d.setSettings({rayMix:1,debug:0,transferEnabled:true});d.renderOnce();
 const o=structuredClone(t);o.mouths[1].center[2]=-2;o.mouths[1].weylScale=.42;
 const u=d.setScene(o);d.renderOnce();const a=d.getState();
 document.getElementById('scaleDemo').click();const clear=d.getState();
 const s=load('showProbe');return {rejected,restored:after.passage,r,err:d.gl.getError(),u:u.passage,why:a.render.transferBypass,clear:clear.passage,status:document.getElementById('passageStatus').textContent};
});console.log(JSON.stringify(rows));await save(f+'-cut-ui');
