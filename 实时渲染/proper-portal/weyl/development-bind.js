const liftRows=new Float32Array(33*4);
function bindDevelopment(){
 const d=geometry.development;
 if(!d){uniform('uLift','uniform4fv',[0,0,0,0]);return;}
 const T=camera.coordinateTime/d.c,rows=d.rows(T);
 const outside=camera.state.lift?.outside;
 for(const [i,o] of rows.entries())liftRows.set([o.x,o.l,(o.epoch/d.r-T),o.f],i*4);
 uniform('uLevels[0]','uniform4fv',liftRows);
 uniform('uLiftPeriod','uniform1f',d.delay);
 uniform('uLift','uniform4fv',[rows.length,d.delay?d.D:0,(settings.showBalls?2:0)+(settings.showSigns?1:0),outside?-1:1]);
 const n=camera.state.lift?.n??0;
 // When the observer is in the throat, start at its paired local epoch.
 if(camera.state.chart||outside){
  const s=d.inverse(T*d.r),x=d.delay?s-n*d.delay:s*d.k**n,o=d.lift(x,n);
  uniform('uLiftEntry','uniform4fv',[o.x,o.l,x-T,o.f]);
 }
}
