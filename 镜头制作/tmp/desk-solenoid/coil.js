  // A single open copper helix; increasing the turn count preserves the pitch.
  const turns=45, pitch=.121, windingRadius=.595, wire=.0375, phase=-Math.PI*.46;
  const copper=[.84,.385,.143], sides=12;
  function loopSection(t){
    const a=phase+tau*turns*t;
    const radial=[Math.cos(a),Math.sin(a),0];
    const tangent=unit([-windingRadius*Math.sin(a),windingRadius*Math.cos(a),pitch/tau]);
    const secondary=cross(tangent,radial);
    const pos=[windingRadius*radial[0],windingRadius*radial[1],.026+wire+turns*pitch*t];
    const ring=Array.from({length:sides},(_,k)=>{
      const b=tau*k/sides, n=add(mul(radial,Math.cos(b)),mul(secondary,Math.sin(b)));
      return [add(pos,mul(n,wire)),n];
    });
    return {pos,ring,tangent};
  }
  let previous=loopSection(0);
  const first=previous;
  for(let j=1;j<=turns*56;j++){
    const current=loopSection(j/(turns*56));
    for(let k=0;k<sides;k++){
      const l=(k+1)%sides, a=previous.ring,b=current.ring;
      for(const [p,n] of [a[k],a[l],b[l],a[k],b[l],b[k]])
        vertex(p,n,plain,copper,M.metal);
    }
    previous=current;
  }
  for(const [section,sign] of [[first,-1],[previous,1]]){
    for(let k=0;k<sides;k++){
      const edge=[section.ring[k][0],section.ring[(k+1)%sides][0]];
      if(sign<0)edge.reverse();
      for(const p of [section.pos,...edge])vertex(p,mul(section.tangent,sign),plain,copper,M.metal);
    }
  }
