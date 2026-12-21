#version 300 es
precision highp float;
uniform float uInvC,uEpochSeconds;
precision highp int;
out vec4 outColor;
uniform vec2 uResolution;
uniform vec2 uViewOrigin;
uniform vec3 uParams; // R,a,h ; c=1, x^0=ct
uniform vec3 uCenters[16];
uniform mat3 uBases[16];
uniform int uMouthCount,uCamPair;
int rayPair;
uniform vec2 uGluing[8];
 // local-to-world, columns ex,ey,ez
uniform mat3 uCamRest; // tetrad axes after inverse canonical boost, for stable high-gamma projection
uniform int uCamChart,uBudget,uDebug,uRootSteps;
uniform vec3 uCamQ;
uniform vec3 uCamDev; // k0, initial phi, signed side when chart 12-15
uniform vec4 uCamU,uCamRight,uCamUp,uCamForward; // time first; STATIC orthonormal components
uniform float uTanHalfFov,uStep,uGround,uSceneScale,uTint,uExposure,uFogDistance;
uniform bool uDoppler,uColorShift;
uniform vec2 uBrightnessRange;
const float PI=3.14159265358979323846;
const float HALFPI=1.57079632679489661923;
const float FAR=1.e19;
bool finite1(float x){return !(isnan(x)||isinf(x));}
bool finite3(vec3 x){return !(any(isnan(x))||any(isinf(x)));}
float safeLength(vec3 v){return sqrt(max(dot(v,v),1.e-30));}
vec3 unit(vec3 v){return v/safeLength(v);}
float epsGeo(){return 2.e-6*min(uParams.x,min(uParams.y,uParams.z));}
vec3 center(int m){return uCenters[m];}
mat3 basis(int m){return uBases[m];}

// Exact inertial charts. Time is the FIRST component of every four-vector.
uniform vec3 uVelocities[16];
uniform float uClocks[16],uCamTime;
uniform float uRayMix,uRadiometry;
vec3 mouthVelocity(int m){return uVelocities[m];}
float mouthClock(int m){return uClocks[m];}
vec4 boost4(vec4 X,vec3 velocity){
  float g=inversesqrt(1.-dot(velocity,velocity)),d=dot(velocity,X.yzw);
  return vec4(g*(X.x+d),X.yzw+(g*g/(g+1.)*d+g*X.x)*velocity);
}
vec4 mouthLocalFour(int m,vec4 K){
  vec4 k=boost4(K,-mouthVelocity(m));
  return vec4(k.x,transpose(basis(m))*k.yzw);
}
vec4 mouthWorldFour(int m,vec4 K){return boost4(vec4(K.x,basis(m)*K.yzw),mouthVelocity(m));}
vec4 mouthLocalEvent(int m,vec4 X){
  vec4 x=mouthLocalFour(m,vec4(X.x,X.yzw-center(m)));
  x.x+=mouthClock(m);return x;
}


vec4 glueFour(int m,vec4 V,bool inverseMap){
  if(m%2==0)return V;
  vec2 g=uGluing[m/2];float c=cos(g.x),s=sin(g.x),e=g.y;vec2 xy=V.yz;
  V.yz=inverseMap?vec2(e*(c*xy.x+s*xy.y),-s*xy.x+c*xy.y):vec2(c*e*xy.x-s*xy.y,s*e*xy.x+c*xy.y);
  return V;
}
// Proper-clock trajectories. Cycles translate events, never reset their clock.
uniform highp sampler2D uProperTable;
uniform vec4 uProperRanges[16],uProperLower[16],uProperUpper[16],uProperCycle[16],uProperMeta[16];
uniform int uProperPairs[8],uProperStages,uProperPasses;
uniform int uProperSteady[16],uProperConstant[16];
uniform ivec4 uProperLimits;
float pmDot(vec4 a,vec4 b){return dot(a,b)-2.*a.x*b.x;}
uniform float uClockDrift[16];
struct PM{vec4 z;mat4 F;vec3 a,w;};
struct PC{vec3 a,w,ad,wd;};
vec4 pmTex(int row,int col){return texelFetch(uProperTable,ivec2(col,row),0);}
bool pmConstantSpan(int m,float t,out float begin,out float end){
 vec4 r=uProperRanges[m];float period=(r.y-1.)*r.w,cycle=uProperMeta[m].x>.5?floor((t-r.z)/period):0.,u=(t-r.z-cycle*period)/r.w;
 if(u<0.||u>r.y-1.)return false;
 int row=int(r.x)+min(int(floor(u)),int(r.y)-2);vec4 a=pmTex(row,16),w=pmTex(row,17);
 if((u-a.w)*abs(w.w)>1.){row++;a=pmTex(row,16);w=pmTex(row,17);}
 if(w.w>=0.)return false;
 begin=r.z+cycle*period+a.w*r.w;end=begin-r.w/w.w;return true;
}
vec4 pmHerm(vec4 a,vec4 b,vec4 da,vec4 db,float h,float x){float xx=x*x,xxx=xx*x;return (2.*xxx-3.*xx+1.)*a+(xxx-2.*xx+x)*h*da+(-2.*xxx+3.*xx)*b+(xxx-xx)*h*db;}

float pmPhase(int m,float t,out float cycle){vec4 r=uProperRanges[m];cycle=uProperMeta[m].x>.5?floor((t-r.z)/((r.y-1.)*r.w)):0.;return t-cycle*(r.y-1.)*r.w;}

