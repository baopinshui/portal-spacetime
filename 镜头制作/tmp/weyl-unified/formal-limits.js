const v=await ev(org=>{
 const rec=[];
 for(const [c,t,xs] of [[1.5,100/60,[557,558,690,691,700]],[30,269/60,[224,248,270,303,304]]]){
   shot(c,t,true);
   const d=portalDebug;
   for(const s of d.segments)if(s.id.startsWith('marker')&&s.type==='sphere')s.size=[1e-6,1e-6,1e-6];
   for(const threshold of [64,128,256]){
     d.setSettings({shiftTraceLimit:threshold,shiftCutoff:true,debug:0});
     const sub=row(539,xs[0],xs.at(-1)),trace=sub.filter(r=>xs.includes(r.x)).map(r=>[r.x,r.rgb.join('/'),+(1/-r.K[0]).toPrecision(5),r.iters,r.err]);
     let w=0,b=0;for(const r of sub){w+=r.rgb.every(z=>z===255);b+=r.rgb.every(z=>z===0)}
     rec.push({c,threshold,w,b,trace})
   }
 }
 return rec;
},true);console.log(JSON.stringify(v))
