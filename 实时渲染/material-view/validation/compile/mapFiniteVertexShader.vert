#version 300 es
precision highp float;
uniform float uInvC,uEpochSeconds;
precision highp int;
out vec4 outColor;
out vec4 properOutK;
out vec4 properOutMeta;
uniform int uProperMapHop;uniform float uProperScreenAspect;
precision highp sampler2DArray;
uniform sampler2DArray uTransferX,uTransferK,uTransferMeta;
uint properPathCode=0u;int properPathDepth=0;
void properRecord(int m){properPathCode=(properPathCode<<4)|uint(m);properPathDepth++;}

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
  properRecord(m);rayPair=m/2;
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
void throatToExternal4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  m+=2*rayPair;properRecord(m);float kap=kappa(m),B=uParams.y;vec3 x,w;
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





// Seven-segment glyphs: a,b,c,d,e,f,g. Fixed loops; no digit atlas or texture IO.



// Past-directed photon, normalized to unit frequency in the observer's frame.
// Its contraction with the emitter's four-velocity includes source motion even
// for a stationary camera. Avoid gamma-|u| cancellation for a fast approach.

// Adapted from NPGS/Shaders/黑洞 留档/BlackHole_common.glsl:
// WavelengthToRgb and SampleBackground's three monochromatic RGB components.


// Traversal records the nearest valid material event. Shade only that event,
// after all worldtubes have been tested (especially expensive clock glyphs).
float objectReadingOffset=0.,nearestReading;
int nearestRow;bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;
vec3 nearestPosition,nearestNormal,nearestDirection;

// One bounded worldtube per label: a thin pair-colored plate and raised glyphs
// on both faces. Slab intersections keep the letters genuinely three-dimensional.




// glyph=0 is the pair-colored plate; +/-1 is the raised letter on that side.
// A distance-tolerance hit lies outside the exact surface, so its z alone
// cannot reliably distinguish the plate from the lettering.
struct PD{float d;vec3 n;float glyph;};



// Affine tails are ordinary host-generated object segments.






vec4 properSampleCoord;

 
 void main(){
 gl_Position=vec4(0.,0.,0.,1.);gl_PointSize=1.;
 int width=int(uResolution.x);
 properSampleCoord=vec4(vec2(gl_VertexID%width,gl_VertexID/width)+.5,0.,1.);
 outColor=vec4(0.);properOutK=vec4(0.);properOutMeta=vec4(-1.);

  vec2 pixel=(2.*(properSampleCoord.xy-uViewOrigin)-uResolution)/uResolution*vec2(1.,uProperScreenAspect);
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
  int previousSteps=0;
  if(uProperMapHop>1){
    ivec3 cell=ivec3(ivec2(properSampleCoord.xy),uProperMapHop-2);
    vec4 meta=texelFetch(uTransferMeta,cell,0);
    if(floor(meta.x)!=float(2*uProperMapHop-1)){outColor=vec4(0.);properOutK=vec4(0.);properOutMeta=vec4(-1.);return;}
    vec4 X=texelFetch(uTransferX,cell,0),K=texelFetch(uTransferK,cell,0);
    q=X.yzw;rayTime=X.x;rayScale=length(K.yzw);v=K.yzw/rayScale;rayDT=K.x/rayScale;chart=0;
    lengthRay=meta.z;properPathCode=uint(meta.y+.5)|(uint(meta.w+.5)<<16);properPathDepth=2*uProperMapHop-2;
    previousSteps=int(fract(meta.x)*8192.+.5);
  }
  for(int iter=previousSteps;iter<uBudget;iter++){
    if(properPathDepth>=2*uProperMapHop&&chart==0){done=true;shadeLength=lengthRay;nearestRow=-1;break;}totalSteps=iter+1;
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
    if(chart==0||(chart!=3&&uProperPairs[rayPair]==0))shadeK=frame;float ts=FAR;nearestRow=-1;shadeDistance=ts;shadeLength=lengthRay;
    if(chart==0){
      mouthUnresolvedDistance=FAR;
      float tp=FAR;int hitMouth=0;
      for(int m=0;m<uMouthCount;m++){float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));if(tm<tp){tp=tm;hitMouth=m;}}
      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
      if(tp>=ts||tp>FAR*.5){
        
        lengthRay+=ts<FAR*.5?ts:0.;done=true;break;
      }
      q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);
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
        
        lengthRay+=bodyHit;rayTime+=rayDT*bodyHit;done=true;break;
      }
      if(!finite1(dt)||dt>FAR*.5){failed=true;break;}
      if(tr<faceExit && abs(signedB(q.z+v.z*tr))<=uSingEps){singular=true;break;}
      q+=v*dt;lengthRay+=dt;rayTime+=rayDT*dt;
      if(faceExit<=tr)throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);
      else{faceToRim(chart,q,v);p=v*rimScale(q);}events++;
    }
  }
  outColor=vec4(rayTime,q);properOutK=vec4(rayDT,v)*rayScale;
  properOutMeta=vec4(done&&!failed&&!singular&&!unresolvedMouth&&chart==0&&properPathDepth==2*uProperMapHop?float(properPathDepth+1)+float(totalSteps)/8192.:-1.,float(properPathCode&65535u),shadeLength,float(properPathCode>>16));
}