vec3 pmRotate(vec3 v,vec3 axis,float angle){float c=cos(angle),s=sin(angle),inv=inversesqrt(c*c+s*s);c*=inv;s*=inv;return c*v+s*cross(axis,v)+(1.-c)*dot(axis,v)*axis;}
PM pmAt(int m,float t){PM P;vec4 info=uProperRanges[m];P.a=vec3(0.);P.w=vec3(0.);
 if(info.y<2.){P.F=mat4(mouthWorldFour(m,vec4(1.,0.,0.,0.)),mouthWorldFour(m,vec4(0.,1.,0.,0.)),mouthWorldFour(m,vec4(0.,0.,1.,0.)),mouthWorldFour(m,vec4(0.,0.,0.,1.)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*P.F[0];return P;}
 if(uProperSteady[m]!=0){int first=int(info.x);P.w=pmTex(first,10).xyz;vec3 axis=normalize(P.w);float angle=mod(length(P.w)*(t-info.z),2.*PI);mat4 F=mat4(pmTex(first,1),pmTex(first,2),pmTex(first,3),pmTex(first,4));P.F=mat4(F[0],F*vec4(0.,pmRotate(vec3(1.,0.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,1.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,0.,1.),axis,angle)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*F[0];return P;}
 float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;int n=int(info.y),first=int(info.x),j=clamp(int(floor(u)),0,n-2),row=first+j;float x=clamp(u-float(j),0.,1.);
 if(uProperMeta[m].z>.5){vec3 axis=pmTex(first,14).xyz;vec4 angular=pmHerm(pmTex(row,13),pmTex(row+1,13),vec4(dot(pmTex(row,10).xyz,axis),0.,0.,0.),vec4(dot(pmTex(row+1,10).xyz,axis),0.,0.,0.),info.w,x);float angle=mod(uProperSteady[m]!=0?dot(pmTex(first,10).xyz,axis)*(t-info.z):angular.x+cycle*uProperMeta[m].w,2.*PI);mat4 F=mat4(pmTex(first,1),pmTex(first,2),pmTex(first,3),pmTex(first,4));P.F=mat4(F[0],F*vec4(0.,pmRotate(vec3(1.,0.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,1.,0.),axis,angle)),F*vec4(0.,pmRotate(vec3(0.,0.,1.),axis,angle)));P.z=vec4(0.,center(m))+(t-mouthClock(m))*F[0];if(u>=0.&&u<=float(n-1))P.w=pmHerm(pmTex(row,10),pmTex(row+1,10),pmTex(row,12),pmTex(row+1,12),info.w,x).xyz;return P;}
 if(uProperMeta[m].x<.5&&(u<=0.||u>=float(n-1))){row=first+(u<=0.?0:n-1);P.F=mat4(pmTex(row,1),pmTex(row,2),pmTex(row,3),pmTex(row,4));P.z=(pmTex(row,0)+(t-info.z-float(row-first)*info.w)*pmTex(row,15)+vec4(t,0.,0.,0.));return P;}
 P.z=(pmHerm(pmTex(row,0),pmTex(row+1,0),pmTex(row,15),pmTex(row+1,15),info.w,x)+vec4(t,0.,0.,0.))+cycle*vec4(uClockDrift[m],uProperCycle[m].yzw);
 P.F[0]=pmHerm(pmTex(row,1),pmTex(row+1,1),pmTex(row,5),pmTex(row+1,5),info.w,x);
 P.F[1]=pmHerm(pmTex(row,2),pmTex(row+1,2),pmTex(row,6),pmTex(row+1,6),info.w,x);
 P.F[2]=pmHerm(pmTex(row,3),pmTex(row+1,3),pmTex(row,7),pmTex(row+1,7),info.w,x);
 P.F[3]=pmHerm(pmTex(row,4),pmTex(row+1,4),pmTex(row,8),pmTex(row+1,8),info.w,x);
 P.F[0]/=sqrt(max(-pmDot(P.F[0],P.F[0]),1.e-20));
 vec4 e=P.F[1]+pmDot(P.F[1],P.F[0])*P.F[0];P.F[1]=e/sqrt(max(pmDot(e,e),1.e-20));
 e=P.F[2]+pmDot(P.F[2],P.F[0])*P.F[0];e-=pmDot(e,P.F[1])*P.F[1];P.F[2]=e/sqrt(max(pmDot(e,e),1.e-20));
 e=P.F[3]+pmDot(P.F[3],P.F[0])*P.F[0];e-=pmDot(e,P.F[1])*P.F[1];e-=pmDot(e,P.F[2])*P.F[2];P.F[3]=e/sqrt(max(pmDot(e,e),1.e-20));
 P.a=pmHerm(pmTex(row,9),pmTex(row+1,9),pmTex(row,11),pmTex(row+1,11),info.w,x).xyz;P.w=pmHerm(pmTex(row,10),pmTex(row+1,10),pmTex(row,12),pmTex(row+1,12),info.w,x).xyz;return P;
}
vec4 pmInverse(PM P,vec4 k){return vec4(-pmDot(P.F[0],k),pmDot(P.F[1],k),pmDot(P.F[2],k),pmDot(P.F[3],k));}
// Fermi-time Newton only needs z, U and dU/dtau. Interpolate the full
// spatial tetrad once after convergence (also for arbitrary accelerated motion).
vec4 pmCurve(int m,float t,out vec4 U,out vec4 A){vec4 info=uProperRanges[m];float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;int n=int(info.y),j=clamp(int(floor(u)),0,n-2),row=int(info.x)+j;float x=clamp(u-float(j),0.,1.);if(uProperMeta[m].x<.5&&(u<=0.||u>=float(n-1))){row=int(info.x)+(u<=0.?0:n-1);U=pmTex(row,1);A=vec4(0.);return (pmTex(row,0)+(t-info.z-float(row-int(info.x))*info.w)*pmTex(row,15)+vec4(t,0.,0.,0.));}vec4 p=pmTex(row,1),q=pmTex(row+1,1),a=pmTex(row,5),b=pmTex(row+1,5);U=pmHerm(p,q,a,b,info.w,x);A=(6.*x*x-6.*x)*(p-q)/info.w+(3.*x*x-4.*x+1.)*a+(3.*x*x-2.*x)*b;return (pmHerm(pmTex(row,0),pmTex(row+1,0),pmTex(row,15),pmTex(row+1,15),info.w,x)+vec4(t,0.,0.,0.))+cycle*vec4(uClockDrift[m],uProperCycle[m].yzw);}
vec4 pmLocateSeed(int m,vec4 X,out PM P,float seed,bool near){vec4 info=uProperRanges[m];float t=near?seed:mouthLocalEvent(m,X).x;
 if(info.y>=2.&&uProperMeta[m].y<.5){
  if(!near){if(uProperMeta[m].x>.5)t=(X.x-pmTex(int(info.x),0).x+info.z*uClockDrift[m]/((info.y-1.)*info.w))/(1.+uClockDrift[m]/((info.y-1.)*info.w));
  for(int j=0;j<uProperLimits.x;j++){vec4 U,A,z=pmCurve(m,t,U,A);float dt=(z.x-X.x)/U.x;t-=dt;if(abs(dt)<2.e-5)break;}}
  for(int j=0;j<uProperLimits.x;j++){vec4 U,A,z=pmCurve(m,t,U,A),d=X-z;float residual=pmDot(U,d);if(abs(residual)<2.e-5)break;t-=clamp(residual/max(1.+pmDot(A,d),.1),-20.,20.);}
 }
 P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);
}
vec4 pmLocate(int m,vec4 X,out PM P){return pmLocateSeed(m,X,P,0.,false);}




vec4 pmCoordinateK(PM P,vec3 y,vec4 K){vec4 k=pmInverse(P,K);k.x/=1.+dot(P.a,y);k.yzw-=cross(P.w,y)*k.x;return k;}



PM pmHitFrame;vec4 pmHitEvent,pmHitK;int pmHitMouth=-1;






// Convex cut-out: distance from a closed planar disk, minus B=a.
// Only the OUTER half-torus belongs to the cut-out. A full torus SDF would be wrong.
float diskF(vec3 x){
  float dr=max(length(x.xy)-uParams.x,0.);
  return length(vec2(dr,x.z))-(uParams.y);
}
vec3 diskN(vec3 x){
  float rho=length(x.xy),dr=max(rho-uParams.x,0.);
  return unit(vec3(x.xy*(dr/max(rho,1.e-20)),x.z));
}
bool boxInterval(vec3 p,vec3 v,vec3 bounds,out float lo,out float hi){
  lo=0.;hi=FAR;
  for(int j=0;j<3;j++){
    if(abs(v[j])<1.e-10){if(abs(p[j])>bounds[j])return false;}
    else{float a=(-bounds[j]-p[j])/v[j],b=(bounds[j]-p[j])/v[j];
      lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  }
  return hi>=lo && hi>epsGeo();
}
// Fixed-cost algebraic intersection with an inertially moving rounded disk.
// Both the event and tangent are transformed; the returned parameter is the
// original caller's affine parameter, including when rayDT is zero.
float mouthUnresolvedDistance=FAR; // reset before testing both mouths in each external segment
float mouthCbrt(float x){return sign(x)*pow(abs(x),1./3.);}
int mouthQuadratic(float b,float c,out vec2 roots){
  roots=vec2(FAR);float D=b*b-4.*c;
  float tol=1.5e-6*(b*b+abs(4.*c)+1.e-25);
  if(D < -tol)return 0;
  float sd=sqrt(max(D,0.)),q=-.5*(b+(b>=0.?sd:-sd));
  if(q==0.){roots=vec2(-.5*b);return 1;}
  roots=vec2(q,c/q);return 2;
}
float mouthCubicLargest(float a,float b,float c){
  float p=b-a*a/3.,q=(2.*a*a*a)/27.-a*b/3.+c;
  float Q=.25*q*q,P=p*p*p/27.,D=Q+P;
  float tol=1.5e-6*(abs(Q)+abs(P)+1.e-25);
  if(p<0. && D<=tol){
    float rad=sqrt(-p/3.);
    float ang=acos(clamp(-.5*q/(rad*rad*rad),-1.,1.))/3.;
    return 2.*rad*cos(ang)-a/3.;
  }
  float sd=sqrt(max(D,0.)),halfQ=-.5*q;
  float u=mouthCbrt(halfQ+(halfQ>=0.?sd:-sd));
  float v=abs(u)>1.e-18?-p/(3.*u):0.;
  return u+v-a/3.;
}
// Double-single arithmetic is used only for quartic coefficients and its
// factorization. It resolves thin-rim root pairs without search iterations.










// Analytic affine intersection with the convex rounded disk.
vec4 pmQuartic(float a,float b,float c,float e){
 float a2=a*a,p=b-.375*a2,q=c-.5*a*b+.125*a2*a;
 float r=e-.25*a*c+.0625*a2*b-.01171875*a2*a2,shift=.25*a;
 vec4 result=vec4(FAR);vec2 roots;
 if(abs(q)<1.e-12){if(mouthQuadratic(p,r,roots)>0){if(roots.x>=0.)result.xy=vec2(sqrt(roots.x),-sqrt(roots.x))-shift;if(roots.y>=0.)result.zw=vec2(sqrt(roots.y),-sqrt(roots.y))-shift;}return result;}
 float y=mouthCubicLargest(2.*p,p*p-4.*r,-q*q);
 float m,ratio;
 if(r<0.){
  // Two real roots: the resolvent's real root can be O(q^2), while
  // Cardano subtracts O(1) terms. Do not divide q by that damaged sqrt(y).
  // y*((p+y)^2-4r)=q^2 gives the same Ferrari factors without cancellation.
  // Here -4r>0, so the denominator is a sum of nonnegative quantities.
  ratio=sign(q)*sqrt((p+max(y,0.))*(p+max(y,0.))-4.*r);
  m=q/ratio;y=m*m;
 }else{
  if(!(y>0.))return result;
  m=sqrt(y);ratio=q/m;
 }
 if(mouthQuadratic(m,.5*(p+y-ratio),roots)>0)result.xy=roots-shift;
 if(mouthQuadratic(-m,.5*(p+y+ratio),roots)>0)result.zw=roots-shift;
 return result;
}

float mouthHitLocal(vec3 p,vec3 v,float cutoff){
  float speed=length(v);if(!(speed>1.e-16)||!finite1(speed))return FAR;
  vec3 d=v/speed;float B=uParams.y,R=uParams.x,S=R+B,lo,hi;
  if(!boxInterval(p,d,vec3(S,S,B),lo,hi))return FAR;
  hi=min(hi,cutoff*speed);if(hi<lo)return FAR;
  float radialSpeed2=dot(d.xy,d.xy);
  if(radialSpeed2>1.e-20){
    float radialSpeed=sqrt(radialSpeed2),cross2=p.x*d.y-p.y*d.x;
    float miss=abs(cross2)/radialSpeed,disc=radialSpeed2*(S-miss)*(S+miss);
    if(disc<0.)return FAR;
    float along=dot(p.xy,d.xy),sd=sqrt(max(disc,0.));
    lo=max(lo,(-along-sd)/radialSpeed2);hi=min(hi,(-along+sd)/radialSpeed2);
    if(hi<lo)return FAR;
  }
  float ep=max(epsGeo(),2.e-7*S),f0=diskF(p);
  if(f0<ep&&dot(diskN(p),d)>=-1.e-7)return FAR;
  // The two planar faces have exact intersections and are checked first.
  if(abs(d.z)>1.e-20){
    float planeT=((d.z<0.?B:-B)-p.z)/d.z;
    vec3 hit=p+planeT*d;
    if(planeT>=-ep&&planeT<=hi&&dot(hit.xy,hit.xy)<=R*R)
      return max(planeT,0.)/speed;
  }
  // Anchor in the already clipped slab before the closest-approach shift.
  // This avoids forming quartic coefficients from a distant world origin.
  vec3 pLo=p+lo*d;
  float shift=-dot(pLo,d),origin=lo+shift;
  vec3 closest=pLo+shift*d;
  if(dot(closest,closest)>S*S*(1.+1.e-6))return FAR;
  if(diskF(pLo)<=ep&&dot(diskN(pLo),d)<0.)return lo/speed;
  // Exact axial and horizontal cases avoid thin-torus cancellation entirely.
  if(d.z==0.){
    float r2=B*B-p.z*p.z;if(r2<0.)return FAR;
    float radius=R+sqrt(max(r2,0.));
    float along=dot(p.xy,d.xy),perp=p.x*d.y-p.y*d.x;
    float D=(radius-abs(perp))*(radius+abs(perp));if(D<0.)return FAR;
    float hit=-along-sqrt(max(D,0.));
    return hit>=-ep&&hit<=hi?max(hit,0.)/speed:FAR;
  }
  if(dot(d.xy,d.xy)==0.){
    float dr=max(length(p.xy)-R,0.),z2=(B-dr)*(B+dr);if(z2<0.)return FAR;
    float hit=((d.z<0.?1.:-1.)*sqrt(max(z2,0.))-p.z)/d.z;
    return hit>=-ep&&hit<=hi?max(hit,0.)/speed:FAR;
  }
  // Closest-approach origin and unit-sized coefficients keep the compact
  // factorization well conditioned. Factor the constant geometrically rather
  // than subtracting two fourth powers (the thin-rim cancellation).
  vec3 z=closest/S;float rr=R/S,aa=B/S,vv=dot(d,d),zd=dot(z,d);
  float A=dot(z,z)+rr*rr-aa*aa,rho=length(z.xy);
  float qa=4.*zd/vv,qb=(2.*A*vv+4.*zd*zd-4.*rr*rr*dot(d.xy,d.xy))/(vv*vv);
  float qc=(4.*zd*A-8.*rr*rr*dot(z.xy,d.xy))/(vv*vv);
  float qe=(((rho-rr)*(rho-rr)+z.z*z.z-aa*aa)*((rho+rr)*(rho+rr)+z.z*z.z-aa*aa))/(vv*vv);
  vec4 roots=pmQuartic(qa,qb,qc,qe);
  float best=FAR,span=max(hi-lo,ep);
  // An algebraic osculating cross-section supplies two additional seeds at
  // the exact enclosing-cylinder entry. This resolves nearly coincident
  // thin-rim roots when single-precision Ferrari radicals coalesce.
  float seedR=length(pLo.xy),seedDr=seedR-R;
  float seedRp=dot(pLo.xy,d.xy)/max(seedR,1.e-30);
  float seedRpp=(radialSpeed2-seedRp*seedRp)/max(seedR,1.e-30);
  float seedA=seedRp*seedRp+seedDr*seedRpp+d.z*d.z;
  float seedB=2.*(seedDr*seedRp+pLo.z*d.z);
  float seedOrigin=seedA>1.e-20?clamp(-.5*seedB/seedA,0.,span):0.;
  vec3 seedPoint=pLo+seedOrigin*d;
  seedR=length(seedPoint.xy);seedDr=seedR-R;
  seedRp=dot(seedPoint.xy,d.xy)/max(seedR,1.e-30);
  seedRpp=(radialSpeed2-seedRp*seedRp)/max(seedR,1.e-30);
  seedA=seedRp*seedRp+seedDr*seedRpp+d.z*d.z;
  seedB=2.*(seedDr*seedRp+seedPoint.z*d.z);
  float seedC=seedDr*seedDr+seedPoint.z*seedPoint.z-B*B;vec2 seed=vec2(FAR);
  if(seedA>1.e-20)mouthQuadratic(seedB/seedA,seedC/seedA,seed);
  float minimumOffset=seedA>1.e-20?clamp(seedOrigin-.5*seedB/seedA,0.,span):seedOrigin;
  // Refine the convex minimum, not the nearly double intersection root.
  // Its supporting line certifies a miss over the entire clipped interval.
  for(int j=0;j<2;j++){
    vec3 q=pLo+minimumOffset*d;float r=length(q.xy),dr=max(r-R,0.);
    float rp=dot(q.xy,d.xy)/max(r,1.e-30),rpp=(radialSpeed2-rp*rp)/max(r,1.e-30);
    float curvature=(r>R?rp*rp+dr*rpp:0.)+d.z*d.z;
    if(curvature>1.e-20)minimumOffset=clamp(minimumOffset-(dr*rp+q.z*d.z)/curvature,0.,span);
  }
  vec3 minimumPoint=pLo+minimumOffset*d;
  float minimumDr=max(length(minimumPoint.xy)-R,0.);
  float minimumF=minimumDr*minimumDr+minimumPoint.z*minimumPoint.z-B*B;
  float minimumSlope=dot(diskN(minimumPoint),d);
  float supportMinimum=diskF(minimumPoint)+min(-minimumOffset*minimumSlope,(span-minimumOffset)*minimumSlope);
  if(supportMinimum>2.e-7*S)return FAR;
  // A clipped endpoint is not a grazing minimum. In particular, rays just
  // leaving this convex mouth can start within roundoff of its boundary.
  // Only a forward, interior minimum can hide an unresolved entry/exit pair.
  bool grazingCandidate=minimumOffset>ep && minimumOffset<span-ep
    && abs(minimumF)<=2.e-6*S*B;
  for(int j=0;j<6;j++){
    float x=j<4?roots[min(j,3)]:0.;
    float t=j<4?origin+S*x:lo+seedOrigin+seed[clamp(j-4,0,1)];
    if(!finite1(t)||abs(t)>.5*FAR)continue;
    if(t<lo-.02*span-ep||t>hi+.02*span+ep)continue;
    // Two local Newton polishes on the exact geometric boundary;
    // candidates are algebraic quartic roots or algebraic quadratic seeds.
    // Every accepted result is checked against the original outer torus.
    for(int polish=0;polish<2;polish++){
      vec3 q=pLo+(t-lo)*d;float rh=length(q.xy),dr=rh-R;
      float f=dr*dr+q.z*q.z-B*B;
      float df=2.*(dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z);
      if(abs(df)>1.e-12*S){float correction=f/df;if(abs(correction)<=.25*span)t-=correction;}
    }
    if(t<lo-ep||t>hi+ep||t>=best)continue;
    vec3 q=pLo+(t-lo)*d;float rh=length(q.xy),dr=rh-R;
    float f=dr*dr+q.z*q.z-B*B;
    float tolerance=max(2.*ep*max(B,abs(dr)),2.e-6*B*B);
    if(rh<R-ep||abs(f)>tolerance)continue;
    float entering=dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z;
    if(entering>=-1.e-9*B)continue;
    best=max(t,0.);
  }
  // A verified entering root resolves this mouth. Do not let the preliminary
  // near-tangent estimate override it, or place uncertainty at the box entry
  // (which can incorrectly occlude an object before the actual tangent).
  if(best<.5*FAR)return best/speed;
  if(grazingCandidate)
    mouthUnresolvedDistance=min(mouthUnresolvedDistance,(lo+minimumOffset)/speed);
  return FAR;
}



float mouthHit(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff){return mouthHitLocal(mouthLocalEvent(m,vec4(rayTime,worldP)).yzw,mouthLocalFour(m,vec4(rayDT,worldV)).yzw,cutoff);}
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

// Work in the fixed inertial rest frame of a uniformly spinning centre.
// Along X+lK the Fermi time is affine and the rest-frame straight ray only
// needs one Rodrigues rotation per trial, not a trajectory/table lookup.
float pmSteadyHit(vec3 p,vec4 rest,vec3 omega,float cutoff){
 float radius=uParams.x+uParams.y,w=length(omega),speed=length(rest.yzw),kt=rest.x,rate=w*kt;vec3 axis=w>0.?omega/w:vec3(0.,0.,1.);
 // Axial roll preserves the entire circular mouth as a set. Likewise a ray
 // with zero rest-frame time component sees one fixed orientation. Only the
 // hit FRAME rotates; finding the boundary requires no rotation or search.
 if(rate==0.||(omega.x==0.&&omega.y==0.)){
  if(uParams.y>0.)return mouthHitLocal(p,rest.yzw,cutoff);
  float hit=FAR;
  if(rest.w!=0.)hit=-p.z/rest.w;
  else if(abs(p.z)<1.e-7){float a=dot(rest.yz,rest.yz),b=dot(p.xy,rest.yz),c=dot(p.xy,p.xy)-uParams.x*uParams.x,D=b*b-a*c;if(a>0.&&b<0.&&c>0.&&D>=0.)hit=c/(-b+sqrt(D));}
  return hit>2.e-5&&hit<cutoff&&dot((p+hit*rest.yzw).xy,(p+hit*rest.yzw).xy)<=uParams.x*uParams.x?hit:FAR;
 }
 float lo=0.,hi=cutoff,A=dot(rest.yzw,rest.yzw),B=dot(p,rest.yzw),C=dot(p,p)-radius*radius;
 if(A>0.){float disc=B*B-A*C;if(disc<0.)return FAR;float root=sqrt(disc);lo=max(0.,(-B-root)/A);hi=min(hi,(-B+root)/A);if(hi<lo)return FAR;}else if(C>0.)return FAR;
 if(uParams.y==0.){
  float cp=axis.z*dot(axis,p),cv=axis.z*dot(axis,rest.yzw);bool coplanar=rate==0.?(p.z==0.&&rest.w==0.):cp==0.&&cv==0.&&p.z==0.&&rest.w==0.&&cross(axis,p).z==0.&&cross(axis,rest.yzw).z==0.;
  if(coplanar){float disc=B*B-A*C;if(!(A>0.&&B<0.&&C>0.&&disc>=0.))return FAR;float t=C/(-B+sqrt(disc));return t>2.e-5&&t<cutoff?t:FAR;}
 }
 float M=2.*w*speed*abs(kt)+w*w*radius*kt*kt,maxSpeed=speed+w*radius*abs(kt),l=lo,previousZ=0.,previousD=0.,previousL=lo;
 for(int j=0;j<uProperLimits.y;j++){
  if(l>hi)break;vec3 q=pmRotate(p+l*rest.yzw,axis,-rate*l),v=pmRotate(rest.yzw,axis,-rate*l)-cross(omega,q)*kt;float rho=length(q.xy),d=diskF(q),eps=max(2.e-7*radius,min(2.e-5,.002*uParams.z));
  bool crossedFace=uParams.y>0.&&j>0&&previousZ*q.z<0.&&rho<=uParams.x;
  bool candidate=crossedFace|| (uParams.y==0.?(l>2.e-5&&(abs(q.z)<2.e-6*max(1.,radius)||j>0&&previousZ*q.z<0.)&&rho<=uParams.x+4.e-6):(d<=eps&&dot(diskN(q),v)<-1.e-7&&(d>=-eps||j>0&&previousD>=0.)));
  if(candidate){float root=l;
   for(int refine=0;refine<uProperStages;refine++){vec3 r=pmRotate(p+root*rest.yzw,axis,-rate*root),velocity=pmRotate(rest.yzw,axis,-rate*root)-cross(omega,r)*kt;float f=crossedFace?r.z-sign(previousZ)*uParams.y:uParams.y==0.?r.z:diskF(r),slope=crossedFace||uParams.y==0.?velocity.z:dot(diskN(r),velocity);if(abs(slope)<1.e-12)break;root=clamp(root-f/slope,max(0.,previousL-2.e-5),hi);}
   vec3 r=pmRotate(p+root*rest.yzw,axis,-rate*root);if(uParams.y>0.||root>2.e-5&&length(r.xy)<=uParams.x+2.e-6)return root;
  }
  float remaining=hi-l,step=max(2.e-6,min(remaining,abs(d)/max(2.*maxSpeed,1.e-8))),sep=abs(q.z)-uParams.y;
  // Use the tangent support of the RIM too, not just the two flat faces.
  // q'' is bounded by M over the enclosing sphere, for every ray causal type.
  if(d>=0.)step=max(step,.95*pmSeparatedSpan(d,dot(diskN(q),v),M,remaining+2.e-6));
  if(sep>=0.){float b=sign(q.z)*v.z,safe;if(M==0.)safe=b<0.?sep/-b:(sep>0.||b>0.?remaining:0.);else{float root=sqrt(b*b+2.*M*sep);safe=b>0.?(root+b)/M:(root-b>0.?2.*sep/(root-b):0.);}step=max(step,.9*min(remaining+2.e-6,safe));}
  previousZ=q.z;previousD=d;previousL=l;l+=step;if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }
 return FAR;
}

uniform int uProperPlanar[16];uniform vec4 uProperMouthLower[16],uProperMouthUpper[16];int ptContact=-1;
bool pmBox(vec4 X,vec4 K,vec4 low,vec4 high,float cutoff,out float lo,out float hi){lo=0.;hi=cutoff;for(int j=0;j<4;j++){if(abs(K[j])<1.e-12){if(X[j]<low[j]||X[j]>high[j])return false;}else{float a=(low[j]-X[j])/K[j],b=(high[j]-X[j])/K[j];lo=max(lo,min(a,b));hi=min(hi,max(a,b));}}return hi>=lo;}

bool pmMouthTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(uProperMeta[m].x>.5){vec3 v=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=v*X.x;K.yzw-=v*K.x;}return pmBox(X,K,uProperMouthLower[m],uProperMouthUpper[m],cutoff,lo,hi);}
float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){if(pmHitMouth==m)pmHitMouth=-1;if(ptContact==m&&uProperPlanar[m]!=0)return FAR;if(uProperRanges[m].y<2.){if(uParams.y==0.){vec3 p=mouthLocalEvent(m,vec4(t,x)).yzw,k=mouthLocalFour(m,vec4(kt,v)).yzw;float d=FAR;if(k.z!=0.)d=-p.z/k.z;else if(abs(p.z)<1.e-7){float a=dot(k.xy,k.xy),b=dot(p.xy,k.xy),c=dot(p.xy,p.xy)-uParams.x*uParams.x,D=b*b-a*c;if(a>0.&&b<0.&&c>0.&&D>=0.)d=c/(-b+sqrt(D));}return d>2.e-5&&d<cutoff&&length((p+d*k).xy)<=uParams.x+2.e-6?d:FAR;}return mouthHit(x,v,t,kt,m,cutoff);}vec4 X=vec4(t,x),K=vec4(kt,v),info=uProperRanges[m];float best=cutoff;
 // Every orientation fits inside the rest-frame enclosing sphere. Reject
 // empty ray lanes before fetching/interpolating any moving tetrad.
 if(uProperMeta[m].y>.5){vec3 p=mouthLocalEvent(m,X).yzw,v=mouthLocalFour(m,K).yzw;float vv=dot(v,v),closest=vv>0.?clamp(-dot(p,v)/vv,0.,cutoff):0.,r=uParams.x+uParams.y+2.e-5;if(dot(p+closest*v,p+closest*v)>r*r)return FAR;}
 // Rotation about the circular mouth's own normal preserves its boundary
 // for any angular history. Only the event frame needs its actual rotation.
 if(uProperMeta[m].y>.5&&uProperPlanar[m]!=0)return pmSteadyHit(mouthLocalEvent(m,X).yzw,mouthLocalFour(m,K),vec3(0.),cutoff);
 // A constant interval inside an arbitrary JSON motion admits the same exact
 // rigid solver as an eternal spin. Certify the entire enclosing-sphere
 // segment against the original key interval before using it.
 float rigidLo=0.,rigidHi=cutoff;bool rigid=uProperSteady[m]!=0;
 if(!rigid&&uProperMeta[m].y>.5){
  vec4 e=mouthLocalEvent(m,X),k=mouthLocalFour(m,K);float aa=dot(k.yzw,k.yzw),bb=dot(e.yzw,k.yzw),radius=uParams.x+uParams.y,cc=dot(e.yzw,e.yzw)-radius*radius;
  float D=bb*bb-aa*cc;
  if(aa>0.&&D>=0.){float root=sqrt(D);rigidLo=max(0.,(-bb-root)/aa);rigidHi=min(cutoff,(-bb+root)/aa);float begin,end,first=e.x+k.x*rigidLo,last=e.x+k.x*rigidHi;
   rigid=rigidHi>=rigidLo&&pmConstantSpan(m,.5*(first+last),begin,end)&&min(first,last)>=begin&&max(first,last)<=end;
  }
 }
 if(rigid){PM frame;vec4 event=pmLocate(m,X+rigidLo*K,frame);vec4 rest=pmInverse(frame,K);float span=rigidHi-rigidLo,previousUnresolved=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;float h=pmSteadyHit(event.yzw,rest,frame.w,span);mouthUnresolvedDistance=min(previousUnresolved,rigidLo+mouthUnresolvedDistance);
#ifndef THIN_PROGRAM
if(h<span){float w=length(frame.w),angle=w*rest.x*h;vec3 axis=w>0.?frame.w/w:vec3(0.,0.,1.);pmHitMouth=m;pmHitFrame=frame;pmHitFrame.z+=frame.F[0]*(rest.x*h);for(int j=0;j<3;j++){vec3 unit=vec3(0.);unit[j]=1.;pmHitFrame.F[j+1]=frame.F*vec4(0.,pmRotate(unit,axis,angle));}vec3 q=pmRotate(event.yzw+h*rest.yzw,axis,-angle);float rho=length(q.xy),dr=max(0.,rho-uParams.x),d=length(vec2(dr,q.z));if(d>0.){q.xy*=rho>0.?(min(rho,uParams.x)+dr*uParams.y/d)/rho:1.;q.z*=uParams.y/d;}pmHitEvent=vec4(event.x+rest.x*h,q);pmHitK=vec4(rest.x,pmRotate(rest.yzw,axis,-angle));}
#endif
return h<span?rigidLo+h:FAR;}
 if(uProperMeta[m].x<.5)for(int side=0;side<uProperPasses;side++){float tau=info.z+float(side)*(info.y-1.)*info.w;PM P=pmAt(m,tau);vec4 p=pmInverse(P,X-P.z),k=pmInverse(P,K);float previousUnresolved=mouthUnresolvedDistance;float h=mouthHitLocal(p.yzw,k.yzw,best);float uncertainTime=tau+p.x+mouthUnresolvedDistance*k.x;if(mouthUnresolvedDistance<previousUnresolved&&((side==0&&uncertainTime>tau)||(side==1&&uncertainTime<tau)))mouthUnresolvedDistance=previousUnresolved;float eventTau=tau+p.x+h*k.x;if(h<best&&(uParams.y>0.||h>2.e-5)&&((side==0&&eventTau<=tau+1.e-5)||(side==1&&eventTau>=tau-1.e-5)))best=h;}
 float lo,hi;if(!pmMouthTube(m,X,K,best,lo,hi))return best<cutoff?best:FAR;float l=lo,tauSeed=0.;
 for(int j=0;j<uProperLimits.y;j++){if(l>hi)break;PM P;vec4 event=pmLocateSeed(m,X+l*K,P,tauSeed,j>0&&uProperMeta[m].y<.5);vec4 localK=pmCoordinateK(P,event.yzw,K);float d=diskF(event.yzw);bool inMotion=uProperMeta[m].x>.5||(event.x>=info.z-1.e-4&&event.x<=info.z+(info.y-1.)*info.w+1.e-4);
  if(uParams.y==0.){if(l>2.e-5&&inMotion&&abs(event.w)<2.e-5&&length(event.yz)<=uParams.x+2.e-6&&(event.w*localK.w<0.||abs(length(event.yz)-uParams.x)<2.e-6&&dot(event.yz,localK.yz)<0.)){if(l<best){pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=vec4(localK.x*(1.+dot(P.a,event.yzw)),localK.yzw+cross(P.w,event.yzw)*localK.x);}return min(best,l);}}else if(inMotion&&abs(d)<max(epsGeo(),2.e-5)&&dot(diskN(event.yzw),localK.yzw)<-1.e-6){if(l<best){pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=vec4(localK.x*(1.+dot(P.a,event.yzw)),localK.yzw+cross(P.w,event.yzw)*localK.x);}return min(best,l);}
  float limit=min(hi-l+2.e-6,.5/max(length(K),1.e-5)),step=max(2.e-6,min(limit,abs(d)/max(2.*length(localK.yzw),1.e-6)));step=max(step,pmSupportStep(m,P,event,K,localK,limit));if(uProperSteady[m]!=0)step=max(step,ptPlaneStep(P,event,K,localK,limit));l+=step;tauSeed=event.x+localK.x*step;
  if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }return best<cutoff?best:FAR;
}

// Common-motion flat metric. Keep the same ADM frame interface and atlas.
// Evaluate the original JSON-key quintic. The host stores its endpoints
// beside each trajectory sample; no persistent per-ray coefficient array.
PC pgCachedControls(int m,float t){
 PC C;C.a=C.w=C.ad=C.wd=vec3(0.);vec4 info=uProperRanges[m];if(info.y<2.)return C;
 float cycle,phase=pmPhase(m,t,cycle),u=(phase-info.z)/info.w;
 if(u<0.||u>info.y-1.)return C;
 int j=min(int(floor(u)),int(info.y)-2),row=int(info.x)+j;
 vec4 a=pmTex(row,16),w=pmTex(row,17),second=pmTex(row,18);
 // Harmonic motion shares the table's cubic acceleration and its derivative.
 if(second.w>0.){float x=u-a.w;vec3 third=pmTex(row,19).xyz;C.a=a.xyz+x*(w.xyz+x*(second.xyz+x*third));C.ad=(w.xyz+x*(2.*second.xyz+3.*x*third))/info.w;return C;}
 float x=(u-a.w)*abs(w.w);
 // At most one original key lies inside a table interval (there are at
 // least 32 samples per key interval). Select its exact right polynomial.
 if(x>1.){row++;a=pmTex(row,16);w=pmTex(row,17);x=(u-a.w)*abs(w.w);}
 C.a=a.xyz;C.w=w.xyz;if(w.w<0.)return C;
 vec3 da=pmTex(row,18).xyz,dw=pmTex(row,19).xyz;
 float f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)*w.w/info.w;
 C.a+=f*da;C.w+=f*dw;C.ad=df*da;C.wd=df*dw;return C;
}

struct PG{vec3 sc,beta;float N,L,normalW;};
PC pgControlB(int pair,float t){return pgCachedControls(2*pair+1,t);}
PC pgControlA(int pair,float t){return pgCachedControls(2*pair,t);}
PG pgMetric(int pair,int chart,vec4 z){
 PG G;G.sc=vec3(1.);G.beta=vec3(0.);G.N=1.;G.L=1.;G.normalW=0.;bool rim=chart==3;
 if(uProperPairs[pair]==0){if(rim){float b=uParams.y-uParams.z*cos(z.y/uParams.z);G.sc=vec3(1.,abs(b),abs(uParams.x+b*cos(z.z)));}return G;}
 float s=rim?z.y:z.w,sg=chart==2?-1.:1.,x=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=x*x*x*(10.+x*(-15.+6.*x));
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),rho;
 if(!rim){rho=vec3(z.yz,sg*s);vec3 W=cross(w,rho);G.beta=vec3(W.xy,sg*W.z);G.normalW=G.beta.z;}
 else{float S=sin(s/uParams.z),b=uParams.y-uParams.z*cos(s/uParams.z),cb=cos(z.z),sb=sin(z.z),r=uParams.x+b*cb;vec3 er=vec3(cos(z.w),sin(z.w),0.),ef=vec3(-er.y,er.x,0.);rho=r*er+vec3(0.,0.,s*sb);vec3 W=cross(w,rho);float Wr=dot(W,er);G.sc=vec3(1.,abs(b),abs(r));G.beta=vec3(S*cb*Wr+sb*W.z,(-sb*Wr+S*cb*W.z)/b,dot(W,ef)/r);G.normalW=G.beta.x;}
 G.N=1.+dot(a,rho);G.L=G.N;return G;
}

