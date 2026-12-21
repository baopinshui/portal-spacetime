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
float pmTimeStep(int pair,float t,float kt){float h=FAR;if(abs(kt)<1.e-12)return h;for(int side=0;side<2;side++){int m=2*pair+side;vec4 r=uProperRanges[m];if(r.y<2.)continue;float end=r.z+(r.y-1.)*r.w,delta=0.;if(uProperMeta[m].x<.5){if(t<r.z){if(kt<0.)continue;delta=r.z-t;}else if(t>end){if(kt>0.)continue;delta=t-end;}}h=min(h,max(delta,4.*r.w)/abs(kt));}return h;}


PM pmHitFrame;vec4 pmHitEvent,pmHitK;int pmHitMouth=-1;
void pmHitData(int m,vec4 X,vec4 K,out PM frame,out vec4 event,out vec4 tangent){if(pmHitMouth==m){frame=pmHitFrame;event=pmHitEvent;tangent=pmHitK;}else{event=pmLocate(m,X,frame);tangent=pmInverse(frame,K);}}

void externalToThroat4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  rayPair=m/2;
  PM portalFrame;vec4 local,tangent;pmHitData(m,vec4(rayTime,q),vec4(rayDT,v),portalFrame,local,tangent);vec4 X=glueFour(m,local,true),K=glueFour(m,tangent,true);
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
int lastExit=-1;
void throatToExternal4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  m+=2*rayPair;lastExit=m;float kap=kappa(m),B=uParams.y;vec3 x,w;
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
vec4 pgCoord(PG G,vec4 k){float t=k.x/G.N;return vec4(t,k.yzw/G.sc-G.beta*t);}
vec4 pgFrame(PG G,vec4 k){return vec4(G.N*k.x,G.sc*(k.yzw+G.beta*k.x));}


// Direct Hamilton equations in canonical momenta. No Christoffel tensor, no
// numerical metric derivatives, and separate face / rim algebra.
uniform int uProperMotionBits[8];
// The final flow evaluation already knows lapse and spatial scales. Its
// consumer uses these four scalars; intermediate stage stores are dead.

vec4 pgMomentum(PG G,vec4 k){vec3 p=G.sc*G.sc*(k.yzw+G.beta*k.x);return vec4(-G.N*G.N*k.x+dot(G.beta,p),p);}
vec4 pgRaise(PG G,vec4 p){float t=(dot(G.beta,p.yzw)-p.x)/(G.N*G.N);return vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);}


