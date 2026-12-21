const v=await ev(org=>{
 const L=[],high=[223,224,248,270,290,303,304,305,327],low=[535,557,558,690,691,700,720,830,845,846,847];
 for(const [c,t,xs] of [[1.5,100/60,low],[30,269/60,high]]){
  shot(c,t,org);
  const d=portalDebug;
  if(org&&c===1.5){
   const seg=d.segments;console.log('markers',seg.map(m=>m.id));
  }
  for(const threshold of [64,128,256,4096]){
   d.setSettings({shiftTraceLimit:threshold,shiftCutoff:true,debug:0});
   const data=row(539,xs[0],xs.at(-1)),sub=data.filter(r=>xs.includes(r.x));
   const trace=sub.map(r=>[r.x,r.rgb.join('/'),+(1/-r.K[0]).toPrecision(5),r.iters,r.err]);
   const rg=c>2?row(503,248,248)[0]:null;
   let w=0,b=0;for(const r of data){w+=r.rgb.every(z=>z===255);b+=r.rgb.every(z=>z===0)}
   L.push({c,threshold,w,b,trace,red:rg&&[rg.rgb,-rg.K[0]]});
  }
 }
 return L
},original)
for(const r of v)console.log(r.c,r.threshold,'pixels W/B',r.w,r.b,JSON.stringify(r.trace),'red',r.red)