vec4 pgFrame(PG G,vec4 k){return vec4(G.N*k.x,G.sc*(k.yzw+G.beta*k.x));}


// Direct Hamilton equations in canonical momenta. No Christoffel tensor, no
// numerical metric derivatives, and separate face / rim algebra.
uniform int uProperMotionBits[8];
// The final flow evaluation already knows lapse and spatial scales. Its
// consumer uses these four scalars; intermediate stage stores are dead.





// The inertial rim has H=(ps^2+pb^2/b^2+pp^2/r^2)/2.
// Time momentum and pp are cyclic. Integrate (sigma,beta,ps,pb/h) in xi=lambda/h.






// Invert the endpoint-matching quadratic, then its quartic defect by one
// rational evaluation. Fixed work; no search, rejected step or RK replay.
// At an entering seam d=0 and v<0, select the second (returning) root.
float pgDenseEvent(float start,float v0,float A,float B,float C,float bound,float h){
 float orient=sign(bound),d=(bound-start)*orient/h,v=v0*orient,a=(A+B+C)*orient;
 float root=sqrt(v*v+4.*a*d),f=v<0.?(root-v)/(2.*a):2.*d/(root+v);
 float residual=f*f*((f-1.)*B+(f*f-1.)*C),derivative=v0+f*(2.*A+f*(3.*B+4.*f*C));
 return f-residual*derivative/(derivative*derivative-residual*(A+f*(3.*B+6.*f*C)));
}
// A step may leave a chart and return before its endpoint. Its quartic dense
// curve then has TWO crossings, although the endpoint is inside. Factor that
// polynomial analytically; reciprocal roots avoid dividing by a small quartic
// coefficient when the motion is almost quadratic. No boundary subdivision.


// A rim contains no ordinary surfaces. Carry canonical momenta continuously
// until the next chart event; the outer loop handles intersection/shading.
// A volumetric surface query consumes individual segments instead.


// Thickness-normalized transport: sigma=s/h, xi=lambda/h. Time and face
// coordinates remain in world units; on the rim store pb/h rather than pb.
// This is an exact change of variables, not the zero-thickness limit.
// All normal-control 1/h factors are cancelled here, before float arithmetic.
vec4 pgUnitGeometry;




// Continuous canonical transport between chart/surface events. Keep the
// momentum, metric and endpoint tangent alive across ordinary RK steps.
// A queried surface consumes one segment; an empty chart consumes the run.
// Dormand-Prince fifth-order propagation and Shampine quartic dense output.
// Only the fifth-order formula is evaluated: no embedded error, retry or
// rejection loop. The endpoint derivative becomes the next first stage.
// Coefficient reference: scipy/integrate/_ivp/rk.py, RK45 A/B/P tables.










// Regular a/h=pi/2 edge blow-up. All powers of h cancel analytically.





// Finite-thickness branch reference in sigma=s/h and xi=lambda/h.
// Every explicit 1/h has been cancelled. Full time/position dependence remains.





// Analytic zero-thickness scattering at an interior point of the disk.
// Tangential canonical momenta (p_tau,p_u,p_v) survive the thin-layer limit.
float ptDiscriminant(float L,vec3 W,float pt,vec2 p,float m2){float q=pt-dot(W.xy,p);return q*q-(L*L-W.z*W.z)*m2;}


// Exact developed charts at a simple zero of b(s). No cap, no smoothed metric.
// uCone=(positive root s0, |b'(s0)|, switch radius). Chart id records root/side.
uniform vec3 uCone;
uniform float uSingEps;
float signedB(float s){float th=s/uParams.z;return abs(th)<.5?uParams.y-uParams.z+2.*uParams.z*pow(sin(.5*th),2.):uParams.y-uParams.z*cos(th);}
struct Cone {
  float r,b,A,F,D,g,j,be,side,rs,s;
  vec2 e,f;
};











// A=0 charts use the signed vanishing radius itself, so tiny radial motion
// is not added to a large s. The regular tetrad is unchanged. Choose the
// non-degenerate meridional inversion, and switch before its derivative vanishes.
struct Axis {
  float A,b,s,be,bp,cb,sb,gs,gb,th;
};