// The inertial rim has H=(ps^2+pb^2/b^2+pp^2/r^2)/2.
// Time momentum and pp are cyclic. Integrate (sigma,beta,ps,pb/h) in xi=lambda/h.
uniform int uCurveQuery;
vec3 pgStaticScale(vec3 q){float b=uParams.y-uParams.z*cos(q.x/uParams.z);return vec3(1.,b,uParams.x+b*cos(q.y));}
vec3 pgStaticUnitScale(vec3 q){float b=uParams.y/uParams.z-cos(q.x);return vec3(1.,b,uParams.x+uParams.z*b*cos(q.y));}
vec4 pgOffsetTrig(vec2 delta,vec4 base){
 vec2 x=delta,t=x*x,s,c;
 // Angle addition reuses each step's range reduction. The polynomial's
 // error on [-1,1] is below single-precision rounding; larger offsets
 // use the full elementary function without restricting the trajectory.
 if(max(abs(x.x),abs(x.y))<=1.){
  s=x*(1.+t*(-1./6.+t*(1./120.+t*(-1./5040.+t*(1./362880.-t/39916800.)))));
  c=1.+t*(-.5+t*(1./24.+t*(-1./720.+t*(1./40320.-t/3628800.))));
 }else{s=sin(x);c=cos(x);}
 return vec4(base.xz*c+base.yw*s,base.yw*c-base.xz*s).xzyw;
}
vec4 pgStaticFlow(vec2 delta,vec3 p,vec4 base,out float azimuth){
 vec4 tr=pgOffsetTrig(delta,base);float h=uParams.z,S=tr.x,b=uParams.y/h-tr.y,cb=tr.w,r=uParams.x+h*b*cb;
 float db=p.y/(b*b),df=p.z/(r*r);azimuth=h*df;
 return vec4(p.x,db,b*S*db*db+h*r*S*cb*df*df,-h*r*b*tr.z*df*df);
}
void pgStaticRK(vec3 q,vec3 p,float h,out vec3 Q,out vec3 P,out vec3 mean,out vec4 trig,out vec3 C,out vec2 Cp){
 trig=vec4(sin(q.x),cos(q.x),sin(q.y),cos(q.y));
 float f1,f2,f3,f4,f5,f6;
 vec4 k1=pgStaticFlow(vec2(0.),p,trig,f1),z=h*(1./5.*k1);
 vec4 k2=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f2);z=h*(3./40.*k1+9./40.*k2);
 vec4 k3=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f3);z=h*(44./45.*k1-56./15.*k2+32./9.*k3);
 vec4 k4=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f4);z=h*(19372./6561.*k1-25360./2187.*k2+64448./6561.*k3-212./729.*k4);
 vec4 k5=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f5);z=h*(9017./3168.*k1-355./33.*k2+46732./5247.*k3+49./176.*k4-5103./18656.*k5);
 vec4 k6=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f6),m=35./384.*k1+500./1113.*k3+125./192.*k4-2187./6784.*k5+11./84.*k6;
 mean=vec3(m.xy,35./384.*f1+500./1113.*f3+125./192.*f4-2187./6784.*f5+11./84.*f6);Q=q+h*mean;P=vec3(p.xy+h*m.zw,p.z);C=vec3(0.);Cp=vec2(0.);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec4 dense=-12715105075./11282082432.*k1+87487479700./32700410799.*k3-10690763975./1880347072.*k4+701980252875./199316789632.*k5-1453857185./822651844.*k6;
  float cf=-12715105075./11282082432.*f1+87487479700./32700410799.*f3-10690763975./1880347072.*f4+701980252875./199316789632.*f5-1453857185./822651844.*f6,f7;
  vec4 k7=pgStaticFlow(Q.xy-q.xy,P,trig,f7);dense+=69997945./29380423.*k7;
  C=vec3(dense.xy,cf+69997945./29380423.*f7);Cp=dense.zw;
 }
}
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
float pgDenseTurn(float q,float v,float A,float B,float C,float edge,float h){
 float d=(q-edge)/h,best=FAR;vec4 roots=vec4(FAR);bool reciprocal=abs(d)>abs(C);
 if(d==0.){
  if(v!=0.){float y=mouthCubicLargest(A/v,B/v,C/v);if(y>=1.)roots.x=1./y;}
  else if(A!=0.){vec2 y;if(mouthQuadratic(B/A,C/A,y)>0){float t=max(y.x,y.y);if(t>=1.)roots.x=1./t;}}
  reciprocal=false;
 }else if(reciprocal)roots=pmQuartic(v/d,A/d,B/d,C/d);
 else if(C!=0.)roots=pmQuartic(B/C,A/C,v/C,d/C);
 for(int i=0;i<4;i++){
  float f=roots[i];if(f>=FAR*.5)continue;if(reciprocal){if(f<1.)continue;f=1./f;}
  if(f>0.&&f<=1.&&(v+f*(2.*A+f*(3.*B+4.*f*C)))*edge>0.)best=min(best,f);
 }
 return best;
}
void pgStaticStep(vec3 q,vec3 p,inout float h,out vec3 Q,out vec3 P){
 vec3 mean,C;vec2 Cp;vec4 trig;pgStaticRK(q,p,h,Q,P,mean,trig,C,Cp);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec3 sc=pgStaticUnitScale(q),end=pgStaticUnitScale(Q),v0=p/(sc*sc),v1=P/(end*end);v0.z*=uParams.z;v1.z*=uParams.z;
  vec3 A=3.*mean-2.*v0-v1+C,B=v0+v1-2.*mean-2.*C;
  float event=2.;int axis=-1;float bound=0.;
  if(abs(Q.x)>HALFPI){bound=sign(Q.x)*HALFPI;event=pgDenseEvent(q.x,v0.x,A.x,B.x,C.x,bound,h);axis=0;}
  if(abs(Q.y)>HALFPI){float edge=sign(Q.y)*HALFPI,f=pgDenseEvent(q.y,v0.y,A.y,B.y,C.y,edge,h);if(f<event){event=f;bound=edge;axis=1;}}
  float unused;vec2 dp0=pgStaticFlow(vec2(0.),p,trig,unused).zw,dp1=pgStaticFlow(Q.xy-q.xy,P,trig,unused).zw,mp=(P.xy-p.xy)/h;
  vec2 Ap=3.*mp-2.*dp0-dp1+Cp,Bp=dp0+dp1-2.*mp-2.*Cp;
  Q=q+h*event*(v0+event*(A+event*(B+event*C)));Q[axis]=bound;
  P.xy=p.xy+h*event*(dp0+event*(Ap+event*(Bp+event*Cp)));h*=event;
 }
}
// A rim contains no ordinary surfaces. Carry canonical momenta continuously
// until the next chart event; the outer loop handles intersection/shading.
// A volumetric surface query consumes individual segments instead.
void pgStaticTransit(vec3 q,vec3 v,float temporal,int available,out vec3 Q,out vec3 V,out float distance,out int count){
 q.x/=uParams.z;vec3 P=v*pgStaticUnitScale(q);Q=q;distance=0.;count=0;
 float quality=pow(uStep/.1,.2),base=.28*quality/(uParams.z*sqrt(temporal*temporal+dot(v,v)));
 for(int j=0;j<available;j++){
  vec3 sc=pgStaticUnitScale(Q),k=P/(sc*sc);k.z*=uParams.z;float h=min(base,.35*quality/max(abs(k.x),1.e-7));
  h=min(h,.28*quality/max(max(abs(k.y),abs(k.z)),1.e-6));
  if(uCurveQuery!=0){float q=sqrt(uStep/.1);h=min(h,min(.055*q/(uParams.z*sqrt(temporal*temporal+dot(v,v))),.065*q/max(abs(k.x),1.e-7)));h=min(h,.06*q/max(max(abs(k.y),abs(k.z)),1.e-6));}
  vec3 next,momentum;pgStaticStep(Q,P,h,next,momentum);Q=next;P=momentum;distance+=h*uParams.z;count++;
  if(uCurveQuery!=0||abs(Q.x)>=HALFPI||abs(Q.y)>=HALFPI)break;
 }
 V=P/pgStaticUnitScale(Q);Q.x*=uParams.z;
}

