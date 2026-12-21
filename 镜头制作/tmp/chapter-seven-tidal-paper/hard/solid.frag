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


vec4 glueFour(int m,vec4 V,bool inverseMap){if(m%2!=0)V.y=-V.y;return V;}
// Proper-clock trajectories. Cycles translate events, never reset their clock.
uniform highp sampler2D uProperTable;
uniform vec4 uProperRanges[16],uProperLower[16],uProperUpper[16],uProperCycle[16],uProperMeta[16];
uniform int uProperPairs[8],uProperStages,uProperPasses;
uniform int uProperSteady[16],uProperConstant[16];
uniform ivec4 uProperLimits;
float pmDot(vec4 a,vec4 b){return dot(a,b)-2.*a.x*b.x;}
uniform float uClockDrift[16];
uniform vec4 uElasticGeometry; // radius, exit X, entry X, axial roll
    uniform vec4 uElasticOrbit; // gamma, gamma-1, gamma*beta, dtheta/d(proper second)
struct PM{vec4 z;mat4 F;vec3 a,w;};
struct PC{vec3 a,w,ad,wd;};
vec4 pmTex(int row,int col){return texelFetch(uProperTable,ivec2(col,row),0);}
vec4 pmHerm(vec4 a,vec4 b,vec4 da,vec4 db,float h,float x){float xx=x*x,xxx=xx*x;return (2.*xxx-3.*xx+1.)*a+(xxx-2.*xx+x)*h*da+(-2.*xxx+3.*xx)*b+(xxx-xx)*h*db;}
vec3 pmHermD(vec3 a,vec3 b,vec3 da,vec3 db,float h,float x){return (6.*x*x-6.*x)*(a-b)/h+(3.*x*x-4.*x+1.)*da+(3.*x*x-2.*x)*db;}
float pmPhase(int m,float t,out float cycle){vec4 r=uProperRanges[m];cycle=uProperMeta[m].x>.5?floor((t-r.z)/((r.y-1.)*r.w)):0.;return t-cycle*(r.y-1.)*r.w;}
uniform mat3 filmR;
uniform vec3 filmB,filmV,filmW,filmA,filmWd,filmJ;
PC pmControls(int m,float t){
 PC C;float f=m==1?uInvC:0.;C.a=(filmA+filmJ*t*uInvC)*f*f;C.w=(filmW+filmWd*t*uInvC)*f;
 C.ad=filmJ*f*f*f;C.wd=filmWd*f*f;return C;
}
vec3 pmRotate(vec3 v,vec3 axis,float angle){
 float c=cos(angle),s=sin(angle);return v*c+s*cross(axis,v)+(1.-c)*dot(axis,v)*axis;
}
PM pmAt(int m,float t){
 PM P;PC C=pmControls(m,t);P.a=C.a;P.w=C.w;
 if(m==0){P.z=vec4(t,-3.,0.,0.);P.F=mat4(1.);return P;}
 // Light takes below one microsecond to cross the set. Evaluate the
 // local orbit and boosted tetrad at that retarded time, in seconds.
 float dt=t*uInvC;vec3 wh=filmW+.5*dt*filmWd;float speed=length(wh);
 mat3 R=filmR;
 if(speed>0.)for(int j=0;j<3;j++)R[j]=filmR*pmRotate(mat3(1.)[j],wh/speed,dt*speed);
 vec3 acc=filmR*filmA,vel=(filmV+dt*acc)*uInvC;
 P.z=vec4(t,filmB+dt*(filmV+.5*dt*acc));
 P.F=mat4(boost4(vec4(1.,0.,0.,0.),vel),boost4(vec4(0.,R[0]),vel),
      boost4(vec4(0.,R[1]),vel),boost4(vec4(0.,R[2]),vel));return P;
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
vec4 pmLocate(int m,vec4 X,out PM P){
        P=pmAt(m,X.x);float tau=X.x-dot(P.F[0].yzw,X.yzw-P.z.yzw);P=pmAt(m,tau);
        return vec4(tau,pmInverse(P,X-P.z).yzw);
    }
vec4 pmCoordinateK(PM P,vec3 y,vec4 K){vec4 k=pmInverse(P,K);k.x/=1.+dot(P.a,y);k.yzw-=cross(P.w,y)*k.x;return k;}
float pmTimeStep(int pair,float t,float kt){return FAR;}


PM pmHitFrame;vec4 pmHitEvent,pmHitK;int pmHitMouth=-1;
void pmHitData(int m,vec4 X,vec4 K,out PM frame,out vec4 event,out vec4 tangent){if(pmHitMouth==m){frame=pmHitFrame;event=pmHitEvent;tangent=pmHitK;}else{event=pmLocate(m,X,frame);tangent=pmInverse(frame,K);}}

void externalToThroat4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  rayPair=m/2;
  PM portalFrame;vec4 local,tangent;pmHitData(m,vec4(rayTime,q),vec4(rayDT,v),portalFrame,local,tangent);vec4 X=glueFour(m,local,true),K=glueFour(m,tangent,true);
  vec3 x=X.yzw;float speed=length(K.yzw),rho=length(x.xy),kap=kappa(m),L=HALFPI*uParams.z;
  rayTime=X.x;rayDT=K.x/speed;rayScale*=speed;v=K.yzw/speed;
  if(rho<=uParams.x*(1.+2.e-6)){
    float sig=x.z>=0.?1.:-1.;chart=sig>0.?1:2;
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
  m+=2*rayPair;float kap=kappa(m),B=uParams.y;vec3 x,w;
  if(chart==3){
    float cb=cos(q.y),sb=sin(q.y),cp=cos(q.z),sp=sin(q.z);
    vec3 er=vec3(cp,sp,0.),ef=vec3(-sp,cp,0.),no=cb*er+vec3(0.,0.,sb),eb=-sb*er+vec3(0.,0.,cb);
    x=(uParams.x+B*cb)*er+vec3(0.,0.,B*sb);w=kap*v.x*no+v.y*eb+v.z*ef;
  }else{float sig=chart==1?1.:-1.;x=vec3(q.xy,sig*B);w=vec3(v.xy,kap*sig*v.z);}
  PM portalFrame=pmAt(m,rayTime);vec4 X=portalFrame.z+portalFrame.F*glueFour(m,vec4(0.,x),false),K=portalFrame.F*glueFour(m,vec4(rayDT,w),false);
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










// Compact Ferrari factorization. The polynomial supplies candidates; each
// accepted root is polished and checked against the original geometric surface.
vec4 pmQuartic(float a,float b,float c,float e){
 float a2=a*a,p=b-.375*a2,q=c-.5*a*b+.125*a2*a;
 float r=e-.25*a*c+.0625*a2*b-.01171875*a2*a2,shift=.25*a;
 vec4 result=vec4(FAR);vec2 roots;
 if(abs(q)<1.e-12){if(mouthQuadratic(p,r,roots)>0){if(roots.x>=0.)result.xy=vec2(sqrt(roots.x),-sqrt(roots.x))-shift;if(roots.y>=0.)result.zw=vec2(sqrt(roots.y),-sqrt(roots.y))-shift;}return result;}
 float y=mouthCubicLargest(2.*p,p*p-4.*r,-q*q);
 if(!(y>0.))return result;
 float m=sqrt(y),ratio=q/m;
 if(mouthQuadratic(m,.5*(p+y-ratio),roots)>0)result.xy=roots-shift;
 if(mouthQuadratic(-m,.5*(p+y+ratio),roots)>0)result.zw=roots-shift;
 return result;
}
// Exact affine face / outer-torus roots; shared by static mouths in dynamic scenes.
float mouthHitLocal(vec3 p,vec3 v,float cutoff){
  if(uParams.y==0.){if(v.z==0.)return FAR;float t=-p.z/v.z;return t>2.e-5&&t<cutoff&&length(p.xy+t*v.xy)<=uParams.x?t:FAR;}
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
 if(true)bound=vec4(length(P.a),length(P.w),0.,0.);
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

vec2 eoSinBounds(float low,float high){
  if(high-low>=2.*PI)return vec2(-1.,1.);
  vec2 result=vec2(min(sin(low),sin(high)),max(sin(low),sin(high)));
  if(ceil((low-HALFPI)/(2.*PI))<=floor((high-HALFPI)/(2.*PI)))result.y=1.;
  if(ceil((low+HALFPI)/(2.*PI))<=floor((high+HALFPI)/(2.*PI)))result.x=-1.;
  return result;
 }
 vec2 eoRadialBounds(vec2 direction){return vec2(direction.x*(direction.x<0.?uElasticGeometry.x+uParams.x:uElasticGeometry.x-uParams.x),direction.y*(direction.y>0.?uElasticGeometry.x+uParams.x:uElasticGeometry.x-uParams.x));}
 bool pmMouthTube(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){
  if(m!=1||uElasticGeometry.w>.5){if(uProperMeta[m].x>.5){vec3 drift=uProperCycle[m].yzw/uProperCycle[m].x;X.yzw-=drift*X.x;K.yzw-=drift*K.x;}return pmBox(X,K,uProperMouthLower[m],uProperMouthUpper[m],cutoff,lo,hi);}
  // Exact circular orbit: a cylinder, not the oversized trajectory/label box.
  // The planar disk contributes R, and the boosted round cross-section g*a.
  float radius=uElasticGeometry.x+uParams.x+uElasticOrbit.x*uParams.y,vertical=uParams.x+uParams.y;
  lo=0.;hi=cutoff;
  if(abs(K.z)<1.e-20){if(abs(X.z)>vertical)return false;}else{float a=(-vertical-X.z)/K.z,b=(vertical-X.z)/K.z;lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  vec2 p=X.yw,v=K.yw;float vv=dot(v,v);
  if(vv<1.e-30){if(dot(p,p)>radius*radius)return false;}else{float centre=-dot(p,v)/vv;vec2 closest=p+centre*v;float D=radius*radius-dot(closest,closest);if(D<0.)return false;float span=sqrt(D/vv);lo=max(lo,centre-span);hi=min(hi,centre+span);}
  if(hi<lo)return false;
  // Retarded phase bounds, not the whole orbit: |T-gamma*tau| <= gamma*beta*a.
  // The disk contributes R along its radial axis; the rounded cap contributes
  // at most gamma*a in each world direction. Both bounds enclose the ENTIRE
  // finite mouth, so this clipping cannot turn a grazing hit into a miss.
  float angular=uElasticOrbit.w*uInvC/uElasticOrbit.x;
  float phase=(X.x*uInvC+uEpochSeconds)*(uElasticOrbit.w/uElasticOrbit.x);
  float pad=abs(angular*uElasticOrbit.z*uParams.y),cap=uElasticOrbit.x*uParams.y+3.e-6;
  for(int pass=0;pass<2;pass++){
   float a=phase+angular*K.x*lo,b=phase+angular*K.x*hi;
   float first=min(a,b)-pad,last=max(a,b)+pad;
   vec2 cb=eoSinBounds(first+HALFPI,last+HALFPI),sb=eoSinBounds(first,last);
   vec2 xb=eoRadialBounds(cb),zb=eoRadialBounds(-sb.yx);float near,far;
   if(!pmBox(X,K,vec4(-FAR,xb.x-cap,-vertical,zb.x-cap),vec4(FAR,xb.y+cap,vertical,zb.y+cap),cutoff,near,far))return false;
   lo=max(lo,near);hi=min(hi,far);if(hi<lo)return false;
  }
  return true;
 }
float pmGeneralHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){vec4 X=vec4(t,x),K=vec4(kt,v);float best=cutoff; float lo,hi;if(!pmMouthTube(m,X,K,best,lo,hi))return best<cutoff?best:FAR;float l=lo,tauSeed=0.;
 for(int j=0;j<uProperLimits.y;j++){if(l>hi)break;PM P;vec4 event=pmLocate(m,X+l*K,P);vec4 localK=pmCoordinateK(P,event.yzw,K);float d=diskF(event.yzw);bool inMotion=true;
  if(uParams.y==0.){if(l>2.e-5&&inMotion&&abs(event.w)<2.e-5&&length(event.yz)<=uParams.x+2.e-6&&(event.w*localK.w<0.||abs(length(event.yz)-uParams.x)<2.e-6&&dot(event.yz,localK.yz)<0.)){if(l<best){pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=vec4(localK.x*(1.+dot(P.a,event.yzw)),localK.yzw+cross(P.w,event.yzw)*localK.x);}return min(best,l);}}else if(inMotion&&abs(d)<max(epsGeo(),2.e-5)&&dot(diskN(event.yzw),localK.yzw)<-1.e-6){if(l<best){pmHitMouth=m;pmHitFrame=P;pmHitEvent=event;pmHitK=vec4(localK.x*(1.+dot(P.a,event.yzw)),localK.yzw+cross(P.w,event.yzw)*localK.x);}return min(best,l);}
  float limit=min(hi-l+2.e-6,.5/max(length(K),1.e-5)),step=max(2.e-6,min(limit,abs(d)/max(2.*length(localK.yzw),1.e-6)));step=max(step,pmSupportStep(m,P,event,K,localK,limit));l+=step;tauSeed=event.x+localK.x*step;
  if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }return best<cutoff?best:FAR;
}

// Common-motion flat metric. Keep the same ADM frame interface and atlas.
bool pmOrbitAffine(vec3 x,vec3 v,float t,float kt,int m,float cutoff,out float result){
   result=FAR;if(m!=1||uElasticOrbit.z>1.e-5)return false;
   vec4 X=vec4(t,x),K=vec4(kt,v);float lo,hi;
   if(!pmMouthTube(m,X,K,cutoff,lo,hi))return true;
   PM P;vec4 event=pmLocate(m,X+lo*K,P),localK=pmCoordinateK(P,event.yzw,K),rest=pmInverse(P,K);
   float span=hi-lo,E=length(rest),A=length(P.a),W=length(P.w);
   float Q=2.*(length(event.yzw)+E*span+uParams.x+uParams.y),L=1.-A*Q;
   if(L<.75||W*Q>.25||A*E*span>.1*L)return false;
   float e=1.125*E,V=e*(1.+W*Q/L),ts=e/L,tt=ts*(2.*A*V+A*W*Q*ts)/L;
   float M=(A*(1.+A*Q)+W*W*Q)*ts*ts+2.*W*V*ts+W*Q*tt;
   if(.5*M*span*span>1.e-8*(uParams.x+uParams.y))return false;
   if(pmHitMouth==m)pmHitMouth=-1;
   float previousUnresolved=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;
   float hit=mouthHitLocal(event.yzw,localK.yzw,span);
   mouthUnresolvedDistance=min(previousUnresolved,lo+mouthUnresolvedDistance);
   if(hit>=FAR*.5)return true;
   hit+=lo;pmHitEvent=pmLocate(m,X+hit*K,pmHitFrame);pmHitK=pmInverse(pmHitFrame,K);pmHitMouth=m;
   result=hit;return true;
  }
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

float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){
        PM P;vec4 loc=pmLocate(m,vec4(t,x),P),K=pmInverse(P,vec4(kt,v));
        vec3 d=K.yzw-cross(P.w,loc.yzw)*K.x;
        float hit=mouthHitLocal(loc.yzw,d,cutoff);
        if(hit<FAR*.5){pmHitEvent=pmLocate(m,vec4(t,x)+hit*vec4(kt,v),pmHitFrame);pmHitK=pmInverse(pmHitFrame,vec4(kt,v));pmHitMouth=m;}
        return hit;
    }
 struct PG{vec3 sc,beta;float N,L,normalW;};
PC pgControlB(int pair,float t){PC C=pmControls(1,t);
        C.a.x=-C.a.x;C.ad.x=-C.ad.x;C.w.yz=-C.w.yz;C.wd.yz=-C.wd.yz;return C;}
PC pgControlA(int pair,float t){PC C=pmControls(2*pair,t);C.a.z=-C.a.z;C.ad.z=-C.ad.z;C.w.xy=-C.w.xy;C.wd.xy=-C.wd.xy;return C;}
PG pgMetric(int pair,int chart,vec4 z){
 PG G;G.sc=vec3(1.);G.beta=vec3(0.);G.N=1.;G.L=1.;G.normalW=0.;bool rim=chart==3;
 if(uProperPairs[pair]==0){if(rim){float b=uParams.y-uParams.z*cos(z.y/uParams.z);G.sc=vec3(1.,abs(b),abs(uParams.x+b*cos(z.z)));}return G;}
 float s=rim?z.y:z.w,sg=chart==2?-1.:1.,x=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=x*x*x*(10.+x*(-15.+6.*x));
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),rho;
 if(!rim){rho=vec3(z.yz,sg*s);vec3 W=cross(w,rho);G.beta=vec3(W.xy,sg*W.z);G.normalW=G.beta.z;}
 else{float S=sin(s/uParams.z),b=uParams.y-uParams.z*cos(s/uParams.z),cb=cos(z.z),sb=sin(z.z),r=uParams.x+b*cb;vec3 er=vec3(cos(z.w),sin(z.w),0.),ef=vec3(-er.y,er.x,0.);rho=r*er+vec3(0.,0.,s*sb);vec3 W=cross(w,rho);float Wr=dot(W,er);G.sc=vec3(1.,abs(b),abs(r));G.beta=vec3(S*cb*Wr+sb*W.z,(-sb*Wr+S*cb*W.z)/b,dot(W,ef)/r);G.normalW=G.beta.x;}
 G.N=1.+dot(a,rho);G.L=G.N;return G;
}
vec4 pgCoord(PG G,vec4 k){float t=k.x/G.N;return vec4(t,k.yzw/G.sc-G.beta*t);}
vec4 pgFrame(PG G,vec4 k){return vec4(G.N*k.x,G.sc*(k.yzw+G.beta*k.x));}
bool pgInside(int chart,vec3 q){float L=HALFPI*uParams.z;return chart==3?(abs(q.x)<=L&&abs(q.y)<=HALFPI):(abs(q.z)<=L&&dot(q.xy,q.xy)<=uParams.x*uParams.x);}

// Direct Hamilton equations in canonical momenta. No Christoffel tensor, no
// numerical metric derivatives, and separate face / rim algebra.
vec4 pgMomentum(PG G,vec4 k){vec3 p=G.sc*G.sc*(k.yzw+G.beta*k.x);return vec4(-G.N*G.N*k.x+dot(G.beta,p),p);}
vec4 pgRaise(PG G,vec4 p){float t=(dot(G.beta,p.yzw)-p.x)/(G.N*G.N);return vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);}
void pgFlowGeneral(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 if(uProperPairs[pair]==0){dp=vec4(0.);dz=vec4(-p.x,p.yzw);if(chart==3){float S=sin(z.y/uParams.z),b=uParams.y-uParams.z*cos(z.y/uParams.z),cb=cos(z.z),A=uParams.x+b*cb;dz.zw/=vec2(b*b,A*A);dp.y=b*S*dz.z*dz.z+A*S*cb*dz.w*dz.w;dp.z=-A*b*sin(z.z)*dz.w*dz.w;}return;}
 bool rim=chart==3;float s=rim?z.y:z.w,sg=chart==2?-1.:1.,x=clamp((s+HALFPI*uParams.z)/(PI*uParams.z),0.,1.),f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/(PI*uParams.z);
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),da=(B.a-A.a)*df,dw=(B.w-A.w)*df;
 // The face has constant spatial scale and zeta=d(rho). No embedding
 // trigonometry, square-root lapse or second spatial derivatives are needed.
 if(!rim){vec3 rho=vec3(z.yz,sg*s),W=cross(w,rho),beta=vec3(W.xy,sg*W.z),K=vec3(p.yz,sg*p.w);float N=1.+dot(a,rho),kt=(dot(beta,p.yzw)-p.x)/(N*N);dz=vec4(kt,p.yzw-beta*kt);
  dp.x=kt*dot(K,cross(wd,rho))-N*dot(ad,rho)*kt*kt;
  dp.yzw=kt*vec3(dot(K,cross(w,vec3(1.,0.,0.))),dot(K,cross(w,vec3(0.,1.,0.))),dot(K,cross(w,vec3(0.,0.,sg))+cross(dw,rho)))-N*kt*kt*vec3(a.xy,sg*a.z+dot(da,rho));return;
 }
 float S=sin(s/uParams.z),C=cos(s/uParams.z),b=uParams.y-uParams.z*C,dd=C/uParams.z,cb=cos(z.z),sb=sin(z.z),r=uParams.x+b*cb;
 vec3 er=vec3(cos(z.w),sin(z.w),0.),ef=vec3(-er.y,er.x,0.),ez=vec3(0.,0.,1.),rho=r*er+s*sb*ez;
 vec3 Z0=S*cb*er+sb*ez,Z1=-b*sb*er+b*S*cb*ez,Z2=r*ef,D1=-b*sb*er+s*cb*ez,W=cross(w,rho),sc2=vec3(1.,b*b,r*r),beta=vec3(dot(W,Z0),dot(W,Z1),dot(W,Z2))/sc2;
 float N=1.+dot(a,rho),kt=(dot(beta,p.yzw)-p.x)/(N*N);vec3 K=p.yzw/sc2,V=Z0*K.x+Z1*K.y+Z2*K.z,v=K-beta*kt;
 dz=vec4(kt,v);dp.x=kt*dot(V,cross(wd,rho))-N*dot(ad,rho)*kt*kt;
 vec3 J0=dd*cb*er*K.x+(-S*sb*er+(S*S+b*dd)*cb*ez)*K.y+S*cb*ef*K.z;
 vec3 J1=(-S*sb*er+cb*ez)*K.x+(-b*cb*er-b*S*sb*ez)*K.y-b*sb*ef*K.z;
 vec3 J2=S*cb*ef*K.x-b*sb*ef*K.y-r*er*K.z;
 dp.yzw=kt*(vec3(dot(V,cross(w,Z0)+cross(dw,rho)),dot(V,cross(w,D1)),dot(V,cross(w,Z2)))+vec3(dot(W,J0),dot(W,J1),dot(W,J2)))-N*kt*kt*vec3(dot(a,Z0)+dot(da,rho),dot(a,D1),dot(a,Z2));
 vec3 shape=v*v-kt*kt*beta*beta;dp.y+=b*S*shape.y+r*S*cb*shape.z;dp.z-=r*b*sb*shape.z;
}

void pgFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){pgFlowGeneral(pair,chart,z,p,dz,dp);}
  void pgHRK(int pair,int chart,vec4 z,vec4 p,inout float h,out vec4 Z,out vec4 P,out vec4 meanK){vec4 sumX=vec4(0.),sumP=vec4(0.),prevX=vec4(0.),prevP=vec4(0.);for(int stage=0;stage<uProperStages;stage++){float x=stage==0?0.:stage==3?1.:.5,weight=stage==0||stage==3?1.:2.;vec4 dx,dp;pgFlow(pair,chart,z+h*x*prevX,p+h*x*prevP,dx,dp);if(stage==0&&uParams.z<.01*uParams.x)h=min(h,.15*sqrt(uParams.z/max(dot(abs(dp),vec4(1.)),1.e-30)));sumX+=weight*dx;sumP+=weight*dp;prevX=dx;prevP=dp;}meanK=sumX/6.;Z=z+h*meanK;P=p+h*sumP/6.;}

float pgConservedEnergy=0.;bool pgHasEnergy=false;
bool pgConstrain(PG G,int si,vec4 p,float causal,out vec4 K){
 vec3 scaled=p.yzw/G.sc;vec2 pt;int n=0;float shift=0.;for(int j=0;j<3;j++)if(j!=si){pt[n++]=scaled[j];shift+=G.beta[j]*p[j+1];}
 float lead=max(abs(pt.x),abs(pt.y)),small=min(abs(pt.x),abs(pt.y)),C=G.L*G.L-G.normalW*G.normalW;
 float base=(abs(p.x)-G.L*lead)*(abs(p.x)+G.L*lead)+causal*G.L*G.L-G.L*G.L*small*small;
 float a=G.normalW*G.normalW*(dot(pt,pt)-causal),b=-2.*p.x*shift,c=shift*shift,D=base+a+b+c,tol=8.e-7*(p.x*p.x+G.L*G.L*(dot(pt,pt)+abs(causal))+abs(a)+abs(b)+abs(c));
 // Near a turning point D is obtained from O(1) momenta. Its error bound
 // must include those input terms, not just the already-cancelled result.
 // Otherwise halving the step cannot remove a pre-existing float-roundoff
 // residual and the solver rejects the same root indefinitely.
 if(D< -tol)return false;vec4 old=pgRaise(G,p);float normal=sign(old[si+1])*sqrt(max(0.,D))/G.N,t=(-p.x+shift+G.beta[si]*normal)/C;K=vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);K[si+1]=normal;return true;
}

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