// Local regularized A=0 cone development, exact intrinsic metric corrections.
// 12..15 map to the two A/beta and two A/s inverse branches (8..11).
// The transported physical triad uses x=radial, y=azimuthal, z=axis-tangent.
// k0 is sampled at predicted closest point of the axis, cancelling 1/r terms.
float axisKAt(int base,float T){
  if(uParams.z<=uParams.x+uParams.y)return 0.;
  float be,b,bp;
  if(base<10){
    be=T;float cb=cos(be);
    if(cb<=1.e-9)return 0.;
    b=-uParams.x/cb;
    float ct=(uParams.y-b)/uParams.z;
    if(ct>=1.||ct<=0.)return 0.;
    bp=(base==8?-1.:1.)*sqrt(max(0.,1.-ct*ct));
  }else{
    b=signedB(T);
    if(b>=-uParams.x)return 0.;
    float ct=-uParams.x/b;
    be=(base==10?-1.:1.)*acos(clamp(ct,-1.,1.));
    bp=sin(T/uParams.z);
  }
  return length(vec2(bp*cos(be),sin(be)));
}
struct Dev {
  Axis a;
  vec2 e,f;
  float r,k,k0,side,ns,nb,ts,tb,delta,rad;
};










// Analytic stationary scenery, all in the SAME exterior Euclidean chart.


vec3 shadeLit(vec3 base,vec3 n,vec3 rd,float dist,float rough,vec3 sun){
  vec3 halfV=unit(sun-rd);
  float light=.25+.75*max(dot(n,sun),0.);
  float spec=pow(max(dot(n,halfV),0.),mix(90.,8.,rough))*(1.-rough)*.9;
  vec3 col=base*light+vec3(spec);
  float fog=uFogDistance>0.?1.-exp(-dist/(uSceneScale*uFogDistance)):0.;
  return mix(col,vec3(.16,.23,.28),fog);
}

float hash13(vec3 p){p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
vec3 sky(vec3 d){
  vec3 c=mix(vec3(.16,.24,.33),vec3(.014,.026,.060),pow(clamp(d.y*.5+.5,0.,1.),.65));
  float sun=dot(d,unit(vec3(-.4,.85,.3)));
  c+=vec3(1.,.71,.36)*pow(max(sun,0.),600.)*.8;
  vec3 cell=floor(d*430.);float star=step(.9991,hash13(cell));
  c+=star*vec3(.75,.85,1.)*smoothstep(0.,.25,d.y);
  // Distant great-circle coordinate grid makes lensing and handedness easy to judge.
  float lon=atan(d.z,d.x),lat=asin(clamp(d.y,-1.,1.));
  vec2 grid=abs(fract(vec2(lon,lat)*12./PI+.5)-.5);
  float line=1.-smoothstep(.009,.017,min(grid.x,grid.y));
  c+=line*.035*vec3(.5,.8,1.);
  return c;
}

vec3 boxChecker(vec3 p,vec3 normal,vec3 halfSize,vec3 base,float footprint){
  vec2 uv=abs(normal.x)>.5?p.yz:(abs(normal.y)>.5?p.xz:p.xy);
  float characteristic=max(min(halfSize.x,halfSize.y),min(max(halfSize.x,halfSize.y),halfSize.z));
  float cell=max(.001,min(.5*uSceneScale,.5*characteristic));
  uv/=cell;float width=max(2.*footprint/cell,.0001);
  // Integrate the alternating square waves over the pixel footprint, avoiding
  // flickering at a distance. Coordinates remain attached to each moving body.
  vec2 lo=1.-abs(mod(uv-width*.5,2.)-1.),hi=1.-abs(mod(uv+width*.5,2.)-1.);
  vec2 wave=clamp((hi-lo)/width,-1.,1.);
  float checker=.5-.5*wave.x*wave.y;
  return base*mix(.28,1.,checker);
}

// Inertial rigid worldtubes, clipped at the ACTUAL material-point seam events.
// Rows are precomputed on scene edits; rays use affine slab / quadratic roots.
uniform highp sampler2D uObjects;
uniform int uObjectCount,uObjectHeads[17];
uniform vec3 uObjectLower[17],uObjectUpper[17];
// Bounds enclose every material event, including all periodic copies.
// Disjoint segment AABBs prove that the finite ray segment cannot hit a body.

vec4 obj(int row,int column){return texelFetch(uObjects,ivec2(column,row),0);}
float mdot4(vec4 a,vec4 b){return -a.x*b.x+dot(a.yzw,b.yzw);}
bool objectClip(int row,vec4 X,float proper){
  vec4 c=obj(row,10),lim=obj(row,11),n0=obj(row,8),n1=obj(row,9);
  vec3 halfSize=obj(row,5).xyz;float objectEps=2.4e-7*min(halfSize.x,min(halfSize.y,halfSize.z));
  float e0=4.8e-7*(dot(abs(n0),abs(X))+abs(c.x))+objectEps;
  float e1=4.8e-7*(dot(abs(n1),abs(X))+abs(c.y))+objectEps;
  if(c.z>.5&&dot(n0,X)+c.x < -e0)return false;
  if(c.w>.5&&dot(n1,X)+c.y < -e1)return false;
  float timeEps=4.8e-7*abs(proper)+objectEps;
  return proper>=lim.x-timeEps&&proper<=lim.y+timeEps;
}
bool bodySlab(vec3 p,vec3 d,vec3 halfSize,out vec2 times,out vec3 nearN,out vec3 farN){
  times=vec2(-FAR,FAR);nearN=vec3(0.);farN=vec3(0.);
  for(int a=0;a<3;a++){
    if(abs(d[a])<1.e-12){if(abs(p[a])>halfSize[a])return false;}
    else{
      float x=(-halfSize[a]-p[a])/d[a],y=(halfSize[a]-p[a])/d[a];
      vec3 no=vec3(0.);no[a]=-sign(d[a]);
      float l=min(x,y),h=max(x,y);
      if(l>times.x){times.x=l;nearN=no;}
      if(h<times.y){times.y=h;farN=-no;}
      if(times.x>times.y)return false;
    }
  }
  return times.y>epsGeo();
}
vec2 quadraticRoots(float a,float b,float c){
  if(abs(a)<1.e-18){if(abs(b)<1.e-18)return vec2(FAR);return vec2(-c/(2.*b),FAR);}
  float D=b*b-a*c;if(D<0.)return vec2(FAR);
  float q=-b-(b>=0.?1.:-1.)*sqrt(max(D,0.));
  if(abs(q)<1.e-25)return vec2(-b/a);
  float x=q/a,y=c/q;return vec2(min(x,y),max(x,y));
}
// Seven-segment glyphs: a,b,c,d,e,f,g. Fixed loops; no digit atlas or texture IO.
int digitMask(int d){
  if(d==0)return 63;if(d==1)return 6;if(d==2)return 91;if(d==3)return 79;if(d==4)return 102;
  if(d==5)return 109;if(d==6)return 125;if(d==7)return 7;if(d==8)return 127;return 111;
}
float segmentGlyph(vec2 uv,int mask,float aa){
  float ink=0.;
  for(int k=0;k<7;k++){
    if((mask&(1<<k))==0)continue;
    vec2 c=k==0?vec2(.5,.90):k==1?vec2(.82,.70):k==2?vec2(.82,.30):k==3?vec2(.5,.10):k==4?vec2(.18,.30):k==5?vec2(.18,.70):vec2(.5,.50);
    vec2 sz=(k==0||k==3||k==6)?vec2(.26,.045):vec2(.045,.16);
    float sd=max(abs(uv.x-c.x)-sz.x,abs(uv.y-c.y)-sz.y);
    ink=max(ink,1.-smoothstep(-aa,aa,sd));
  }
  return ink;
}
vec3 clockColor(vec3 p,vec3 normal,vec3 h,float reading,vec3 body,float footprint){
  vec2 uv;
  if(abs(normal.z)>.5)uv=vec2(normal.z*p.x,p.y)/h.xy;
  else if(abs(normal.x)>.5)uv=vec2(-normal.x*p.z,p.y)/h.zy;
  else uv=vec2(p.x,-normal.y*p.z)/h.xz;
  vec2 panel=vec2(.91,.42),edge=abs(uv)-panel;
  float border=max(edge.x,edge.y);
  vec3 c=body*(.55+.45*step(0.,border));
  if(border>0.)return c;
  c=vec3(.010,.014,.018);
  // Signed decimal, up to seven integral digits, one tenth. Every face shows τ_hit.
  float rounded=floor(abs(reading)*10.+.5)/10.;
  int digits=int(clamp(floor(log(max(rounded,1.))/log(10.))+1.,1.,7.));
  int cells=digits+3;
  float horizontal=(uv.x/panel.x*.5+.5)*float(cells);
  int cell=int(floor(horizontal));vec2 guv=vec2(fract(horizontal),(uv.y/.33*.5+.5));
  if(guv.y<0.||guv.y>1.||cell<0||cell>=cells)return c;
  float aa=clamp(footprint/max(min(h.x,min(h.y,h.z)),1.e-6)*float(cells),.012,.18),ink=0.;
  if(cell==0){
    ink=segmentGlyph(guv,64,aa);
    if(reading>=0.){float d=max(abs(guv.x-.5)-.045,abs(guv.y-.5)-.20);ink=max(ink,1.-smoothstep(-aa,aa,d));}
  }else if(cell==digits+1){float d=length((guv-vec2(.5,.14))*vec2(1.,.75))-.07;ink=1.-smoothstep(-aa,aa,d);}
  else{
    float power=cell<=digits?pow(10.,float(digits-cell)):0.1;
    int d=int(mod(floor(rounded/power+.0008),10.));
    ink=segmentGlyph(guv,digitMask(d),aa);
  }
  if(abs(reading)>9999999.)ink=segmentGlyph(guv,64,aa);
  return mix(c,vec3(1.,.95,.72)*1.6,ink);
}
// Past-directed photon, normalized to unit frequency in the observer's frame.
// Its contraction with the emitter's four-velocity includes source motion even
// for a stationary camera. Avoid gamma-|u| cancellation for a fast approach.
float emitterFrequency(vec4 K,vec4 U,float rayScale){
  float speed=length(U.yzw);
  if(speed>1.e-8){
    vec3 sum=unit(K.yzw)+U.yzw/speed;
    float restEnergy=1./(U.x+speed)+.5*speed*dot(sum,sum);
    return max(1.e-8,rayScale*(uRayMix==0.?-K.x:length(K.yzw))*restEnergy);
  }
  return max(1.e-8,rayScale*(uRayMix==0.?mdot4(K,U):length(K.yzw)*U.x+dot(K.yzw,U.yzw)));
}
// Adapted from NPGS/Shaders/黑洞 留档/BlackHole_common.glsl:
// WavelengthToRgb and SampleBackground's three monochromatic RGB components.
vec3 WavelengthToRgb(float wavelength){
  vec3 c=vec3(0.);
  if(wavelength<=380.)c=vec3(1.,0.,1.);
  else if(wavelength<440.)c=vec3((440.-wavelength)/60.,0.,1.);
  else if(wavelength<490.)c=vec3(0.,(wavelength-440.)/50.,1.);
  else if(wavelength<510.)c=vec3(0.,1.,(510.-wavelength)/20.);
  else if(wavelength<580.)c=vec3((wavelength-510.)/70.,1.,0.);
  else if(wavelength<645.)c=vec3(1.,(645.-wavelength)/65.,0.);
  else c=vec3(1.,0.,0.);
  float factor=.3;
  if(wavelength>=380.&&wavelength<420.)factor=.3+.7*(wavelength-380.)/40.;
  else if(wavelength>=420.&&wavelength<645.)factor=1.;
  else if(wavelength>=645.&&wavelength<=750.)factor=.3+.7*(750.-wavelength)/105.;
  return c*factor/sqrt(c.r*c.r+2.25*c.g*c.g+.36*c.b*c.b)*(.1*(c.r+c.g+c.b)+.9);
}
vec3 shiftRGB(vec3 color,float D){
  vec3 shifted=color.r*WavelengthToRgb(max(453.,645./D))
    +color.g*1.5*WavelengthToRgb(max(416.,510./D))
    +color.b*.6*WavelengthToRgb(max(380.,440./D));
  float originalStrength=dot(color,vec3(.3,.6,.1));
  float shiftedStrength=dot(shifted,vec3(.3,.6,.1));
  return shifted*(originalStrength/max(shiftedStrength,.001));
}
// Traversal records the nearest valid material event. Shade only that event,
// after all worldtubes have been tested (especially expensive clock glyphs).
float objectReadingOffset=0.,nearestReading;
int nearestRow;bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;
vec3 nearestPosition,nearestNormal,nearestDirection;
void acceptObjectHit(int row,float hit,vec3 localN,vec3 p,vec3 d,vec4 X,vec4 K,
  float tau0,float tauD,inout float best){
  if(!(hit>epsGeo())||hit>=best||!finite1(hit))return;
  float reading=tau0+hit*tauD;vec4 event=X+hit*K;
  if(!objectClip(row,event,reading-obj(row,5).w))return;
  nearestAttached=false;nearestRow=row;nearestReading=(reading+objectReadingOffset)*uInvC+obj(row,12).w;
  nearestPosition=p+hit*d;nearestNormal=localN;nearestDirection=d;best=hit;
}
// One bounded worldtube per label: a thin pair-colored plate and raised glyphs
// on both faces. Slab intersections keep the letters genuinely three-dimensional.
void labelBox(vec3 p,vec3 d,vec3 center,vec3 halfSize,vec2 axis,inout float best,inout vec3 normal){
  vec2 across=vec2(-axis.y,axis.x);vec3 q=p-center;
  vec3 localP=vec3(dot(q.xy,axis),dot(q.xy,across),q.z);
  vec3 localD=vec3(dot(d.xy,axis),dot(d.xy,across),d.z);
  // Vector slabs avoid duplicating the general per-axis clipping loop for
  // every glyph stroke inside the large portal tracer on D3D compilers.
  bvec3 parallel=lessThan(abs(localD),vec3(1.e-12));
  if(any(bvec3(parallel.x&&abs(localP.x)>halfSize.x,parallel.y&&abs(localP.y)>halfSize.y,parallel.z&&abs(localP.z)>halfSize.z)))return;
  vec3 inv=mix(vec3(-1.),vec3(1.),greaterThanEqual(localD,vec3(0.)))/max(abs(localD),vec3(1.e-12));
  vec3 a=(-halfSize-localP)*inv,b=(halfSize-localP)*inv;
  vec3 lo=mix(min(a,b),vec3(-FAR),parallel),hi=mix(max(a,b),vec3(FAR),parallel);
  float nearT=max(lo.x,max(lo.y,lo.z)),farT=min(hi.x,min(hi.y,hi.z));
  if(nearT>farT||farT<=epsGeo()||nearT>=best)return;
  bool entering=nearT>epsGeo();float t=entering?nearT:farT;
  if(t>=best)return;
  vec3 face=entering?lo:hi,n=vec3(0.);int dim=face.x==t?0:face.y==t?1:2;
  n[dim]=(entering?-1.:1.)*sign(localD[dim]);
  best=t;normal=vec3(n.x*axis+n.y*across,n.z);
}
void portalLabelHit(int row,vec3 p,vec3 d,vec3 h,bool letterB,
  vec4 X,vec4 K,float tau0,float tauD,inout float best){
  // Reject the thin complete plaque before traversing its raised strokes.
  bvec3 parallel=lessThan(abs(d),vec3(1.e-12));
  if(any(bvec3(parallel.x&&abs(p.x)>h.x,parallel.y&&abs(p.y)>h.y,parallel.z&&abs(p.z)>h.z)))return;
  vec3 inv=mix(vec3(-1.),vec3(1.),greaterThanEqual(d,vec3(0.)))/max(abs(d),vec3(1.e-12));
  vec3 a=(-h-p)*inv,b=(h-p)*inv;
  vec3 lo=mix(min(a,b),vec3(-FAR),parallel),hi=mix(max(a,b),vec3(FAR),parallel);
  float entry=max(lo.x,max(lo.y,lo.z)),exitT=min(hi.x,min(hi.y,hi.z));
  if(entry>exitT||exitT<=epsGeo()||entry>=best)return;
  float nearest=best;vec3 normal=vec3(0.);
  labelBox(p,d,vec3(0.),vec3(h.xy,h.z*.24),vec2(1.,0.),nearest,normal);
  float scale=h.x/.19;
  int count=letterB?10:3,start=letterB?3:0;
  for(int part=0;part<2*count;part++){
    float side=part<count?-1.:1.;
    // The opaque plate usually already occludes the entire opposite face.
    // This interval test also handles edge-on rays and origins inside a plaque.
    float z=side*h.z*.62,dz=h.z*.38;
    if(abs(d.z)<1.e-12){if(abs(p.z-z)>dz)continue;}
    else {float a=(z-dz-p.z)/d.z,b=(z+dz-p.z)/d.z;
      if(max(a,b)<=epsGeo()||min(a,b)>=nearest)continue;}
    int stroke=start+part%count;
    vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);
    labelBox(p,d,vec3(bar.xy*vec2(side,1.)*scale,z),
      vec3(bar.zw*scale,dz),axis.xy*vec2(side,1.),nearest,normal);
  }
  acceptObjectHit(row,nearest,normal,p,d,X,K,tau0,tauD,best);
}
// Intersection state, populated AFTER an unchanged accepted geodesic step.
// A cubic Hermite interpolant uses its endpoints and coordinate tangents.
// Surface planes are intersected analytically; no ray reintegration/substeps.
const bool matCurve=false;
float matLength=0.;
vec4 matStart,matEnd,matD0,matD1;
vec4 matC1,matC2,matC3;
vec4 matLow,matHigh;
void matBound(float u){
 vec4 a=u*matC1,b=u*u*matC2,c=u*u*u*matC3;
 vec4 p1=a/3.,p2=(2.*a+b)/3.,p3=a+b+c;
 matLow=min(vec4(0.),min(p1,min(p2,p3)));
 matHigh=max(vec4(0.),max(p1,max(p2,p3)));
}
void matPrepare(float timeScale){
 vec4 chord=(matEnd-matStart)/matLength;
 vec4 a=3.*chord-2.*matD0-matD1,b=matD0+matD1-2.*chord;
 matC1=vec4(matD0.yzw,matD0.x*timeScale)*matLength;
 matC2=vec4(a.yzw,a.x*timeScale)*matLength;
 matC3=vec4(b.yzw,b.x*timeScale)*matLength;
 matBound(1.);
}
vec4 matDerivative(float distance){float u=distance/matLength;return matD0+u*(2.*(3.*(matEnd-matStart)/matLength-2.*matD0-matD1)+3.*u*(matD0+matD1-2.*(matEnd-matStart)/matLength));}
float matCbrt(float x){return sign(x)*pow(abs(x),1./3.);}
int matPolish(vec4 p,inout vec3 roots,int count){
 // One algebraic residual correction, not a root-search loop. It removes the
 // cancellation in Cardano's two cube roots without resampling the geodesic.
 for(int i=0;i<3;i++){if(i>=count)break;float x=roots[i],f=p.x+x*(p.y+x*(p.z+x*p.w)),d=p.y+x*(2.*p.z+3.*x*p.w),d2=2.*p.z+6.*x*p.w,den=2.*d*d-f*d2;if(den!=0.)roots[i]-=2.*f*d/den;}
 return count;
}
int matRoots(vec4 p,out vec3 roots){
 roots=vec3(-2.);float scale=max(max(abs(p.x),abs(p.y)),max(abs(p.z),abs(p.w)));
 if(scale==0.)return 0;p/=scale;
 if(abs(p.w)<2.e-7){
  if(abs(p.z)<2.e-7){if(abs(p.y)<2.e-7)return 0;roots.x=-p.x/p.y;return 1;}
  float d=p.y*p.y-4.*p.z*p.x;if(d<0.)return 0;
  float q=-.5*(p.y+(p.y>=0.?1.:-1.)*sqrt(d));
  if(q==0.){roots.x=-p.y/(2.*p.z);return 1;}
  roots.xy=vec2(q/p.z,p.x/q);return 2;
 }
 vec3 c=p.xyz/p.w;float a=c.z/3.,P=c.y-3.*a*a,Q=2.*a*a*a-a*c.y+c.x,D=Q*Q/4.+P*P*P/27.;
 if(D>0.){float s=sqrt(D);roots.x=matCbrt(-Q/2.+s)+matCbrt(-Q/2.-s)-a;return matPolish(p,roots,1);}
 if(P>=0.){roots.x=-a;return 1;}
 float radius=2.*sqrt(-P/3.),angle=acos(clamp((3.*Q/(2.*P))*sqrt(-3./P),-1.,1.))/3.;
 roots=radius*cos(vec3(angle,angle-2.0943951023931953,angle-4.1887902047863905))-a;return matPolish(p,roots,3);
}
bool matSimplex(int part,vec4 X,vec4 A,vec4 e,vec4 f,vec4 g,float limit,out float hit,out vec4 weights,out vec3 normal){
 vec3 velocity=g.xyz/g.w,ep=e.xyz-velocity*e.w,fp=f.xyz-velocity*f.w,N=cross(ep,fp);
 float ee=dot(ep,ep),ff=dot(fp,fp),ef=dot(ep,fp),det=dot(N,N);if(!(det>1.e-30))return false;
 vec4 n=vec4(N,-dot(N,velocity)),poly=vec4(dot(n,X-A),dot(n,matC1),dot(n,matC2),dot(n,matC3));
 // Bernstein coefficients enclose every value on the accepted prefix.
 float uMax=min(1.,limit/matLength);
 vec3 coef=poly.yzw*vec3(uMax,uMax*uMax,uMax*uMax*uMax);
 vec4 control=poly.x+vec4(0.,coef.x/3.,(2.*coef.x+coef.y)/3.,dot(coef,vec3(1.)));
 float roundoff=2.e-6*(dot(abs(n),abs(X-A))+dot(abs(coef),vec3(1.)));
 if(all(greaterThan(control,vec4(roundoff)))||all(lessThan(control,vec4(-roundoff))))return false;
 vec3 roots;int count=matRoots(poly,roots);bool found=false;hit=limit;
 for(int i=0;i<3;i++){
  if(i>=count)break;float u=roots[i],distance=u*matLength;
  if(u<0.||u>1.||distance<1.e-6||distance>=hit)continue;
  vec4 point=X+u*(matC1+u*(matC2+u*matC3)),delta=point-A;vec3 r=delta.xyz-velocity*delta.w;
  float re=dot(r,ep),rf=dot(r,fp),alpha=(re*ff-rf*ef)/det,beta=(rf*ee-re*ef)/det,t=(delta.w-alpha*e.w-beta*f.w)/g.w;
  vec4 w=part==0?vec4(1.-alpha-beta,alpha,beta-t,t):part==1?vec4(1.-alpha,alpha-t,t-beta,beta):vec4(1.-t,t-alpha-beta,alpha,beta);
  if(any(lessThan(w,vec4(-2.e-5)))||any(greaterThan(w,vec4(1.00002))))continue;
  found=true;hit=distance;weights=w;
 }
 normal=N;return found;
}

