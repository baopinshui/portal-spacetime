function elasticView(which){
 const d=elasticState.dataset;if(!d)return;
 const m=d.meta,T=camera.coordinateTime/lightC(),pair=m.pair||0;
 let target;
 if(m.schema==='portal-material-atlas-1'){
  const boxes=d.coverBounds?.length?d.coverBounds:[m.worldBounds];
  const centers=boxes.map(b=>b[0].map((v,i)=>(v+b[1][i])/2));
  target=centers.sort((a,b)=>Math.hypot(...a.map((v,i)=>v-camera.state.q[i]))-Math.hypot(...b.map((v,i)=>v-camera.state.q[i])))[0];
  if(which!=='body')target=geometry.worldEvent(2*pair+(which==='entry'?1:0),camera.coordinateTime,[which==='entry'?-params.R:params.R,0,0]).q;
 }else if(which==='body'){
  const q=elasticBodyPoint(d,T);target=elasticWorld(q,T,q[2]>0?1:0,m).slice(0,3);
 }else target=geometry.worldEvent(2*pair+(which==='entry'?1:0),camera.coordinateTime,[0,0,0]).q;
 const position=target.map((x,i)=>x+[1.2,1.1,3][i]);
 setCamera({state:{chart:0,q:position},forward:target.map((x,i)=>x-position[i]),up:[0,1,0],coordinateTime:T*lightC(),properTime:camera.properTime,mode:'static'});
}
