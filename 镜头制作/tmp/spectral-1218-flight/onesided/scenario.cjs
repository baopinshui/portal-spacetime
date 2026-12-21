'use strict';
// Physical time runs from the ordinary exterior into the pocket.
// u is the B clock's local coordinate time, equal to -s in the note.
const L=3.2,C=299792458,period=32,peak=.2;
const P=x=>x<=0?0:x>=1?1:x**3*(10+x*(-15+6*x));
const I=x=>x<=0?0:x>=1?x-.5:x**4*(2.5+x*(-3+x));
const rate=x=>x<=0||x>=1?0:30*x*x*(1-x)**2;
const scale=u=>(1+2*P((Math.abs(u)-18)/4))/3;
const speed=u=>-peak*(1-P((Math.abs(u)-14)/4));
const away=a=>a>=18?L:peak*(a-4*I((a-14)/4));
function at(u,base=0){
  return [base-Math.sign(u)*away(Math.abs(u)),scale(u),speed(u),Math.sign(u)*rate((Math.abs(u)-18)/4)/6];
}
// dtA/du. The ramp and aperture interpolation have disjoint support.
// Sample the strictly positive derivative once. Use the same monotone
// Hermite data in both directions; there is no per-pixel time solve.
const J=u=>Math.sqrt(1-(speed(u)/C)**2)/scale(u);
const N=4096,step=4/N;
const time=new Float64Array(N*2+1);
time[0]=14*J(0);
for(let i=0;i<2*N;i++){
  const a=14+i*step;
  time[i+1]=time[i]+step*(J(a)+4*J(a+.5*step)+J(a+step))/6;
}
const end=time[2*N],epoch=end+period-22;
function hermite(x,x0,x1,y0,y1,a,b){
  const h=x1-x0,u=(x-x0)/h;
  return y0+(y1-y0)*u*u*(3-2*u)+h*u*(1-u)*((1-u)*a-u*b);
}
function forward(x){
  if(x<=14)return J(0)*x;
  if(x>=22)return end+x-22;
  const i=Math.min(2*N-1,Math.floor((x-14)/step)),a=14+i*step;
  return hermite(x,a,a+step,time[i],time[i+1],J(a),J(a+step));
}
function reverse(x){
  if(x<=time[0])return x/J(0);
  if(x>=end)return 22+x-end;
  let lo=0,hi=2*N;
  while(hi-lo>1){const mid=(hi+lo)>>1;if(x<time[mid])hi=mid;else lo=mid}
  const a=14+lo*step;
  return hermite(x,time[lo],time[hi],a,a+step,1/J(a),1/J(a+step));
}
const toA=u=>Math.sign(u)*forward(Math.abs(u))-epoch;
const toB=t=>Math.sign(t+epoch)*reverse(Math.abs(t+epoch));
function timing(sec){
  if(sec>=4)return [5*sec-44,5];
  const v=(116-15*1.275-5*.45)/(3.55-1.275);
  const a=(sec-1)/.55,b=(sec-3.1)/.9;
  return [-140+15*sec+(v-15)*.55*I(a)+(5-v)*.9*I(b),15+(v-15)*P(a)+(5-v)*P(b)];
}
function state(sec,split){
  const [t,pace]=timing(sec),q=t>=0;
  const m=q?Math.floor(t/period):0;
  const bank=q?L*(1-m):0,u=q?t-period*m:t;
  const body=at(u,bank);
  // In O, the first crossing through A may land in Q. In Q, the
  // leading moving opening goes to A while O still contains B.
  const mate=q?toA(u):toB(t);
  const other=at(mate);
  const v=q?1/J(u):J(mate);
  const local=(t>=0?L:0)-Math.sign(t)*away(Math.abs(t))*.5;
  const move=(a,b)=>P((t-a)/(b-a));
  let x,z=local,yaw=0,fov=106;
  if(split){
    x=1.47*P(1-Math.abs(t)/16);fov=114;
  }else{
    const early=1-P((t+140)/115),retreat=move(10,53);
    x=1.47+3.53*P(Math.abs(t)/18)+.65*early+8.55*retreat;
    z-=11.2*move(15,54);
    yaw=55.5*move(14,54);fov=106-28.5*move(15,54);
  }
  return {t,pace,q,bank,body,other,v,mate,x,z,yaw,fov};
}
module.exports={L,C,period,at,state,timing,toA,toB,J,scale,away,epoch};