// Surface worldtube: triangle x time prisms are split into three 4D simplices.
// Intersection is algebraic, including spacelike rays and moving optical time.
uniform highp sampler2D uSolidQ,uSolidStress,uSolidMaterial,uSolidFine,uSolidError;
uniform highp isampler2D uSolidPatch;

uniform ivec2 uSolidWork; // simplex parts, barycentric vertices
uniform int uSolidLODPatches;


uniform ivec3 uSolidFineSize;
uniform highp isampler2D uSolidTriangles,uSolidLinks;
uniform ivec4 uSolidSize; // vertices, frames, nodes, temporal blocks
uniform ivec4 uSolidCounts; // triangles, block frames, cut first triangle, cut nodes
uniform vec3 uSolidTime; // first proper time, sample interval, observer phase
uniform int uSolidFrame,uSolidColor,uSolidAxis,uSolidSide,uSolidLoops;
uniform vec4 uSolidCut; // position, fraction between layers, opacity, enabled
uniform vec2 uSolidRange;
uniform int uMaterialPair;
vec4 solidHitK;bool solidDirect=false;bool solidNearest=false;float solidOpacity=1.;vec3 solidColor,solidNormal;vec4 solidU;
ivec3 solidIDs;int solidFrame,solidPart,solidChart,solidLOD,solidTriangle;vec4 solidWeights;
vec3 solidAccum=vec3(0.);float solidTransmission=1.,solidRayLimit=FAR,solidLODFootprint=0.,solidLODDistance=0.;
vec4 esTex(highp sampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
ivec4 esInt(highp isampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
vec4 esNode(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidQ,frame*uSolidSize.x+id);ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidQ,frame*uSolidSize.x+link.x),esTex(uSolidQ,frame*uSolidSize.x+link.y),uSolidCut.y);}
vec3 esMaterial(int id){if(id<uSolidSize.x)return esTex(uSolidMaterial,id).xyz;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidMaterial,link.x).xyz,esTex(uSolidMaterial,link.y).xyz,uSolidCut.y);}
float esStress(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidStress,frame*uSolidSize.x+id).x;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidStress,frame*uSolidSize.x+link.x).x,esTex(uSolidStress,frame*uSolidSize.x+link.y).x,uSolidCut.y);}
uniform highp sampler2D uMaterialFrames;
uniform highp sampler2D uWorldNodes;
uniform ivec4 uWorldWindow;
uniform highp sampler2D uMaterialTiles;
uniform int uTileColumns;
ivec2 materialTile(){
 if(!solidDirect||uTileColumns==0)return ivec2(0,-1);
 ivec2 cell=ivec2((gl_FragCoord.xy-uViewOrigin)/32.);
 return ivec2(esTex(uMaterialTiles,cell.x+cell.y*uTileColumns).xy);
}
vec4 esEvent(vec3 q,int f,int chart){
 float tick=float(f-uSolidFrame);
 if(chart==2)return vec4(q,tick);
 int at=5*(chart*uSolidSize.y+f);
 vec4 origin=esTex(uMaterialFrames,at);
 vec3 local=glueFour(2*uMaterialPair+chart,vec4(0.,q.xy,uParams.y+abs(q.z)-HALFPI*uParams.z),false).yzw;
 origin.w+=tick;
 return origin+local.x*esTex(uMaterialFrames,at+1)+local.y*esTex(uMaterialFrames,at+2)+local.z*esTex(uMaterialFrames,at+3);
}
vec4 materialNodeEvent(int id,vec3 q,int f,int chart){
 if(chart<2&&id<uSolidSize.x&&f>=uWorldWindow[chart]&&f<uWorldWindow[chart]+uWorldWindow.z){
  int slot=chart*uWorldWindow.z+f%uWorldWindow.z;
  vec4 event=esTex(uWorldNodes,slot*uWorldWindow.w+id);event.w+=float(f-uSolidFrame);return event;
 }
 return esEvent(q,f,chart);
}
vec2 materialFrameTimes(int chart,int f,vec3 low,vec3 high){
 float tick=float(f-uSolidFrame);
 if(chart==2)return vec2(tick);
 int at=5*(chart*uSolidSize.y+f);
 vec4 origin=esTex(uMaterialFrames,at);
 vec3 slope=esTex(uMaterialFrames,at+4).xyz;
 vec3 a=(low-origin.xyz)*slope,b=(high-origin.xyz)*slope;
 return vec2(tick+origin.w)+vec2(dot(min(a,b),vec3(1.)),dot(max(a,b),vec3(1.)));
}
// Branch-free four-dimensional slab clipping. A zero direction is handled
// explicitly; no 0*infinity and no loop with four dependent divisions.
bool esBox(vec4 X,vec4 K,vec4 lo,vec4 hi,float limit,out float enter,out float leave){
 if(matCurve){
  vec4 a=X+matLow,b=X+matHigh;enter=0.;leave=min(limit,matLength);
  return !any(greaterThan(lo,hi))&&!any(greaterThan(lo,b+vec4(2.e-6)))&&!any(lessThan(hi,a-vec4(2.e-6)));
 }
 bvec4 zero=lessThan(abs(K),vec4(1.e-25));
 if(any(greaterThan(lo,hi))||any(bvec4(zero.x&&(X.x<lo.x||X.x>hi.x),zero.y&&(X.y<lo.y||X.y>hi.y),zero.z&&(X.z<lo.z||X.z>hi.z),zero.w&&(X.w<lo.w||X.w>hi.w)))){enter=0.;leave=-1.;return false;}
 vec4 inv=1./mix(K,vec4(1.),zero),a=(lo-X)*inv,b=(hi-X)*inv;
 vec4 near=mix(min(a,b),vec4(-FAR),zero),far=mix(max(a,b),vec4(FAR),zero);
 enter=max(0.,max(max(near.x,near.y),max(near.z,near.w)));
 leave=min(limit,min(min(far.x,far.y),min(far.z,far.w)));return leave>=enter;
}



