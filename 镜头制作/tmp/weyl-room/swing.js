// A throw is a short camera move, in watch seconds. The sight line starts
// reversing at frame 9. The hand and then the load change direction later.
// The chair is still attached until the end of frame interval [17,18].
const castTime=18/60;
const castEase=t=>t*t*t*(2-t); // slope 2 and zero acceleration at release
function castPose(t,back,through,reverse){
 if(t<reverse)return back*ease(t/reverse);
 const duration=castTime-reverse;
 if(t<castTime)return back+(through-back)*castEase((t-reverse)/duration);
 // Continue with the same angular velocity, then settle over the live pan.
 const u=t-castTime,w=2*(through-back)/duration,k=15;
 return (through+(w+k*through)*u+4*w*u*u)*Math.exp(-k*u)*(1-ease((u-.25)/.19));
}
function cameraAxes(){
 let [x,y,z]=sim.slice(2,5);
 if(!cast||pull)return [x,y,z];
 const {time:t,side}=cast;
 const yaw=side?side*castPose(t,.324,-.215,.15):castPose(t,.225,-.075,.15);
 const pitch=side?castPose(t,-.058,.063,.15):castPose(t,.205,-.086,.15);
 const roll=side?side*castPose(t,.031,-.078,.175):castPose(t,-.057,.041,.17);
 function turnPair(a,b,r){
   const c=Math.cos(r),s=Math.sin(r);
   return [linear(a,b,c,s),linear(b,a,c,-s)];
 }
 [z,x]=turnPair(z,x,yaw);
 [z,y]=turnPair(z,y,pitch);
 [x,y]=turnPair(x,y,roll);
 return [x,y,z];
}
function beginCast(kind){
 if(!isCarried()||cast)return;
 const side=kind==='left'?1:kind==='right'?-1:0;
 cast={side,time:0};
 tool.follow=!!side;
}
function dropSeat(){
 if(!isCarried())return;
 if(cast&&!pull)[sim[2],sim[3],sim[4]]=cameraAxes();
 pull=null;cast=null;tool.swing=tool.dip=0;tool.follow=false;
 seat.phase='air';seat.v=zero();seat.spin=0;
}
function updateGrip(){
 if(!cast||pull)return;
 const {time:t,side}=cast;
 const snap=castPose(t,-.38,.62,.195);
 tool.swing=side?side*snap:-.58*snap;
 tool.dip=side?.27*snap:snap;
}
// A time-scaled displacement is used instead of imparting a velocity to a
// stationary chair. q reaches zero with dq/dt = -1. The bend is quadratic
// in q, so only the chosen tangential / forward velocity survives there.
function stroke(target){
 const {time:t,side}=cast,reverse=12/60;
 const q=t<reverse?ease(t/reverse):1-castEase((t-reverse)/(castTime-reverse));
 const back=(castTime-reverse)*q*.5;
 const scale=scaleOf(sim);
 const outward=rr(target.pos)>0?radial(target.pos):[1,0,0];
 const v=side?add(mul(cross(axisZ,outward),14.05*side),axisZ,1.65)
             :add(mul(sim[4],11),axisZ,2.15);
 const spin=side?side*1.15:.7;
 const bend=side?add(mul(outward,-.117),axisZ,-.068):linear(sim[2],sim[3],.415,.365);
 const pos=add(add(target.pos,v,-scale*back),bend,scale*q*q);
 seat.yaw=target.yaw-spin*back*scale+(side?-.19*side:-.20)*q*q;
 placeSeat(pos,true);
 if(t>=castTime){
   seat.phase='air';seat.v=v;seat.spin=spin;tool.kick=1;
 }
}