// Right-handed local coordinates of the green mat, z perpendicular to the desk.
(function(root){
 const {sin,cos,PI,sqrt,hypot,atan2}=Math;
 const dot=(a,b)=>a.reduce((s,z,i)=>s+z*b[i],0);
 const mul=(x,k)=>x.map(v=>v*k);
 const add=(x,y,k=1)=>x.map((v,i)=>v+y[i]*k);
 const unit=x=>mul(x,1/hypot(...x));
 const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
 const lerp=(a,b,t)=>a+(b-a)*t;
 const ramp=(k,a,b)=>{let t=Math.min(1,Math.max(0,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t))};
 const Z=[0,0,1];
 const W=1288/138,H=936/138,R=sqrt(W*H/(4*PI)),L=R*.40;
 const tilt=1.35,yaw=.265;
 const right=y=>[cos(y),sin(y),0],front=(b,y)=>[sin(y)*sin(b),-cos(y)*sin(b),cos(b)];
 const F=front(tilt,yaw),X=right(yaw),U=cross(F,X);
 const A=add(mul(F,1/sqrt(3)),U,sqrt(2/3));
 const B=add(add(mul(F,1/sqrt(3)),U,-1/sqrt(6)),X,-1/sqrt(2));
 const C=add(B,X,sqrt(2)),corners=[A,B,C,A],V0=mul(X,-1);
 const spin=(x,axis,a)=>add(add(mul(x,cos(a)),cross(axis,x),sin(a)),axis,(1-cos(a))*dot(x,axis));
 // Weyl one-form A = b F.(n x dn), with n the unit sphere position.
 // For each oriented quarter-circle, F.(n x n') = 1/sqrt(3).
 // With Dg=2 A g, d log L=A and the extra rotation relative to LC
 // is -A(J dn) = b F.dn. Both integrals have closed forms.
 const strength=Math.log(1.5)*sqrt(3)/(1.5*PI);
 function transport(q,weyl=false){
   let p=A,v=V0;
   for(let i=0;i<3&&q>i;i++){
     const n=unit(cross(corners[i],corners[i+1]));
     const angle=.5*PI*Math.min(q-i,1);
     p=spin(corners[i],n,angle);
     v=spin(v,n,angle);
   }
   const coeff=weyl?strength:0;
   const gain=Math.exp(coeff*q*PI/(2*sqrt(3)));
   v=spin(v,p,coeff*dot(F,add(p,A,-1)));
   return {p,v,gain};
 }
 // Blend a near-constant traversal with short zero-velocity corners.
 function step(t){
   if(t<=0)return 0;if(t>=1)return 1;
   const f=.26;
   const partial=x=>f*x*x*x*(1-.5*x)/(1-f);
   return t<f?partial(t/f):t>1-f?1-partial((1-t)/f):(t-.5*f)/(1-f);
 }
 function model(k){
   const m=ramp(k,0,64),s=ramp(k,5,64),b=tilt*s;
   const orbit=ramp(k,0,68),y=yaw*orbit,xdir=right(y),f=front(b,y),u=cross(f,xdir);
   const az=s*lerp(W/(2*R),PI,s),alt=s*lerp(H/(2*R),PI/2,s);
   const t=Math.min(alt,atan2(sin(b),-cos(b)*cos(az)));
   // The minimum height on the patch occurs at one of the two seams.
   const low=s?R/s*(cos(b)*(1-cos(az)*cos(t))+sin(b)*sin(t)):0;
   const pole=add([.65,1,.055+low+.92*m],f,-R*s);
   pole[2]=.055+low+.92*m;
   const O=add(pole,f,-R);
   const weyl=k>=344, times=weyl?[405,458,511,564]:[83,126,169,212];
   const q=times.slice(0,3).reduce((n,t,i)=>n+step((k-t)/(times[i+1]-t)),0);
   const {p,v,gain}=transport(q,weyl),P=add(O,p,R),w=cross(p,v);
   const first=ramp(k,167,230)*(1-ramp(k,286,352)),second=ramp(k,511,586);
   const near=first+second;
   const start=front(tilt*orbit+.29*sin(PI*orbit),y+.16*sin(PI*orbit));
   const follow=ramp(k,times[0]-13,times[0]+27)*(1-ramp(k,times[2],times[3]));
   const view=unit(add(mul(unit(add(start,p,.215*follow)),1-near),A,near));
   const mid=add(pole,f,-R*s);
   const dist=540/Math.tan(PI/9)/138;
   const showcase=ramp(k,287,349)*(1-ramp(k,377,432));
   const distance=lerp(dist,10.65,orbit)+2.45*sin(PI*orbit)-2.65*near-1.82*showcase;
   const eye=add(mid,view,distance);
   const cameraUp=unit(cross(view,xdir));
   const vis=1-ramp(k,290,313)+ramp(k,385,406);
   const ink=weyl?ramp(k,376,402):ramp(k,49,78);
   const plane=ramp(k,57,78);
   const guide=weyl?ramp(k,539,575):ramp(k,198,223);
   const arrow=ramp(k,61,78),echo=ramp(q,.14,.42);
   return {k,s,m,b,f,u,xdir,pole,O,q,p,v,w,P,R,L,A,B,C,V0,eye,mid,cameraUp,F,U,
     slide:.087*orbit,ink,plane,guide,arrow,echo,vis,gain,near,weyl,
     change:ramp(k,319,345),field:ramp(k,310,351),fieldAlpha:1-ramp(k,378,401)};
 }
 root.Octant={model,transport,spin,W,H,R,L,V0,A,B,C,X,F,U,unit,cross,add,mul,dot,ramp,strength};
})(globalThis);