// Each prism simplex contains one material worldline edge g. Eliminate its
// time coordinate first: the remaining problem is one ordinary 3D ray/plane
// intersection, with analytic barycentric inequalities. No matrix inversion.
bool esSimplex(int part,vec4 X,vec4 K,vec4 A,vec4 B,vec4 C,vec4 D,float limit,out float hit,out vec4 weights,out vec3 normal){
 vec4 e,f,g;if(part==0){e=B-A;f=C-A;g=D-C;}else if(part==1){e=B-A;f=D-C;g=C-B;}else{e=C-B;f=D-B;g=B-A;}
 if(!(g.w>1.e-12))return false;if(matCurve)return matSimplex(part,X,A,e,f,g,limit,hit,weights,normal);vec3 velocity=g.xyz/g.w,ep=e.xyz-velocity*e.w,fp=f.xyz-velocity*f.w,r=(X-A).xyz-velocity*(X.w-A.w),dir=K.xyz-velocity*K.w,h=cross(dir,fp);float det=dot(ep,h),scale=length(ep)*length(h);if(!(scale>1.e-30)||abs(det)<1.e-8*scale)return false;
 float alpha=dot(r,h)/det;vec3 crossR=cross(r,ep);float beta=dot(dir,crossR)/det;hit=dot(fp,crossR)/det;if(hit<1.e-6||hit>=limit)return false;float u=(X.w-A.w+hit*K.w-alpha*e.w-beta*f.w)/g.w;
 weights=part==0?vec4(1.-alpha-beta,alpha,beta-u,u):part==1?vec4(1.-alpha,alpha-u,u-beta,beta):vec4(1.-u,u-alpha-beta,alpha,beta);normal=cross(ep,fp);return all(greaterThanEqual(weights,vec4(-2.e-5)))&&all(lessThanEqual(weights,vec4(1.00002)));
}
vec3 esPalette(float value,float range){float x=clamp(value/max(range,1.e-30),0.,1.);return clamp(vec3(1.5-abs(4.*x-3.),1.5-abs(4.*x-2.),1.5-abs(4.*x-1.)),0.,1.);}
int esPatchID(int tile,int i){return esInt(uSolidPatch,tile*7+i/4)[i%4];}
ivec3 esSort(ivec3 v){if(v.x>v.y)v.xy=v.yx;if(v.y>v.z)v.yz=v.zy;if(v.x>v.y)v.xy=v.yx;return v;}
void esFields(int tile,vec3 material,int frame,float timeMix,out float strain,out float stress){int p0=esPatchID(tile,0),px=esPatchID(tile,4),py=esPatchID(tile,20);vec3 origin=esMaterial(p0),u=esMaterial(px)-origin,v=esMaterial(py)-origin;vec2 uv=clamp(vec2(dot(material-origin,u)/dot(u,u),dot(material-origin,v)/dot(v,v))*4.,vec2(0.),vec2(3.99999));ivec2 cell=ivec2(floor(uv));uv=fract(uv);strain=0.;stress=0.;for(int j=0;j<uSolidWork.y;j++){int x=j%2,y=j/2,id=esPatchID(tile,cell.x+x+5*(cell.y+y));float weight=(x==0?1.-uv.x:uv.x)*(y==0?1.-uv.y:uv.y);if(uSolidColor==2)strain+=weight*mix(esNode(id,frame).w,esNode(id,frame+1).w,timeMix);if(uSolidColor==1)stress+=weight*mix(esStress(id,frame),esStress(id,frame+1),timeMix);}}
void esCandidate(int part,vec4 X,vec4 K,vec4 a,vec4 b,vec4 c,vec4 d,vec4 z,int chart,inout float best){float hit;vec4 w;vec3 normal;if(!esSimplex(part,X,K,a,b,c,d,best,hit,w,normal))return;float s=dot(z,w),L=HALFPI*uParams.z;if(chart==0&&s> -L+2.e-6||chart==1&&s<L-2.e-6||chart==2&&abs(s)>L+2.e-6)return;solidPart=part;solidWeights=w;solidNormal=normal;best=hit;}
void esTriangle(int tri,ivec3 ids,int lod,int frame,int chart,vec4 X,vec4 K,inout float best){
 vec3 qa=esNode(ids.x,frame).xyz,qb=esNode(ids.y,frame).xyz,qc=esNode(ids.z,frame).xyz,qd=esNode(ids.x,frame+1).xyz,qe=esNode(ids.y,frame+1).xyz,qf=esNode(ids.z,frame+1).xyz;float L=HALFPI*uParams.z,qmin=min(min(qa.z,qb.z),min(min(qc.z,qd.z),min(qe.z,qf.z))),qmax=max(max(qa.z,qb.z),max(max(qc.z,qd.z),max(qe.z,qf.z)));if(chart==0&&qmin> -L||chart==1&&qmax<L||chart==2&&(qmin>L||qmax< -L))return;
 vec4 a=materialNodeEvent(ids.x,qa,frame,chart),b=materialNodeEvent(ids.y,qb,frame,chart),c=materialNodeEvent(ids.z,qc,frame,chart),d=materialNodeEvent(ids.x,qd,frame+1,chart),e=materialNodeEvent(ids.y,qe,frame+1,chart),f=materialNodeEvent(ids.z,qf,frame+1,chart),low=min(min(a,b),min(min(c,d),min(e,f))),high=max(max(a,b),max(max(c,d),max(e,f)));float enter,leave;if(!esBox(X,K,low-vec4(2.e-5),high+vec4(2.e-5),best,enter,leave))return;
 float before=best;
 for(int part=0;part<uSolidWork.x;part++){
  vec4 B=part==2?d:b,C=part==0?c:e,z=part==0?vec4(qa.z,qb.z,qc.z,qf.z):part==1?vec4(qa.z,qb.z,qe.z,qf.z):vec4(qa.z,qd.z,qe.z,qf.z);
  esCandidate(part,X,K,a,B,C,f,z,chart,best);
 }
 if(best<before){solidIDs=ids;solidFrame=frame;solidChart=chart;solidLOD=lod;solidTriangle=tri;solidNearest=true;nearestRow=0;}
}
// Fetch attributes and the emitting material frame only for the final hit.
void esFinish(vec4 X,vec4 K,float hit){int frame=solidFrame,chart=solidChart;ivec3 ids=solidIDs;vec4 w=solidWeights;ivec4 ix=solidPart==0?ivec4(0,1,2,5):solidPart==1?ivec4(0,1,4,5):ivec4(0,3,4,5);vec3 material=vec3(0.),pos=vec3(0.),tw=vec3(0.);float strain=0.,stress=0.,timeMix=0.;for(int j=0;j<uSolidWork.y;j++){int k=ix[j],id=ids[k%3],f=frame+k/3;vec4 q=esNode(id,f);material+=w[j]*esMaterial(id);pos+=w[j]*q.xyz;strain+=w[j]*q.w;if(uSolidColor==1)stress+=w[j]*esStress(id,f);tw[k%3]+=w[j];timeMix+=w[j]*float(k/3);}
 if(solidLOD>=0&&(uSolidColor==1||uSolidColor==2||uSolidColor==4))esFields(solidLOD,material,frame,timeMix,strain,stress);bool cut=solidTriangle>=uSolidCounts.z;solidOpacity=!cut&&uSolidCut.w>.5&&float(uSolidSide)*(material[uSolidAxis]-uSolidCut.x)>1.e-6?uSolidCut.z:1.;
 // Parameterize the material FACE. Its constant normal coordinate lies on a
 // checker boundary (+/- .44): flooring its interpolated value flipped the
 // entire face between the two colours at individual floating-point ULPs.
 // The undeformed triangle also gives a stable projection for cut surfaces.
 if(uSolidColor==0||uSolidColor==3){vec3 ma=esMaterial(ids.x),n=abs(cross(esMaterial(ids.y)-ma,esMaterial(ids.z)-ma));vec2 uv=n.x>=n.y&&n.x>=n.z?material.yz:n.y>=n.z?material.xz:material.xy;float ck=mod(floor((uv.x+.44)/.11)+floor((uv.y+.44)/.11),2.);if(uSolidColor==3){vec2 p=(uv+.44)/.11,d=abs(fract(p+.5)-.5),aa=max(fwidth(p),vec2(.002));float line=1.-min(smoothstep(aa.x,2.*aa.x,d.x),smoothstep(aa.y,2.*aa.y,d.y));solidColor=mix(vec3(.68,.82,.86),vec3(.025,.09,.12),line);}else solidColor=mix(vec3(.22,.35,.43),vec3(.88,.93,.94),ck);}else solidColor=esPalette(uSolidColor==1?stress:strain,uSolidColor==1?uSolidRange.x:uSolidRange.y);
 if((uSolidColor==1||uSolidColor==2||uSolidColor==4)||uRadiometry<=0.||(!uDoppler&&!uColorShift)){solidU=vec4(1.,0.,0.,0.);solidNormal=normalize(solidNormal);return;}vec4 velocity=vec4(0.);for(int j=0;j<uSolidWork.x;j++)velocity+=tw[j]*(esEvent(esNode(ids[j],frame+1).xyz,frame+1,chart)-esEvent(esNode(ids[j],frame).xyz,frame,chart));float dt=velocity.w*uSolidTime.y;vec3 beta=velocity.xyz*(uInvC/dt);
 #ifndef ES_EXTERNAL_ONLY
 if(chart==2){PG G=pgMetric(uMaterialPair,1,vec4(((X.w+hit*K.w)*uSolidTime.y-uSolidTime.z)/uInvC,pos));vec4 v=pgFrame(G,vec4(1.,beta));solidU=v/sqrt(max(1.e-16,-pmDot(v,v)));}else
 #endif
 solidU=vec4(1.,beta)*inversesqrt(max(1.e-16,1.-dot(beta,beta)));solidNormal=normalize(solidNormal);
}

bool esCoarse(int chart,int node,vec4 meta,float lo){if(meta.y>=0.||solidLODFootprint==0.||chart==2)return false;int tile=int(-meta.y-.5)/32;if(tile>=uSolidLODPatches)return false;float bound=solidLODFootprint*max(.01,solidLODDistance+lo)/8.,error=0.;int frame=int(meta.w+.5);for(int j=0;j<=uSolidFineSize.z;j++)error=max(error,esTex(uSolidError,min(frame+j,uSolidSize.y-1)*uSolidLODPatches+tile).x);if(error>=bound)return false;int inner=2*uSolidFineSize.x+node;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;return chart==0?zmax< -L-error:zmin>L+error;}




// A single iterator owns tree, frame and triangle cursors. The expensive
// simplex kernel has ONE call site, shared by the material BVH leaves.
// Inlining nested leaf/frame/triangle functions in FXC multiplies register
// liveness and makes both compilation and first execution disproportionately slow.
void esQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){
 if(sceneChart==2||sceneChart>2||rayPair!=uMaterialPair&&sceneChart!=0)return;
 vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);
 int chart=sceneChart==0?0:2,last=sceneChart==0?1:2,node=0,visits=0;
 int frame=0,endFrame=0,start=0,count=0,leaf=0,index=0,triangles=0,tile=0;
 vec3 frameBoxLow,frameBoxHigh;vec2 rayWindow;float near=0.;bool coarse=false;
 ivec2 list=materialTile();int cursor=0,stop=list.y<0?uSolidFineSize.x:0;
 while(chart<=last){
  int tri,hitFrame,hitChart,lod;ivec3 ids;
  if(index<triangles){
   tri=coarse?start:start+index;hitFrame=frame-1;hitChart=chart;lod=coarse?tile:-1;
   ids=coarse?esSort(ivec3(esPatchID(tile,0),esPatchID(tile,index==0?4:24),esPatchID(tile,index==0?24:20))):esInt(uSolidTriangles,tri).xyz;
   index++;
  }else if(frame<endFrame){
   vec2 t0=materialFrameTimes(chart,frame,frameBoxLow,frameBoxHigh),t1=materialFrameTimes(chart,frame+1,frameBoxLow,frameBoxHigh);
   float timePad=2.e-4+2.e-6*max(max(abs(t0.x),abs(t0.y)),max(abs(t1.x),abs(t1.y)));
   if(max(t0.y,t1.y)<rayWindow.x-timePad||min(t0.x,t1.x)>rayWindow.y+timePad){frame++;continue;}
   float error=tile<uSolidLODPatches?max(esTex(uSolidError,frame*uSolidLODPatches+tile).x,esTex(uSolidError,(frame+1)*uSolidLODPatches+tile).x):FAR;
   coarse=(count==0||count==32)&&tile<uSolidLODPatches&&8.*error<solidLODFootprint*max(.01,solidLODDistance+near);
   if(coarse){int inner=2*uSolidFineSize.x+leaf;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;coarse=chart==0?zmax< -L-error:chart==1?zmin>L+error:false;}
   triangles=coarse?2:count;index=0;frame++;continue;
  }else{
   if(node>=stop||visits>=uSolidLoops){
    if(list.y<0){chart++;node=0;}else{
     if(cursor>=list.y)break;
     vec4 entry=esTex(uMaterialTiles,list.x+cursor++);if(entry.w>best+length(ro-uCamQ)+2.e-5*max(1.,entry.w))break;
     ivec3 ref=ivec3(entry.xyz);
     node=ref.x;stop=ref.y;chart=ref.z;
    }
    visits=0;continue;
   }
   visits++;int ref=chart*uSolidFineSize.x+node;
   vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),meta=esTex(uSolidFine,3*ref+2);
   low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);
   float lo,hi;if(!esBox(X,K,low,high,best,lo,hi)){node=int(meta.z+.5);continue;}
   if(meta.x>=0.){if(!esCoarse(chart,node,meta,lo)){node++;continue;}meta=vec4(meta.y,0.,meta.z,meta.w);}
   leaf=node;node=int(meta.z+.5);near=lo;start=int(-meta.x-.5);count=int(meta.y+.5);tile=start/32;
   int begin=int(meta.w+.5);float ta=X.w+lo*K.w,tb=X.w+hi*K.w,tmin=min(ta,tb),tmax=max(ta,tb);
   frame=begin;endFrame=min(begin+uSolidFineSize.z,uSolidSize.y-1);
   frameBoxLow=low.xyz;frameBoxHigh=high.xyz;
   rayWindow=matCurve?X.w+vec2(matLow.w,matHigh.w):vec2(tmin,tmax);
   triangles=index=0;continue;
  }
  float before=best;esTriangle(tri,ids,lod,hitFrame,hitChart,X,K,best);if(matCurve&&best<before)matBound(best/matLength);
 }
}

