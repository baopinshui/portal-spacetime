// CPU culling and GPU geometry must describe the same saved worldtube.
const assert=require('assert'),{c,el}=require('./units-elastic.cjs');
for(const id of ['solidFragmentShader','resolveSolidFragmentShader','unifiedDirectFragment']){
  const s=el(id).textContent;
  assert(s.includes('uniform vec3 uParams;'),id+' must use uploaded geometry');
  assert(!/const vec3 uParams\s*=/.test(s),id+' freezes geometry');
}
for(const h of [.12,.6/Math.PI,.25]){
  const meta={c:1,a:.3,h,geometry:{motion:'orbit',radius:3,entryX:3,exitX:-10,speed:.4,omega:.4/3}};
  c.geometryTestMeta=meta;
  for(const t of [0,2,7])for(const q of [[.2,.1,-.4],[-.3,.2,0],[.1,-.1,.5]]){
    c.geometryTestPoint=q;c.geometryTestTime=t;
    const g=1/Math.sqrt(1-.4**2),a=g*t*.4/3,z=.3+q[2]-Math.PI*h/2;
    const expected=[(3+q[0])*Math.cos(a)-g*z*Math.sin(a),q[1],-(3+q[0])*Math.sin(a)-g*z*Math.cos(a),g*(t+.4*z)];
    const actual=c.hostEval('elasticWorld(geometryTestPoint,geometryTestTime,1,geometryTestMeta)');
    actual.forEach((v,i)=>assert(Math.abs(v-expected[i])<1e-12));
  }
}
c.hostEval(`(()=>{
 const m={h:.6/Math.PI,triangles:32,leafTriangles:32,fineBlocks:1,blocks:1,fineBlockFrames:6,blockFrames:60};
 const coarse=new Float32Array(36),fine=new Float32Array(24);
 for(let ch=0;ch<3;ch++){
  coarse.set([-1,32,1,0],ch*12+8);
  fine.set([-1,-1,.24,0,1,1,.26,1],ch*8);
 }
 const boxes=elasticFineTree({meta:m},coarse,fine,1,1);
 if(!(boxes[0]>boxes[4]&&boxes[8]>boxes[12]&&boxes[16]<boxes[20]))throw Error('CPU culling uses a different throat extent');
})()`);
console.log('PASS shader uniforms, CPU world events and intrinsic/exterior BVH classification agree with dataset h');
