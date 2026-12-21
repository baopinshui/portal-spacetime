await ev(()=>weyl.view(4));
const k=require('./compare.json')[4].errors[0]?.k||[-1,-0.749749272303348,-0.2866212120900488,-0.596426281664911];
console.log(await ev(k=>{
 const t=[];let r={state:{chart:0,q:[0,0,1.5]},k,time:0,S:1};
 for(let j=0;j<14;j++){r=weyl.trace(r.state,r.time,r.k,1e22,[],r.S,1);t.push([r.transitions,r.state.chart,Math.log2(r.S),...[r.time,...r.state.q].map(x=>x.toPrecision(6))].join(' '));}
 return t;
},k));