uniform int uRimEnabled,uRimNodes,uRimRootCount,uRimRootOffset,uRimRoots[80];
uniform vec3 uRimTime; // observer seconds, first/last VALID saved seconds
uniform highp sampler2D uRimPlanes;
uniform highp sampler2D uRimSlices;
uniform highp sampler2D uRimGrid;
uniform int uRimBins;
bool rmValid(int chart,vec4 label,vec3 q){
 float L=HALFPI*uParams.z;
 if(chart==0)return label.x<=-L+2.e-6;
 if(chart==1)return label.x>=L-2.e-6;
 if(abs(label.x)>L+2.e-6)return false;
 if(chart==2||chart==3)return label.z<=2.e-6&&(chart==2?label.y>=-2.e-6:label.y<=2.e-6)&&dot(q.xy,q.xy)<=uParams.x*uParams.x+4.e-6;
 return label.z>=-2.e-6&&abs(q.y)<=HALFPI+2.e-6;
}
void rmQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){
 if(sceneChart>3||rayPair!=0&&sceneChart!=0||uRimNodes==0)return;
 vec4 X=vec4(ro,uRimTime.x+rayTime*uInvC),K=vec4(rd,rayDT*uInvC);
 if(sceneChart==3)X.z=mod(X.z+PI,2.*PI)-PI;
 if(matCurve)matPrepare(uInvC);
 int first=sceneChart==0?0:sceneChart+1,last=sceneChart==0?1:first;
 int winner=-1,winPart=0;vec4 winWeights;vec3 winNormal;
 ivec2 list=materialTile();int countRoots=list.y<0?uRimRootCount:list.y;
 for(int root=0;root<countRoots;root++){
  int chart,node,end,bank=-1,bin=-1;vec2 interval;
  ivec3 cell,dim,advance;vec3 next,deltaCell;int gridBase=0;float cellEntry=0.,gridEnd=0.;
  if(list.y>=0){
   vec4 entry=esTex(uMaterialTiles,list.x+root);
   if(entry.w>best+length(ro-uCamQ)+2.e-5*max(1.,entry.w))break;
   ivec3 ref=ivec3(entry.xyz);node=ref.x;end=ref.y;chart=ref.z;
  }else{
   chart=root%5;if(chart<first||chart>last)continue;
   node=uRimRoots[root];if(node<0)continue;end=int(esTex(uSolidFine,3*node+2).z+.5);
   if(uRimBins>0){
    vec4 lo=esTex(uSolidFine,3*node),hi=esTex(uSolidFine,3*node+1);
    float t0,t1;if(!esBox(X,K,lo,hi,best,t0,t1))continue;
    vec2 timeRange=matCurve?X.w+vec2(matLow.w,matHigh.w):X.w+K.w*vec2(t0,t1);
    interval=vec2(lo.w,hi.w);float pad=5.e-7*max(1.,max(abs(lo.w),abs(hi.w)));
    vec2 bounds=vec2(min(timeRange.x,timeRange.y)-pad,max(timeRange.x,timeRange.y)+pad);
    if(hi.w>lo.w){
     vec2 range=clamp((bounds-lo.w)*float(uRimBins)/(hi.w-lo.w),0.,float(uRimBins));
     int b=min(int(.5*(range.x+range.y)),uRimBins-1);
     if(range.x>=float(b)-.05&&range.y<=float(b+1)+.05){bin=b;bank=uRimNodes*b;}
    }
    if(bank>=0&&chart<2&&!matCurve){
     int header=2*((root+uRimRootOffset)*uRimBins+bin);vec4 base=esTex(uRimGrid,header);
     if(base.w>0.){
      vec4 desc=esTex(uRimGrid,header+1);dim=ivec3(desc.xyz);gridBase=int(desc.w);
      vec4 low=esTex(uRimSlices,2*(bank+node)),high=esTex(uRimSlices,2*(bank+node)+1);
      if(!esBox(X,K,vec4(low.xyz,interval.x),vec4(high.xyz,interval.y),best,cellEntry,gridEnd))continue;
      cell=clamp(ivec3(floor((X.xyz-base.xyz+cellEntry*K.xyz)/base.w)),ivec3(0),dim-1);advance=ivec3(sign(K.xyz));
      vec3 edge=base.xyz+(vec3(cell)+step(vec3(0.),K.xyz))*base.w;
      bvec3 parallel=equal(K.xyz,vec3(0.));vec3 inv=1./mix(K.xyz,vec3(1.),parallel);
      next=mix((edge-X.xyz)*inv,vec3(FAR),parallel);deltaCell=base.w*abs(inv);
     }
    }
   }
  }
  for(int visit=0;visit<uRimNodes;visit++){
   int begin,count;
   if(gridBase>0){
    if(any(lessThan(cell,ivec3(0)))||any(greaterThanEqual(cell,dim))||cellEntry>min(best,gridEnd)+2.e-5*max(1.,abs(cellEntry)))break;
    vec2 span=esTex(uRimGrid,gridBase+cell.x+dim.x*(cell.y+dim.y*cell.z)).xy;
    begin=int(span.x);count=int(span.y);
    int axis=next.x<=next.y&&next.x<=next.z?0:next.y<=next.z?1:2;
    cellEntry=next[axis];cell[axis]+=advance[axis];next[axis]+=deltaCell[axis];
   }else{
   if(node>=end)break;
   vec4 low,high;
   if(bank>=0){
    low=esTex(uRimSlices,2*(bank+node));high=esTex(uRimSlices,2*(bank+node)+1);low.w=interval.x;high.w=interval.y;
   }else{low=esTex(uSolidFine,3*node);high=esTex(uSolidFine,3*node+1);}
   vec4 meta=esTex(uSolidFine,3*node+2);float enter,leave;
   if(!esBox(X,K,low,high,best,enter,leave)){node=int(meta.z+.5);continue;}
   count=int(meta.y+.5);if(count==0){node++;continue;}
   begin=int(meta.x+.5);node=int(meta.z+.5);
   }
   for(int j=0;j<count;j++){
    int tri=begin+j;if(gridBase>0)tri=int(esTex(uRimGrid,tri>>2)[tri&3]);int base=6*tri;
    vec4 a=esTex(uSolidQ,base),delta=X-a;float dt=esTex(uSolidQ,base+3).w-a.w;
    float radius=esTex(uSolidStress,base).w;
    if(radius>0.){
     vec3 c0=esTex(uSolidQ,base+2).xyz,c1=esTex(uSolidQ,base+5).xyz;
     vec3 velocity=(c1-c0)/dt,offset=X.xyz-c0-velocity*(X.w-a.w),v=K.xyz-velocity*K.w;
     float vv=dot(v,v);if(vv==0.)continue;
     float mid=-dot(offset,v)/vv;vec3 perpendicular=offset+mid*v;
     float h2=radius*radius-dot(perpendicular,perpendicular);if(h2<0.)continue;
     float halfChord=sqrt(h2/vv);
     for(int side=0;side<2;side++){
      float u=mid+(side==0?-halfChord:halfChord),event=X.w+u*K.w,t=(event-a.w)/dt;
      if(u<1.e-6||u>=best||t<0.||t>1.||event<uRimTime.y||event>uRimTime.z)continue;
      best=u;winner=tri;winPart=2;winWeights=vec4(1.-t,t,0.,0.);winNormal=normalize(perpendicular+(u-mid)*v);
     }
     continue;
    }
    for(int part=0;part<3;part++){
     int row=9*tri+3*part;vec4 plane=esTex(uRimPlanes,row);
     float offset=dot(plane,delta);vec3 roots;int n;
     if(matCurve){
      vec4 poly=vec4(offset,dot(plane,matC1),dot(plane,matC2),dot(plane,matC3));
      float u=min(1.,best/matLength);vec3 c=poly.yzw*vec3(u,u*u,u*u*u);
      vec4 control=offset+vec4(0.,c.x/3.,(2.*c.x+c.y)/3.,dot(c,vec3(1.)));
      float pad=2.e-6*(dot(abs(plane),abs(delta))+dot(abs(c),vec3(1.)));
      if(all(greaterThan(control,vec4(pad)))||all(lessThan(control,vec4(-pad))))continue;
      n=matRoots(poly,roots);
     }else{
      float denom=dot(plane,K);if(denom==0.)continue;
      roots.x=-offset/denom;n=1;
     }
     for(int i=0;i<n;i++){
     float u=roots[i],hit=matCurve?u*matLength:u;
     if(!(hit>=1.e-6&&hit<best)||(matCurve&&u>1.))continue;
     vec4 r=delta+(matCurve?u*(matC1+u*(matC2+u*matC3)):hit*K);
     float alpha=dot(esTex(uRimPlanes,row+1),r),beta=dot(esTex(uRimPlanes,row+2),r),t=r.w/dt;
     vec4 weights=part==0?vec4(1.-alpha-beta,alpha,beta-t,t):part==1?vec4(1.-alpha,alpha-t,t-beta,beta):vec4(1.-t,t-alpha-beta,alpha,beta);
     if(any(lessThan(weights,vec4(-2.e-5)))||any(greaterThan(weights,vec4(1.00002))))continue;
     ivec4 ix=part==0?ivec4(0,1,2,5):part==1?ivec4(0,1,4,5):ivec4(0,3,4,5);
     vec4 label=vec4(0.),point=vec4(0.);for(int k=0;k<4;k++){label+=weights[k]*esTex(uSolidStress,base+ix[k]);point+=weights[k]*esTex(uSolidQ,base+ix[k]);}
     if(point.w<uRimTime.y||point.w>uRimTime.z||!rmValid(chart,label,point.xyz))continue;
     winner=tri;winPart=part;winWeights=weights;winNormal=plane.xyz;best=hit;
     if(matCurve)matBound(u);
     }
    }
   }
  }
 }
 if(winner<0)return;
 int base=6*winner;ivec4 ix=winPart==0?ivec4(0,1,2,5):winPart==1?ivec4(0,1,4,5):ivec4(0,3,4,5);
 vec4 attr=vec4(0.),fields=vec4(0.),point=vec4(0.);vec3 tw=vec3(0.);
 for(int k=0;k<4;k++){int id=base+ix[k];float w=winWeights[k];attr+=w*esTex(uSolidMaterial,id);fields+=w*esTex(uSolidError,id);point+=w*esTex(uSolidQ,id);tw[ix[k]%3]+=w;}
 vec4 velocity=vec4(0.);for(int k=0;k<3;k++)velocity+=tw[k]*(esTex(uSolidQ,base+k+3)-esTex(uSolidQ,base+k));
 vec3 beta=velocity.xyz*(uInvC/velocity.w);vec4 U=vec4(1.,beta);vec3 N=winNormal;
 solidHitK=matCurve?matDerivative(best):vec4(rayDT,rd);
 if(sceneChart!=0){PG G=pgMetric(rayPair,sceneChart,vec4((point.w-uRimTime.x)/uInvC,point.xyz));U=pgFrame(G,U);N/=G.sc;solidHitK=pgFrame(G,solidHitK);}
 float norm=-pmDot(U,U);if(!(norm>0.))return;
 solidU=U*inversesqrt(norm);solidNormal=normalize(N);solidNearest=true;nearestRow=0;solidOpacity=1.;
 if(fields.z>.5)solidColor=(uSolidColor==1||uSolidColor==2||uSolidColor==4)?esPalette(0.,uSolidColor==1?uSolidRange.x:uSolidRange.y):vec3(1.,.48,.12);
 else if(uSolidColor==1)solidColor=esPalette(fields.y,uSolidRange.x);
 else if(uSolidColor==2)solidColor=esPalette(abs(attr.w),uSolidRange.y);
 else if(uSolidColor==4)solidColor=mix(vec3(.16,.65,.85),vec3(1.,.15,.06),fields.x);
 else{
  vec3 ma=esTex(uSolidMaterial,base).xyz,normal=abs(cross(esTex(uSolidMaterial,base+1).xyz-ma,esTex(uSolidMaterial,base+2).xyz-ma));
  vec2 uv=normal.x>=normal.y&&normal.x>=normal.z?attr.yz:normal.y>=normal.z?attr.xz:attr.xy;
  float checker=mod(floor((uv.x+.44)/.11)+floor((uv.y+.44)/.11),2.);solidColor=mix(vec3(.22,.35,.43),vec3(.88,.93,.94),checker);
  if(uSolidColor==3){vec2 p=(uv+.44)/.11,edge=abs(fract(p+.5)-.5),aa=max(fwidth(p),vec2(.002));float line=1.-min(smoothstep(aa.x,2.*aa.x,edge.x),smoothstep(aa.y,2.*aa.y,edge.y));solidColor=mix(vec3(.68,.82,.86),vec3(.025,.09,.12),line);}
 }
}

void esSurface(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){if(uRimEnabled!=0){rmQuery(sceneChart,ro,rd,rayTime,rayDT,best);return;}if(uSolidSize.x==0)return;if(matCurve)matPrepare(uInvC/uSolidTime.y);esQuery(sceneChart,ro,rd,rayTime,rayDT,best);solidHitK=matCurve?matDerivative(best):vec4(rayDT,rd);if(solidNearest){vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);if(matCurve){float u=best/matLength;X+=u*(matC1+u*(matC2+u*matC3));K=vec4(0.);}if(sceneChart!=0){vec3 point=matCurve?X.xyz:ro+best*rd;float eventTime=matCurve?(X.w*uSolidTime.y-uSolidTime.z)/uInvC:rayTime+best*rayDT;solidHitK=pgFrame(pgMetric(rayPair,sceneChart,vec4(eventTime,point)),solidHitK);}esFinish(X,K,matCurve?0.:best);}}
bool esDataColor(){return solidNearest&&(uSolidColor==1||uSolidColor==2||uSolidColor==4);}
void esShade(vec4 K,float rayScale,out vec3 color,out float sourceEnergy){float light=.32+.68*abs(dot(solidNormal,normalize(vec3(-.4,.85,.3))));color=solidColor*light;sourceEnergy=(uSolidColor==1||uSolidColor==2||uSolidColor==4)?1.:emitterFrequency(solidHitK,solidU,rayScale);}

void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy){
  if(solidNearest){esShade(K,rayScale,color,sourceEnergy);return;}
  int row=nearestRow;float reading=nearestReading;
  vec3 localN=nearestNormal,d=nearestDirection;
  vec4 meta=obj(row,7),info=obj(row,6);int shape=int(info.w+.5);
  vec3 pos=nearestPosition,base=info.xyz;
  vec3 viewDirection=unit(d);
  float distance=pathLength+hit;
  float fp=max(.001,distance*uTanHalfFov/uResolution.x);
  if(shape==0||shape==2)base=boxChecker(pos,localN,obj(row,5).xyz,base,fp/max(abs(dot(localN,viewDirection)),.12));
  if(shape==0)base=clockColor(pos,localN,obj(row,5).xyz,reading,base,fp);
  if(shape==1&&meta.y>.5&&meta.y<1.5)base*=mix(.22,1.,step(0.,sin(atan(localN.z,localN.x)*12.)*sin(acos(clamp(localN.y,-1.,1.))*10.)));
  if(shape==1&&meta.y>1.5){
    // Both mouths use the same local face sign. Front-to-front gluing makes
    // the cap seen after crossing and turning around retain its color.
    float edge=min(.08,max(.002,fp/max(obj(row,5).z,.001)));
    vec3 cap=localN.z>=0.?vec3(1.,.52,.035):vec3(.025,.46,1.);
    base=mix(info.xyz,cap,smoothstep(.34-edge,.34+edge,abs(localN.z)));
  }
  if(shape==5){float glyph=nearestAttached?nearestAttachedGlyph:(abs(pos.z)>obj(row,5).z*.2401?sign(pos.z):0.);if(glyph!=0.)base=glyph>0.?vec3(1.,.52,.035):vec3(.025,.46,1.);}
  if(shape==4){
    float cell=max(obj(row,5).x,.01),checker=mod(floor(pos.x/cell)+floor(pos.z/cell),2.);
    checker=mix(checker,.5,smoothstep(cell*.12,cell*.6,fp));
    vec3 quad=pos.x>=0.?(pos.z>=0.?vec3(.90,.15,.09):vec3(.46,.10,.86)):(pos.z>=0.?vec3(.60,.82,.04):vec3(.02,.57,.76));
    base=quad*mix(.20,.52,checker);
    vec2 grid=abs(fract(pos.xz/cell+.5)-.5)*cell;
    float line=1.-smoothstep(.012*cell,.012*cell+fp,min(grid.x,grid.y));base=mix(base,quad*.8,line*.65);
    float ax=1.-smoothstep(.025*cell,.025*cell+fp,min(abs(pos.x),abs(pos.z)));base=mix(base,vec3(.8),ax*.75);
  }
  // This is illustrative lighting, not a second light-ray simulation. Keep its
  // direction in material coordinates across every atlas copy of the body.
  // Both the normal and view direction are in that same comoving frame.
  color=shadeLit(base,localN,viewDirection,distance,shape==1?.24:.65,unit(obj(row,12).xyz));
  if(shape==0){vec3 emissive=max(base-vec3(1.),vec3(0.));color+=emissive;}

  sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale);
}
vec3 cycleCoordinates(vec3 p,vec4 rotation,float cycles){
  float angle=mod(-cycles*rotation.w,2.*PI),c=cos(angle),s=sin(angle);vec3 axis=rotation.xyz;
  return p*c+cross(axis,p)*s+axis*dot(axis,p)*(1.-c);
}
// glyph=0 is the pair-colored plate; +/-1 is the raised letter on that side.
// A distance-tolerance hit lies outside the exact surface, so its z alone
// cannot reliably distinguish the plate from the lettering.
struct PD{float d;vec3 n;float glyph;};
PD pmBoxDistance(vec3 p,vec3 h){vec3 d=abs(p)-h,outer=max(d,vec3(0.));PD r;r.glyph=0.;r.d=length(outer)+min(max(d.x,max(d.y,d.z)),0.);if(length(outer)>1.e-12)r.n=normalize(outer)*sign(p);else{r.n=vec3(0.);int j=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);r.n[j]=p[j]<0.?-1.:1.;}return r;}
PD pmMarkerDistance(int row,vec3 p){vec4 info=obj(row,6),sz=obj(row,5);if(info.w<2.){PD r;r.glyph=0.;r.d=length(p)-sz.x;r.n=p/max(length(p),1.e-12);return r;}PD best=pmBoxDistance(p,vec3(sz.xy,sz.z*.24));float scale=sz.x/.19;int count=obj(row,7).y>.5?10:3,start=count==10?3:0;
 for(int part=0;part<2*count;part++){float side=part<count?-1.:1.;int stroke=start+part%count;vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);vec2 ax=axis.xy*vec2(side,1.),perp=vec2(-ax.y,ax.x),d=p.xy-bar.xy*vec2(side,1.)*scale;vec3 q=vec3(dot(d,ax),dot(d,perp),p.z-side*sz.z*.62);PD candidate=pmBoxDistance(q,vec3(bar.zw*scale,sz.z*.38));if(candidate.d<best.d){best.d=candidate.d;best.n=vec3(candidate.n.x*ax+candidate.n.y*perp,candidate.n.z);best.glyph=side;}}return best;
}
bool pmMarkerTube(int row,int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(uProperMeta[m].x>.5){vec3 v=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=v*X.x;K.yzw-=v*K.x;}return pmBox(X,K,obj(row,16),obj(row,17),cutoff,lo,hi);}
// Affine tails are ordinary host-generated object segments.
void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){int m=int(obj(row,13).y+.5);vec3 offset=obj(row,14).xyz;float lo=FAR,hi=-FAR,a,b;vec4 info=uProperRanges[m];if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;}
 if(hi<lo)return;float l=lo,tauSeed=0.;
 // A steady centre has affine Fermi time. Evaluate its frame once; transport
 // local points and tangents by Rodrigues rotation inside the shared query.
 // Reuse the ray's storage for the local affine ray. Its world values are
 // no longer needed in this branch.
 bool steady=uProperSteady[m]!=0;vec3 omega=vec3(0.),axis=vec3(0.,0.,1.);float rate=0.,curvature=0.;
 if(steady){PM base;X=pmLocate(m,X+lo*K,base);K=pmInverse(base,K);omega=base.w;float w=length(omega);if(w>0.)axis=omega/w;rate=w*K.x;curvature=2.*w*length(K.yzw)*abs(K.x)+rate*rate*(length(X.yzw)+(hi-lo)*length(K.yzw));}
 for(int step=0;step<uProperLimits.z;step++){if(l>hi||l>=best)break;PM P;vec4 local,dk;
  if(steady){float t=l-lo;local=vec4(X.x+t*K.x,pmRotate(X.yzw+t*K.yzw,axis,-rate*t));dk=vec4(K.x,pmRotate(K.yzw,axis,-rate*t)-cross(omega,local.yzw)*K.x);}
  else{local=pmLocateSeed(m,X+l*K,P,tauSeed,step>0&&uProperMeta[m].y<.5);dk=pmCoordinateK(P,local.yzw,K);}
  vec3 p=local.yzw-offset;PD measured=pmBoxDistance(p,obj(row,5).xyz*1.8);bool outer=measured.d>=.02;if(!outer)measured=pmMarkerDistance(row,p);float d=measured.d;
  if(d<2.e-5){if(steady)P=pmAt(m,local.x);vec3 n=measured.n;vec4 U=P.F*vec4(1.+dot(P.a,local.yzw),cross(P.w,local.yzw));float n2=-pmDot(U,U);if(n2<=1.e-6)return;nearestRow=row;nearestPosition=p;nearestAttachedGlyph=measured.glyph;nearestNormal=n;nearestDirection=dk.yzw;nearestReading=local.x;nearestAttached=true;nearestAttachedU=U/sqrt(n2);best=l;return;}
  float limit=steady?hi-l+2.e-6:min(hi-l+2.e-6,.4/max(length(K),1.e-5)),advance=max(2.e-6,min(limit,d/max(2.*length(dk.yzw),1.e-6)));if(outer||obj(row,6).w<2.)advance=max(advance,steady?.95*pmSeparatedSpan(d,dot(measured.n,dk.yzw),curvature,limit):pmSupportSpan(m,P,local.yzw,K,dk,d,dot(measured.n,dk.yzw),limit));l+=advance;tauSeed=local.x+dk.x*advance;
 }
}


