const flyPosition=position;
const blend=x=>x<=0?0:x>=1?1:x**3*(10+x*(-15+6*x));
position=function(t){
 if(t<=5)return flyPosition(t);
 const old=flyPosition(Math.min(t,10));
 let r=old.q[0]+2.67*blend((t-5)/9)-.67*blend((t-16)/8);
 let z=t<=10?old.q[2]:3+.18*(Math.min(t,14)-10)*(1-(Math.min(t,14)-10)/8)-.22*blend((t-14)/10);
 let yaw=old.yaw-10*blend((t-6)/7)+3*blend((t-16)/8),a=yaw*Math.PI/180;
 return {x:-z,y:-r,yaw,q:[r,0,z],forward:[-Math.cos(a),.067*blend((t-7)/6),Math.sin(a)]};
};
function lens(t){return 111-19*blend((t-7)/6)+5*blend((t-15)/6)}
