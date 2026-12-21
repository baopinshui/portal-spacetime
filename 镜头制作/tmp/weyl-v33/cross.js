const tests=await ev(async()=>{
 const d=portalDebug,cam=d.camera,g=d.gl,W=432,H=264;
 const pix=()=>{d.renderOnce({size:[W,H],origin:[0,0],rect:[0,0,W,H]});const a=new Uint8Array(W*H*4);g.readPixels(0,0,W,H,g.RGBA,g.UNSIGNED_BYTE,a);return a};
 const diff=(p,q)=>{
  let a=0,f=0;for(let i=0;i<p.length;i+=4){let e=0;for(let j=i;j<i+3;j++)e+=Math.abs(p[j]-q[j]);a+=e;if(e>24)f++;}return [+((a/(W*H*3)).toFixed(4)),+(100*f/(W*H)).toFixed(3)];
 };
 const test=(q,f,T,eps,D)=>{
  d.setCamera({chart:0,q,coordinateTime:T,mode:'static',forward:f});
  const axes=[cam.U,...cam.E],k=cam.E[2].slice(),origin={chart:0,q};
  const pt=(length,limit=Infinity)=>weyl.trace(origin,T,k,length,axes,1,limit);
  const render=r=>{d.setCamera({state:r.state,U:r.vectors[0],E:r.vectors.slice(1),chartScale:r.S,coordinateTime:r.time,mode:'static'});return pix()};
  const results=[];
  for(let i=1;i<=40;i++){
   const cut=pt(D,i);if(cut.transitions!==i)break;
   const s=cut.travelled,b=pt(s-eps/cut.S),a=pt(s+eps/cut.S),A=render(b),B=render(a);
   results.push([i,+s.toFixed(6),b.state.chart+'>'+a.state.chart,cut.S,...diff(A,B)]);
  }
  return results;
 };
 weyl.seek(-13.98);d.setSettings({rayMode:0,keySmoothing:0});
 const sample=eps=>test([5.3,1.08,-.45],[-1,-.16,-.074],-13.98,eps,10.6);
 const rim=eps=>test([1.2,0,-1.398],[-1,0,0],-13.98,eps,.24);
 return {cross:sample(.0001),cross2:sample(.000001),rim:rim(.0001),rim2:rim(.000001),err:g.getError()};
});console.log(JSON.stringify(tests));
