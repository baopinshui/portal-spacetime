const fs=require('fs'),{c,P}=require('./proper-runtime.cjs')();
const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (3).json','utf8')),initial=scene.camera;
for(const h of [.01,.003,.001,.0003,.0001]){
  const g=new c.PortalGeometry({...scene.params,a:2.5*h,h,mouths:scene.mouths});P.setup(g);
  let state=structuredClone(initial.state),time=initial.coordinateTime-2,k=initial.U.slice(),vs=structuredClone(initial.E),transitions=0,iterations=0;
  for(let j=0;j<600;j++){
    const r=g.advance4(state,time,k,.01,vs);state=r.state;time=r.time;k=r.k;vs=r.vectors;transitions+=r.transitions;iterations+=r.iterations;
    if(!r.ok||transitions>=2){console.log(JSON.stringify({h,j,time,delay:time-initial.coordinateTime,ok:r.ok,reason:r.reason,transitions,iterations,state,k,vs}));break;}
    if(j===599)console.log(JSON.stringify({h,time,transitions,state,k,iterations}));
  }
}
