function tableState(k){
  const C=PortalStudioCore, {unit,sub,add,mul,dot}=C;
  const ease=(a,b)=>{const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));};
  const open=ease(29,107),place=ease(1,118),radius=1.21*open;
  const nA=unit([-.17,-.985,0]),nB=unit([.22,-.976,0]);
  // Ramp up before the encounter, then sweep through at constant normal speed.
  const t=Math.max(0,k-105),v=.0165;
  const travel=t<36?v*t*t/72:v*(t-18);
  const gate=(n,c)=>({n,u:[-n[1],n[0],0],c});
  const cube=[-4.50,-.32,.70],h=.026+1.252*open;
  const gA=gate(nA,add([cube[0],cube[1],h],mul(nA,-2.03+travel)));
  const gB=gate(nB,[-1.35,.85,h]),gates=[gA,gB];
  function map(p,i){
    const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));
  }
  return {gates,map,cube,half:.46*ease(45,95),radius,open,group:[3.05*place,.30*place,1-.37*place]};
}