vec3 rimScale(vec3 q){
  float th=clamp(q.x/uParams.z,-HALFPI,HALFPI),be=clamp(q.y,-HALFPI,HALFPI);
  float b=signedB(th*uParams.z),A=uParams.x+b*max(cos(be),0.);
  return vec3(1.,abs(b),abs(A));
}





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

// Surface worldtube: triangle x time prisms are split into three 4D simplices.
// Intersection is algebraic, including spacelike rays and moving optical time.
uniform highp sampler2D uSolidQ,uSolidStress,uSolidMaterial,uSolidTree,uSolidFine,uSolidError;
uniform highp isampler2D uSolidPatch,uSolidTileHeads,uSolidTileIDs;
uniform ivec4 uSolidTileSize;
uniform ivec4 uSolidWork; // simplex parts, barycentric vertices, prism vertices, transparency layers
uniform int uSolidLODPatches;
uniform highp sampler2DArray uSolidHits;
uniform int uSolidHitLayers;
uniform ivec3 uSolidFineSize;
uniform highp isampler2D uSolidTriangles,uSolidLinks;
uniform ivec4 uSolidSize; // vertices, frames, nodes, temporal blocks
uniform ivec4 uSolidCounts; // triangles, block frames, cut first triangle, cut nodes
uniform vec4 uSolidTime; // first tau, dt, camera phase, gamma-1
uniform int uSolidFrame,uSolidColor,uSolidAxis,uSolidSide,uSolidLoops;
uniform vec4 uSolidCut; // position, fraction between layers, opacity, enabled
uniform vec2 uSolidRange,uSolidMotion; // center speed, angular speed
uniform vec4 uSolidGeometry; // radius, exit X, entry X, axial roll
bool solidDirect=false;bool solidNearest=false;float solidOpacity=1.;vec3 solidColor,solidNormal;vec4 solidU;
ivec3 solidIDs;int solidFrame,solidPart,solidChart,solidLOD,solidTriangle;vec4 solidWeights;
vec3 solidAccum=vec3(0.);float solidTransmission=1.,solidRayLimit=FAR,solidLODFootprint=0.,solidLODDistance=0.;
vec4 esTex(highp sampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
ivec4 esInt(highp isampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
vec4 esNode(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidQ,frame*uSolidSize.x+id);ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidQ,frame*uSolidSize.x+link.x),esTex(uSolidQ,frame*uSolidSize.x+link.y),uSolidCut.y);}
vec3 esMaterial(int id){if(id<uSolidSize.x)return esTex(uSolidMaterial,id).xyz;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidMaterial,link.x).xyz,esTex(uSolidMaterial,link.y).xyz,uSolidCut.y);}
float esStress(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidStress,frame*uSolidSize.x+id).x;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidStress,frame*uSolidSize.x+link.x).x,esTex(uSolidStress,frame*uSolidSize.x+link.y).x,uSolidCut.y);}
vec4 esEvent(vec3 q,int f,int chart){float tau=uSolidTime.x+float(f)*uSolidTime.y,t=float(f-uSolidFrame),L=HALFPI*uParams.z;if(chart==2)return vec4(q,t);if(chart==0)return vec4(q.x+uSolidGeometry.y,q.y,uParams.y-L-q.z,t);
 if(uSolidGeometry.w>.5){float a=tau*uSolidMotion.y,cs=cos(a),sn=sin(a);return vec4(uSolidGeometry.z-q.x*cs-q.y*sn,-q.x*sn+q.y*cs,uParams.y+q.z-L,t);}
 float gamma=1.+uSolidTime.w,angle=gamma*tau*uSolidMotion.y,z=uParams.y+q.z-L,cs=cos(angle),sn=sin(angle);return vec4((uSolidGeometry.x+q.x)*cs-gamma*z*sn,q.y,-(uSolidGeometry.x+q.x)*sn-gamma*z*cs,t+(uSolidTime.w*tau+gamma*uSolidMotion.x*uInvC*uInvC*z)/uSolidTime.y);
}
// Branch-free four-dimensional slab clipping. A zero direction is handled
// explicitly; no 0*infinity and no loop with four dependent divisions.
bool esBox(vec4 X,vec4 K,vec4 lo,vec4 hi,float limit,out float enter,out float leave){
 bvec4 zero=lessThan(abs(K),vec4(1.e-25));
 if(any(greaterThan(lo,hi))||any(bvec4(zero.x&&(X.x<lo.x||X.x>hi.x),zero.y&&(X.y<lo.y||X.y>hi.y),zero.z&&(X.z<lo.z||X.z>hi.z),zero.w&&(X.w<lo.w||X.w>hi.w)))){enter=0.;leave=-1.;return false;}
 vec4 inv=1./mix(K,vec4(1.),zero),a=(lo-X)*inv,b=(hi-X)*inv;
 vec4 near=mix(min(a,b),vec4(-FAR),zero),far=mix(max(a,b),vec4(FAR),zero);
 enter=max(0.,max(max(near.x,near.y),max(near.z,near.w)));
 leave=min(limit,min(min(far.x,far.y),min(far.z,far.w)));return leave>=enter;
}

