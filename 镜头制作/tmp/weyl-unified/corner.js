const z=await ev(org=>{
 shot(30,269/60,org);
 return [[248,503],[546,249],[609,326],[888,176],[373,115]].map(([x,y])=>{
  const v=debug=>probe(debug,x,y)(x,y),r=v(11),a=v(0).map(w=>w*255),steps=[];
  for(let i=0;i<r[1];i++){
    const [_,m,q,t]=v(100+i),X=v(200+i),K=v(300+i);
    steps.push([i,(m?'B':'A')+q,t, X[0]+134.5, X[3], Math.hypot(X[1],X[2]),-K[0],X[3]-.048-134.5-X[0],(X[1]*K[1]+X[2]*K[2])]);
  }
  return [x,a[0],r,steps.slice(-5)]
 })
},original);for(const [x,a,r,steps] of z){console.log(x,a.toFixed(2),r);for(const s of steps)console.log(' ',s.map(x=>typeof x==='number'?+x.toPrecision(7):x).join(' '))}