// Thickness-normalized transport: sigma=s/h, xi=lambda/h. Time and face
// coordinates remain in world units; on the rim store pb/h rather than pb.
// This is an exact change of variables, not the zero-thickness limit.
// All normal-control 1/h factors are cancelled here, before float arithmetic.
vec4 pgUnitGeometry;
bool pgUnitInside(int chart,vec4 z){return chart==3?(abs(z.y)<=HALFPI&&abs(z.z)<=HALFPI):(abs(z.w)<=HALFPI&&dot(z.yz,z.yz)<=uParams.x*uParams.x);}
vec4 pgUnitDecode(int chart,vec4 z){z[chart==3?1:3]*=uParams.z;return z;}
void pgUnitFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 bool rim=chart==3,accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&2)!=0;
 float h=uParams.z,sigma=rim?z.y:z.w,s=h*sigma,sg=chart==2?-1.:1.,x=clamp((sigma+HALFPI)/PI,0.,1.);
 float f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/PI;
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);
 vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),da=(B.a-A.a)*df,dw=(B.w-A.w)*df;
 if(!rim){
  vec3 rho=vec3(z.yz,sg*s),beta=vec3(0.);if(rotating){vec3 W=cross(w,rho);beta=vec3(W.xy,sg*W.z);}
  float N=accelerated?1.+dot(a,rho):1.,kt=(dot(beta,p.yzw)-p.x)/(N*N);
  pgUnitGeometry=vec4(N,1.,1.,1.);dz=vec4(h*kt,h*(p.yz-beta.xy*kt),p.w-beta.z*kt);dp=vec4(0.);
  if(rotating){vec3 K=vec3(p.yz,sg*p.w);dp.x=h*kt*dot(K,cross(wd,rho));dp.yzw=kt*vec3(h*dot(K,cross(w,vec3(1.,0.,0.))),h*dot(K,cross(w,vec3(0.,1.,0.))),dot(K,cross(w,vec3(0.,0.,h*sg))+cross(dw,rho)));}
  if(accelerated)dp-=N*kt*kt*vec4(h*dot(ad,rho),h*a.xy,h*sg*a.z+dot(da,rho));return;
 }
 float S=sin(sigma),C=cos(sigma),b=uParams.y/h-C,cb=cos(z.z),sb=sin(z.z),r=uParams.x+h*b*cb;
 vec2 er=vec2(cos(z.w),sin(z.w)),ef=vec2(-er.y,er.x);
 float wr=dot(w.xy,er),wf=dot(w.xy,ef),ar=dot(a.xy,er),T=s*sb,rs=S*cb;
 float F0=rs*T-sb*r,F1=-(sb*T+rs*r)/b,F2=T/r;
 vec3 beta=rotating?vec3(wf*F0,wf*F1,w.z-wr*F2):vec3(0.),K=p.yzw/vec3(1.,b*b,r*r);
 float N=accelerated?1.+ar*r+a.z*T:1.,kt=(dot(beta,p.yzw)-p.x)/(N*N),lapse=N*kt*kt;
 pgUnitGeometry=vec4(N,1.,b,r);
 dz=vec4(h*kt,K.xy-beta.xy*kt,h*(K.z-beta.z*kt));
 dp=vec4(0.,b*S*K.y*K.y+h*r*rs*K.z*K.z,-h*r*b*sb*K.z*K.z,0.);
 if(rotating){
  float wtf=dot(wd.xy,ef),wtr=dot(wd.xy,er);
  dp.x=h*kt*dot(p.yzw,vec3(wtf*F0,wtf*F1,wd.z-wtr*F2));
  float wsf=dot(dw.xy,ef),wsr=dot(dw.xy,er);
  vec3 bs=vec3(wsf*F0+wf*C*cb*T,wsf*F1-wf*(h*sb*sb+C*cb*r+h*rs*rs+F1*S)/b,dw.z-wsr*F2-h*wr*(sb-F2*rs)/r);
  dp.y+=kt*dot(p.yzw,bs);
  vec3 bb=vec3(wf*(S*s*(cb*cb-sb*sb)-cb*r+h*b*sb*sb),-wf*(2.*s*sb*cb-S*sb*r-h*rs*b*sb)/b,-wr*(s*cb+h*F2*b*sb)/r);
  dp.z+=kt*dot(p.yzw,bb);
  dp.w=h*kt*dot(p.yzw,vec3(-wr*F0,-wr*F1,-wf*F2));
 }
 if(accelerated)dp-=lapse*vec4(h*(dot(ad.xy,er)*r+ad.z*T),h*(ar*rs+a.z*sb)+dot(da.xy,er)*r+da.z*T,-h*ar*b*sb+a.z*s*cb,h*dot(a.xy,ef)*r);
}