vec4 esCross(vec4 a,vec4 b,vec4 c){return vec4(dot(a.yzw,cross(b.yzw,c.yzw)),-dot(a.xzw,cross(b.xzw,c.xzw)),dot(a.xyw,cross(b.xyw,c.xyw)),-dot(a.xyz,cross(b.xyz,c.xyz)));}
vec3 esDrop(vec4 v,int j){return j==0?v.yzw:j==1?v.xzw:j==2?v.xyw:v.xyz;}
// Each prism simplex contains one material worldline edge g. Eliminate its
// time coordinate first: the remaining problem is one ordinary 3D ray/plane
// intersection, with analytic barycentric inequalities. No matrix inversion.
bool esSimplex(int part,vec4 X,vec4 K,vec4 A,vec4 B,vec4 C,vec4 D,float limit,out float hit,out vec4 weights,out vec3 normal){
 vec4 e,f,g;if(part==0){e=B-A;f=C-A;g=D-C;}else if(part==1){e=B-A;f=D-C;g=C-B;}else{e=C-B;f=D-B;g=B-A;}
 if(!(g.w>1.e-12))return false;vec3 velocity=g.xyz/g.w,ep=e.xyz-velocity*e.w,fp=f.xyz-velocity*f.w,r=(X-A).xyz-velocity*(X.w-A.w),dir=K.xyz-velocity*K.w,h=cross(dir,fp);float det=dot(ep,h),scale=length(ep)*length(h);if(!(scale>1.e-30)||abs(det)<1.e-8*scale)return false;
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
 vec4 a=esEvent(qa,frame,chart),b=esEvent(qb,frame,chart),c=esEvent(qc,frame,chart),d=esEvent(qd,frame+1,chart),e=esEvent(qe,frame+1,chart),f=esEvent(qf,frame+1,chart),low=min(min(a,b),min(min(c,d),min(e,f))),high=max(max(a,b),max(max(c,d),max(e,f)));float enter,leave;if(!esBox(X,K,low-vec4(2.e-5),high+vec4(2.e-5),best,enter,leave))return;
 float before=best;
 for(int part=0;part<uSolidWork.x;part++){
  vec4 B=part==2?d:b,C=part==0?c:e,z=part==0?vec4(qa.z,qb.z,qc.z,qf.z):part==1?vec4(qa.z,qb.z,qe.z,qf.z):vec4(qa.z,qd.z,qe.z,qf.z);
  esCandidate(part,X,K,a,B,C,f,z,chart,best);
 }
 if(best<before){solidIDs=ids;solidFrame=frame;solidChart=chart;solidLOD=lod;solidTriangle=tri;solidNearest=true;nearestRow=0;}
}
// Fetch attributes and the emitting material frame only for the final hit.
void esFinish(vec4 X,vec4 K,float hit){int frame=solidFrame,chart=solidChart;ivec3 ids=solidIDs;vec4 w=solidWeights;ivec4 ix=solidPart==0?ivec4(0,1,2,5):solidPart==1?ivec4(0,1,4,5):ivec4(0,3,4,5);vec3 material=vec3(0.),pos=vec3(0.),tw=vec3(0.);float strain=0.,stress=0.,timeMix=0.;for(int j=0;j<uSolidWork.y;j++){int k=ix[j],id=ids[k%3],f=frame+k/3;vec4 q=esNode(id,f);material+=w[j]*esMaterial(id);pos+=w[j]*q.xyz;strain+=w[j]*q.w;if(uSolidColor==1)stress+=w[j]*esStress(id,f);tw[k%3]+=w[j];timeMix+=w[j]*float(k/3);}
 if(solidLOD>=0&&(uSolidColor==1||uSolidColor==2))esFields(solidLOD,material,frame,timeMix,strain,stress);bool cut=solidTriangle>=uSolidCounts.z;solidOpacity=!cut&&uSolidCut.w>.5&&float(uSolidSide)*(material[uSolidAxis]-uSolidCut.x)>1.e-6?uSolidCut.z:1.;
 // Parameterize the material FACE. Its constant normal coordinate lies on a
 // checker boundary (+/- .44): flooring its interpolated value flipped the
 // entire face between the two colours at individual floating-point ULPs.
 // The undeformed triangle also gives a stable projection for cut surfaces.
 if(uSolidColor==0||uSolidColor==3){vec3 ma=esMaterial(ids.x),n=abs(cross(esMaterial(ids.y)-ma,esMaterial(ids.z)-ma));vec2 uv=n.x>=n.y&&n.x>=n.z?material.yz:n.y>=n.z?material.xz:material.xy;float ck=mod(floor((uv.x+.44)/.11)+floor((uv.y+.44)/.11),2.);if(uSolidColor==3){vec2 p=(uv+.44)/.11,d=abs(fract(p+.5)-.5),aa=max(fwidth(p),vec2(.002));float line=1.-min(smoothstep(aa.x,2.*aa.x,d.x),smoothstep(aa.y,2.*aa.y,d.y));solidColor=mix(vec3(.68,.82,.86),vec3(.025,.09,.12),line);}else solidColor=mix(vec3(.22,.35,.43),vec3(.88,.93,.94),ck);}else solidColor=esPalette(uSolidColor==1?stress:strain,uSolidColor==1?uSolidRange.x:uSolidRange.y);
 if((uSolidColor==1||uSolidColor==2)||uRadiometry<=0.||(!uDoppler&&!uColorShift)){solidU=vec4(1.,0.,0.,0.);solidNormal=normalize(solidNormal);return;}vec4 velocity=vec4(0.);for(int j=0;j<uSolidWork.x;j++)velocity+=tw[j]*(esEvent(esNode(ids[j],frame+1).xyz,frame+1,chart)-esEvent(esNode(ids[j],frame).xyz,frame,chart));float dt=velocity.w*uSolidTime.y;vec3 beta=velocity.xyz*(uInvC/dt);
 #ifndef ES_EXTERNAL_ONLY
 if(chart==2){PG G=pgMetric(0,1,vec4(((X.w+hit*K.w)*uSolidTime.y-uSolidTime.z)/uInvC,pos));vec4 v=pgFrame(G,vec4(1.,beta));solidU=v/sqrt(max(1.e-16,-pmDot(v,v)));}else
 #endif
 solidU=vec4(1.,beta)*inversesqrt(max(1.e-16,1.-dot(beta,beta)));solidNormal=normalize(solidNormal);
}
void esLeaf(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){
   int start=int(-meta.x-.5),count=int(meta.y+.5),frameStart=int(meta.w+.5);float ta=X.w+lo*K.w,tb=X.w+hi*K.w,tmin=min(ta,tb),tmax=max(ta,tb);if(chart==1){int internal=2*uSolidFineSize.x+node;float za=esTex(uSolidFine,3*internal).z+uParams.y-HALFPI*uParams.z,zb=esTex(uSolidFine,3*internal+1).z+uParams.y-HALFPI*uParams.z,gamma=1.+uSolidTime.w,off=uSolidTime.w*(uSolidTime.x+float(uSolidFrame)*uSolidTime.y)/uSolidTime.y,scale=gamma*uSolidMotion.x*uInvC*uInvC/uSolidTime.y;tmin=(tmin-off-scale*zb)/gamma;tmax=(tmax-off-scale*za)/gamma;}
   int fa=max(frameStart,uSolidFrame+int(floor(tmin-2.e-4))),fb=min(min(frameStart+uSolidFineSize.z,uSolidSize.y-1),uSolidFrame+int(floor(tmax+2.e-4))+1);for(int f=fa;f<fb;f++){int tile=start/32;float error=tile<uSolidLODPatches?max(esTex(uSolidError,f*uSolidLODPatches+tile).x,esTex(uSolidError,(f+1)*uSolidLODPatches+tile).x):FAR;bool coarse=(count==0||count==32)&&tile<uSolidLODPatches&&8.*error<solidLODFootprint*max(.01,solidLODDistance+lo);if(coarse){int inner=2*uSolidFineSize.x+node;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;coarse=chart==0?zmax< -L-error:chart==1?zmin>L+error:false;}for(int j=0;j<(coarse?2:count);j++){
  ivec3 ids=coarse?esSort(ivec3(esPatchID(tile,0),esPatchID(tile,j==0?4:24),esPatchID(tile,j==0?24:20))):esInt(uSolidTriangles,start+j).xyz;
  esTriangle(coarse?start:start+j,ids,coarse?tile:-1,f,chart,X,K,best);
 }}
}
bool esCoarse(int chart,int node,vec4 meta,float lo){if(meta.y>=0.||solidLODFootprint==0.||chart==2)return false;int tile=int(-meta.y-.5)/32;if(tile>=uSolidLODPatches)return false;float bound=solidLODFootprint*max(.01,solidLODDistance+lo)/8.,error=0.;int frame=int(meta.w+.5);for(int j=0;j<=uSolidFineSize.z;j++)error=max(error,esTex(uSolidError,min(frame+j,uSolidSize.y-1)*uSolidLODPatches+tile).x);if(error>=bound)return false;int inner=2*uSolidFineSize.x+node;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;return chart==0?zmax< -L-error:zmin>L+error;}
void esTileBranch(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){if(meta.x<0.){esLeaf(chart,node,meta,X,K,lo,hi,best);return;}if(esCoarse(chart,node,meta,lo)){esLeaf(chart,node,vec4(meta.y,0.,meta.z,meta.w),X,K,lo,hi,best);return;}int end=int(meta.z+.5);node++;for(int visit=0;visit<8;visit++){if(node>=end)break;int ref=chart*uSolidFineSize.x+node;vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),info=esTex(uSolidFine,3*ref+2);low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);float a,b;if(!esBox(X,K,low,high,best,a,b)){node=int(info.z+.5);continue;}if(info.x>=0.){node++;continue;}esLeaf(chart,node,info,X,K,a,b,best);node=int(info.z+.5);}}
// Exact first-segment intersections, rasterized once per view. Distances are
// measured from the original eye, including after transparent continuation.
// Exhausting the depth layers falls back to the hierarchy, never to a miss.
int esCachePick(vec4 X,vec4 K,float best,out ivec3 record){
 record=ivec3(0);if(!solidDirect||uSolidHitLayers==0)return 0;
 float traveled=dot(X.xyz-uCamQ,K.xyz)/dot(K.xyz,K.xyz);ivec2 pixel=ivec2(gl_FragCoord.xy-uViewOrigin);
 for(int layer=0;layer<uSolidHitLayers;layer++){
  vec4 h=texelFetch(uSolidHits,ivec3(pixel,layer),0);
  if(h.x>FAR*.5)return 1;
  float t=h.x-traveled;if(t<1.e-6)continue;if(t>=best)return 1;
  record=ivec3(h.yzw+vec3(.5));return 2;
 }
 return 0;
}
bool esCached(vec4 X,vec4 K,inout float best){
 ivec3 record;int result=esCachePick(X,K,best,record);if(result!=2)return result==1;
 float before=best;esTriangle(record.x,esInt(uSolidTriangles,record.x).xyz,-1,record.y,record.z,X,K,best);return best<before;
}
// A single iterator owns tree, frame and triangle cursors. The expensive
// simplex kernel has ONE call site, shared by cache recovery and BVH queries.
// Inlining nested leaf/frame/triangle functions in FXC multiplies register
// liveness and makes both compilation and first execution disproportionately slow.
void esQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){
 if(sceneChart==2||sceneChart>2||rayPair!=0&&sceneChart!=0)return;
 vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);
 ivec3 cached;int cache=esCachePick(X,K,best,cached);if(cache==1)return;
 int chart=sceneChart==0?0:2,last=sceneChart==0?1:2,node=0,visits=0;
 int frame=0,endFrame=0,start=0,count=0,leaf=0,index=0,triangles=0,tile=0;
 float near=0.;bool coarse=false;
 while(cache==2||chart<=last){
  int tri,hitFrame,hitChart,lod;ivec3 ids;
  if(cache==2){tri=cached.x;hitFrame=cached.y;hitChart=cached.z;lod=-1;ids=esInt(uSolidTriangles,tri).xyz;}
  else if(index<triangles){
   tri=coarse?start:start+index;hitFrame=frame-1;hitChart=chart;lod=coarse?tile:-1;
   ids=coarse?esSort(ivec3(esPatchID(tile,0),esPatchID(tile,index==0?4:24),esPatchID(tile,index==0?24:20))):esInt(uSolidTriangles,tri).xyz;
   index++;
  }else if(frame<endFrame){
   float error=tile<uSolidLODPatches?max(esTex(uSolidError,frame*uSolidLODPatches+tile).x,esTex(uSolidError,(frame+1)*uSolidLODPatches+tile).x):FAR;
   coarse=(count==0||count==32)&&tile<uSolidLODPatches&&8.*error<solidLODFootprint*max(.01,solidLODDistance+near);
   if(coarse){int inner=2*uSolidFineSize.x+leaf;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;coarse=chart==0?zmax< -L-error:chart==1?zmin>L+error:false;}
   triangles=coarse?2:count;index=0;frame++;continue;
  }else{
   if(node>=uSolidFineSize.x||visits>=uSolidLoops){chart++;node=0;visits=0;continue;}
   visits++;int ref=chart*uSolidFineSize.x+node;
   vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),meta=esTex(uSolidFine,3*ref+2);
   low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);
   float lo,hi;if(!esBox(X,K,low,high,best,lo,hi)){node=int(meta.z+.5);continue;}
   if(meta.x>=0.){if(!esCoarse(chart,node,meta,lo)){node++;continue;}meta=vec4(meta.y,0.,meta.z,meta.w);}
   leaf=node;node=int(meta.z+.5);near=lo;start=int(-meta.x-.5);count=int(meta.y+.5);tile=start/32;
   int begin=int(meta.w+.5);float ta=X.w+lo*K.w,tb=X.w+hi*K.w,tmin=min(ta,tb),tmax=max(ta,tb);
   if(chart==1){
    int internal=2*uSolidFineSize.x+leaf;
    float za=esTex(uSolidFine,3*internal).z+uParams.y-HALFPI*uParams.z,zb=esTex(uSolidFine,3*internal+1).z+uParams.y-HALFPI*uParams.z;
    float gamma=1.+uSolidTime.w,off=uSolidTime.w*(uSolidTime.x+float(uSolidFrame)*uSolidTime.y)/uSolidTime.y,scale=gamma*uSolidMotion.x*uInvC*uInvC/uSolidTime.y;
    tmin=(tmin-off-scale*zb)/gamma;tmax=(tmax-off-scale*za)/gamma;
   }
   frame=max(begin,uSolidFrame+int(floor(tmin-2.e-4)));endFrame=min(min(begin+uSolidFineSize.z,uSolidSize.y-1),uSolidFrame+int(floor(tmax+2.e-4))+1);
   triangles=index=0;continue;
  }
  float before=best;esTriangle(tri,ids,lod,hitFrame,hitChart,X,K,best);
  if(cache==2){cache=0;if(best<before)return;}
 }
}

