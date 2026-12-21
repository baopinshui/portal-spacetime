// Direct scalar event equation for the circular worldtube.  f is the squared
// distance to its instantaneous rest disk, minus a^2.  It is C1 across the
// face/rim seam.  Analytic f', f'' locate extrema as well as sign crossings;
// grazing rays never advance by a succession of tiny distance-field steps.
vec3 eoValue(vec4 X,vec4 K,float l){
 PM P;vec4 e=pmLocate(1,X+l*K,P),k=pmInverse(P,K);vec3 q=e.yzw;
 float L=1.+dot(P.a,q),tp=k.x/L;
 vec3 v=k.yzw-cross(P.w,q)*tp;
 float tpp=-tp*dot(P.a,k.yzw+v)/L;
 vec3 acc=-(P.a*k.x+cross(P.w,k.yzw+v))*tp-cross(P.w,q)*tpp;
 float r=length(q.xy),dr=max(r-uParams.x,0.),n=r>uParams.x?dr/r:0.;
 vec3 grad=vec3(n*q.xy,q.z);
 float h=n*dot(v.xy,v.xy)+v.z*v.z;
 if(r>uParams.x){float vr=dot(q.xy,v.xy)/r;h+=(uParams.x/r)*vr*vr;}
 return vec3(dr*dr+q.z*q.z-uParams.y*uParams.y,2.*dot(grad,v),2.*(h+dot(grad,acc)));
}
float eoHit(vec4 X,vec4 K,float cutoff){
 if(pmHitMouth==1)pmHitMouth=-1;
 float lo,hi;if(!pmMouthTube(1,X,K,cutoff,lo,hi))return FAR;
 float speed=length(K.yzw),beta=uElasticOrbit.z/uElasticOrbit.x;
 float rate=abs(uElasticOrbit.w*uInvC/uElasticOrbit.x);
 // The exact Fermi-angle equation gives |theta'| <= this bound everywhere
 // in the clipped outer cylinder. This works for null, timelike and spacelike K.
 float radius=uElasticGeometry.x+uParams.x+uElasticOrbit.x*uParams.y;
 float angular=rate*(abs(K.x)+beta*speed)/max(.1,1.-rate*beta*radius);
 if(speed==0.){if(angular==0.)return FAR;hi=min(hi,lo+2.*PI/(rate*abs(K.x)));}
 float subdivisions=ceil((hi-lo)*angular/.20);
 // Extremely time-directed queries can span many turns. Preserve the general
 // solver outside this bounded specialization instead of silently dropping roots.
 if(subdivisions>128.||!finite1(subdivisions))return pmGeneralHit(X.yzw,K.yzw,X.x,K.x,1,cutoff);
 int pieces=max(1,int(subdivisions));
 // One equation-evaluation call site. FXC inlines GLSL functions: separate
 // endpoint / extremum / root helpers otherwise clone the Fermi solver many
 // times. A small flat state machine also keeps their registers shared.
 float width=(hi-lo)/float(pieces),a=lo,b=lo,c=lo,x=lo;
 float lower=lo,upper=hi,hit=FAR,error=FAR;
 vec3 A=vec3(0.),B=A,C=A;int state=0,part=0,iteration=0;
 bool minimum=true,found=false;
 int work=2+pieces*(uProperLimits.w+3)+uProperLimits.w;
 for(int evaluation=0;evaluation<work;evaluation++){
  vec3 V=eoValue(X,K,x);
  if(state==0){A=V;b=min(hi,lo+width);x=b;state=1;continue;}
  if(state==1){
   B=V;c=b;C=B;
   if(A.y*B.y<0.){
    minimum=A.y<0.;lower=a;upper=b;iteration=0;
    x=mix(a,b,abs(A.y)/(abs(A.y)+abs(B.y)));state=2;continue;
   }
  }else if(state==2){
   c=x;C=V;iteration++;
   if(abs(V.y)>=2.e-7&&iteration<uProperLimits.w){
    if((V.y<0.)==minimum)lower=x;else upper=x;
    float next=x-V.y/V.z;if(!(next>lower&&next<upper))next=.5*(lower+upper);
    if(abs(next-x)>=2.e-7*max(1.,abs(x))){x=next;continue;}
   }
  }else{
   float residual=abs(V.x);if(residual<error){hit=x;error=residual;}
   iteration++;
   if(residual<1.e-7||iteration>=uProperLimits.w){found=true;break;}
   if(V.x>0.)lower=x;else upper=x;
   float next=x-V.x/V.y;if(!(next>lower&&next<upper))next=.5*(lower+upper);
   if(abs(next-x)<1.e-7*max(1.,abs(x))){found=true;break;}
   x=next;continue;
  }
  if(A.x>0.&&C.x<=0.){lower=a;upper=c;x=mix(a,c,A.x/(A.x-C.x));state=3;iteration=0;continue;}
  if(C.x>0.&&B.x<=0.){lower=c;upper=b;x=mix(c,b,C.x/(C.x-B.x));state=3;iteration=0;continue;}
  part++;if(part>=pieces)break;
  a=b;A=B;b=part==pieces-1?hi:lo+float(part+1)*width;x=b;state=1;
 }
 if(!found||hit>=cutoff)return FAR;
 pmHitEvent=pmLocate(1,X+hit*K,pmHitFrame);pmHitK=pmInverse(pmHitFrame,K);
 // Put the cached handoff on the exact geometric boundary. This removes the
 // last floating-point residual without changing the scalar root or its branch.
 vec3 q=pmHitEvent.yzw;float rho=length(q.xy),dr=max(0.,rho-uParams.x),d=length(vec2(dr,q.z));
 if(d>0.){q.xy*=rho>0.?(min(rho,uParams.x)+dr*uParams.y/d)/rho:1.;q.z*=uParams.y/d;}
 pmHitEvent.yzw=q;pmHitMouth=1;return hit;
}