// Continuous canonical transport between chart/surface events. Keep the
// momentum, metric and endpoint tangent alive across ordinary RK steps.
// A queried surface consumes one segment; an empty chart consumes the run.
// Dormand-Prince fifth-order propagation and Shampine quartic dense output.
// Only the fifth-order formula is evaluated: no embedded error, retry or
// rejection loop. The endpoint derivative becomes the next first stage.
// Coefficient reference: scipy/integrate/_ivp/rk.py, RK45 A/B/P tables.
void pgMotionRK(int pair,int chart,vec4 z,vec4 p,float h,vec4 k1,vec4 d1,out vec4 Z,out vec4 P,out vec4 meanK,out vec4 k7,out vec4 d7,out vec4 C,out vec4 Cp){
 vec4 k2=vec4(0.),d2=k2,k3=k2,d3=k2,k4=k2,d4=k2,k5=k2,d5=k2,k6=k2,d6=k2;
 // One flow call site. The stage count is a uniform (four + one), so every
 // active lane executes the same fixed six-stage formula while the native
 // compiler shares the large Hamiltonian body across stages.
 for(int stage=0;stage<uProperStages+1;stage++){
  vec4 dx,dp;
  if(stage==0){dx=1./5.*k1;dp=1./5.*d1;}
  else if(stage==1){dx=3./40.*k1+9./40.*k2;dp=3./40.*d1+9./40.*d2;}
  else if(stage==2){dx=44./45.*k1-56./15.*k2+32./9.*k3;dp=44./45.*d1-56./15.*d2+32./9.*d3;}
  else if(stage==3){dx=19372./6561.*k1-25360./2187.*k2+64448./6561.*k3-212./729.*k4;dp=19372./6561.*d1-25360./2187.*d2+64448./6561.*d3-212./729.*d4;}
  else{dx=9017./3168.*k1-355./33.*k2+46732./5247.*k3+49./176.*k4-5103./18656.*k5;dp=9017./3168.*d1-355./33.*d2+46732./5247.*d3+49./176.*d4-5103./18656.*d5;}
  pgUnitFlow(pair,chart,z+h*dx,p+h*dp,k6,d6);
  if(stage==0){k2=k6;d2=d6;}else if(stage==1){k3=k6;d3=d6;}else if(stage==2){k4=k6;d4=d6;}else if(stage==3){k5=k6;d5=d6;}
 }
 meanK=35./384.*k1+500./1113.*k3+125./192.*k4-2187./6784.*k5+11./84.*k6;
 Z=z+h*meanK;P=p+h*(35./384.*d1+500./1113.*d3+125./192.*d4-2187./6784.*d5+11./84.*d6);
 C=Cp=vec4(0.);
 // Finish all uses of stages 1..6 before evaluating the endpoint. Keeping
 // those 48 scalar derivatives live across another flow raises register use.
 {
  C=-12715105075./11282082432.*k1+87487479700./32700410799.*k3-10690763975./1880347072.*k4+701980252875./199316789632.*k5-1453857185./822651844.*k6;
  Cp=-12715105075./11282082432.*d1+87487479700./32700410799.*d3-10690763975./1880347072.*d4+701980252875./199316789632.*d5-1453857185./822651844.*d6;
 }
 pgUnitFlow(pair,chart,Z,P,k7,d7);
 C+=69997945./29380423.*k7;Cp+=69997945./29380423.*d7;
}
float pgMotionPlane(float q,float v,float A,float B,float C,float edge,float h){
 float orient=sign(edge),d=(edge-q)*orient/h,w=v*orient,a=(A+B+C)*orient,root=sqrt(w*w+4.*a*d);
 float f=w<0.?(root-w)/(2.*a):2.*d/(root+w);
 float F=f*f*((f-1.)*B+(f*f-1.)*C),D=v+f*(2.*A+f*(3.*B+4.*f*C));
 return f-F*D/(D*D-F*(A+f*(3.*B+6.*f*C)));
}
float pgCircleEvent(vec2 q,vec2 v,vec2 mean,vec2 A,vec2 B,vec2 C,float h){
 float d=(uParams.x-length(q))*(uParams.x+length(q)),b=dot(q,mean),a=dot(mean,mean),root=sqrt(b*b+a*d);
 float f=b<0.?(root-b)/(h*a):d/(h*(root+b));
 vec2 x=q+h*f*(v+f*(A+f*(B+f*C))),dx=v+f*(2.*A+f*(3.*B+4.*f*C));
 float F=dot(x,x)-uParams.x*uParams.x,D=2.*h*dot(x,dx),DD=2.*h*h*dot(dx,dx)+4.*h*dot(x,A+f*(3.*B+6.*f*C));
 return f-2.*F*D/(2.*D*D-F*DD);
}
void pgMotionTransit(int pair,int chart,vec4 z,vec4 frame,PG G,vec4 k,int available,bool segmentOnly,out vec4 Z,out vec4 F,out vec4 K,out float distance,out int count){
 int si=chart==3?1:3;float thickness=uParams.z;
 vec4 p=pgMomentum(G,k);if(chart==3)p.z/=thickness;
 Z=z;Z[si]/=thickness;F=frame;K=k;distance=0.;count=0;
 float quality=pow(uStep/.1,.2);vec4 v0,d0;pgUnitFlow(pair,chart,Z,p,v0,d0);
 for(int j=0;j<available;j++){
  float h=min(.4*quality/(thickness*length(F)),(chart==3?.5:.9)*quality/max(abs(v0[si]),1.e-7));
  // Normal momentum can turn while sigma' is zero. Bound the dimensionless
  // phase-space advance, not distance to a seam; no retry or rejected step.
  h=min(h,.65*quality/max(abs(v0[si])+sqrt(abs(d0[si])),1.e-7));
  if(chart==3)h=min(h,.4*quality/max(max(abs(v0.z),abs(v0.w)),1.e-6));
  // Surface queries retain their original chord resolution. Empty charts
  // use the higher-order transport step independently of material sampling.
  if(segmentOnly){float q=sqrt(uStep/.1);h=min(h,min(.055*q/(thickness*length(F)),.065*q/max(abs(v0[si]),1.e-7)));if(chart==3)h=min(h,.06*q/max(max(abs(v0.z),abs(v0.w)),1.e-6));}
  h=min(h,pmTimeStep(pair,Z.x,v0.x));
  vec4 next,momentum,mean,v1,d1,C,Cp;pgMotionRK(pair,chart,Z,p,h,v0,d0,next,momentum,mean,v1,d1,C,Cp);
  bool turning=v0[si]*v1[si]<0.||(chart==3&&v0.z*v1.z<0.);
  bool boundary=!pgUnitInside(chart,next);
  if(boundary||turning){
   vec4 A=3.*mean-2.*v0-v1+C,B=v0+v1-2.*mean-2.*C;
   float event=2.,bound=0.;int axis=-1;
   if(abs(next[si])>HALFPI){bound=sign(next[si])*HALFPI;event=pgMotionPlane(Z[si],v0[si],A[si],B[si],C[si],bound,h);axis=si;}
   if(v0[si]*v1[si]<0.)for(int side=0;side<2;side++){float edge=side==0?-HALFPI:HALFPI,f=pgDenseTurn(Z[si],v0[si],A[si],B[si],C[si],edge,h);if(f<event){event=f;bound=edge;axis=si;}}
   if(chart==3){
    if(abs(next.z)>HALFPI){float edge=sign(next.z)*HALFPI,f=pgMotionPlane(Z.z,v0.z,A.z,B.z,C.z,edge,h);if(f<event){event=f;bound=edge;axis=2;}}
    if(v0.z*v1.z<0.)for(int side=0;side<2;side++){float edge=side==0?-HALFPI:HALFPI,f=pgDenseTurn(Z.z,v0.z,A.z,B.z,C.z,edge,h);if(f<event){event=f;bound=edge;axis=2;}}
   }else if(dot(next.yz,next.yz)>uParams.x*uParams.x){
    float f=pgCircleEvent(Z.yz,v0.yz,mean.yz,A.yz,B.yz,C.yz,h);if(f<event){event=f;axis=0;}
   }
   boundary=event<=1.;
   if(boundary){
   vec4 mp=(momentum-p)/h,Ap=3.*mp-2.*d0-d1+Cp,Bp=d0+d1-2.*mp-2.*Cp;
   next=Z+h*event*(v0+event*(A+event*(B+event*C)));
   if(axis==0)next.yz*=uParams.x/length(next.yz);else next[axis]=bound;
   momentum=p+h*event*(d0+event*(Ap+event*(Bp+event*Cp)));h*=event;
   }
  }
  Z=next;p=momentum;distance+=h*thickness;count++;
  if(boundary){G=pgMetric(pair,chart,pgUnitDecode(chart,Z));vec4 physical=p;if(chart==3)physical.z*=thickness;K=pgRaise(G,physical);F=pgFrame(G,K);}
  else{K=v1/thickness;K[si]=v1[si];F=vec4(pgUnitGeometry.x*K.x,p.yzw/pgUnitGeometry.yzw);}
  v0=v1;d0=d1;
  if(boundary||segmentOnly)break;
 }
 Z=pgUnitDecode(chart,Z);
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


// RGB master curve fitted in display space, with fixed black and white points.
vec3 displayCurve(vec3 x){
  vec3 rgb = x + x*(1.-x)*(.425 + x*(.441 - .510*x));
  float luma = dot(rgb, vec3(.2126, .7152, .0722));
  return clamp(mix(vec3(luma), rgb, 1.10), 0., 1.);
}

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
  nearestRow=-1;int nextRow=uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;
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
  return best;
}


