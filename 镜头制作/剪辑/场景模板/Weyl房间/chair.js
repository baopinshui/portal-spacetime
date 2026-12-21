// Use the actual folding chair from the desk mesh. Its metric pivot is at
// mid-height above the centre of the four ferrules. The upright collision
// cylinder circumscribes all vertices, including the hinge pins.
const chairShape={};
function prepareChair(group){
 let lo=Infinity,hi=-Infinity,r2=0;
 for(let i=0;i<group.length;i+=12){
   const [x,y,z]=rot([group[i],group[i+1],group[i+2]],-studioAngle);
   lo=Math.min(lo,z);hi=Math.max(hi,z);r2=Math.max(r2,x*x+(y+8.35)**2);
 }
 Object.assign(chairShape,{pivot:[0,-8.35,(lo+hi)/2],half:(hi-lo)/2,radius:Math.sqrt(r2)});
}
function chairVertex(data,i){
 return add(rot([data[i],data[i+1],data[i+2]],-studioAngle),chairShape.pivot,-1);
}
function seated(T){
 const pos=T.world(chairShape.pivot);
 pos[2]=T.unit*chairShape.half;
 return {pos,yaw:T.angle,scale:1,floor:0,v:zero(),spin:0,phase:'home'};
}
let seat,tool,pull,cast,grip;
const gravity=9.81,friction=.067;
const isCarried=()=>seat.phase==='held'||seat.phase==='pull';
const ease=t=>t<=0?0:t>=1?1:t*t*t*(10+t*(6*t-15));
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
function resetCarry(){
 seat=seated(placed);pull=null;cast=null;grip=null;
 tool={on:false,lift:0,load:0,kick:0,swing:0,dip:0,follow:false};
 dirty=true;
}
// Integral of min(r²,1) dφ along a chord. Outside the core use signed
// angles, inside use x dy - y dx. Split analytically at the unit circle.
function transportAngle(a,b){
 const turn=(p,q)=>Math.atan2(p[0]*q[1]-p[1]*q[0],p[0]*q[0]+p[1]*q[1]);
 const d=add(b,a,-1),l=rr(d);
 if(!l)return 0;
 const h=a[0]*d[1]-a[1]*d[0],disc=l-h*h;
 if(disc<=0)return turn(a,b);
 const m=-(a[0]*d[0]+a[1]*d[1]),s=Math.sqrt(disc);
 const t=Math.max(0,(m-s)/l),u=Math.min(1,(m+s)/l);
 if(u<=t)return turn(a,b);
 return (t?turn(a,add(a,d,t)):0)+h*(u-t)+(u<1?turn(add(a,d,u),b):0);
}
const seatUnit=()=>placed.unit*seat.scale;
function relocate(p){
 seat.scale*=Math.exp(-K*transportAngle(seat.pos,p));seat.pos=p;
}
// Only the direction lags. Transport the angular velocity on the unit
// sphere, so turning cannot shorten the ruler's lever arm or cross a yaw seam.
// The critically damped solution for a fixed target is exact along a great
// circle. At steady pan speed the lag is 2/32 seconds in watch time.
function trackGrip(dt){
 const x=grip.dir,v=grip.rate,aim=sim[4],n=cross(x,aim),sin=Math.hypot(...n);
 const angle=Math.atan2(sin,dot(x,aim));
 const err=sin>0?mul(cross(n,x),angle/sin):mul(sim[2],angle);
 const w=32,k=w*dt,e=Math.exp(-k);
 const displacement=linear(err,v,1-(1+k)*e,dt*e);
 const rate=linear(v,err,(1-k)*e,w*k*e);
 const turn=Math.hypot(...displacement);
 if(!turn){grip.rate=rate;return;}
 const along=mul(displacement,1/turn),c=Math.cos(turn),s=Math.sin(turn);
 grip.dir=unit(linear(x,along,c,s));
 const parallel=dot(rate,along);
 grip.rate=tangent(add(rate,linear(along,x,c-1,-s),parallel),grip.dir);
}
function eyeTarget(){
 const aim=grip.dir,scale=scaleOf(sim);
 const p=add(sim[0],aim,2.22*scale);
 p[2]+=.135*scale;
 const dir=Math.hypot(aim[0],aim[1])>1e-7?aim:sim[3];
 return {pos:p,yaw:Math.atan2(dir[1],dir[0])+Math.PI/2+.52};
}
function grabSeat(){
 stopCast();
 grip={dir:sim[4].slice(),rate:zero()};
 tool.on=true;tool.follow=false;
 const dist=Math.hypot(...add(seat.pos,eyeTarget().pos,-1));
 pull={from:seat.pos.slice(),yaw:seat.yaw,age:0,duration:.68+dist*.052,home:seat.phase==='home'};
 seat.phase='pull';seat.v=zero();seat.spin=0;
}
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
 const yaw=side?side*castPose(t,.324,-.258,.15):castPose(t,.225,-.103,.15);
 const pitch=side?castPose(t,-.058,.043,.15):castPose(t,.085,-.097,.15);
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
function stopCast(){
 if(!cast)return;
 [sim[2],sim[3],sim[4]]=cameraAxes();
 cast=null;tool.swing=tool.dip=0;
}
function dropSeat(){
 if(!isCarried())return;
 stopCast();pull=null;grip=null;tool.follow=false;
 seat.phase='air';seat.v=zero();seat.spin=0;
}
function updateGrip(){
 if(!cast||pull)return;
 const {time:t,side}=cast;
 const snap=castPose(t,-.38,.62,.195);
 tool.swing=side?side*snap:-.58*snap;
 tool.dip=side ? .27*snap : snap;
}
// A time-scaled displacement is used instead of imparting a velocity to a
// stationary chair. The time offset reaches zero with derivative -1. The bend is quadratic
// in q, so only the chosen tangential / forward velocity survives there.
function stroke(target){
 const {time:t,side}=cast,reverse=12/60;
 const lag=2/60;
 const q=t<reverse?ease((t-lag)/(reverse-lag)):1-castEase((t-reverse)/(castTime-reverse));
 const back=(castTime-reverse)*q*.5;
 const scale=scaleOf(sim);
 const outward=rr(target.pos)>0?radial(target.pos):[1,0,0];
 const v=side?add(mul(cross(axisZ,outward),14.05*side),axisZ,1.65)
             :add(mul(sim[4],11),axisZ,2.15);
 const spin=side?side*1.15:.7;
 const bend=side?add(mul(outward,-.107),axisZ,-.035):add(linear(sim[2],sim[3],.415,.464),sim[4],.276);
 const pos=add(add(target.pos,v,-scale*back),bend,scale*q*q);
 seat.yaw=target.yaw-spin*back*scale+(side?-.19*side:-.20)*q*q;
 placeSeat(pos,true);
 if(t>=castTime){
   grip=null;seat.phase='air';seat.v=v;seat.spin=spin;tool.kick=1;
 }
}
function seatAction(action){
 switch(action){
   case 'toggle':return seatAction(tool.on?'stow':'equip');
   case 'take':return seatAction(isCarried()?'drop':'grab');
   case 'equip':tool.on=true;break;
   case 'stow':dropSeat();tool.on=false;break;
   case 'grab':if(!isCarried())grabSeat();break;
   case 'throw':case 'left':case 'right':beginCast(action);break;
   case 'drop':dropSeat();break;
   case 'follow':tool.follow=!tool.follow;break;
   case 'reset':resetCarry();break;
   case 'light':c=299792458;$('light').value=c;break;
   case 'slow':c=1;$('light').value=c;break;
   default:throw RangeError('未知椅子操作 '+action);
 }
 dirty=true;
}
// Non-penetration against the desk and bookcase. Work in metres in the
// furniture frame, then remove only the normal component of incident speed.
function furnitureContact(p,r,h,box,held){
 const [cx,cy,hx,hy,zMax,angle]=box;
 const top=placed.anchor[2]+zMax*placed.unit;
 const center=placed.world([cx,cy,0]),yaw=placed.angle+angle;
 const q=rot(add(p,center,-1),-yaw),dx=Math.abs(q[0])-hx*placed.unit,dy=Math.abs(q[1])-hy*placed.unit;
 const d=Math.hypot(Math.max(dx,0),Math.max(dy,0));
 if(held){
   // Raise the load before it crosses the tabletop, including on a return
   // orbit where the enlarged feet may reach the desk before the pivot.
   const margin=.20+.78*Math.max(0,seat.scale-1);
   const entering=pull?ease((pull.age/pull.duration-(pull.home ? .39 : 0))/.29):1;
   const clearance=ease(1+(r-d)/margin)*entering;
   if(clearance>0&&p[2]<top+h+.09)p[2]+=(top+h+.09-p[2])*clearance;
   if(d<r&&clearance===1)seat.floor=Math.max(seat.floor,top);
   return;
 }
 if(d>=r)return;
 if(seat.pos[2]-seatUnit()*chairShape.half>=top-1e-8){
   seat.floor=Math.max(seat.floor,top);return;
 }
 const sx=q[0]<0?-1:1,sy=q[1]<0?-1:1;
 const n=rot(d?[sx*Math.max(dx,0)/d,sy*Math.max(dy,0)/d,0]:dx>dy?[sx,0,0]:[0,sy,0],yaw);
 const depth=r-(d||Math.max(dx,dy));
 p[0]+=n[0]*depth;p[1]+=n[1]*depth;
 if(dot(n,seat.v)<0)seat.v=tangent(seat.v,n);
}
const volumes=[[0,2.05,17.5,8.1,.026,0],[-13.65,13.7,7,1.6,9,14*Math.PI/180]];
function placeSeat(p,held){
 const before=seat.pos;
 const oldFloor=seat.floor;
 seat.floor=0;
 const scale=seat.scale*Math.exp(-K*transportAngle(before,p));
 let r=placed.unit*scale*chairShape.radius,h=placed.unit*scale*chairShape.half;
 if($('desk').checked&&!(pull?.home&&pull.age<.39*pull.duration))for(const box of volumes)furnitureContact(p,r,h,box,held);
 if(!held&&seat.phase==='slide'&&seat.floor<oldFloor)seat.phase='air';
 r=seatUnit()*chairShape.radius*Math.exp(-K*transportAngle(before,p));
 const d=Math.sqrt(rr(p));
 if(d>R-r || (pillarVisible&&d<1+r)){
   const n=d?radial(p):rr(before)>0?radial(before):[1,0,0],outer=d>R-r;
   const dist=outer?R-r:1+r;
   if(!held){
     // First impact on the cylinder. Interpolate the transported radius
     // across the chord and solve the resulting quadratic at the contact.
     const s=outer?1:-1,base=outer?R:1;
     const r0=base-s*seatUnit()*chairShape.radius,dr=dist-r0;
     const dp=add(p,before,-1);
     const g=s*(r0*r0-rr(before)),end=s*(dist*dist-rr(p));
     const b=2*s*(r0*dr-before[0]*dp[0]-before[1]*dp[1]);
     const at=g<=1.e-10?0:entry(g,end,b,2*(end-g)-b);
     const hit=at<1?add(before,dp,at):p;
     const normal=rr(hit)>0?radial(hit):n;
     if(s*dot(normal,seat.v)>0)seat.v=tangent(seat.v,normal);
     if(outer)seat.v=rot(seat.v,transportAngle(hit,p));
   }
   p[0]=n[0]*dist;p[1]=n[1]*dist;
 }
 relocate(p);
 h=seatUnit()*chairShape.half;
 if(p[2]+h>H){p[2]=H-h;seat.v[2]=Math.min(seat.v[2],0);}
 if(p[2]<=h+seat.floor || (!held && seat.phase==='slide')){
   p[2]=h+seat.floor;seat.v[2]=0;
   if(!held)seat.phase='slide';
 }
}
function carrySeat(dt){
 trackGrip(dt);
 const target=eyeTarget();
 if(cast&&!pull){stroke(target);return;}
 if(pull){
   pull.age+=dt;
   const t=pull.age/pull.duration;
   // First draw the feet clear of the front edge; only then turn the back.
   const w=ease(pull.home?(t-.39)/.61:t),q=ease(pull.home?(t-.19)/.81:t);
   const src=pull.from,top=target.pos[2];
   const clear=pull.home?add(src,radial(placed.anchor),-.75*ease(t/.46)):src;
   const goal=target.pos;
   target.pos=linear(clear,goal,1-w,w);
   if(pillarVisible&&rr(clear)>0&&rr(goal)>0){
     const angle=wrap(Math.atan2(goal[1],goal[0])-Math.atan2(clear[1],clear[0]));
     if(pull.angle==null)pull.angle=angle;
     pull.angle+=wrap(angle-pull.angle);
     const a=rot(radial(clear),pull.angle*w);
     const r=(1-w)*Math.sqrt(rr(clear))+w*Math.sqrt(rr(goal));
     const blend=ease((Math.abs(pull.angle)-.63)/.69);
     target.pos=linear(target.pos,mul(a,r),1-blend,blend);
   }
   target.pos[2]=src[2]+(top-src[2])*q;
   if(!pull.home)target.pos[2]+=4*q*(1-q)*Math.min(1.6,.22*Math.hypot(...add(goal,src,-1)));
   target.yaw=pull.yaw+wrap(target.yaw-pull.yaw)*ease(pull.home?(t-.32)/.68:t);
   if(t>=1){seat.phase='held';pull=null;}
 }
 seat.yaw=target.yaw;placeSeat(target.pos,true);
}
// High-c demonstration in room seconds. Gravity is vertical, the angular
// Weyl force is absent. In flight the horizontal velocity is constant up to
// contact. Coulomb friction acts only on the supported part of the step.
function fallSeat(dt){
 if(seat.phase!=='air'&&seat.phase!=='slide')return;
 const p=seat.pos,v=seat.v;
 const grounded=seat.phase==='slide';
 let t=dt;
 if(grounded){
   const speed=Math.sqrt(rr(v)),decel=friction*gravity;
   const stop=speed/decel,tau=Math.min(stop,dt);
   t=speed?tau*(1-.5*tau/stop):0;
   const spinTime=Math.min(dt,Math.abs(seat.spin)/1.85);
   seat.yaw+=spinTime*(seat.spin-.925*spinTime*Math.sign(seat.spin));
   seat.spin=spinTime<dt?0:seat.spin-Math.sign(seat.spin)*1.85*dt;
   seat.v=speed&&dt<stop?mul(v,1-dt/stop):zero();
 }else{
   const h0=seatUnit()*chairShape.half;
   const gap=p[2]-(h0+seat.floor);
   const rate=-K*fieldRate(p,v);
   const vz=v[2]-h0*rate;
   const end=Math.sqrt(vz*vz+2*gravity*gap);
   const hit=vz>0?(vz+end)/gravity:gap>0?2*gap/(end-vz):0;
   t=Math.min(hit,dt);
   seat.yaw+=seat.spin*t;
   seat.v=add(v,axisZ,-gravity*t);
 }
 const next=add(p,v,t);
 if(!grounded)next[2]-=.5*gravity*t*t;
 placeSeat(next,false);
 if(!grounded&&t<dt&&next[2]<=seat.floor+seatUnit()*chairShape.half+1.e-5){
   seat.phase='slide';seat.pos[2]=seat.floor+seatUnit()*chairShape.half;seat.v[2]=0;
   fallSeat(dt-t);
 }else if(seat.phase==='slide'&&!rr(seat.v)&&!seat.spin)seat.phase='rest';
}
function fieldRate(x,v){return (x[0]*v[1]-x[1]*v[0])/Math.max(1,rr(x));}
function followSeat(dt){
 const diff=add(seat.pos,sim[0],-1);
 if(dot(diff,diff)<1e-12)return;
 const goal=unit(diff),front=sim[4],side=cross(front,goal);
 const a=Math.atan2(Math.hypot(...side),dot(front,goal));
 if(a<1e-10)return;
 const axis=dot(side,side)>1e-18?unit(side):sim[3];
 const theta=a*(-Math.expm1(-dt*14)),co=Math.cos(theta),si=Math.sin(theta);
 for(let j=2;j<5;j++){
   const v=sim[j];sim[j]=add(linear(v,cross(axis,v),co,si),axis,(1-co)*dot(v,axis));
 }
 // Keep the horizon level during a long, guided pan.
 if(rr(sim[4])>1e-12){
   const level=unit(cross(sim[4],axisZ));
   const roll=Math.atan2(dot(level,sim[3]),dot(level,sim[2]));
   turn(2,3,roll*(-Math.expm1(-dt*15)));
   orthogonal(sim);
 }
 dirty=true;
}
function ride(dt,u,turnDegrees){
 if(turnDegrees)tool.follow=false;
 const moving=()=>!!cast||isCarried()||seat.phase==='air'||seat.phase==='slide'||tool.follow;
 let left=dt;
 while(left>1e-13){
   const pending=cast&&!pull&&isCarried();
   const h=moving()?Math.min(left,1/120,pending?castTime-cast.time:Infinity):left;
   const start=sim[5][1];
   const elapsed=orbit?(stepOrbit(h),h):advanceCamera(h,u)??h;
   watch+=elapsed;
   if(turnDegrees)look(...mul(turnDegrees,Math.PI/180*elapsed/dt));
   const roomDt=sim[5][1]-start;
   if(cast&&!pull){
     cast.time+=elapsed;
     if(pending&&cast.time>=castTime-1.e-12)cast.time=castTime;
     updateGrip();
     if(cast.time>=castTime+.44)cast=null;
   }
   const held=isCarried();
   if(held)carrySeat(elapsed);
   else if(seat.phase==='air'||seat.phase==='slide'){
     for(let t=roomDt;t>1e-13&&(seat.phase==='air'||seat.phase==='slide');t-=1/240)fallSeat(Math.min(t,1/240));
   }
   if(tool.follow&&!held)followSeat(elapsed);
   const old=tool.lift;
   tool.lift=tool.on?Math.min(1,old+elapsed/.34):Math.max(0,old-elapsed/.28);
   tool.load+=(Number(held)-tool.load)*(-Math.expm1(-elapsed*12));
   if(!held)tool.kick=Math.max(0,tool.kick-elapsed/.29);
   if(old!==tool.lift||moving()||tool.kick)dirty=true;
   left-=elapsed;
   if(elapsed<h)break;
 }
}