float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){
  float best=FAR;
  vec4 X=vec4(rayTime,ro),K=vec4(rayDT,rd);
  solidNearest=false;nearestRow=-1;int nextRow=chart==3?uObjectCount:uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;
  while(nextRow<uObjectCount){
    int row=nextRow;
    vec4 meta=obj(row,7);int following=int(meta.w+.5);
    vec4 repeatData=obj(row,13);
    if(repeatData.x<0.){nextRow=following;copy=-1;pmMarkerHit(row,X,K,best);continue;}
    vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);
    float cycle=0.;
    if(repeatData.x>0.){
      cycle=floor((rayTime+rayDT*max(0.,dot(obj(row,14).xyz-ro,rd))-O.x)/repeatData.x)+float(copy);
      copy++;if(copy>1){nextRow=following;copy=-1;}
    }else {nextRow=following;copy=-1;}
    vec4 X=vec4(rayTime-cycle*repeatData.x,ro);
    objectReadingOffset=cycle*repeatData.y;
    vec4 offset=X-O;
    float tau0=sz.w-mdot4(U,offset),tauD=-mdot4(U,K);int shape=int(info.w+.5);
    vec2 life=obj(row,11).xy;float elapsed=tau0-sz.w;
    if(abs(tauD)<1.e-12){if(elapsed<life.x||elapsed>life.y)continue;}
    else {float a=(life.x-elapsed)/tauD,b=(life.y-elapsed)/tauD;if(max(a,b)<0.||min(a,b)>best)continue;}
    // The worldtube fits inside a lab-frame sphere at each simultaneous time:
    // Lorentz contraction can only shrink this enclosing rest-frame sphere.
    // Reject rays before fetching the material tetrad or rotating loop copies.
    if(shape!=4){
      vec3 velocity=U.yzw/U.x,relative=offset.yzw-velocity*offset.x,direction=K.yzw-velocity*K.x;
      float a=dot(direction,direction),b=dot(relative,direction),radius2=dot(sz.xyz,sz.xyz);
      float closest=a>1.e-24?clamp(-b/a,0.,best):0.;vec3 miss=relative+closest*direction;
      if(dot(miss,miss)>radius2*(1.+2.e-5)+1.e-8)continue;
    }
    vec4 E0=obj(row,2),E1=obj(row,3),E2=obj(row,4);
    vec3 p=vec3(mdot4(E0,offset),mdot4(E1,offset),mdot4(E2,offset));
    vec3 d=vec3(mdot4(E0,K),mdot4(E1,K),mdot4(E2,K));
    vec4 rotation=obj(row,15);if(rotation.w!=0.){p=cycleCoordinates(p,rotation,cycle);d=cycleCoordinates(d,rotation,cycle);}
    if(shape==4){
      if(abs(d.y)>1.e-12)acceptObjectHit(row,-p.y/d.y,vec3(0.,-sign(d.y),0.),p,d,X,K,tau0,tauD,best);
      continue;
    }
    // One cheap worldtube bounding sphere rejects most rows before slab / glyph work.
    float bound=length(sz.xyz),aa=dot(d,d),bb=dot(p,d),cc=dot(p,p)-bound*bound;
    float disc=bb*bb-aa*cc;
    if(disc<0.||(-bb+sqrt(max(disc,0.)))<=0.)continue;
    if(shape==1){
      vec2 roots=quadraticRoots(aa,bb,dot(p,p)-sz.x*sz.x);
      for(int k=0;k<2;k++){float t=roots[k];acceptObjectHit(row,t,unit(p+t*d),p,d,X,K,tau0,tauD,best);}
    }else if(shape==5){
      portalLabelHit(row,p,d,sz.xyz,meta.y>.5,X,K,tau0,tauD,best);
    }else if(shape==3){
      float radius=sz.x/3.,neck=.42*sz.z,tip=sz.z,tail=-sz.z,coneH=tip-neck,coneSlope=sz.x/coneH;
      vec2 roots=quadraticRoots(dot(d.xy,d.xy),dot(p.xy,d.xy),dot(p.xy,p.xy)-radius*radius);
      for(int k=0;k<2;k++){float t=roots[k],z=p.z+t*d.z;if(z>=tail&&z<=neck)acceptObjectHit(row,t,vec3(unit(vec3(p.xy+t*d.xy,0.)).xy,0.),p,d,X,K,tau0,tauD,best);}
      float s2=coneSlope*coneSlope,z0=tip-p.z;
      roots=quadraticRoots(dot(d.xy,d.xy)-s2*d.z*d.z,dot(p.xy,d.xy)+s2*z0*d.z,dot(p.xy,p.xy)-s2*z0*z0);
      for(int k=0;k<2;k++){float t=roots[k];vec3 hit=p+t*d;if(hit.z>=neck&&hit.z<=tip)acceptObjectHit(row,t,unit(vec3(hit.xy,s2*(tip-hit.z))),p,d,X,K,tau0,tauD,best);}
      if(abs(d.z)>1.e-12){
        float t=(tail-p.z)/d.z;if(length(p.xy+t*d.xy)<=radius)acceptObjectHit(row,t,vec3(0.,0.,-1.),p,d,X,K,tau0,tauD,best);
        t=(neck-p.z)/d.z;float r=length(p.xy+t*d.xy);if(r>=radius&&r<=sz.x)acceptObjectHit(row,t,vec3(0.,0.,-1.),p,d,X,K,tau0,tauD,best);
      }
    }else{
      vec2 times;vec3 nearN,farN;
      if(!bodySlab(p,d,sz.xyz,times,nearN,farN)||times.x>=best)continue;
      acceptObjectHit(row,times.x,nearN,p,d,X,K,tau0,tauD,best);
      acceptObjectHit(row,times.y,farN,p,d,X,K,tau0,tauD,best);
    }
  }
  float solidBest=min(best,solidRayLimit);esSurface(chart,ro,rd,rayTime,rayDT,solidBest);if(solidNearest)best=min(best,solidBest);return best;
}


// Query every visible layer inside ONE accepted transport segment. The ray
// integrator's endpoint and tangent are never replaced by a material hit.
bool materialQueryFailed=false;
float materialSegment(int chart,vec3 origin,vec3 direction,float time,float temporal,float limit,float scale,out vec4 hitK){
 bool curved=matCurve;float length0=matLength,offset=0.;
 vec4 start0=matStart,end0=matEnd,d0=matD0,d1=matD1;
 vec4 A=vec4(0.),B=vec4(0.);
 if(curved){A=3.*(end0-start0)/length0-2.*d0-d1;B=d0+d1-2.*(end0-start0)/length0;}
 materialQueryFailed=false;
 for(int layer=0;layer<uBudget;layer++){
  vec4 point=vec4(time,origin)+offset*vec4(temporal,direction),tangent=vec4(temporal,direction);
  if(curved){float u=offset/length0;point=start0+offset*(d0+u*(A+u*B));tangent=d0+u*(2.*A+3.*u*B);matStart=point;matD0=tangent;matEnd=end0;matD1=d1;matLength=length0-offset;}
  solidRayLimit=limit-offset;
  // Ordinary primitives retain their existing endpoint-chord query. Material
  // primitives use matStart/End/D0/D1 inside the shared scene query instead.
  vec4 queryK=curved?(end0-point)/(length0-offset):tangent;
  float hit=scene4(chart,point.yzw,queryK.yzw,point.x,queryK.x);
  hitK=solidNearest&&curved?matDerivative(hit):queryK;
  if(!solidNearest||solidOpacity>=.9999||hit>=solidRayLimit)return hit<FAR*.5?offset+hit:FAR;
  vec3 color;float energy;esShade(hitK,scale,color,energy);
  if(uRadiometry>0.&&!esDataColor()){
   vec3 unshifted=color;float D=1./max(energy,1.e-8);
   if(uColorShift)color=shiftRGB(color,D);
   if(uDoppler)color*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);
   color=mix(unshifted,color,uRadiometry);
  }
  solidAccum+=solidTransmission*solidOpacity*color;solidTransmission*=1.-solidOpacity;
  offset+=hit+3.e-5;
  if(offset>=limit){solidNearest=false;nearestRow=-1;return FAR;}
 }
 materialQueryFailed=true;return FAR;
}

void main(){
  vec2 pixel=(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution.x;
  vec3 n=normalize(vec3(pixel*uTanHalfFov,1.));
  vec4 past=-uCamU+n.x*uCamRight+n.y*uCamUp+n.z*uCamForward;
  float energy=-past.x;
  if(uCamU.x>32.){
    // Algebraically the SAME four-tetrad projection, without subtracting two
    // O(gamma) values to obtain an O(1/gamma) forward light-cone component.
    vec3 restN=unit(uCamRest*n),u=uCamU.yzw;
    float speed=safeLength(u),gamma=uCamU.x,small=1./(gamma+speed);
    vec3 axis=u/speed,diff=restN-axis;
    float oneMinusCos=.5*dot(diff,diff);
    vec3 transverse=restN-dot(restN,axis)*axis;
    energy=small+speed*oneMinusCos;
    past=vec4(-energy,transverse+(small-gamma*oneMinusCos)*axis);
  }
  // k = -(1-blend) U + n^i E_i. Its norm rises continuously from 0 to +1.
  past+=uRayMix*uCamU;energy=-past.x;
  if((uRayMix==0.&&!(energy>0.))||!finite3(past.yzw)||!finite1(past.x)) {outColor=vec4(1.,0.,1.,1.);return;}
  vec3 v=unit(past.yzw),q=uCamQ,p=vec3(0.);int chart=uCamChart;rayPair=uCamPair;
  float rayScale=safeLength(past.yzw),rayDT=past.x/rayScale,rayTime=uCamTime,sourceEnergy=1.;

  vec3 col=vec3(0.);bool done=true,failed=false,singular=false,unresolvedMouth=false;
  float lengthRay=0.,rimLength=0.,maxError=0.,shadeLength=0.;int events=0,rimSteps=0,coneSteps=0,totalSteps=1;
  solidDirect=true;solidLODFootprint=dot(uCamU.yzw,uCamU.yzw)<1.e-18?.3*uTanHalfFov/uResolution.x:0.;
  nearestAttached=false;nearestReading=0.;nearestAttachedGlyph=0.;
  vec4 shadeK;float shadeDistance=materialSegment(0,q,v,rayTime,rayDT,FAR,rayScale,shadeK);
  if(materialQueryFailed)discard;
  mouthUnresolvedDistance=FAR;
  for(int m=0;m<uMouthCount;m++){
   float portal=pmHit(q,v,rayTime,rayDT,m,shadeDistance);
   if(portal<shadeDistance||mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=shadeDistance)discard;
  }
  if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
  if(shadeDistance<FAR*.5)lengthRay=shadeDistance;
  if(done&&nearestRow>=0)shadeObjectHit(shadeK,rayScale,shadeLength,shadeDistance,col,sourceEnergy);
  if(uDebug==6){outColor=vec4(rayTime,q);return;}
  if(uDebug==7){outColor=vec4(rayDT,v)*rayScale;return;}
  // Mutually exclusive visible statuses: unresolved singular / NaN / budget / complete.
  if(singular)col=vec3(1.,.48,.015);
  else if(unresolvedMouth)col=vec3(1.,.75,.04);
  else if(failed)col=vec3(1.,0.,1.);
  else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}
  else{
    col=mix(col,col*.65+vec3(.015,.22,.23),uTint*(1.-exp(-rimLength/max(uParams.x,.01))));
    if(uRadiometry>0.&&!esDataColor()){
      vec3 unshifted=col;
      float D=1./max(sourceEnergy,1.e-8);
      if(uColorShift)col=shiftRGB(col,D);
      if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);
      col=mix(unshifted,col,uRadiometry);
    }
  }
  if(done)col=solidAccum+solidTransmission*col;
  if(uDebug==1&&!singular&&!unresolvedMouth&&!failed)col=vec3(float(rimSteps)/float(uBudget),float(events)/12.,done?.2:.8);
  if(uDebug==2&&!singular&&!unresolvedMouth&&!failed){float e=clamp((log(max(maxError,1.e-10))/log(10.)+8.)/6.,0.,1.);col=vec3(e,.45*(1.-e),1.-e);}
  if(uDebug==3&&done)col=.5+.5*unit(v);
  if(uDebug==4&&done)col=vec3(1.-exp(-lengthRay/max(uSceneScale*12.,.01)),float(events)/12.,float(coneSteps)/50.);
  if(uDebug==5){
    // Exact status: 0 OK, 1 unresolved singularity, 2 budget, 3 NaN, 4 unresolved grazing mouth.
    float status=singular?1.:(unresolvedMouth?4.:(failed?3.:(done?0.:2.)));
    outColor=vec4(status/255.,min(float(totalSteps),255.)/255.,min(float(coneSteps),255.)/255.,1.);return;
  }
  if(!finite3(col))col=vec3(1.,0.,1.);
  if(uDebug==0&&!singular&&!unresolvedMouth&&!failed)col=vec3(1.)-exp(-max(col,vec3(0.))*uExposure);
  outColor=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);

}