uniform highp sampler2D nodes,tri,art;uniform int selectedMouth;uniform float cutHeight,sweepPart,deskScale;uniform vec3 deskLight;
 vec4 node(int n){return texelFetch(nodes,ivec2(n%1024,n/1024),0);}
 vec4 face(int n){return texelFetch(tri,ivec2(n%1024,n/1024),0);}
 bool box(vec3 ro,vec3 invD,vec3 a,vec3 b,float limit){
 vec3 t0=(a-ro)*invD,t1=(b-ro)*invD,l=min(t0,t1),h=max(t0,t1);
 return max(0.,max(l.x,max(l.y,l.z)))<=min(limit,min(h.x,min(h.y,h.z)));}

int sceneHit(vec3 ro,vec3 rd,inout float best,out vec2 bary){vec3 invD=1./rd;
 int stack[40];stack[0]=0;int top=1,id=-1;bary=vec2(0.);
 while(top>0){int ix=stack[--top];vec4 a=node(2*ix),b=node(2*ix+1);if(!box(ro,invD,a.xyz,b.xyz,best))continue;
 int child=int(a.w);if(child>=0){stack[top++]=child;stack[top++]=int(b.w);continue;}
 int start=-child-1;for(int j=0;j<int(b.w);j++){int f=5*(start+j);vec3 e1=face(f+1).xyz,e2=face(f+2).xyz,h=cross(rd,e2);
 float det=dot(e1,h);if(abs(det)<1.e-8)continue;vec3 rel=ro-face(f).xyz;float u=dot(rel,h)/det;if(u<0.||u>1.)continue;
 vec3 q=cross(rel,e1);float v=dot(rd,q)/det;if(v<0.||u+v>1.)continue;float tt=dot(e2,q)/det;if(tt>.0001&&tt<best){id=f;best=tt;bary=vec2(u,v);}}
 }
return id;}