void esSurface(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){esQuery(sceneChart,ro,rd,rayTime,rayDT,best);if(solidNearest)esFinish(vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),vec4(rd,rayDT*uInvC/uSolidTime.y),best);}
bool esDataColor(){return solidNearest&&(uSolidColor==1||uSolidColor==2);}
void esShade(vec4 K,float rayScale,out vec3 color,out float sourceEnergy){float light=.32+.68*abs(dot(solidNormal,normalize(vec3(-.4,.85,.3))));color=solidColor*light;sourceEnergy=(uSolidColor==1||uSolidColor==2)?1.:emitterFrequency(K,solidU,rayScale);}


uniform vec4 filmState;
uniform vec3 filmOut,filmOutV;
uniform mat3 filmOutR;
uniform vec2 filmColorData;
float fieldTrans=1.;
vec3 fieldLight=vec3(0.);
bool probeHit=false;vec3 probeColor;
void sampleLayer(int chart,vec3 q,float ds){
 float h=uParams.z,a=uParams.y,r;
 if(chart==3){
    float co=cos(q.x/h),b=a-h*co;
    r=abs(co)/(h*b)*(.3*2./PI)*(.3-.3*2./PI);
 }else{
    float u=q.z/a,f=(u+1.)*.5;
    f=f*f*f*(10.+f*(-15.+6.*f));
    float fp=.9375*(1.-u*u)*(1.-u*u), fpp=-3.75*u*(1.-u*u);
    float x=-dot(q.xy,filmColorData);
    float d2phi=-3.*x*fpp-x*x*(fp*fp+f*fpp);
    r=abs(d2phi)/13.519213344*pow(.3/a,2.);
 }
 float z=clamp(log(1.+30.*r)/log(3001.),0.,1.);
 vec3 color=clamp(1.5-abs(4.*z-vec3(3.,2.,1.)),0.,1.);
 float T=exp(-filmState.y*ds/h*(.055+2.8*z*z));
 fieldLight+=fieldTrans*(1.-T)*color;fieldTrans*=T;
}
void thinFlip(int m,inout vec3 q,inout vec3 v,inout float kt,inout float time,inout float scale){
 PM P;vec4 X=pmLocate(m,vec4(time,q),P),K=pmInverse(P,vec4(kt,v));
 int other=1-m;PM B=pmAt(other,X.x);
 vec3 Y=vec3(-X.y,X.z,0.),win=cross(P.w,X.yzw),wout=cross(B.w,Y);
 float conserved=(1.+dot(P.a,X.yzw))*K.x-dot(win,K.yzw);
 vec2 pt=vec2(-K.y,K.z);float E=conserved+dot(wout.xy,pt),N=1.+dot(B.a,Y);
 float den=(N-wout.z)*(N+wout.z),b=E*wout.z;
 float hi=max(abs(pt.x),abs(pt.y)),lo=min(abs(pt.x),abs(pt.y));
 float D=b*b+den*((abs(E)-N*hi)*(abs(E)+N*hi)-N*N*lo*lo);
 if(D<0.){vec4 back=P.F*vec4(K.xyz,-K.w);float l=length(back.yzw);v=back.yzw/l;kt=back.x/l;scale*=l;return;}
 float pn=(b-sign(K.w)*sqrt(D))/den;vec4 ray=B.F*vec4((E+wout.z*pn)/N,pt,pn);
 vec4 hit=B.z+B.F*vec4(0.,Y);q=hit.yzw;time=hit.x;float l=length(ray.yzw);v=ray.yzw/l;kt=ray.x/l;scale*=l;
}
uniform vec3 fractureState; // fraction of stress colour, debris enabled, retained peak weight
vec3 stressPaint(vec3 checker,vec3 n,vec3 material,float side,float memory){
 float current=1.-smoothstep(0.,.15,side);
 float retained=memory*fractureState.z;
 float level=max(current,retained);
 vec3 key=esPalette(level,1.);
 float shade=.72+.26*max(0.,dot(n,normalize(vec3(-.35,.72,.55))));
 // Keep the material checks legible under the illustrative stress field.
 vec3 face=abs(n);vec2 uv=face.x>.5?material.yz:face.y>.5?material.xz:material.xy;
 float check=mod(floor((uv.x+.145)/.0725)+floor((uv.y+.145)/.0725),2.);
 vec3 target=key*mix(shade*(.86+.14*check),1.,smoothstep(.88,1.,level)*.74);
 vec3 radiance=-log(1.-.94*pow(target,vec3(2.2)))/uExposure;
 return mix(checker,radiance,fractureState.x);
}
void pieces(vec3 ro,vec3 rd,float kt,inout float best){
 mat3 ax=filmOutR;vec3 p=transpose(ax)*(ro-filmOut),d=transpose(ax)*(rd-filmOutV*(kt*uInvC));
 vec3 inv=vec3(1.)/vec3(d.x==0.?1.e-30:d.x,d.y==0.?1.e-30:d.y,d.z==0.?1.e-30:d.z);
 int node=0;vec3 finalN=vec3(0.),material=vec3(0.);float side=0.,memory=0.;
 for(int visit=0;visit<1023;visit++){
   if(node>=1023)break;
   int row=9+node/6,col=3*(node%6);
   vec4 lo=obj(row,col),hi=obj(row,col+1);
   vec3 t0=(lo.xyz-p)*inv,t1=(hi.xyz-p)*inv;
   vec3 tl=min(t0,t1),th=max(t0,t1);
   float enter=max(tl.x,max(tl.y,tl.z)),leave=min(th.x,min(th.y,th.z));
   if(leave<max(enter,2.e-5)||enter>=best){node=int(lo.w);continue;}
   if(hi.w<0.){node++;continue;}
   vec3 center=.5*(lo.xyz+hi.xyz),hs=.5*(hi.xyz-lo.xyz);
   vec2 roots;vec3 nearN,farN;
   if(bodySlab(p-center,d,hs,roots,nearN,farN)){
     for(int j=0;j<2;j++){
       float hit=roots[j];if(hit<=2.e-5||hit>=best)continue;
       float plane=dot(ro+hit*rd-filmB,filmR[2]);if(plane<0.)continue;
       vec4 ref=obj(row,col+2);
       material=ref.xyz+p+hit*d-center;finalN=j==0?nearN:farN;
       side=plane;memory=ref.w;best=hit;
     }
   }
   node++;
 }
 if(dot(finalN,finalN)>.5){
   vec3 paint=boxChecker(material,finalN,vec3(.145),vec3(.2,.58,.94),max(.0002,best*uTanHalfFov/uResolution.x));
   probeColor=stressPaint(shadeLit(paint,finalN,unit(d),best,.65,unit(vec3(-.45,.9,.35))),finalN,material,side,memory);
   probeHit=true;solidNearest=false;nearestRow=0;
 }
}
void marker(vec3 ro,vec3 rd,float kt,inout float best){
 vec3 halfSize=vec3(.145);
 for(int m=0;m<2;m++){
    if((m==1&&filmState.w<-.22)||(m==0&&filmState.w>.22))continue;
    if(m==1&&fractureState.y>.5){pieces(ro,rd,kt,best);continue;}
    mat3 ax=m==0?mat3(1.):filmOutR;
    vec3 center=m==0?vec3(-2.2,0.,filmState.z):filmOut;
    vec3 vel=m==0?vec3(0.,0.,-1.44):filmOutV;
    vec3 p=transpose(ax)*(ro-center),d=transpose(ax)*(rd-vel*(kt*uInvC));
    vec2 roots;vec3 nearN,farN;if(!bodySlab(p,d,halfSize,roots,nearN,farN))continue;
    for(int j=0;j<2;j++){
       float t=roots[j];if(t<=2.e-5||t>=best)continue;
       vec3 world=ro+t*rd;
       float side=m==0?world.z:dot(world-filmB,filmR[2]);
       if(side<0.)continue;
       vec3 n=j==0?nearN:farN,hit=p+t*d;
       vec3 paint=boxChecker(hit,n,halfSize,vec3(.2,.58,.94),max(.0002,t*uTanHalfFov/uResolution.x));
       probeColor=shadeLit(paint,n,unit(d),t,.65,unit(vec3(-.45,.9,.35)));
       if(abs(filmState.w)<.24){
          float glint=1.-smoothstep(.004,.020,side);
          probeColor=mix(probeColor,vec3(1.35,.75,.19),glint*.82*(1.-fractureState.x));
       }
       probeColor=stressPaint(probeColor,n,hit,side,0.);
       probeHit=true;solidNearest=false;nearestRow=0;best=t;
    }
 }
}

