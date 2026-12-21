process.chdir(__dirname);
const vm=require('vm'),cp=require('child_process');global.window=global;global.sceneMath={rgb:()=>[1,1,1]};
vm.runInThisContext(cp.execFileSync('python',['-B','build.py','cpu'],{encoding:'utf8',maxBuffer:3000000}));
for(const c of [1.5,299792458]){
 const doc=flight(c),g=new PortalGeometry({...doc.params,mouths:doc.mouths});ProperPortal.validate(g);
 let fail=0,err=[],N=0,ms=Date.now(),max=0,steps=0,count=0;
 for(let t=-10;t<=10.001;t+=.25)for(let a=-55;a<=55;a+=2.5){
 const p=position(t),f=(p.yaw+a)*Math.PI/180;
 let n=0,laps=0,E=0;
 g.capture=(st,T,k,logE,end)=>{if(!end){E=logE;n++}else if(end.count)laps+=end.count};
 const r=g.advance4({chart:0,q:p.q},t*c,[-1,-Math.cos(f),0,Math.sin(f)],1e6);
 if(!r.ok||r.state.chart||!Number.isFinite(E)){if(fail<5)err.push([t,a,n,laps,r.reason]);fail++;}
 if(laps>0)count++;max=Math.max(max,laps);steps=Math.max(steps,n);N++;
 }
 console.log({c,N,fail,err,max,steps,count,ms:Date.now()-ms})
}