uniform vec3 barA,barB,aim,shelfLight;uniform float roomScale;uniform sampler2D contacts,fibres,signatureInk;
float noisePaper(vec2 p){return texture(fibres,p).r-.5;}
void areaLight(vec3 world,vec3 n,vec3 v,float gloss,out float irradiance,out float highlight){
  irradiance=0.;highlight=0.;
  vec3 vis=vec3(1.);
 for(int j=0;j<3;j++){vec3 delta=mix(barA,barB,.11270167+float(j)*.38729833)-world;vec2 bary;float range=length(delta)-.025*roomScale;
 int id=sceneHit(world+n*.012*roomScale,normalize(delta),range,bary);if(id>=0&&int(face(id+3).w+.5)!=5)vis[j]=0.;}
  for(int i=0;i<12;i++){
    float t=(float(i)+.5)/12.;
    vec3 delta=(mix(barA,barB,t)-world)/roomScale;
    float d2=dot(delta,delta);
    vec3 l=delta*inversesqrt(max(d2,.000001));
    float cosine=max(dot(n,l),0.);
    float alignment=dot(-l,aim);
    float beam=max(alignment,0.)*smoothstep(-.22,.55,l.z*.76+alignment*.24);
    float visibility=mix(vis.x,vis.y,smoothstep(.1127,.50,t))+(vis.z-vis.y)*smoothstep(.5,.8873,t);
    float incoming=beam*14.8/(2.+d2)*visibility;
    irradiance+=incoming*cosine;
    highlight+=incoming*smoothstep(0.,.055,cosine)*pow(max(dot(n,normalize(l+v)),0.),gloss);
  }
}
vec3 deskColor(vec3 ro,vec3 rd){
 float best=1.e5;vec2 bary;int id=sceneHit(ro,rd,best,bary);
 if(id<0)return vec3(.09,.098,.096);
 vec3 world=ro+rd*best;vec4 surface=face(id+3),co=face(id+4);
 vec2 uv=vec2(face(id).w,face(id+1).w)+co.xy*bary.x+co.zw*bary.y;
 vec3 N=normalize(cross(face(id+1).xyz,face(id+2).xyz));if(dot(rd,N)>0.)N=-N;
    int material=int(surface.w+.5);
    if(material==5){return vec3(1.,.945,.814);}
    vec3 n=N,v=-rd;
    vec3 p=world/roomScale;
    vec3 albedo=surface.rgb;
    float gloss=18.,spec=.035;
    if(material==1){
      float grit=noisePaper(p.xy*.058)*.24+noisePaper(p.xy*.21)*.15;
      albedo*=1.+grit*.52;gloss=11.;spec=.024;
      vec2 mat=(uv-.5)*vec2(18.4,9.8);
      vec2 signUV=(mat-vec2(-.15,-.28))/vec2(14.0,3.5)+.5;
      if(n.z>.98&&all(greaterThanEqual(signUV,vec2(0.)))&&all(lessThanEqual(signUV,vec2(1.)))){
        float coverage=texture(signatureInk,vec2(signUV.x,1.-signUV.y)).a;
        albedo=mix(albedo,vec3(1.),coverage*.16);
      }
      vec2 inset=abs(mat)-vec2(8.78,4.48);
      float edge=length(max(inset,0.))+min(max(inset.x,inset.y),0.)-.24;
      albedo=mix(albedo,vec3(.45,.63,.48),.52*(1.-smoothstep(.008,.023,abs(edge))));
    }else if(material==2){
      albedo*=1.+.22*noisePaper((p.xy+p.z*.43)*1.8);
    }else if(material==3){
      float freq=490.;
      albedo*=.96+.064*sin(freq*p.z)*(1.-smoothstep(.65,3.,freq*fwidth(p.z)))+.025*sin(65.*p.z);
    }else if(material==4){gloss=68.;spec=.34;}
    else if(material==6){
      if(dot(n,v)<0.)n=-n;
      float midrib=1.-smoothstep(.013,.045+fwidth(uv.y),abs(uv.y));
      float veins=abs(fract(uv.x*9.-abs(uv.y)*1.8)-.5);
      albedo*=.90+.18*uv.x+.08*(1.-smoothstep(.018,.085+fwidth(uv.x)*9.,veins));
      albedo+=vec3(.085,.089,.028)*midrib;
      gloss=27.;spec=.13;
    }else if(material==7 || material==8){gloss=material==8?196.:76.;spec=material==8?.25:.14;}
    else if(material==9)albedo=texture(art,uv).rgb*(1.+.10*noisePaper(p.xy*1.42));
    else if(material==11 || material==31){
      albedo*=1.+.028*sin(p.x*47.+2.6*sin(p.y*.33))+.12*noisePaper(p.xy*vec2(.72,.08));
      if(material==31 && n.z>.94){
        // The floor slab covers 100 x 98 units about (0,2). Contact under
        // the seat is broad, with narrower occlusion at the four rubber feet.
        vec2 xy=(uv-.5)*vec2(100.,98.)+vec2(0.,2.);
        vec2 q=vec2(abs(xy.x),xy.y);
        vec2 a=q-vec2(3.70,-5.15),b=q-vec2(3.29,-11.55);
        float d2=min(dot(a,a),dot(b,b));
        vec2 seat=(xy+vec2(0.,8.25))/vec2(4.65,3.85);
        albedo*=1.-.28*exp(-dot(seat,seat))-.36*exp(-6.*d2)-.15*exp(-.80*d2);
      }
    }
    float key,shine;areaLight(world,n,v,gloss,key,shine);
    vec3 mid=.5*(barA+barB);
    float bounced=exp(-dot(p.xy-mid.xy/roomScale,p.xy-mid.xy/roomScale)*.015);
    float ambient=.26+.23*max(n.z,0.)+.18*bounced;
    float contact=material==1 && n.z>.94?texture(contacts,(vec2((uv.x-.5)*18.4,(uv.y-.5)*9.8-1.05)/vec2(35.,16.2))+.5).r:1.;
    vec3 linear=pow(albedo,vec3(2.2))*(vec3(.81,.88,1.)*ambient*contact+vec3(.14,.20,.25)*max(dot(n,normalize(vec3(.5,-.45,.75))),0.)+vec3(1.,.80,.58)*1.23*key*mix(.70,1.,contact));
    vec3 toShelf=(shelfLight-world)/roomScale;
    float shelfDist=dot(toShelf,toShelf);
    vec3 shelfDir=toShelf*inversesqrt(max(.0001,shelfDist));
    float accent=19.*max(dot(n,shelfDir),0.)*smoothstep(.1,.85,shelfDir.z)/(1.+shelfDist);
    linear+=pow(albedo,vec3(2.2))*vec3(1.,.54,.24)*accent;
    linear+=vec3(1.,.76,.50)*shine*spec;
    if(material==4 || material==7 || material==8){
      vec3 reflection=reflect(-v,n);
      float strip=pow(max(dot(reflection,normalize(vec3(-.69,-.23,.70))),0.),12.);
      float fresnel=pow(1.-abs(dot(n,v)),3.);
      linear+=vec3(.86,.77,.62)*((material==4?.22:.055)*strip+(.01+.07*fresnel)*bounced);
      if(material==4){
        vec3 r=reflection;
        float ceiling=smoothstep(.05,.68,r.z);
        float warmBand=exp(-8.*abs(r.z+.23))*(.55+.45*r.y);
        linear+=vec3(.18,.17,.165)*ceiling+vec3(.30,.20,.115)*warmBand*bounced;
      }
    }
    vec3 deskColor=pow(vec3(1.)-exp(-linear*1.08),vec3(1./2.2));
    return deskColor;
  }

