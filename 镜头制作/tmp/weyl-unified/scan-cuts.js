const v=await ev(org=>{
 const a=shot(1.5,100/60,org);const rb=row(539,390,878),sa=changeBands(rb);
 const b=shot(30,269/60,org),wb=row(539,210,466),sb=changeBands(wb);
 const points=[[248,503],[248,576],[546,249],[609,326],[888,176],[373,115]];
 const red=points.map(([x,y])=>row(y,x-1,x+1));
 const packs=R=>R.map(({x,y,rgb,n,rim,err,iters,X,K})=>[x,y,rgb,n,rim,err,iters,...[X[0],...X.slice(1),-K[0]].map(v=>+v.toFixed(4))]);
 return {a,b,sa,sb,red:packs(red.flat()),black:packs(rb.filter(r=>[556,557,558,689,690,691,845,846,847].includes(r.x))),white:packs(wb.filter(r=>[223,224,248,270,290,303,304,305,327].includes(r.x)))};
},original);
console.log(JSON.stringify(v));
