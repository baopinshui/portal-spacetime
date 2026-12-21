const {fresh,step,bPoint,basis,B,cfg,geometry,add,sub,mul,norm,unit,dot}=require('./physics.cjs');
const up=[0,1,0],A=cfg.mouths[0].center;
function run(x,speed,skew=0,y=.1,phase=860,z=-.46,last=17){
 const dir=unit(add(basis[2],mul(basis[0],skew))),c=fresh(bPoint(x,y,z),dir,phase);
 c._boost([0,0,1],Math.atanh(speed));let events=[];
 for(let j=0;j<last*100;j++){
   let ch=c.state.chart;step(c,.01);
   if(ch!==c.state.chart){
    const q=c.state.q.slice();events.push({t:+((j+1)/100).toFixed(2),ch:c.state.chart,s:c.state.side,q:q.map(n=>+n.toFixed(2)),b:c.state.chart===0?Math.hypot(...sub(q,B)).toFixed(2):'',v:+c.beta.toFixed(4)});
    if(c.state.chart===0&&events.length>=2)break;
   }
 }
 return events;
}
if(require.main===module){
 const test=fresh(bPoint(0,1.12,-6.8),unit(sub(bPoint(0,.12,0),bPoint(0,1.12,-6.8))),847.64);console.log('B local x dot screen right',dot(basis[0],test.E[0].slice(1)));
 for(const x of [1.05,1.35,1.68,-1.35])for(const v of [.45,.72,.9])console.log(x,v,JSON.stringify(run(x,v)));
}
module.exports={run};
