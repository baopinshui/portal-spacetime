// Frame 393 follows the last frame of the 14-degree aerogel shot.
function pairFrame(k){
  const i=k-393;
  function ease(a,b){
    const t=Math.max(0,Math.min(1,(i-a)/(b-a)));
    return t*t*t*(10+t*(-15+6*t));
  }
  const move=ease(1,75), framing=ease(0,77);
  const axis=-.16+.00097*(393+40-78);
  const dx=2.63*move*Math.cos(axis),dy=2.63*move*Math.sin(axis);
  const lift=.235*Math.sin(Math.PI*move)**2;
  return {
    left:[-dx,-dy,lift],right:[dx,dy,lift],
    side:2.78,reshape:ease(3,73),material:ease(8,73),leftTurn:.52*move,
    labels:1-ease(0,21),distance:10.48+1.26*framing,
    focusOffset:.48*(1-framing),focusHeight:3.16*.47-.12*framing
  };
}