in vec2 radialParam,meridianParam;in vec2 diskParam;uniform int entryPatch;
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
    nearestRow=-1;nearestAttached=false;nearestReading=0.;nearestAttachedGlyph=0.;
    nearestPosition=nearestNormal=nearestDirection=vec3(0.);nearestAttachedU=vec4(0.);
    pmHitMouth=-1;pmHitEvent=pmHitK=vec4(0.);
    pmHitFrame=PM(vec4(0.),mat4(1.),vec3(0.),vec3(0.));
    shadeK=vec4(0.);shadeDistance=shadeLength=0.;
 
    if(!finite3(q)||!finite3(v)||!finite3(p)||!finite1(rayTime)||!finite1(rayDT)||!finite1(rayScale)){failed=true;break;}
    int pgStepCount=1;float dt=FAR;vec4 Z=vec4(rayTime,q),frame=vec4(rayDT,v);
    if(chart!=0&&(chart==3||uProperPairs[rayPair]!=0)){
      vec4 kc,K;
      if(uProperPairs[rayPair]==0&&chart==3){
        vec3 sc=pgStaticScale(q),kc=v/sc;
        if(abs(q.x)>=L-2.e-5*uParams.z&&q.x*kc.x>0.){q.x=sign(q.x)*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q.x>0.?1:0);events++;continue;}
        if(abs(q.y)>=HALFPI-2.e-6&&q.y*kc.y>0.){rimToFace(chart,q,v,sign(q.y));events++;continue;}
        vec3 Q,V;pgStaticTransit(q,v,rayDT,uBudget-iter,Q,V,dt,pgStepCount);
        Z=vec4(rayTime+rayDT*dt,Q);frame=vec4(rayDT,V);
        float err=abs(dot(frame.yzw,frame.yzw)-dot(v,v))/max(rayDT*rayDT+dot(v,v),1.e-10);maxError=max(maxError,err);
      }else{

      PG M=pgMetric(rayPair,chart,vec4(rayTime,q));vec4 k0=vec4(rayDT,v),z=vec4(rayTime,q);kc=pgCoord(M,k0);int si=chart==3?0:2;
      if(abs(q[si])>=L-2.e-5*uParams.z&&q[si]*kc[si+1]>0.){q[si]=sign(q[si])*L;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);events++;continue;}
      if(chart==3&&abs(q.y)>=HALFPI-2.e-6&&q.y*kc.z>0.){rimToFace(chart,q,v,sign(q.y));events++;continue;}
      if(chart!=3&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,kc.yz)>0.){faceToRim(chart,q,v);events++;continue;}

        bool segmentOnly=uCurveQuery!=0||(chart!=3&&uObjectHeads[chart+2*rayPair]<uObjectCount);
        pgMotionTransit(rayPair,chart,z,k0,M,kc,uBudget-iter,segmentOnly,Z,frame,K,dt,pgStepCount);
        float err=abs(pmDot(frame,frame)-pmDot(k0,k0))/max(dot(k0,k0),1.e-10);maxError=max(maxError,err);
        if(!finite1(frame.x)||!finite3(frame.yzw)||err>.025){failed=true;break;}
      }
       shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);
    }
    if(chart==0||(chart!=3&&uProperPairs[rayPair]==0))shadeK=frame;float ts=FAR;shadeDistance=ts;shadeLength=lengthRay;
    if(chart==0){
      mouthUnresolvedDistance=FAR;

      if(events==0){
        int m=selectedMouth;vec3 local,norm;
        if(entryPatch==0){
          vec2 er=normalize(radialParam),mer=normalize(meridianParam);
          norm=vec3(mer.x*er,mer.y);
          local=vec3((uParams.x+uParams.y*mer.x)*er,uParams.y*mer.y);
        }else{
          float side=entryPatch==1?1.:-1.;
          local=vec3(diskParam*uParams.x,side*uParams.y);norm=vec3(0.,0.,side);
        }
        q=center(m)+basis(m)*local;
        if(dot(norm,transpose(basis(m))*v)>=0.||q.z>cutHeight)discard;
        rayTime+=rayDT*length(q-uCamQ);
        externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,m);
        if(chart==3)p=v*rimScale(q);events++;continue;
      }
      float tp=FAR;int hitMouth=0;
      for(int m=0;m<uMouthCount;m++){if(m==lastExit)continue;float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));if(tm<tp){tp=tm;hitMouth=m;}}
      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
      if(tp>=ts||tp>FAR*.5){outColor=vec4(deskColor(q,v),1.);return;}
      if(uDebug==8){PM F;vec4 E=pmLocate(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp),F);outColor=vec4(tp,E.x,length(E.yz),E.w);return;}if(uDebug==9){outColor=vec4(float(uProperSteady[hitMouth]),uParams.y,uProperRanges[hitMouth].y,float(hitMouth));return;}q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);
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
      if(chart!=3&&ts<=dt){done=true;break;}
      q=Z.yzw;rayTime=Z.x;float speed=length(frame.yzw);if(!(speed>1.e-10)){failed=true;break;}v=frame.yzw/speed;rayDT=frame.x/speed;rayScale*=speed;lengthRay+=dt;rimLength+=dt;rimSteps+=pgStepCount;iter+=pgStepCount-1;totalSteps=iter+1;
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
  vec3 displayRGB=pow(clamp(col,0.,1.),vec3(1./2.2));
  outColor=vec4(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB,1.);

}
