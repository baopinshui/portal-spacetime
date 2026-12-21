const data=await ev(()=>{
 const d=portalDebug;d.setPaused(true);const doc=d.getState(),g=d.geometry;
 const cross=(g)=>g.advance4({chart:0,q:[-1.85,0,.5]},0,[1,0,0,-1],1,[[1,0,0,0]]);
 const r=cross(g),ret=g.advance4(r.state,r.time,r.k.map(x=>-x),1,r.vectors);
 const obj={id:'clockA',name:'clock',type:'clock',angles:[0,0,0],time:0,proper:0,chart:0,size:[.075,.075,.075],position:[-1.85,0,1],velocity:[0,0,-.3],color:[.7,.5,.5]};
 const segments=ClockWorldlines.build(obj,g).segments.map(s=>[s.chart,s.O,s.half,s.unit]);
 const outputs={r,ret,segments};const test=structuredClone(doc);test.mouths[1].pulse={amplitude:.1,period:8,phase:-90};test.objects=[doc.objects[0]];
 const s=d.setScene(test);d.renderOnce();const q=d.geometry;
 const r2=cross(q),back2=q.advance4(r2.state,r2.time,r2.k.map(x=>-x),1,r2.vectors);
 let err=0;for(let i=-100;i<100;i++){const a=q.scales[1],t=i*.7;err=Math.max(err,Math.abs(PortalScale.local(a,PortalScale.common(a,t).t).t-t));}
 return {...outputs,r2,back2,err,gl:d.gl.getError(),scale:s.scale};
});console.log(JSON.stringify(data));await save('pulse',true);
await ev(()=>{const d=portalDebug;d.setSettings({debug:5});d.renderOnce()});await save('pulse-debug',true);