uniform sampler2D solvedMesh;
uniform int solvedN,setupFull;
uniform mat3 solvedA,solvedB;
uniform float solvedScale;
vec4 meshTex(int i){return texelFetch(solvedMesh,ivec2(i%1024,i/1024),0);}
bool meshBox(int addr,vec3 o,vec3 inv,float best){
 vec3 lo=(meshTex(addr).xyz-o)*inv,hi=(meshTex(addr+1).xyz-o)*inv;
 vec3 a=min(lo,hi),b=max(lo,hi);float enter=max(a.x,max(a.y,a.z)),leave=min(b.x,min(b.y,b.z));
 return leave>=max(2.e-5,enter)&&enter<best;
}
void meshTriangle(vec4 a,vec4 b,vec4 c,vec3 o,vec3 d,int m,float raw,
                  inout float best,inout vec3 normHit,inout float stress){
 vec3 ab=b.xyz-a.xyz,ac=c.xyz-a.xyz,p=cross(d,ac);float det=dot(ab,p);
 if(abs(det)<1.e-12)return;vec3 dif=o-a.xyz;float u=dot(dif,p)/det;
 if(u<0.||u>1.)return;vec3 h=cross(dif,ab);float v=dot(d,h)/det;
 if(v<0.||u+v>1.)return;float t=dot(ac,h)/det;
 if(t<=2.e-5||t>=best)return;float z=o.z+t*d.z;
 if(setupFull==0 && ((m==0&&z>0.)||(m==1&&z<0.)))return;
 best=t;normHit=normalize(cross(ab,ac));if(dot(normHit,d)>0.)normHit=-normHit;
 stress=raw>=0.?raw:((1.-u-v)*a.w+u*b.w+v*c.w);
}
void solvedHit(vec3 ro,vec3 rd,inout float best){
 if(solvedN==0)return;
 int n=solvedN,g=n/16,L=n/4,coarse=14,tile=coarse+12*g*g,verts=tile+12*L*L,cells=verts+6*(n+1)*(n+1);
 for(int m=0;m<2;m++){
  if(setupFull!=0 && m==0)continue;mat3 ori=m==0?solvedA:solvedB;vec3 ctr=m==0?vec3(-3.,0.,0.):filmB;
  vec3 o=transpose(ori)*(ro-ctr),d=transpose(ori)*rd;
  vec3 inv=1./vec3(d.x==0.?1.e-30:d.x,d.y==0.?1.e-30:d.y,d.z==0.?1.e-30:d.z);
  if(!meshBox(0,o,inv,best))continue;
  float before=best,stress=0.;vec3 normal=vec3(0.);
  for(int f=0;f<6;f++){
   if(!meshBox(2+2*f,o,inv,best))continue;
   for(int group=0;group<g*g;group++){
    if(!meshBox(coarse+2*(f*g*g+group),o,inv,best))continue;
    for(int block=0;block<16;block++){
     int a=(group/g)*4+block/4,b=(group%g)*4+block%4;
     if(!meshBox(tile+2*((f*L+a)*L+b),o,inv,best))continue;
     for(int localCell=0;localCell<16;localCell++){
      int u=a*4+localCell/4,v=b*4+localCell%4,idx=verts+(f*(n+1)+u)*(n+1)+v;
      vec4 p00=meshTex(idx),p01=meshTex(idx+1),p10=meshTex(idx+n+1),p11=meshTex(idx+n+2);
      vec3 val=meshTex(cells+(f*n+u)*n+v).xyz;
      if(val.z<.5){
       meshTriangle(p00,p01,p11,o,d,m,val.x,best,normal,stress);
       meshTriangle(p00,p10,p11,o,d,m,val.y,best,normal,stress);
      }else{
       meshTriangle(p00,p10,p01,o,d,m,val.x,best,normal,stress);
       meshTriangle(p01,p10,p11,o,d,m,val.y,best,normal,stress);
      }
     }
    }
   }
  }
  if(best<before){
   solidColor=esPalette(stress,solvedScale);
   solidNormal=normalize(ori*normal);
   solidU=vec4(1.,0.,0.,0.);
   solidOpacity=1.;solidNearest=true;probeHit=false;nearestRow=0;
  }
 }
}


