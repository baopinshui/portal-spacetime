const {fresh,step,bPoint,basis,cfg,add,sub,mul,norm}=require('./physics.cjs');
function trial(speed,x,angle,until=75,y=0) {
  const forward=add(mul(basis[2],-Math.cos(angle)),mul(basis[0],Math.sin(angle)));
  const c=fresh(bPoint(x,y,.52),forward,113);c._boost([0,0,1],Math.atanh(speed));
  const events=[];
  for(let i=0;i<until/.06;i++){
    const chart=c.state.chart;
    step(c,.06);
    if(chart!==c.state.chart){
      events.push([+(i*.06).toFixed(2),c.state.chart,+c.beta.toFixed(5)]);
      if(events.length===3)break;
    }
  }
  return {speed,x,angle,events,distance:norm(sub(c.state.q,cfg.mouths[0].center))};
}
if(require.main===module){
  for(const speed of [.08,.1,.12,.14,.16]){
    for(const angle of [0,.35,.65,-.35,-.65]){
      const opts=[];
      for(let j=0;j<12;j++){
        const x=.15+.085*j;const r=trial(speed,x,angle,56);
        if(r.events.length===2&&r.distance>4)opts.push(r);
      }
      opts.sort((a,b)=>Math.abs(a.events[1][2]/speed-2)-Math.abs(b.events[1][2]/speed-2));
      if(opts.length) console.log(JSON.stringify(opts[0]));
    }
  }
}
module.exports={trial};
