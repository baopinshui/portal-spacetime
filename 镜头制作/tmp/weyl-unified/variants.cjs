const init=require('fs').readFileSync('tmp/weyl-unified/walk.cjs','utf8');eval(init.slice(0,init.indexOf("for(const k of ['probe'"))+String.raw`
function check(name,kind,fn){
 const d=passagePreset(kind);fn(d.mouths,d);const t=performance.now();
 try{const g=build(d);console.log(name,'OK',JSON.stringify(g.proper.passage),g.proper.cuts?.[0]?.h,Math.round(performance.now()-t))}catch(e){console.log(name,'ERR',e.message.slice(0,55),Math.round(performance.now()-t))}
}
for(const z of [-2,0,2,4])for(const flip of [false,true])check('weyl'+z+flip,'weyl',m=>{m[1].center[2]=z;if(flip)m[1].basis=m[0].basis});
for(const z of [1.2,1.55,1.9,2.1])check('probe'+z,'probe',m=>{m.forEach(n=>delete n.motion);m[1].center=[0,0,z]});
check('cross-tilt','pairs',m=>{m[2].basis=[[0,0,-1],[0,1,0],[1,0,0]]})
check('cross-oblique','pairs',m=>{m[2].velocity=[.04,0,.18]})
check('cross-acc','pairs',m=>{m[2].motion={mode:'loop',harmonic:{period:15,tau:0,amplitude:.8}};m[2].velocity=[0,0,0];m[2].center[2]=-.8})
check('cross-mismatch','pairs',m=>{m[1].pulse={amplitude:.08,period:15,phase:0}})
check('cross-sync','pairs',m=>{m[0].pulse=m[1].pulse={amplitude:.08,period:15,phase:0}})
check('cross-contact','pairs',m=>{m[2].center[1]=1.12})
check('cross-bad','pairs',m=>{m[0].center[0]=m[1].center[0]})
check('self-mismatch','probe',m=>{delete m[1].motion})
check('self-bad','probe',m=>{m[1].center=[0,0,0]})
`)