void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy){
  if(probeHit){color=probeColor;sourceEnergy=1.;return;}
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
// Before/after a finite motion, the marker follows an affine worldtube.
// Intersect each clipped tail directly; never march across the empty gap
// formed by taking the union of its bounds and the moving interval.
void pmMarkerTail(int row,PM P,vec4 local,vec4 k,float tau,int side,inout float best){
 float lo=0.,hi=best;if(abs(k.x)>1.e-12){float edge=-local.x/k.x;if((side==1)==(k.x>0.))lo=max(lo,edge);else hi=min(hi,edge);}else if((side==0&&local.x>0.)||(side==1&&local.x<0.))return;
 if(hi<=lo)return;vec3 p=local.yzw+lo*k.yzw-obj(row,14).xyz,h=obj(row,5).xyz,n=vec3(0.);float hit=hi-lo,glyph=0.;
 if(obj(row,6).w<2.){float a=dot(k.yzw,k.yzw),b=dot(p,k.yzw),c=dot(p,p)-h.x*h.x,D=b*b-a*c;if(a<=0.||D<0.)return;float root=sqrt(D),t=(-b-root)/a;if(t<=epsGeo())t=(-b+root)/a;if(t<=epsGeo()||t>=hit)return;hit=t;n=normalize(p+t*k.yzw);}
 else{
  labelBox(p,k.yzw,vec3(0.),vec3(h.xy,h.z*.24),vec2(1.,0.),hit,n);
  float scale=h.x/.19;int count=obj(row,7).y>.5?10:3,start=count==10?3:0;
  for(int part=0;part<2*count;part++){float face=part<count?-1.:1.;int stroke=start+part%count;vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);float before=hit;labelBox(p,k.yzw,vec3(bar.xy*vec2(face,1.)*scale,face*h.z*.62),vec3(bar.zw*scale,h.z*.38),axis.xy*vec2(face,1.),hit,n);if(hit<before)glyph=face;}
 }
 if(hit>=hi-lo)return;best=lo+hit;nearestRow=row;nearestPosition=p+hit*k.yzw;nearestNormal=n;nearestDirection=k.yzw;nearestReading=tau+local.x+best*k.x;nearestAttachedGlyph=glyph;nearestAttached=true;nearestAttachedU=P.F[0];
}
void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){
        int m=int(obj(row,13).y+.5);PM P;vec4 loc=pmLocate(m,X,P);
        vec4 dk=pmCoordinateK(P,loc.yzw,K);pmMarkerTail(row,P,vec4(0.,loc.yzw),dk,loc.x,dk.x>0.?1:0,best);
    }
