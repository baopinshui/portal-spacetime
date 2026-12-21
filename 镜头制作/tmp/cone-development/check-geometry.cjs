const fs=require('fs');
const code=fs.readFileSync('tmp/cone-development/patch.js','utf8');
const pre=code.slice(code.indexOf('const pi='),code.indexOf('const glc='));
const fn=code.slice(code.indexOf('const angle=.56'),code.indexOf('function rotate'));
const checks=new Function('a','h','tip','world',pre+fn+`
return [-.041,.041].map(v=>{
 const p=path(v,0,false);
 const xy=p.map(([r,g])=>[-r*Math.cos(g),r*Math.sin(g)]);
 const err=Math.max(...xy.map(([x,y])=>Math.abs(-sn*x+cs*y-v)));
 if(err>1e-5)throw Error("straightness "+err);
 return {samples:p.length,maxDeviationMetres:err,minMiss:Math.min(...p.map(q=>q[0])),sectorDegrees:2*half*180/pi}
});
`);
console.log(checks(.36,.6,[0,0,0],x=>x));
