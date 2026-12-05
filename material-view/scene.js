// Static atlas playback can turn a mouth about its centre by a world-axis
// half turn. The recorded chart coordinates and the gluing stay intrinsic.
function rimPlacement(scene,meta){
 if(meta.schema!=='portal-material-atlas-1'||!scene.mouths||!meta.physics?.mouths)return null;
 const flips=[];
 for(const [i,m] of meta.physics.mouths.entries()){
  const b=scene.mouths[i]?.basis;
  if(!b||!m.basis)return null;
  const signs=[0,1,2].map(j=>{
   const k=m.basis.findIndex(v=>Math.abs(v[j])>.5);
   return k<0?0:Math.sign(b[k]?.[j]*m.basis[k][j]);
  });
  if(signs[0]*signs[1]*signs[2]!==1||!m.basis.every((axis,k)=>axis.every((v,j)=>Math.abs(b[k]?.[j]-v*signs[j])<1e-10)))return null;
  flips.push(signs);
 }
 return flips.some(a=>a.includes(-1))?flips:null;
}
// Recorded physics is explicit. Never invent geometry or a two-key orbit.
function elasticValidateScene(scene,meta){
 const p=meta?.physics;if(p?.metric!=='portal-symmetric-new')throw Error('结果未声明当前新度规');
 const eq=(a,b)=>typeof b==='number'?Number.isFinite(a)&&Math.abs(a-b)<=2e-10*Math.max(1e-20,Math.abs(b)):Array.isArray(b)?Array.isArray(a)&&a.length===b.length&&b.every((v,i)=>eq(a[i],v)):b&&typeof b==='object'?a&&Object.keys(b).every(k=>eq(a[k],b[k])):a===b;
 const flips=rimPlacement(scene,meta);
 const mouths=flips?p.mouths.map((m,i)=>({...m,basis:m.basis.map(axis=>axis.map((v,j)=>v*flips[i][j]))})):p.mouths;
 if(!eq(scene.settings?.lightSpeed,p.c)||!eq(scene.params,p.params)||!eq(scene.mouths,mouths))throw Error('场景的度规参数、光速或门运动与保存的结果不一致');
 // Additional motion controls may not be silently added to a static record.
 if(scene.mouths.some((m,i)=>!!m.motion!==!!p.mouths[i].motion))throw Error('结果的门运动被修改');
 if(!(p.params.a>p.params.h&&p.params.h>0))throw Error('材料数据需要常规有限厚度坐标图');
}
function elasticWorld(v,t,ch,meta=elasticState.dataset?.meta){
 if(ch===2)return [...v,t];
 const m=2*(meta.pair||0)+ch,L=Math.PI*meta.h/2;
 const local=PortalGluing.vector([v[0],v[1],meta.a+Math.abs(v[2])-L],PortalGluing.forMouth(geometry.mouths,m));
 const event=geometry.worldEvent(m,t*meta.c,local);return [...event.q,event.time/meta.c];
}
