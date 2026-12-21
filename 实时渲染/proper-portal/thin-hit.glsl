// Positive root of a supporting-plane lower bound d+b*l-M*l*l/2.
// In particular, an OUTGOING grazing ray has a finite free-flight interval;
// taking abs(distance)/speed here would stick to the surface indefinitely.
float pmSeparatedSpan(float d,float b,float M,float limit){
 if(d<0.)return 0.;
 if(M<=0.)return b<0.?min(limit,d/(-b)):limit;
 float root=sqrt(b*b+2.*M*d);
 float span=b>0.?(root+b)/M:(root-b>0.?2.*d/(root-b):0.);
 return min(limit,span);
}

// Bounds on the cubic control curves, computed once on the CPU from their
// Bezier control hulls: |a|, |omega|, |da/dtau|, |domega/dtau|.
uniform vec4 uProperControlBounds[16];
float pmSupportSpan(int m,PM P,vec3 q,vec4 K,vec4 localK,float d,float slope,float limit){
 vec4 bound=uProperControlBounds[m];
 if(uProperConstant[m]!=0)bound=vec4(length(P.a),length(P.w),0.,0.);
 float A=bound.x,W=bound.y,Ad=bound.z,Wd=bound.w;
 // The frozen tangent support plane belongs to the convex rounded disk.
 // Its second derivative is bounded by |q''|; no distance-field curvature
 // estimate, finite differences, or reject-and-retry integration is needed.

 if(d<0.)return 0.;
 float margin=.25*(uParams.x+uParams.y),Q=length(q)+margin,L=1.-A*Q;
 if(L<=.05)return 0.;
 vec4 k=pmInverse(P,K);float E=length(k),Emax=1.125*E;
 float V=Emax*(1.+W*Q/L),tauSpeed=Emax/L;
 // dE/dlambda <= A E^2/L. These limits keep both E and |q| inside
 // the domain used for the bound throughout the proposed interval.
 limit=min(limit,margin/max(V,1.e-20));
 if(A>0.)limit=min(limit,.1*L/max(A*E,1.e-20));
 float tauSecond=tauSpeed*(2.*A*V+(A*W+Ad)*Q*tauSpeed)/L;
 float M=(A*(1.+A*Q)+(W*W+Wd)*Q)*tauSpeed*tauSpeed
         +2.*W*V*tauSpeed+W*Q*tauSecond;
 return .95*pmSeparatedSpan(d,slope,1.02*M,limit);
}

float pmSupportStep(int m,PM P,vec4 event,vec4 K,vec4 localK,float limit){return pmSupportSpan(m,P,event.yzw,K,localK,diskF(event.yzw),dot(diskN(event.yzw),localK.yzw),limit);}

// Uniform spin about an inertial centre: a certified plane-separation step.
// y'' = -2 omega x v_rest k0 + omega x (omega x y) k0^2.
// Within delta <= limit, |y| <= |y0|+|v_rest| limit bounds |z''|.
// Solve d+slope*delta-M*delta^2/2=0 without subtractive cancellation.
float ptPlaneStep(PM P,vec4 event,vec4 K,vec4 localK,float limit){
 float d=abs(event.w)-uParams.y;if(d<0.)return 0.;
 vec4 rest=pmInverse(P,K);float speed=length(rest.yzw),w=length(P.w),kt=abs(rest.x),M=2.*w*speed*kt+w*w*(length(event.yzw)+speed*limit)*kt*kt,slope=sign(event.w)*localK.w;
 float safe;
 if(M==0.)safe=slope<0.?d/(-slope):(d>0.||slope>0.?limit:0.);
 else{float root=sqrt(slope*slope+2.*M*d);safe=slope>0.?(root+slope)/M:(root-slope>0.?2.*d/(root-slope):0.);}
 return .8*min(limit,safe);
}
