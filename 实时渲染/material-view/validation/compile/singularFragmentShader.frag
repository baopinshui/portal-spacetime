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
float kappa(int m){return m%2==0?-1.:1.;}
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
vec4 mouthWorldEvent(int m,vec4 X){
  vec4 x=mouthWorldFour(m,vec4(X.x-mouthClock(m),X.yzw));
  x.yzw+=center(m);return x;
}

vec4 glueFour(int m,vec4 V,bool inverseMap){
  if(m%2==0)return V;
  vec2 g=uGluing[m/2];float c=cos(g.x),s=sin(g.x),e=g.y;vec2 xy=V.yz;
  V.yz=inverseMap?vec2(e*(c*xy.x+s*xy.y),-s*xy.x+c*xy.y):vec2(c*e*xy.x-s*xy.y,s*e*xy.x+c*xy.y);
  return V;
}
int zeroExteriorContact=-1;
void externalToThroat4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  zeroExteriorContact=-1;rayPair=m/2;
  vec4 X=glueFour(m,mouthLocalEvent(m,vec4(rayTime,q)),true),K=glueFour(m,mouthLocalFour(m,vec4(rayDT,v)),true);
  vec3 x=X.yzw;float speed=length(K.yzw),rho=length(x.xy),kap=kappa(m),L=HALFPI*uParams.z;
  rayTime=X.x;rayDT=K.x/speed;rayScale*=speed;v=K.yzw/speed;
  if(rho<=uParams.x*(1.+2.e-6)){
    float sig=uParams.y==0.?-sign(v.z):(x.z>=0.?1.:-1.);chart=sig>0.?1:2;
    q=vec3(x.xy,kap*L);v=vec3(v.xy,kap*sig*v.z);
  }else{
    float phi=atan(x.y,x.x),beta=atan(x.z,rho-uParams.x);
    vec3 er=vec3(cos(phi),sin(phi),0.),ef=vec3(-sin(phi),cos(phi),0.);
    vec3 no=cos(beta)*er+vec3(0.,0.,sin(beta)),eb=-sin(beta)*er+vec3(0.,0.,cos(beta));
    q=vec3(kap*L,beta,phi);v=vec3(kap*dot(v,no),dot(v,eb),dot(v,ef));chart=3;
  }
}
void throatToExternal4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  m+=2*rayPair;if(uParams.y==0.)zeroExteriorContact=m;float kap=kappa(m),B=uParams.y;vec3 x,w;
  if(chart==3){
    float cb=cos(q.y),sb=sin(q.y),cp=cos(q.z),sp=sin(q.z);
    vec3 er=vec3(cp,sp,0.),ef=vec3(-sp,cp,0.),no=cb*er+vec3(0.,0.,sb),eb=-sb*er+vec3(0.,0.,cb);
    x=(uParams.x+B*cb)*er+vec3(0.,0.,B*sb);w=kap*v.x*no+v.y*eb+v.z*ef;
  }else{float sig=chart==1?1.:-1.;x=vec3(q.xy,sig*B);w=vec3(v.xy,kap*sig*v.z);}
  vec4 X=mouthWorldEvent(m,glueFour(m,vec4(rayTime,x),false)),K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));
  float speed=length(K.yzw);q=X.yzw;rayTime=X.x;rayDT=K.x/speed;v=K.yzw/speed;rayScale*=speed;chart=0;
}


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
vec2 mouthDS(float a){return vec2(a,0.);}
vec2 mouthDSadd(vec2 a,vec2 b){float s=a.x+b.x,v=s-a.x,e=(a.x-(s-v))+(b.x-v)+a.y+b.y;float hi=s+e;return vec2(hi,e-(hi-s));}
vec2 mouthDSsub(vec2 a,vec2 b){return mouthDSadd(a,-b);}
vec2 mouthDSmul(vec2 a,vec2 b){
  float p=a.x*b.x,ca=4097.*a.x,cb=4097.*b.x;
  float ah=ca-(ca-a.x),al=a.x-ah,bh=cb-(cb-b.x),bl=b.x-bh;
  float e=((ah*bh-p)+ah*bl+al*bh)+al*bl+a.x*b.y+a.y*b.x;
  float hi=p+e;return vec2(hi,e-(hi-p));
}
vec2 mouthDSscale(vec2 a,float b){return mouthDSmul(a,vec2(b,0.));}
vec2 mouthDSdiv(vec2 a,vec2 b){float q=a.x/b.x;vec2 r=mouthDSsub(a,mouthDSscale(b,q));return mouthDSadd(vec2(q,0.),vec2((r.x+r.y)/b.x,0.));}
vec2 mouthDSsqrt(vec2 a){float x=sqrt(max(a.x,0.));if(x==0.)return vec2(0.);vec2 r=mouthDSsub(a,mouthDSmul(vec2(x,0.),vec2(x,0.)));return mouthDSadd(vec2(x,0.),mouthDSscale(r,.5/x));}
vec2 mouthDSdot(vec3 a,vec3 b){return mouthDSadd(mouthDSadd(mouthDSmul(mouthDS(a.x),mouthDS(b.x)),mouthDSmul(mouthDS(a.y),mouthDS(b.y))),mouthDSmul(mouthDS(a.z),mouthDS(b.z)));}
int mouthDSquadratic(vec2 b,vec2 c,out vec2 roots){
  roots=vec2(FAR);vec2 D=mouthDSsub(mouthDSmul(b,b),mouthDSscale(c,4.));
  float tol=3.e-12*(b.x*b.x+abs(4.*c.x)+1.e-25);
  if(D.x+D.y < -tol)return 0;
  vec2 sd=mouthDSsqrt(D),x=mouthDSscale(mouthDSsub(-b,sd),.5),y=mouthDSscale(mouthDSadd(-b,sd),.5);
  roots=vec2(x.x+x.y,y.x+y.y);return 2;
}
vec4 mouthQuarticDS(vec2 a,vec2 b,vec2 c,vec2 e){
  vec2 a2=mouthDSmul(a,a);
  vec2 p=mouthDSsub(b,mouthDSscale(a2,.375));
  vec2 q=mouthDSadd(mouthDSsub(c,mouthDSscale(mouthDSmul(a,b),.5)),mouthDSscale(mouthDSmul(a2,a),.125));
  vec2 r=mouthDSsub(mouthDSadd(mouthDSsub(e,mouthDSscale(mouthDSmul(a,c),.25)),mouthDSscale(mouthDSmul(a2,b),.0625)),mouthDSscale(mouthDSmul(a2,a2),.01171875));
  vec2 shift=mouthDSscale(a,.25);vec4 roots=vec4(FAR);vec2 z;
  if(abs(q.x)+abs(q.y)<1.e-15){
    int n=mouthDSquadratic(p,r,z);
    if(n>0&&z.x>=-2.e-12){float v=sqrt(max(z.x,0.));roots.xy=vec2(v,-v)-vec2(shift.x+shift.y);}
    if(n>1&&z.y>=-2.e-12){float v=sqrt(max(z.y,0.));roots.zw=vec2(v,-v)-vec2(shift.x+shift.y);}
    return roots;
  }
  vec2 ca=mouthDSscale(p,2.),cb=mouthDSsub(mouthDSmul(p,p),mouthDSscale(r,4.)),cc=-mouthDSmul(q,q);
  vec2 y=mouthDS(mouthCubicLargest(ca.x,cb.x,cc.x));
  // Fixed two corrections of the cubic factorization, evaluated with guard
  // digits; the actual ray-boundary polish remains two direct Newton steps.
  for(int j=0;j<2;j++){
    vec2 f=mouthDSadd(mouthDSmul(mouthDSadd(mouthDSmul(mouthDSadd(y,ca),y),cb),y),cc);
    vec2 df=mouthDSadd(mouthDSmul(mouthDSadd(mouthDSscale(y,3.),mouthDSscale(ca,2.)),y),cb);
    if(abs(df.x)>1.e-20)y=mouthDSsub(y,mouthDSdiv(f,df));
  }
  if(y.x+y.y<=0.)return roots;
  vec2 m=mouthDSsqrt(y),ratio=mouthDSdiv(q,m);
  vec2 n=mouthDSscale(mouthDSsub(mouthDSadd(p,y),ratio),.5);
  vec2 k=mouthDSscale(mouthDSadd(mouthDSadd(p,y),ratio),.5);
  if(mouthDSquadratic(m,n,z)>0)roots.xy=z-vec2(shift.x+shift.y);
  if(mouthDSquadratic(-m,k,z)>0)roots.zw=z-vec2(shift.x+shift.y);
  return roots;
}
float mouthHit(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff){
  if(m==zeroExteriorContact)return FAR;
  vec4 event=mouthLocalEvent(m,vec4(rayTime,worldP));
  vec4 tangent=mouthLocalFour(m,vec4(rayDT,worldV));
  vec3 p=event.yzw,v=tangent.yzw;
  if(uParams.y==0.){
    if(v.z==0.)return FAR;
    float t=-p.z/v.z;vec2 hit=p.xy+t*v.xy;
    return t>epsGeo()&&t<=cutoff&&dot(hit,hit)<=uParams.x*uParams.x?t:FAR;
  }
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
  vec3 z=closest;vec2 rr=mouthDS(R),aa=mouthDS(B),scale=mouthDS(S);
  vec2 rr2=mouthDSmul(rr,rr),aa2=mouthDSmul(aa,aa);
  vec2 zd=mouthDSdot(z,d),zz=mouthDSdot(z,z),vv=mouthDSdot(d,d);
  vec2 A=mouthDSsub(mouthDSadd(zz,rr2),aa2),lead=mouthDSmul(vv,vv);
  vec2 dxy=mouthDSdot(vec3(d.xy,0.),vec3(d.xy,0.));
  vec2 zxy=mouthDSdot(vec3(z.xy,0.),vec3(z.xy,0.));
  vec2 zdx=mouthDSdot(vec3(z.xy,0.),vec3(d.xy,0.));
  vec2 qa=mouthDSdiv(mouthDSscale(mouthDSmul(zd,vv),4.),mouthDSmul(lead,scale));
  vec2 den2=mouthDSmul(mouthDSmul(lead,scale),scale);
  vec2 qb=mouthDSdiv(mouthDSsub(mouthDSadd(mouthDSscale(mouthDSmul(A,vv),2.),mouthDSscale(mouthDSmul(zd,zd),4.)),mouthDSscale(mouthDSmul(rr2,dxy),4.)),den2);
  vec2 qc=mouthDSdiv(mouthDSsub(mouthDSscale(mouthDSmul(zd,A),4.),mouthDSscale(mouthDSmul(rr2,zdx),8.)),mouthDSmul(den2,scale));
  vec2 qe=mouthDSdiv(mouthDSsub(mouthDSmul(A,A),mouthDSscale(mouthDSmul(rr2,zxy),4.)),mouthDSmul(mouthDSmul(den2,scale),scale));
  vec4 roots=mouthQuarticDS(qa,qb,qc,qe);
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
  vec3 minimumPoint=pLo+minimumOffset*d;
  float minimumDr=max(length(minimumPoint.xy)-R,0.);
  float minimumF=minimumDr*minimumDr+minimumPoint.z*minimumPoint.z-B*B;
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
    float tolerance=max(12.*ep*max(B,abs(dr)),2.e-6*B*B);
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


// Exact developed charts at a simple zero of b(s). No cap, no smoothed metric.
// uCone=(positive root s0, |b'(s0)|, switch radius). Chart id records root/side.
uniform vec3 uCone;
uniform float uSingEps;
float signedB(float s){float th=s/uParams.z;return abs(th)<.5?uParams.y-uParams.z+2.*uParams.z*pow(sin(.5*th),2.):uParams.y-uParams.z*cos(th);}
struct Cone {
  float r,b,A,F,D,g,j,be,side,rs,s;
  vec2 e,f;
};
// The whole a=0 rim has metric h^2 dn^2+(R-h*n.x)^2 dPhi^2.
// Cartesian sphere coordinates remove the 1/cos(s/h) stiffness everywhere,
// not just near a pole. J_phi is conserved exactly. The only remaining force
// is the physical azimuthal coupling; there is no polar connection to cancel.
vec3 pzN,pzP;float pzJ,pzPhi;bool pzReady=false;
void pzRHS(vec3 n,vec3 p,out vec3 dp,out float phi){
 float A=uParams.x-uParams.z*n.x,az=pzJ/A;
 dp=-dot(p,p)*n-(uParams.z*az*az/A)*(vec3(1.,0.,0.)-n.x*n);
 phi=uParams.z*az/A;
}
void pzBegin(vec3 q,vec3 v){
 float sigma=q.x/uParams.z,cs=cos(sigma),ss=sin(sigma);
 float cb=abs(q.y)==HALFPI?0.:cos(q.y),sb=sin(q.y);
 pzN=vec3(cs*cb,cs*sb,ss);
 pzP=v.x*vec3(-ss*cb,-ss*sb,cs)+v.y*vec3(-sb,cb,0.);
 pzJ=(uParams.x-uParams.z*pzN.x)*v.z;pzPhi=q.z;pzReady=true;
}
bool pzAdvance(inout vec3 q,inout vec3 v,out float distance,out float face){
 if(!pzReady)pzBegin(q,v);
 float A=uParams.x-uParams.z*pzN.x,force=uParams.z*pzJ/(A*A);
 float step=uStep*inversesqrt(1.+3.*force*force);
 vec3 n=pzN,p=pzP,a1,a2,a3,a4,n2,p2,n3,p3,n4,p4;float w1,w2,w3,w4;
 pzRHS(n,p,a1,w1);n2=n+.5*step*p;p2=p+.5*step*a1;
 pzRHS(n2,p2,a2,w2);n3=n+.5*step*p2;p3=p+.5*step*a2;
 pzRHS(n3,p3,a3,w3);n4=n+step*p3;p4=p+step*a3;
 pzRHS(n4,p4,a4,w4);
 vec3 N=n+step*(p+2.*p2+2.*p3+p4)/6.,P=p+step*(a1+2.*a2+2.*a3+a4)/6.;
 float phi=pzPhi+step*(w1+2.*w2+2.*w3+w4)/6.,fraction=1.;face=0.;
 if(N.x<0.){
   // Direct quadratic event interpolation through both endpoints and the
   // initial tangent. Evaluate the trajectory's cubic Hermite extension at
   // that root; never shorten and repeat an integration step.
   float linear=step*p.x,quad=N.x-n.x-linear;
   fraction=n.x==0.?0.:2.*n.x/(-linear+sqrt(linear*linear-4.*quad*n.x));
   float f=fraction,f2=f*f,f3=f2*f;vec3 endN=N;
   N=(2.*f3-3.*f2+1.)*n+(f3-2.*f2+f)*step*p+(-2.*f3+3.*f2)*N+(f3-f2)*step*P;
   P=(6.*f2-6.*f)*(n-endN)/step+(3.*f2-4.*f+1.)*p+(3.*f2-2.*f)*P;
   // Integrate the RK4 dense-output polynomial for azimuth.
   phi=pzPhi+step*((f-1.5*f2+2.*f3/3.)*w1+(f2-2.*f3/3.)*(w2+w3)+(-.5*f2+2.*f3/3.)*w4);
   N.x=0.;face=sign(N.y);
 }
 N=normalize(N);P-=N*dot(N,P);float az=pzJ/(uParams.x-uParams.z*N.x);
 pzN=N;pzP=P;pzPhi=phi;distance=step*fraction*uParams.z;
 if(face!=0.){
   if(abs(N.y)*uParams.z<=uSingEps)return false;
   float sigma=atan(N.z,abs(N.y));vec3 es=vec3(0.,-sin(sigma)*face,cos(sigma)),eb=vec3(-face,0.,0.);
   q=vec3(uParams.z*sigma,face*HALFPI,phi);v=vec3(dot(P,es),dot(P,eb),az);pzReady=false;
 }
 return true;
}

Cone coneMetric(int chart,vec3 q){
  Cone m;int n=chart-4;m.rs=n>=2?1.:-1.;m.side=(n-2*(n/2))==1?1.:-1.;
  m.r=length(q.xy);m.e=q.xy/m.r;m.f=vec2(-m.e.y,m.e.x);
  m.be=atan(m.e.y,m.e.x)/uCone.y;
  float d=m.side*m.r/uParams.z,sh=sin(.5*d),sd=sin(d);
  float sinc=abs(d)<.001?1.-d*d/6.+d*d*d*d/120.:sd/d;
  m.b=2.*uParams.y*sh*sh+m.rs*uCone.y*m.side*m.r*sinc;
  float ab=abs(m.b),br=m.side*(m.rs*uCone.y*cos(d)+(uParams.y/uParams.z)*sd);
  m.A=uParams.x+m.b*cos(m.be);m.F=ab/(uCone.y*m.r);
  // Polar connection minus rotation of the developed Cartesian gauge.
  m.D=uParams.y==0.?-tan(m.r/(2.*uParams.z))/uParams.z:(-2.*uCone.y*sh*sh+m.rs*(uParams.y/uParams.z)*sd)/ab;
  m.g=br*cos(m.be)/m.A;m.j=sign(m.b)*sin(m.be)/m.A;
  m.s=m.rs*uCone.x+m.side*m.r;
  return m;
}
void coneRHS(int chart,vec3 q,vec3 v,out vec3 dq,out vec3 dv){
  Cone m=coneMetric(chart,q);
  float vr=dot(m.e,v.xy),vb=dot(m.f,v.xy);
  dq=vec3(m.e*vr+m.f*vb/m.F,v.z/abs(m.A));
  float dr=m.D*vb*vb+m.g*v.z*v.z,db=-m.D*vb*vr-m.j*v.z*v.z;
  dv=vec3(m.e*dr+m.f*db,-m.g*v.z*vr+m.j*v.z*vb);
}
void coneRK4(int chart,vec3 q,vec3 v,float dt,out vec3 Q,out vec3 V){
  vec3 q1,v1,q2,v2,q3,v3,q4,v4;
  coneRHS(chart,q,v,q1,v1);
  coneRHS(chart,q+.5*dt*q1,v+.5*dt*v1,q2,v2);
  coneRHS(chart,q+.5*dt*q2,v+.5*dt*v2,q3,v3);
  coneRHS(chart,q+dt*q3,v+dt*v3,q4,v4);
  Q=q+dt*(q1+2.*q2+2.*q3+q4)/6.;V=v+dt*(v1+2.*v2+2.*v3+v4)/6.;
}
bool toCone(inout int chart,inout vec3 q,inout vec3 v){
  if(uCone.y<=0.)return false;
  float rs=q.x<0.?-1.:1.,d=q.x-rs*uCone.x,r=abs(d);
  if(r>=uCone.z*.8||r==0.)return false;
  float side=d<0.?-1.:1.,an=uCone.y*q.y;
  vec2 e=vec2(cos(an),sin(an)),f=vec2(-e.y,e.x);
  q=vec3(r*e,q.z);v=vec3(side*v.x*e+v.y*f,v.z);
  chart=4+(rs>0.?2:0)+(side>0.?1:0);return true;
}
void fromCone(inout int chart,inout vec3 q,inout vec3 v){
  Cone m=coneMetric(chart,q);
  v=vec3(m.side*dot(m.e,v.xy),dot(m.f,v.xy),v.z);q=vec3(m.s,m.be,q.z);chart=3;
}
vec3 rimScale(vec3 q){
  float th=clamp(q.x/uParams.z,-HALFPI,HALFPI),be=clamp(q.y,-HALFPI,HALFPI);
  float b=signedB(th*uParams.z),A=uParams.x+b*max(cos(be),0.);
  return vec3(1.,abs(b),abs(A));
}
void hamilton(vec3 q,vec3 p,out vec3 dq,out vec3 dp){
  float th=clamp(q.x/uParams.z,-HALFPI,HALFPI),be=clamp(q.y,-HALFPI,HALFPI);
  float b=signedB(th*uParams.z),A=uParams.x+b*max(cos(be),0.);
  vec3 scale=vec3(1.,abs(b),abs(A)),v=p/scale;
  dq=v/scale;dp=vec3(sin(th)*(v.y*v.y/b+cos(be)*v.z*v.z/A),-b*sin(be)*v.z*v.z/A,0.);
}
void rk4(vec3 q,vec3 p,float dt,out vec3 Q,out vec3 P){
  vec3 q1,p1,q2,p2,q3,p3,q4,p4;
  hamilton(q,p,q1,p1);hamilton(q+.5*dt*q1,p+.5*dt*p1,q2,p2);
  hamilton(q+.5*dt*q2,p+.5*dt*p2,q3,p3);hamilton(q+dt*q3,p+dt*p3,q4,p4);
  Q=q+dt*(q1+2.*q2+2.*q3+q4)/6.;P=p+dt*(p1+2.*p2+2.*p3+p4)/6.;
}
void energyProject(vec3 q,inout vec3 p,inout float maxError){
  vec3 v=p/rimScale(q);float n=dot(v,v),mer=dot(v.xy,v.xy),az=v.z*v.z;
  maxError=max(maxError,abs(n-1.));
  if(mer>1.e-20&&az<1.-1.e-7)p.xy*=sqrt((1.-az)/mer);else p*=inversesqrt(max(n,1.e-30));
}
float heuristic(vec3 q,vec3 p){
  vec3 sc=rimScale(q),v=p/sc;
  float th=clamp(q.x/uParams.z,-HALFPI,HALFPI),be=clamp(q.y,-HALFPI,HALFPI),b=signedB(q.x);
  float bp=sin(th),C=max(cos(th),0.),B=max(cos(be),0.);
  float changeB=abs(bp*v.x)/sc.y,changeA=abs(bp*B*v.x-sign(b)*sin(be)*v.y)/sc.z;
  float rate=max(max(abs(v.x)/uParams.z,abs(v.y)/sc.y),abs(v.z)/sc.z);
  rate=max(rate,sqrt(C/(uParams.z*sc.y)+C*B/(uParams.z*sc.z)));
  float dt=uStep/max(max(rate,changeB),max(changeA,1.e-15));
  vec3 dq,dp;hamilton(q,p,dq,dp);
  if(p.x*dp.x<0.)dt=min(dt,1.2*abs(p.x/dp.x));
  if(p.y*dp.y<0.)dt=min(dt,1.2*abs(p.y/dp.y));
  if(uCone.y>0.){float d=q.x-(q.x<0.?-1.:1.)*uCone.x;if(d*v.x<0.)dt=min(dt,.5*abs(d)/max(abs(v.x),.1));}
  float ds=((v.x>=0.?1.:-1.)*HALFPI*uParams.z-q.x)/v.x;
  float db=((v.y>=0.?1.:-1.)*HALFPI-q.y)*sc.y/v.y;
  if(ds>epsGeo()&&finite1(ds))dt=min(dt,1.03*ds);
  if(db>epsGeo()&&finite1(db))dt=min(dt,1.03*db);
  return dt;
}

// A=0 charts use the signed vanishing radius itself, so tiny radial motion
// is not added to a large s. The regular tetrad is unchanged. Choose the
// non-degenerate meridional inversion, and switch before its derivative vanishes.
struct Axis {
  float A,b,s,be,bp,cb,sb,gs,gb,th;
};
Axis axisMetric(int chart,vec3 q){
  Axis m;m.A=q.x;
  if(chart<10){
    m.be=q.y;m.cb=cos(m.be);m.sb=sin(m.be);m.b=(m.A-uParams.x)/m.cb;
    float ct=clamp((uParams.y-m.b)/uParams.z,-1.,1.),sg=chart==8?-1.:1.;
    m.th=sg*acos(ct);m.s=uParams.z*m.th;m.bp=sg*sqrt(max(0.,1.-ct*ct));
  }else{
    m.s=q.y;m.th=m.s/uParams.z;m.b=signedB(m.s);m.bp=sin(m.th);
    m.cb=clamp((m.A-uParams.x)/m.b,-1.,1.);float sg=chart==10?-1.:1.;
    m.be=sg*acos(m.cb);m.sb=sg*sqrt(max(0.,1.-m.cb*m.cb));
  }
  m.gs=m.bp*m.cb;m.gb=-sign(m.b)*m.sb;return m;
}
float axisRadius(Axis m){return .06*min(uParams.x,min(abs(m.b),uParams.z));}
bool toAxis(inout int chart,inout vec3 q){
  float b=signedB(q.x),A=uParams.x+b*cos(q.y),gs=abs(sin(q.x/uParams.z)*cos(q.y)),gb=abs(sin(q.y));
  float radius=.03*min(uParams.x,min(abs(b),uParams.z));
  if(abs(A)>=radius||max(gs,gb)<1.e-4)return false;
  chart=gs>=gb?(q.x<0.?8:9):(q.y<0.?10:11);q=vec3(A,chart<10?q.y:q.x,q.z);return true;
}
void fromAxis(inout int chart,inout vec3 q){Axis m=axisMetric(chart,q);q=vec3(m.s,m.be,q.z);chart=3;}
void axisRHS(int chart,vec3 q,vec3 v,out vec3 dq,out vec3 dv){
  Axis m=axisMetric(chart,q);
  dq=vec3(m.gs*v.x+m.gb*v.y,chart<10?v.y/abs(m.b):v.x,v.z/abs(m.A));
  float f=m.bp/m.b,g=m.gs/m.A,j=sign(m.b)*m.sb/m.A;
  dv=vec3(f*v.y*v.y+g*v.z*v.z,-f*v.y*v.x-j*v.z*v.z,-g*v.z*v.x+j*v.z*v.y);
}
void axisRK4(int chart,vec3 q,vec3 v,float dt,out vec3 Q,out vec3 V){
  vec3 q1,v1,q2,v2,q3,v3,q4,v4;
  axisRHS(chart,q,v,q1,v1);axisRHS(chart,q+.5*dt*q1,v+.5*dt*v1,q2,v2);
  axisRHS(chart,q+.5*dt*q2,v+.5*dt*v2,q3,v3);axisRHS(chart,q+dt*q3,v+dt*v3,q4,v4);
  Q=q+dt*(q1+2.*q2+2.*q3+q4)/6.;V=v+dt*(v1+2.*v2+2.*v3+v4)/6.;
}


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
Dev devMetric(int chart,vec3 q,float k0,float side){
  Dev m;m.r=length(q.xy);m.e=q.xy/m.r;m.f=vec2(-m.e.y,m.e.x);
  m.a=axisMetric(chart-4,vec3(side*k0*m.r,q.z,0.));
  m.k=length(vec2(m.a.gs,m.a.gb));m.k0=k0;m.side=side;
  m.ns=m.a.gs/m.k;m.nb=m.a.gb/m.k;m.ts=-m.nb;m.tb=m.ns;
  m.delta=(m.k*m.k-k0*k0)/(k0*(m.k+k0)*m.r);
  m.rad=.033*min(uParams.x,min(abs(m.a.b),uParams.z));
  return m;
}
vec4 devVec(Dev m,vec3 w){
  float wr=dot(m.e,w.xy),wp=dot(m.f,w.xy),wt=w.z;
  float vs=m.side*wr*m.ns+wt*m.ts,vb=m.side*wr*m.nb+wt*m.tb;
  return vec4(wr,wp,vs,vb);
}
bool toDev(inout int chart,inout vec3 q,inout vec3 v,
           inout float axisK,inout float axisPhi,inout float axisSign){
  if(uParams.z<=uParams.x+uParams.y)return false;
  float b=signedB(q.x),A=uParams.x+b*cos(q.y),bp=sin(q.x/uParams.z);
  vec2 grad=vec2(bp*cos(q.y),-sign(b)*sin(q.y));float k=length(grad);
  if(!(b<-.8*uParams.x&&k>.075))return false;
  float rad=.033*min(uParams.x,min(abs(b),uParams.z)),r=abs(A)/k;
  if(r>=.78*rad||r<=1.1*uSingEps)return false;
  int base=abs(grad.x)>=abs(grad.y)?(q.x<0.?8:9):(q.y<0.?10:11);
  vec2 n=grad/k,t=vec2(-n.y,n.x);
  float vn=dot(n,v.xy),vt=dot(t,v.xy),side=A<0.?-1.:1.,vr=side*vn;
  float close=max(0.,-r*vr/max(vr*vr+v.z*v.z,1.e-20));
  float T=base<10?q.y:q.x;
  float dT=base<10?vt*t.y/abs(b):vt*t.x;
  float k0=axisKAt(base,T+close*dT);
  if(k0<=.075)k0=k;
  float rr=abs(A)/k0;
  axisK=k0;axisPhi=q.z;axisSign=side;
  q=vec3(rr,0.,T);v=vec3(vr,v.z,vt);chart=base+4;return true;
}
void fromDev(inout int chart,inout vec3 q,inout vec3 v,
             float axisK,float axisPhi,float axisSign){
  Dev m=devMetric(chart,q,axisK,axisSign);
  vec4 w=devVec(m,v);
  q=vec3(m.a.s,m.a.be,axisPhi+atan(m.e.y,m.e.x)/axisK);
  v=vec3(w.z,w.w,w.y);chart=3;
}
void devRHS(int chart,vec3 q,vec3 v,float axisK,float axisSign,
            out vec3 dq,out vec3 dv){
  Dev m=devMetric(chart,q,axisK,axisSign);vec4 u=devVec(m,v);
  float wr=u.x,wp=u.y,vs=u.z,vb=u.w,wt=v.z;
  dq=vec3((m.k/axisK)*wr*m.e+wp*m.f,
           chart<14?vb/abs(m.a.b):vs);
  float f=m.a.bp/m.a.b;
  float gsDot=cos(m.a.th)/uParams.z*m.a.cb*vs-m.a.bp*m.a.sb*vb/abs(m.a.b);
  float gbDot=-sign(m.a.b)*m.a.cb*vb/abs(m.a.b);
  float omega=(m.a.gs*gbDot-m.a.gb*gsDot)/(m.k*m.k);
  float regS=f*vb*vb,regB=-f*vb*vs;
  float regN=m.ns*regS+m.nb*regB,regT=m.ts*regS+m.tb*regB;
  float dr=m.side*(regN+omega*wt)+m.delta*wp*wp;
  float dp=-m.delta*wp*wr,dt=regT-omega*m.side*wr;
  dv=vec3(dr*m.e+dp*m.f,dt);
}
void devRK4(int chart,vec3 q,vec3 v,float dt,float k0,float side,
            out vec3 Q,out vec3 V){
  vec3 q1,v1,q2,v2,q3,v3,q4,v4;
  devRHS(chart,q,v,k0,side,q1,v1);
  devRHS(chart,q+.5*dt*q1,v+.5*dt*v1,k0,side,q2,v2);
  devRHS(chart,q+.5*dt*q2,v+.5*dt*v2,k0,side,q3,v3);
  devRHS(chart,q+dt*q3,v+dt*v3,k0,side,q4,v4);
  Q=q+dt*(q1+2.*q2+2.*q3+q4)/6.;
  V=v+dt*(v1+2.*v2+2.*v3+v4)/6.;
}

void rimToFace(inout int chart,inout vec3 q,inout vec3 v,float sig){
  float cp=cos(q.z),sp=sin(q.z);
  v=vec3(-sig*v.y*cp-v.z*sp,-sig*v.y*sp+v.z*cp,v.x);
  q=vec3(uParams.x*cp,uParams.x*sp,q.x);chart=sig>0.?1:2;
}
void faceToRim(inout int chart,inout vec3 q,inout vec3 v){
  float sig=chart==1?1.:-1.,phi=atan(q.y,q.x),cp=cos(phi),sp=sin(phi);
  v=vec3(v.z,-sig*(cp*v.x+sp*v.y),-sp*v.x+cp*v.y);
  q=vec3(q.z,sig*HALFPI,phi);chart=3;
}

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
bool emptyFaceSegment(int chart,vec3 start,vec3 end){
  int group=chart+2*rayPair;
  if(uObjectHeads[group]>=uObjectCount)return true;
  return any(lessThan(max(start,end),uObjectLower[group]))||any(greaterThan(min(start,end),uObjectUpper[group]));
}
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
int nearestRow;
vec3 nearestPosition,nearestNormal,nearestDirection;
void acceptObjectHit(int row,float hit,vec3 localN,vec3 p,vec3 d,vec4 X,vec4 K,
  float tau0,float tauD,inout float best){
  if(!(hit>epsGeo())||hit>=best||!finite1(hit))return;
  float reading=tau0+hit*tauD;vec4 event=X+hit*K;
  if(!objectClip(row,event,reading-obj(row,5).w))return;
  nearestRow=row;nearestReading=(reading+objectReadingOffset)*uInvC+obj(row,12).w;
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
void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy){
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
  if(shape==5&&abs(pos.z)>obj(row,5).z*.2401)base=pos.z>0.?vec3(1.,.52,.035):vec3(.025,.46,1.);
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

  sourceEnergy=emitterFrequency(K,obj(row,1),rayScale);
}
vec3 cycleCoordinates(vec3 p,vec4 rotation,float cycles){
  float angle=mod(-cycles*rotation.w,2.*PI),c=cos(angle),s=sin(angle);vec3 axis=rotation.xyz;
  return p*c+cross(axis,p)*s+axis*dot(axis,p)*(1.-c);
}
float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){
  float best=FAR;
  vec4 X=vec4(rayTime,ro),K=vec4(rayDT,rd);
  nearestRow=-1;int nextRow=uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;
  while(nextRow<uObjectCount){
    int row=nextRow;
    vec4 meta=obj(row,7);int following=int(meta.w+.5);
    vec4 repeatData=obj(row,13),O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);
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
  return best;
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
  float axisK=uCamDev.x,axisPhi=uCamDev.y,axisSign=uCamDev.z;
  if(chart==3)p=v*rimScale(q);
  vec3 col=vec3(0.);bool done=false,failed=false,singular=false,unresolvedMouth=false;
  float lengthRay=0.,rimLength=0.,maxError=0.;int events=0,rimSteps=0,totalSteps=0,coneSteps=0;
  float L=HALFPI*uParams.z;
  for(int iter=0;iter<uBudget;iter++){
    totalSteps=iter+1;
    if(!finite3(q)||!finite3(v)||!finite3(p)||!finite1(rayTime)||!finite1(rayDT)||!finite1(rayScale)){failed=true;break;}
    if(chart==0){
      float ts=scene4(0,q,v,rayTime,rayDT);
      mouthUnresolvedDistance=FAR;
      float tp=FAR;int hitMouth=0;
      for(int m=0;m<16;m++){if(m>=uMouthCount)break;float tm=mouthHit(q,v,rayTime,rayDT,m,min(ts,tp));if(tm<tp){tp=tm;hitMouth=m;}}
      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
      if(tp>=ts||tp>FAR*.5){
        if(nearestRow>=0)shadeObjectHit(vec4(rayDT,v),rayScale,lengthRay,ts,col,sourceEnergy);
        else {col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
        lengthRay+=ts<FAR*.5?ts:0.;done=true;break;
      }
      q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);
      if(chart==3)p=v*rimScale(q);events++;
      // A disk is convex: if both endpoints lie strictly inside it, the entire
      // face segment misses the curved rim. Consume the same two budget steps.
      if((chart==1||chart==2)&&iter+1<uBudget&&abs(v.z)>1.e-12){
        float straight=max(((v.z>0.?L:-L)-q.z)/v.z,0.);vec3 end=q+v*straight;
        float innerRadius2=uParams.x*uParams.x*(1.-4.e-6);
        if(straight<FAR*.5&&dot(q.xy,q.xy)<innerRadius2&&dot(end.xy,end.xy)<innerRadius2&&emptyFaceSegment(chart,q,end)){
          q=end;lengthRay+=straight;rayTime+=rayDT*straight;
          throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);events++;iter++;totalSteps=iter+1;
        }
      }
    }else if(chart==1||chart==2){
      float ts=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
      float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
      float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
      float dt=min(ts,tr);
      float bodyHit=FAR;
      if(!emptyFaceSegment(chart,q,q+v*dt))bodyHit=scene4(chart,q,v,rayTime,rayDT);
      if(bodyHit<=dt){
        if(bodyHit<FAR*.5)shadeObjectHit(vec4(rayDT,v),rayScale,lengthRay,bodyHit,col,sourceEnergy);
        else {col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
        lengthRay+=bodyHit;rayTime+=rayDT*bodyHit;done=true;break;
      }
      if(!finite1(dt)||dt>FAR*.5){failed=true;break;}
      if(tr<ts && abs(signedB(q.z+v.z*tr))<=uSingEps){singular=true;break;}
      q+=v*dt;lengthRay+=dt;rayTime+=rayDT*dt;
      if(ts<=tr)throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);
      else{faceToRim(chart,q,v);p=v*rimScale(q);}events++;
    }else if(chart>=4&&chart<8){
      Cone m=coneMetric(chart,q);coneSteps++;
      if(m.r<=uSingEps){singular=true;break;}
      if(m.r>uCone.z){fromCone(chart,q,v);p=v*rimScale(q);continue;}
      float rate=max(abs(m.D)+abs(m.g)+abs(m.j),max(1./uParams.z,abs(v.z/m.A)));
      float dt=min(uStep/max(rate,1.e-15),.45*uCone.z);
      vec3 dq,dv;coneRHS(chart,q,v,dq,dv);
      float vv=dot(dq.xy,dq.xy),tclose=-dot(q.xy,dq.xy)/max(vv,1.e-30);
      float miss=abs(q.x*dq.y-q.y*dq.x)/sqrt(max(vv,1.e-30));
      if(tclose>0.&&miss<4.*uSingEps){
        if(m.r<24.*uSingEps){singular=true;break;}
        dt=min(dt,.6*tclose);
      }
      float sa=sin(uCone.y*HALFPI),ca=cos(uCone.y*HALFPI),early=0.;
      for(int j=0;j<2;j++){
        float sg=j==0?-1.:1.,d=-sa*q.x+sg*ca*q.y,speed=-sa*dq.x+sg*ca*dq.y;
        if(speed>1.e-12){
          if(abs(d)<uSingEps && sg*m.be>0.){early=sg;break;}
          float t=-d/speed;if(t>uSingEps)dt=min(dt,1.03*t);
        }
      }
      if(early!=0.){fromCone(chart,q,v);q.y=early*HALFPI;rimToFace(chart,q,v,early);events++;continue;}
      vec3 Q,V;coneRK4(chart,q,v,dt,Q,V);rimSteps++;
      if(!finite3(Q)||!finite3(V)||!(dt>0.)){failed=true;break;}
      float fraction=1.,sgEdge=0.;
      for(int j=0;j<2;j++){
        float sg=j==0?-1.:1.,old=-sa*q.x+sg*ca*q.y,nw=-sa*Q.x+sg*ca*Q.y;
        if(nw>0.&&nw>old&&(uParams.y!=0.||sg*Q.y>0.)){float f=max(0.,-old/(nw-old));if(f<=fraction){fraction=f;sgEdge=sg;}}
      }
      vec3 nq=mix(q,Q,fraction),nv=mix(v,V,fraction);
      if(length(nq.xy)<uSingEps){singular=true;break;}
      Cone nm=coneMetric(chart,nq);
      maxError=max(maxError,abs(dot(nv,nv)-1.));
      float az=abs(m.A)*v.z/abs(nm.A),mer=dot(nv.xy,nv.xy);
      if(abs(az)<1.&&mer>1.e-20)nv=vec3(nv.xy*sqrt((1.-az*az)/mer),az);else nv=unit(nv);
      q=nq;v=nv;lengthRay+=dt*fraction;rimLength+=dt*fraction;rayTime+=rayDT*dt*fraction;
      if(sgEdge!=0.){fromCone(chart,q,v);q.y=sgEdge*HALFPI;rimToFace(chart,q,v,sgEdge);events++;}
    }else if(chart>=12){
      Dev m=devMetric(chart,q,axisK,axisSign);
      if(m.r>m.rad){fromDev(chart,q,v,axisK,axisPhi,axisSign);p=v*rimScale(q);continue;}
      if(m.r<=uSingEps||!(m.k>0.)){singular=true;break;}
      vec3 dq,dv;devRHS(chart,q,v,axisK,axisSign,dq,dv);
      float vxy=length(dq.xy),miss=abs(q.x*dq.y-q.y*dq.x)/max(vxy,1.e-30);
      if(miss<2.*uSingEps&&m.r<16.*uSingEps){singular=true;break;}
      float rate=max(max(abs(m.delta)*abs(v.y),abs(m.a.bp/m.a.b)),max(abs(v.z/m.a.b),1./uParams.z));
      float dt=min(.08*m.rad/max(vxy,.15),uStep/max(rate,1.e-15));
      vec3 Q,V;devRK4(chart,q,v,dt,axisK,axisSign,Q,V);rimSteps++;
      if(!finite3(Q)||!finite3(V)||!(dt>0.)){failed=true;break;}
      vec2 dd=Q.xy-q.xy;float t=clamp(-dot(q.xy,dd)/max(dot(dd,dd),1.e-30),0.,1.);
      if(length(q.xy+t*dd)<uSingEps||length(Q.xy)<=uSingEps){singular=true;break;}
      Dev nm=devMetric(chart,Q,axisK,axisSign);
      float az=abs(m.a.A)*dot(m.f,v.xy)/abs(nm.a.A),vr=dot(nm.e,V.xy),vt=V.z;
      float mer=vr*vr+vt*vt;maxError=max(maxError,abs(dot(V,V)-1.));
      if(abs(az)<1.&&mer>1.e-20){float sc=sqrt((1.-az*az)/mer);V=vec3((vr*sc)*nm.e+az*nm.f,vt*sc);}
      else V=unit(V);
      q=Q;v=V;lengthRay+=dt;rimLength+=dt;rayTime+=rayDT*dt;
    }else if(chart>=8){
      Axis m=axisMetric(chart,q);
      if(abs(m.A)>axisRadius(m)){fromAxis(chart,q);p=v*rimScale(q);continue;}
      float gs=abs(m.gs),gb=abs(m.gb);
      if((chart<10&&gs<.5*gb)||(chart>=10&&gb<.5*gs)){
        chart=gs>=gb?(m.s<0.?8:9):(m.be<0.?10:11);q=vec3(m.A,chart<10?m.be:m.s,q.z);continue;
      }
      float gn=length(vec2(m.gs,m.gb)),vr=sign(m.A)*dot(vec2(m.gs,m.gb),v.xy)/max(gn,1.e-30);
      float rr=abs(m.A)/max(gn,1.e-30),miss=rr*abs(v.z)/max(length(vec2(vr,v.z)),1.e-30);
      if(abs(m.A)<=uSingEps||(vr<0.&&rr<24.*uSingEps&&miss<4.*uSingEps)){singular=true;break;}
      // Try the full-curvature Cartesian cone development before 1/A stiffness.
      if(abs(m.A)<.024*min(uParams.x,min(abs(m.b),uParams.z))){
        fromAxis(chart,q);p=v*rimScale(q);
        if(toDev(chart,q,v,axisK,axisPhi,axisSign)){p=vec3(0.);continue;}
        // Leave the inverse chart to the next regular step when still outside.
        if(chart==3){if(toAxis(chart,q)){p=vec3(0.);}}
      }
      if(chart==3)continue;
      float Adot=dot(vec2(m.gs,m.gb),v.xy);
      float rate=max(max(abs(v.x)/uParams.z,abs(v.y)/abs(m.b)),max(abs(v.z/m.A),abs(Adot/m.A)));
      rate=max(rate,sqrt(abs(cos(m.th))/(uParams.z*abs(m.A))));
      float dt=uStep/max(rate,1.e-15);vec3 dq,dv;axisRHS(chart,q,v,dq,dv);
      float Addot=dot(vec2(m.gs,m.gb),dv.xy);
      if(Adot*Addot<0.)dt=min(dt,1.2*abs(Adot/Addot));
      vec3 Q,V;axisRK4(chart,q,v,dt,Q,V);rimSteps++;
      if(!finite3(Q)||!finite3(V)||!(dt>0.)){failed=true;break;}
      if(q.x*Q.x<=0.||abs(Q.x)<=uSingEps){singular=true;break;}
      float az=abs(q.x)*v.z/abs(Q.x),mer=dot(V.xy,V.xy);
      maxError=max(maxError,abs(dot(V,V)-1.));
      if(abs(az)<1.&&mer>1.e-20)V=vec3(V.xy*sqrt((1.-az*az)/mer),az);else V=unit(V);
      q=Q;v=V;q.z=mod(q.z+PI,2.*PI)-PI;lengthRay+=dt;rimLength+=dt;rayTime+=rayDT*dt;
    }else{
      if(uParams.y==0.&&uParams.z<uParams.x){
        float dt,side;if(!pzAdvance(q,v,dt,side)){singular=true;break;}
        lengthRay+=dt;rimLength+=dt;rayTime+=rayDT*dt;rimSteps++;
        if(side!=0.){rimToFace(chart,q,v,side);events++;}continue;
      }
      vec3 sc=rimScale(q);float b0=signedB(q.x),A0=uParams.x+b0*cos(q.y);
      if(sc.y<=uSingEps||sc.z<=uSingEps){singular=true;break;}
      v=unit(p/sc);
      vec2 ag=vec2(sin(q.x/uParams.z)*cos(q.y),-sign(b0)*sin(q.y));float gn=length(ag);
      if(gn>1.e-8){float rr=abs(A0)/gn,vr=sign(A0)*dot(ag,v.xy)/gn;
        if(vr<0.&&rr<24.*uSingEps&&rr*abs(v.z)/max(length(vec2(vr,v.z)),1.e-30)<4.*uSingEps){singular=true;break;}}
      if(abs(q.x)>=L-epsGeo()&&q.x*v.x>0.){throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q.x>0.?1:0);events++;continue;}
      if(abs(q.y)>=HALFPI-2.e-7&&q.y*v.y>0.){rimToFace(chart,q,v,q.y>0.?1.:-1.);events++;continue;}
      if(toCone(chart,q,v)){p=vec3(0.);continue;}
      if(toDev(chart,q,v,axisK,axisPhi,axisSign)){p=vec3(0.);continue;}
      if(toAxis(chart,q)){p=vec3(0.);continue;}
      float dt=heuristic(q,p);vec3 Q,P;rk4(q,p,dt,Q,P);rimSteps++;
      if(!finite3(Q)||!finite3(P)||!(dt>0.)){failed=true;break;}
      float fraction=1.,sig=0.;int edge=0;
      if(Q.x>L&&Q.x>q.x){fraction=(L-q.x)/(Q.x-q.x);edge=1;sig=1.;}
      if(Q.x<-L&&Q.x<q.x){fraction=(-L-q.x)/(Q.x-q.x);edge=1;sig=-1.;}
      if(Q.y>HALFPI&&Q.y>q.y){float f=(HALFPI-q.y)/(Q.y-q.y);if(f<=fraction){fraction=f;edge=2;sig=1.;}}
      if(Q.y<-HALFPI&&Q.y<q.y){float f=(-HALFPI-q.y)/(Q.y-q.y);if(f<=fraction){fraction=f;edge=2;sig=-1.;}}
      fraction=clamp(fraction,0.,1.);vec3 nq=mix(q,Q,fraction),np=mix(p,P,fraction);
      float bn=signedB(nq.x),An=uParams.x+bn*cos(nq.y);
      if(b0*bn<=0.||A0*An<=0.||abs(bn)<=uSingEps||abs(An)<=uSingEps){singular=true;break;}
      q=nq;p=np;energyProject(q,p,maxError);v=unit(p/rimScale(q));
      lengthRay+=dt*fraction;rimLength+=dt*fraction;rayTime+=rayDT*dt*fraction;
      if(edge==1){q.x=sig*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,sig>0.?1:0);events++;}
      else if(edge==2){q.y=sig*HALFPI;rimToFace(chart,q,v,sig);events++;}
      else q.z=mod(q.z+PI,2.*PI)-PI;
    }
  }
  if(uDebug==6){outColor=vec4(rayTime,q);return;}if(uDebug==7){outColor=vec4(rayDT,v)*rayScale;return;}
  // Mutually exclusive visible statuses: unresolved singular / NaN / budget / complete.
  if(singular)col=vec3(1.,.48,.015);
  else if(unresolvedMouth)col=vec3(1.,.75,.04);
  else if(failed)col=vec3(1.,0.,1.);
  else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}
  else{
    col=mix(col,col*.65+vec3(.015,.22,.23),uTint*(1.-exp(-rimLength/max(uParams.x,.01))));
    if(uRadiometry>0.){
      vec3 unshifted=col;
      float D=1./max(sourceEnergy,1.e-8);
      if(uColorShift)col=shiftRGB(col,D);
      if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);
      col=mix(unshifted,col,uRadiometry);
    }
  }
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