float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){
  float best=FAR;
  vec4 X=vec4(rayTime,ro),K=vec4(rayDT,rd);
  probeHit=false;solidNearest=false;nearestRow=-1;int nextRow=uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;
  while(nextRow<uObjectCount){
    int row=nextRow;
    vec4 meta=obj(row,7);int following=int(meta.w+.5);
    vec4 repeatData=obj(row,13),O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);
    if(repeatData.x<0.){pmMarkerHit(row,X,K,best);nextRow=following;copy=-1;continue;}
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
  float solidBest=min(best,solidRayLimit);if(filmState.x>0.){esSurface(chart,ro,rd,rayTime,rayDT,solidBest);solidOpacity*=filmState.x;}if(solidNearest)best=min(best,solidBest);if(chart==0){if(filmState.z<7.5)marker(ro,rd,rayDT,best);solvedHit(ro,rd,best);}return best;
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
  vec4 shadeK=vec4(0.);float shadeDistance=0.,shadeLength=0.;
  float L=HALFPI*uParams.z;
  for(int iter=0;iter<uBudget;iter++){
    totalSteps=iter+1;
    if(!finite3(q)||!finite3(v)||!finite3(p)||!finite1(rayTime)||!finite1(rayDT)||!finite1(rayScale)){failed=true;break;}
    if(chart==0)pgHasEnergy=false;float dt=FAR;vec4 Z=vec4(rayTime,q),frame=vec4(rayDT,v);shadeK=frame;
    if(chart!=0&&(chart==3||uProperPairs[rayPair]!=0)){
      PG M=pgMetric(rayPair,chart,vec4(rayTime,q));vec4 k0=vec4(rayDT,v),kc=pgCoord(M,k0),z=vec4(rayTime,q);int si=chart==3?0:2;
      if(abs(q[si])>=L-2.e-5*uParams.z&&q[si]*kc[si+1]>0.){q[si]=sign(q[si])*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);events++;continue;}
      if(chart==3&&abs(q.y)>=HALFPI-2.e-6&&q.y*kc.z>0.){rimToFace(chart,q,v,sign(q.y));events++;continue;}
      if(chart!=3&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,kc.yz)>0.){faceToRim(chart,q,v);events++;continue;}
      float quality=sqrt(uStep/.1);dt=min(.055*quality/max(length(k0),1.e-6),.065*quality*uParams.z/max(abs(kc[si+1]),1.e-7));
      if(chart==3)dt=min(dt,.06*quality/max(max(abs(kc.z),abs(kc.w)),1.e-6));
      dt=min(dt,pmTimeStep(rayPair,rayTime,kc.x));
      Z=z;vec4 K=kc;vec4 pc=pgMomentum(M,kc),momentum;PG end=M;bool stationary=uParams.z<.01*uParams.x&&uProperConstant[2*rayPair]!=0&&uProperConstant[2*rayPair+1]!=0;
      if(stationary){if(!pgHasEnergy){pgConservedEnergy=(-M.N*k0.x+dot(M.beta*M.sc,k0.yzw))*rayScale;pgHasEnergy=true;}pc.x=pgConservedEnergy/rayScale;}
      bool accepted=false;
      for(int pass=0;pass<uRootSteps;pass++){vec4 meanK;pgHRK(rayPair,chart,z,pc,dt,Z,momentum,meanK);end=pgMetric(rayPair,chart,Z);K=pgRaise(end,momentum);
        if(stationary&&!pgConstrain(end,si,momentum,(2.*uRayMix-uRayMix*uRayMix)/(rayScale*rayScale),K)){dt*=.5;continue;}
        if(pgInside(chart,Z.yzw)){accepted=true;break;}
        // Form the dense polynomial from the RK mean derivative. Subtracting
        // Z-z here would lose small increments at large clocks/azimuths.
        vec4 A=3.*meanK-2.*kc-K,B=kc+K-2.*meanK;
        float lo=0.,hi=1.;for(int attempt=0;attempt<uProperLimits.w;attempt++){float mid=(lo+hi)*.5;vec4 point=z+dt*mid*(kc+mid*(A+mid*B));if(pgInside(chart,point.yzw))lo=mid;else hi=mid;}
        // Locate the chart event on the already computed dense curve.
        // Do NOT run the four Hamilton stages again just to land on a seam.
        vec4 hit=z+dt*hi*(kc+hi*(A+hi*B));
        K=kc+hi*(2.*A+3.*hi*B);
        Z=hit;dt*=hi;end=pgMetric(rayPair,chart,Z);
        if(stationary){momentum=pgMomentum(end,K);momentum.x=pgConservedEnergy/rayScale;if(!pgConstrain(end,si,momentum,(2.*uRayMix-uRayMix*uRayMix)/(rayScale*rayScale),K)){dt*=.5;continue;}}
        accepted=true;break;
      }
      if(!accepted){failed=true;break;}
      frame=pgFrame(end,K);float err=abs(pmDot(frame,frame)-pmDot(k0,k0))/max(dot(k0,k0),1.e-10);maxError=max(maxError,err);
      if(!finite1(frame.x)||!finite3(frame.yzw)||err>.025){failed=true;break;}
      shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);
    }
    solidDirect=events==0&&chart==0;solidLODFootprint=solidDirect&&dot(uCamU.yzw,uCamU.yzw)<1.e-18?.3*uTanHalfFov/uResolution.x:0.;solidLODDistance=lengthRay;float tp=FAR;int hitMouth=0;mouthUnresolvedDistance=FAR;
    if(chart==0)for(int m=0;m<uMouthCount;m++){float tm=pmHit(q,v,rayTime,rayDT,m,tp);if(tm<tp){tp=tm;hitMouth=m;}}
    solidRayLimit=chart==0?min(tp,mouthUnresolvedDistance):dt;float ts=chart==3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);shadeDistance=ts;shadeLength=lengthRay;
    if(chart==0){

      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
      if(tp>=ts||tp>FAR*.5){if(solidNearest&&solidOpacity<.9999){vec3 layer;float energy;esShade(shadeK,rayScale,layer,energy);if(uRadiometry>0.&&!esDataColor()){vec3 unshifted=layer;float D=1./max(energy,1.e-8);if(uColorShift)layer=shiftRGB(layer,D);if(uDoppler)layer*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);layer=mix(unshifted,layer,uRadiometry);}solidAccum+=solidTransmission*solidOpacity*layer;solidTransmission*=1.-solidOpacity;float advance=ts+3.e-5;vec4 continuation=shadeK;if(chart!=0){float f=clamp(advance/dt,0.,1.);vec4 solidCurveStart=pgCoord(pgMetric(rayPair,chart,vec4(rayTime,q)),vec4(rayDT,v)),solidCurveEnd=pgCoord(pgMetric(rayPair,chart,Z),frame);continuation=6.*f*(1.-f)*shadeK+(3.*f*f-4.*f+1.)*solidCurveStart+(3.*f*f-2.*f)*solidCurveEnd;}q+=shadeK.yzw*advance;rayTime+=shadeK.x*advance;lengthRay+=advance;if(chart!=0){vec4 tangent=pgFrame(pgMetric(rayPair,chart,vec4(rayTime,q)),continuation);float ss=length(tangent.yzw);v=tangent.yzw/ss;rayDT=tangent.x/ss;rayScale*=ss;}continue;}
        if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
        lengthRay+=ts<FAR*.5?ts:0.;done=true;break;
      }
      if(uDebug==8){PM F;vec4 E=pmLocate(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp),F);outColor=vec4(tp,E.x,length(E.yz),E.w);return;}if(uDebug==9){outColor=vec4(float(uProperSteady[hitMouth]),uParams.y,uProperRanges[hitMouth].y,float(hitMouth));return;}q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;if(uParams.y==0.){thinFlip(hitMouth,q,v,rayDT,rayTime,rayScale);events++;continue;}externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);
      if(chart==3)p=v*rimScale(q);events++;
      // A disk is convex: if both endpoints lie strictly inside it, the entire
      // face segment misses the curved rim. Consume the same two budget steps.
      if(uProperPairs[rayPair]==0&&(chart==1||chart==2)&&iter+1<uBudget&&abs(v.z)>1.e-12){
        float straight=max(((v.z>0.?L:-L)-q.z)/v.z,0.);vec3 end=q+v*straight;
        float innerRadius2=uParams.x*uParams.x*(1.-4.e-6);
        if(straight<FAR*.5&&dot(q.xy,q.xy)<innerRadius2&&dot(end.xy,end.xy)<innerRadius2&&emptyFaceSegment(chart,q,end)){
          q=end;lengthRay+=straight;rayTime+=rayDT*straight;
          throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);events++;iter++;totalSteps=iter+1;
        }
      }
    }else if(chart==3||uProperPairs[rayPair]!=0){
      if(chart!=3&&ts<=dt){if(solidNearest&&solidOpacity<.9999){vec3 layer;float energy;esShade(shadeK,rayScale,layer,energy);if(uRadiometry>0.&&!esDataColor()){vec3 unshifted=layer;float D=1./max(energy,1.e-8);if(uColorShift)layer=shiftRGB(layer,D);if(uDoppler)layer*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);layer=mix(unshifted,layer,uRadiometry);}solidAccum+=solidTransmission*solidOpacity*layer;solidTransmission*=1.-solidOpacity;float advance=ts+3.e-5;vec4 continuation=shadeK;if(chart!=0){float f=clamp(advance/dt,0.,1.);vec4 solidCurveStart=pgCoord(pgMetric(rayPair,chart,vec4(rayTime,q)),vec4(rayDT,v)),solidCurveEnd=pgCoord(pgMetric(rayPair,chart,Z),frame);continuation=6.*f*(1.-f)*shadeK+(3.*f*f-4.*f+1.)*solidCurveStart+(3.*f*f-2.*f)*solidCurveEnd;}q+=shadeK.yzw*advance;rayTime+=shadeK.x*advance;lengthRay+=advance;if(chart!=0){vec4 tangent=pgFrame(pgMetric(rayPair,chart,vec4(rayTime,q)),continuation);float ss=length(tangent.yzw);v=tangent.yzw/ss;rayDT=tangent.x/ss;rayScale*=ss;}continue;}done=true;break;}
      if(filmState.y>0.){sampleLayer(chart,mix(q,Z.yzw,.25),.5*dt);sampleLayer(chart,mix(q,Z.yzw,.75),.5*dt);}
      q=Z.yzw;rayTime=Z.x;float speed=length(frame.yzw);if(!(speed>1.e-10)){failed=true;break;}v=frame.yzw/speed;rayDT=frame.x/speed;rayScale*=speed;lengthRay+=dt;rimLength+=dt;rimSteps++;
    }else if(chart==1||chart==2){
      float faceExit=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
      float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
      float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
      float dt=min(faceExit,tr);
      float bodyHit=ts;
      if(bodyHit<=dt){
        if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
        lengthRay+=bodyHit;rayTime+=rayDT*bodyHit;done=true;break;
      }
      if(!finite1(dt)||dt>FAR*.5){failed=true;break;}
      if(tr<faceExit && abs(signedB(q.z+v.z*tr))<=uSingEps){singular=true;break;}
      q+=v*dt;lengthRay+=dt;rayTime+=rayDT*dt;
      if(faceExit<=tr)throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);
      else{faceToRim(chart,q,v);p=v*rimScale(q);}events++;
    }
  }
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
  vec3 display=pow(clamp(col,0.,1.),vec3(1./2.2));outColor=vec4(fieldLight+fieldTrans*display,1.);

}
