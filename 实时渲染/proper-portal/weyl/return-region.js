// A sufficient ray-space invariant, computed independently for each ordered
// pair in the common rest frame. All dimensions below are in host units.
// Only static geometry in that frame is needed. The camera can move freely.
function returnRegions(){
 const g=geometry,p=g.proper,P=ProperPortal;
 if(p.regions&&p.regionSegments===bodySegments&&p.regionMaterial===elasticState.dataset)return p.regions;
 const table=p.regions=new Float32Array(64);p.regionSegments=bodySegments;p.regionMaterial=elasticState.dataset;
 if(elasticState.dataset||p.thin||p.cuts||g.distinct||!g.scaled)return table;
 const frame=i=>P.inertial(g.mouths[i],0),norm=v=>Math.hypot(...v);
 function entry(i){
  const j=i^1,A=g.scales[i],B=g.scales[j],k=B.b/A.b;
  if(!(k<1)||A.e||B.e||p.tracks[i].active||p.tracks[j].active)return;
  const F=frame(i),G=frame(j),inv=v=>P.invFour(F.F,v);
  const relative=inv(G.F[0]),axis=inv(G.F[3]);
  if(norm(relative.slice(1))>1e-13||norm([axis[1],axis[2],axis[3]+1])>1e-13)return;
  const delta=inv(P.sub(G.z,F.z)),sign=Math.sign(delta[3]),z=Math.abs(delta[3]);
  const gap=z-g.a*(A.b+B.b);
  if(!(gap>0))return;
  const offset=g.gluingFour(i,delta,true).slice(1,3).map(v=>v/A.b);
  let safe=g.R*A.b;
  // An obstruction outside the axial slab or outside the projected tube
  // cannot be hit. Otherwise reduce the certified radius, never the object.
  function exclude(q,r){
   const v=inv(P.sub(q,F.z)),w=sign*v[3];
   if(w+r<g.a*A.b||w-r>z-g.a*B.b)return;
   safe=Math.min(safe,Math.hypot(v[1],v[2])-r);
  }
  for(let l=0;l<g.mouths.length;l++){
   if(l===i||l===j)continue;
   const o=frame(l);
   if(p.tracks[l].active||norm(inv(o.F[0]).slice(1))>1e-13)return;
   exclude(o.z,(g.R+g.a)*g.scales[l].top);
  }
  for(const o of bodySegments){
   if(o.chart!==0){if((o.pair??0)===(i>>1))return;continue;}
   if(o.id==='marker'+i||o.id==='marker'+j)continue;
   if(o.period||o.attachedMouth!==undefined||norm(inv(o.U).slice(1))>1e-13)return;
   if(o.type==='plane'){
    const n=inv(o.E[1]),v=P.md(o.E[1],P.sub(o.O,F.z)),b=v-sign*n[3]*z;
    if(b*v<=0)return;
    const a=Math.hypot(n[1],n[2]);
    if(a>0)safe=Math.min(safe,Math.min(Math.abs(v),Math.abs(b))/a);
   }else exclude(o.O,o.type==='sphere'?Math.max(...o.size):norm(o.size));
  }
  if(!(safe>0))return;
  // When the transverse gluing is the identity we can use the exact
  // translated fixed point. Arbitrary twists use a rotation-invariant ball.
  const direct=[1,2].every(n=>{
   const v=[0,+(n===1),+(n===2),0];
   return norm(P.sub(inv(g.worldFour(j,g.gluingFour(j,g.gluingFour(i,v,true)))),v))<1e-12;
  });
  table.set([...offset,(direct?-1:1)*gap/A.b,sign*safe/A.b],4*i);
 }
 for(let m=0;m<g.mouths.length;m++)entry(m);
 return table;
}
