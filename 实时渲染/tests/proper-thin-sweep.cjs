const fs=require('fs'),path=require('path'),assert=require('assert'),{c,P}=require('./proper-runtime.cjs')();
const I=[[1,0,0],[0,1,0],[0,0,1]],rows=[];
for(const h of [.00430786978834387,1e-4,1e-7,0]){
 const g=new c.PortalGeometry({R:2,a:h*2.5,h,mouths:[{center:[-7,0,0],basis:I,motion:{reference:80,mode:'loop',keys:[{tau:80,omega:[0,.16,0]},{tau:80+2*Math.PI/.16,omega:[0,.16,0]}]}},{center:[7,0,0],basis:I}]});P.setup(g);
 for(const x of [-1.5,-.01,0,.01,1.5]){
  const st={chart:0,q:[-7+x,.1,0]},start=performance.now(),r=g.advance4(st,79,[1,0,0,0],2,[[0,1,0,0],[0,0,1,0],[0,0,0,1]]),row={h,x,ms:performance.now()-start,ok:r.ok,reason:r.reason,chart:r.state.chart,transitions:r.transitions,iterations:r.iterations,norm:P.md(r.k,r.k),remaining:r.remaining,k:r.k};rows.push(row);console.log(JSON.stringify(row));
 }
}
fs.writeFileSync(path.resolve(__dirname,'../proper-portal/thin-sweep-results.json'),JSON.stringify(rows,null,2));
for(const row of rows){assert(row.ok,JSON.stringify(row));assert(Math.abs(row.norm+1)<1e-5,JSON.stringify(row));}
