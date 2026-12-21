const {cfg,geometry,fresh,bPoint,basis,add,mul,unit,dot}=require('../chapter-six-horizon-flight/physics.cjs');
const v=.65,x=1.42,dir=unit(add(basis[2],mul(basis[0],-x/6.5))),q=bPoint(-x,0,-.3),c=fresh(q,dir,845);
c._boost([0,0,1],Math.atanh(v));
for(let i=1;i<=350;i++){c.update(.001,{thrust:[0,0,0]});if([1,150,290,325].includes(i))console.log(i,c.state.chart,c.state.q,c.coordinateTime,c.U,c.E);}
