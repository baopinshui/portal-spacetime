#version 430
uniform float uTanHalfFov,uStep;
uniform vec3 camera,forward,rightDir,upDir;
uniform vec2 uResolution,jitter;
uniform int uProperStages, budget;
const float uSceneScale=2.,uExposure=1.5,uFogDistance=0.,uRayMix=0.,uInvC=.2;
const int uObjectCount=14;
uniform vec3 uParams;
const int uProperMotionBits[1]=int[1](1),uProperPairs[1]=int[1](1);
uniform sampler2D uObjects;
layout(location=0) out vec4 frag;
layout(location=1) out vec4 stats;
bool forceOn;
const float PI=3.14159265358979323846;
const float HALFPI=1.57079632679489661923;
const float FAR=1.e19;
bool finite1(float x){return !(isnan(x)||isinf(x));}
bool finite3(vec3 x){return !(any(isnan(x))||any(isinf(x)));}
float safeLength(vec3 v){return sqrt(max(dot(v,v),1.e-30));}
vec3 unit(vec3 v){return v/safeLength(v);}
float epsGeo(){return 2.e-6*min(uParams.x,min(uParams.y,uParams.z));}
float kappa(int m){return m%2==0?-1.:1.;}
struct PC{vec3 a,w,ad,wd;};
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

PC pgCachedControls(int m,float t){
 PC C;C.w=C.ad=C.wd=vec3(0.);C.a=vec3(0.,0.,forceOn ? (m==0?-1./25.:-1./33.) : 0.);
 return C;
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
vec4 pgRaise(PG G,vec4 p){float t=(dot(G.beta,p.yzw)-p.x)/(G.N*G.N);return vec4(t,p.yzw/(G.sc*G.sc)-G.beta*t);}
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
vec4 pgUnitGeometry;
bool pgUnitInside(int chart,vec4 z){return chart==3?(abs(z.y)<=HALFPI&&abs(z.z)<=HALFPI):(abs(z.w)<=HALFPI&&dot(z.yz,z.yz)<=uParams.x*uParams.x);}
vec4 pgUnitDecode(int chart,vec4 z){z[chart==3?1:3]*=uParams.z;return z;}
// The past-null mass shell fixes N*k^t = -|p_spatial| in the Eulerian
// frame at every stage, including in time-dependent fields and at a light surface.
void pgUnitFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 bool rim=chart==3,accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&2)!=0;
 float h=uParams.z,sigma=rim?z.y:z.w,s=h*sigma,sg=chart==2?-1.:1.,x=clamp((sigma+HALFPI)/PI,0.,1.);
 float f=x*x*x*(10.+x*(-15.+6.*x)),df=30.*x*x*(1.-x)*(1.-x)/PI;
 PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);
 vec3 a=mix(A.a,B.a,f),w=mix(A.w,B.w,f),ad=mix(A.ad,B.ad,f),wd=mix(A.wd,B.wd,f),da=(B.a-A.a)*df,dw=(B.w-A.w)*df;
 if(!rim){
  vec3 rho=vec3(z.yz,sg*s),beta=vec3(0.);if(rotating){vec3 W=cross(w,rho);beta=vec3(W.xy,sg*W.z);}
  float N=accelerated?1.+dot(a,rho):1.,kt=uRayMix==0.?-length(p.yzw)/N:(dot(beta,p.yzw)-p.x)/(N*N);
  pgUnitGeometry=vec4(N,1.,1.,1.);dz=vec4(h*kt,h*(p.yz-beta.xy*kt),p.w-beta.z*kt);dp=vec4(0.);
  if(rotating){vec3 K=vec3(p.yz,sg*p.w);dp.x=h*kt*dot(K,cross(wd,rho));dp.yzw=kt*vec3(h*dot(K,cross(w,vec3(1.,0.,0.))),h*dot(K,cross(w,vec3(0.,1.,0.))),dot(K,cross(w,vec3(0.,0.,h*sg))+cross(dw,rho)));}
  if(accelerated)dp-=N*kt*kt*vec4(h*dot(ad,rho),h*a.xy,h*sg*a.z+dot(da,rho));return;
 }
 float S=sin(sigma),C=cos(sigma),b=uParams.y/h-C,cb=cos(z.z),sb=sin(z.z),r=uParams.x+h*b*cb;
 vec2 er=vec2(cos(z.w),sin(z.w)),ef=vec2(-er.y,er.x);
 float wr=dot(w.xy,er),wf=dot(w.xy,ef),ar=dot(a.xy,er),T=s*sb,rs=S*cb;
 float F0=rs*T-sb*r,F1=-(sb*T+rs*r)/b,F2=T/r;
 vec3 beta=rotating?vec3(wf*F0,wf*F1,w.z-wr*F2):vec3(0.),K=p.yzw/vec3(1.,b*b,r*r);
 float N=accelerated?1.+ar*r+a.z*T:1.,kt=uRayMix==0.?-length(p.yzw/vec3(1.,b,r))/N:(dot(beta,p.yzw)-p.x)/(N*N),lapse=N*kt*kt;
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
 // Match the initial radial derivative as well as the endpoint. A step
 // starting on the circle may first enter the disk and then leave it.
 float r=length(q),gap=(uParams.x-r)*(uParams.x+r)/(2.*h),b=dot(q,v);
 float a=dot(q,mean-v)+.5*h*dot(mean,mean),root=sqrt(b*b+4.*a*gap);
 float f=b<0.?(root-b)/(2.*a):2.*gap/(root+b);
 vec2 chord=v+f*(A+f*(B+f*C)),x=q+h*f*chord,dx=v+f*(2.*A+f*(3.*B+4.*f*C));
 float F=f*(dot(q,chord)+.5*h*f*dot(chord,chord))-gap,D=dot(x,dx);
 float halfDD=.5*h*dot(dx,dx)+dot(x,A+f*(3.*B+6.*f*C));
 return f-F*D/(D*D-F*halfDD);
}
bool queryBend;void pgMotionTransit(int pair,int chart,vec4 z,vec4 frame,PG G,vec4 k,float rayScale,int available,bool segmentOnly,out vec4 Z,out vec4 F,out vec4 K,out float distance,out int count){
 int si=chart==3?1:3;float thickness=uParams.z;
 vec3 spatialP=G.sc*frame.yzw;
 vec4 p=vec4(dot(G.beta,spatialP)-G.N*frame.x,spatialP);if(chart==3)p.z/=thickness;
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
  // Bound the relative change of spatial momentum in the orthonormal frame.
  // A trapped ray can change frequency quickly even at fixed coordinates.
  if(uRayMix==0.){
   float rate=length(d0.yzw/pgUnitGeometry.yzw);
   if(rate>0.)h=min(h,.35*quality*length(F.yzw)/rate);
  }
  // Constant body-frame controls give a stationary throat. In that case
  // resolve the angular phase, independently of the exterior pose table.


  vec4 next,momentum,mean,v1,d1,C,Cp;pgMotionRK(pair,chart,Z,p,h,v0,d0,next,momentum,mean,v1,d1,C,Cp);
  bool turning=v0[si]*v1[si]<0.||(chart==3&&v0.z*v1.z<0.);
  bool boundary=!pgUnitInside(chart,next);
  if(boundary||turning||(forceOn&&next.x<=0.)){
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
   if(forceOn&&next.x<=0.){
      float f=Z.x/(Z.x-next.x);
      float d=v0.x+f*(2.*A.x+f*(3.*B.x+4.*f*C.x));
      f-=(Z.x/h+f*(v0.x+f*(A.x+f*(B.x+f*C.x))))/d;
      if(f<event){event=f;axis=-2;}
    }
    boundary=event<=1.;
   if(boundary){
   vec4 mp=(momentum-p)/h,Ap=3.*mp-2.*d0-d1+Cp,Bp=d0+d1-2.*mp-2.*Cp;
   next=Z+h*event*(v0+event*(A+event*(B+event*C)));
   if(axis==-2)next.x=0.;else if(axis==0)next.yz*=uParams.x/length(next.yz);else next[axis]=bound;
   momentum=p+h*event*(d0+event*(Ap+event*(Bp+event*Cp)));h*=event;
   }
  }
  Z=next;p=momentum;distance+=h*thickness;count++;
  if(boundary){G=pgMetric(pair,chart,pgUnitDecode(chart,Z));vec4 physical=p;if(chart==3)physical.z*=thickness;if(uRayMix==0.){vec3 local=physical.yzw/G.sc;F=vec4(-length(local),local);K=pgCoord(G,F);}else{K=pgRaise(G,physical);F=pgFrame(G,K);}}
  else{K=v1/thickness;K[si]=v1[si];F=vec4(pgUnitGeometry.x*K.x,p.yzw/pgUnitGeometry.yzw);}
  v0=v1;d0=d1;
  if(boundary||segmentOnly||queryBend)break;
 }
 Z=pgUnitDecode(chart,Z);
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
vec4 obj(int row,int column){return texelFetch(uObjects,ivec2(column,row),0);}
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
  vec3 shifted=color.r*WavelengthToRgb(645./D)
    +color.g*1.5*WavelengthToRgb(510./D)
    +color.b*.6*WavelengthToRgb(440./D);
  float originalStrength=dot(color,vec3(.3,.6,.1));
  float shiftedStrength=dot(shifted,vec3(.3,.6,.1));
  float k=dot(color,vec3(.3,.6,.1));
    vec3 rgb=shifted*(k/shiftedStrength);
    float width=max(0.,log(D/1.22));
    return mix(rgb,vec3(k),1.-exp(-width*width*1.75));
}
float objectReadingOffset=0.,nearestReading;
int nearestRow;bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;
vec3 nearestPosition,nearestNormal,nearestDirection;
void shadeObjectHit(float pathLength,float hit,out vec3 color){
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
    vec2 width=(2.*fp/cell)*sqrt(vec2(1.)+viewDirection.xz*viewDirection.xz/(viewDirection.y*viewDirection.y+1.e-12));
    vec2 uv=pos.xz/cell;
    vec2 hi=1.-abs(mod(uv+width*.5,2.)-1.),lo=1.-abs(mod(uv-width*.5,2.)-1.);
    vec2 wave=(hi-lo)/width;
    checker=.5-.5*wave.x*wave.y;
    vec3 quad=pos.x>=0.?(pos.z>=0.?vec3(.90,.15,.09):vec3(.46,.10,.86)):(pos.z>=0.?vec3(.60,.82,.04):vec3(.02,.57,.76));
    base=quad*mix(.20,.52,checker);
    vec2 grid=abs(fract(pos.xz/cell+.5)-.5)*cell;
    float line=1.-smoothstep(.012*cell,.012*cell+fp,min(grid.x,grid.y));base=mix(base,quad*.8,line*.65*(1.-smoothstep(.24,.94,max(width.x,width.y))));
    float ax=1.-smoothstep(.025*cell,.025*cell+fp,min(abs(pos.x),abs(pos.z)));base=mix(base,vec3(.8),ax*.75);
  }
  // This is illustrative lighting, not a second light-ray simulation. Keep its
  // direction in material coordinates across every atlas copy of the body.
  // Both the normal and view direction are in that same comoving frame.
  color=shadeLit(base,localN,viewDirection,distance,shape==1?.24:.65,unit(obj(row,12).xyz));
  if(shape==0){vec3 emissive=max(base-vec3(1.),vec3(0.));color+=emissive;}

}
// Exact exterior in the instantaneous Minkowski frame at the start of each leg.
// The next surface is found from the ray, never used to shorten a geodesic step.
const float horizon=-28.18;
uniform vec3 cA,cB;uniform mat3 Arot,Brot;
struct Leg{vec3 p,d;float r,b,time;bool acc;};
struct Hit{float t;int row;vec3 n;};
vec3 atP(Leg a,float s){
    vec3 q=a.p+a.d*s;
    if(a.acc){
        float dd=s*(2.*a.r*a.d.y-a.b*s);
        q.y=a.p.y+dd/(sqrt(a.r*a.r+dd)+a.r);
    }
    return q;
}
vec2 planes(Leg a,float y){
    if(!a.acc)return a.d.y==0.?vec2(FAR):vec2((y-a.p.y)/a.d.y,FAR);
    return quadraticRoots(-a.b,a.r*a.d.y,(a.p.y-y)*(a.r+y-horizon));
}
void arrive(Leg a,float s,out vec3 q,out vec3 d,out float t,inout float energy){
    q=atP(a,s);
    if(!a.acc){d=a.d;t=a.time-s;return;}
    float r=q.y-horizon;
    d=vec3(a.d.x*r,a.r*a.d.y-a.b*s,a.d.z*r)/a.r;
    t=a.time-25.*asinh(s/r);energy*=a.r/r;
}
void boxHit(Leg a,vec3 c,vec3 h,int row,inout Hit hit){
    // A horizontal slab is crossed at most twice. Only the first inward
    // crossing of each side of the vertical prism can be visible.
    vec2 r=(c.xz-a.p.xz),d=a.d.xz;
    vec2 slopes=mix(1./d,vec2(0.),equal(d,vec2(0.)));
    vec2 L=(r-h.xz)*slopes,H=(r+h.xz)*slopes;
    if(any(bvec2(d.x==0.&&abs(r.x)>h.x,d.y==0.&&abs(r.y)>h.z)))return;
    vec2 m=mix(min(L,H),vec2(-FAR),equal(d,vec2(0.)));
    vec2 M=mix(max(L,H),vec2(FAR),equal(d,vec2(0.)));
    float l=max(m.x,m.y),u=min(min(M.x,M.y),hit.t);
    if(l>u||u<=0.)return;
    if(l>0.&&l<hit.t&&abs(atP(a,l).y-c.y)<=h.y){
        hit=Hit(l,row,m.x>m.y?vec3(-sign(d.x),0.,0.):vec3(0.,0.,-sign(d.y)));return;
    }
    for(int side=-1;side<=1;side+=2){
        vec2 sol=planes(a,c.y+float(side)*h.y);
        for(int i=0;i<2;i++)if(sol[i]>0.&&sol[i]>=l&&sol[i]<=u&&sol[i]<hit.t)
           hit=Hit(sol[i],row,vec3(0.,float(side),0.));
    }
}
int invalid=0;
void roundHit(Leg a,vec3 c,float disk,float radius,int row,inout Hit hit){
    // Sphere is a zero-radius disk dilation. Restrict in transverse coordinates.
    vec2 rel=a.p.xz-c.xz;
    float R=disk+radius;
    vec2 sol=quadraticRoots(a.b,dot(rel,a.d.xz),dot(rel,rel)-R*R);
    float l=max(0.,sol.x),u=min(sol.y,hit.t);
    if(l>u||l>=hit.t||u<=0.)return;
    // Distance to a tangent plane of this convex solid bounds the travel
    // from below. The exact vertical second derivative is -rho0^2/rho^3.
    float bend=a.acc?a.r*a.r/(24.68*24.68*24.68):0.;
    for(int j=0;j<36;j++){
        vec3 pos=atP(a,l),q=pos-c;
        float r=length(q.xz);
        if(r<=disk)q.xz=vec2(0.);
        else q.xz*=1.-disk/r;
        float len=length(q),gap=len-radius;
        vec3 n=q/len;
        float vy=a.acc?(a.r*a.d.y-a.b*l)/(pos.y-horizon):a.d.y;
        float dn=dot(n.xz,a.d.xz)+n.y*vy;
        if(gap<=.000006&&dn<=0.){
            if(l<hit.t)hit=Hit(l,row,n);
            return;
        }
        float k=bend*max(n.y,0.);
        if(dn>=0.&&k==0.)return;
        float stepLen;
        if(dn>=0.)stepLen=(dn+sqrt(dn*dn+2.*k*max(gap,0.)))/k;
        else stepLen=2.*gap/(sqrt(dn*dn+2.*k*gap)-dn);
        l+=stepLen;
        if(l>u||l>=hit.t)return;
    }
    invalid=1;
}
void plate(Leg a,int row,inout Hit hit){
    vec3 c=obj(row,0).yzw,h=obj(row,5).xyz;
    float side=-1.;
    Hit test=Hit(hit.t,-1,vec3(0));
    boxHit(a,c,vec3(h.x,h.z,h.y),row,test);
    if(test.row<0)return;
    boxHit(a,c,vec3(h.x,.24*h.z,h.y),row,hit);
    int n=row==12?3:10;
    for(int j=0;j<2*n;j++){
        float sig=j<n?-1.:1.;
        int index=(row==12?0:3)+j%n;
        vec4 bar=obj(14,index)*2.;
        vec2 axis=obj(15,index).xy;
        mat2 m=mat2(axis.x*sig,axis.y*side,-axis.y*sig,axis.x*side);
        float roll=1.;
        m*=roll;bar.xy*=roll;
        Leg b=a;
        b.p.xz=(a.p.xz-c.xz-bar.xy*vec2(sig,side))*m;b.d.xz=a.d.xz*m;
        Hit glyph=Hit(hit.t,-1,vec3(0));
        boxHit(b,vec3(0.,c.y-side*sig*h.z*.62,0.),vec3(bar.z,.38*h.z,bar.w),row,glyph);
        if(glyph.row>=0){hit=glyph;hit.n.xz=m*hit.n.xz;}
    }
}
bool rmValid(int chart,vec4 label,vec3 q){
 float L=HALFPI*uParams.z;
 if(chart==0)return label.x<=-L+2.e-6;
 if(chart==1)return label.x>=L-2.e-6;
 if(abs(label.x)>L+2.e-6)return false;
 if(chart==2||chart==3)return label.z<=2.e-6&&(chart==2?label.y>=-2.e-6:label.y<=2.e-6)&&dot(q.xy,q.xy)<=uParams.x*uParams.x+4.e-6;
 return label.z>=-2.e-6&&abs(q.y)<=HALFPI+2.e-6;
}
layout(std430,binding=2) readonly buffer Nodes { vec4 nodes[]; };
layout(std430,binding=3) readonly buffer Positions { vec4 points[]; };
layout(std430,binding=4) readonly buffer Labels { vec4 labels[]; };
layout(std430,binding=5) readonly buffer Stress { vec4 fields[]; };
uniform int roots[5];
uniform vec3 lead;
uniform bool preFlight;
uniform float phase,spanInv,stressPhase;
const float invC=1./299792458.;
vec3 gelN,gelD;float vm=0.,plastic=0.;uniform float stressMax; uniform bool strainMode;
vec3 positionAt(int i,float s){return mix(points[i].xyz,points[i+3].xyz,s);}
vec3 labelAt(int i,float s){return mix(labels[i].xyz,labels[i+3].xyz,s);}
bool query(int c,vec3 p,vec3 d,float path,inout float limit){
 int node=roots[c];if(node<0)return false;
 int end=int(nodes[3*node+2].z);
 vec3 inv=1./mix(d,vec3(1.e-30),equal(d,vec3(0.)));
 bool hit=false;
 float s=phase-path*(invC*spanInv);
 while(node<end){
    vec3 l=nodes[3*node].xyz,u=nodes[3*node+1].xyz;
    vec3 data=nodes[3*node+2].xyz;
    vec3 a=(l-p-2.e-6)*inv,b=(u-p+2.e-6)*inv;
    vec3 mn=min(a,b),mx=max(a,b);
    if(max(0.,max(mn.x,max(mn.y,mn.z)))>min(limit,min(mx.x,min(mx.y,mx.z)))){node=int(data.z);continue;}
    node++;
    int first=int(data.x)*6,last=first+int(data.y)*6;
    for(int i=first;i<last;i+=6){
      float radius=labels[i].w;
      if(radius>0.){
         vec3 r=p-positionAt(i+2,s);
         float k=dot(r,d),j=dot(d,d),disc=k*k-j*(dot(r,r)-radius*radius);
         if(disc<0.)continue;
         float t=(-k-sqrt(disc))/j;if(t<=0.||t>=limit)continue;
         hit=true;limit=t;gelN=unit(r+t*d);gelD=unit(d);vm=0.;continue;
      }
      vec3 x=positionAt(i,s),ab=positionAt(i+1,s)-x,ac=positionAt(i+2,s)-x;
      vec3 h=cross(d,ac),r=p-x;
      float det=dot(ab,h);
      if(det==0.)continue;
      float v=dot(h,r)/det;if(v<0.||v>1.)continue;
      vec3 j=cross(r,ab);
      float w=dot(j,d)/det;if(w<0.||v+w>1.)continue;
      float t=dot(j,ac)/det;if(t<=0.||t>=limit)continue;
      float k=1.-v-w;
      vec3 lab=labelAt(i,s)*k+labelAt(i+1,s)*v+labelAt(i+2,s)*w;
      if(!rmValid(c,vec4(lab,0.),p+d*t))continue;
      vm=mix(fields[i].y,fields[i+3].y,stressPhase);plastic=mix(fields[i].z,fields[i+3].z,stressPhase);
      hit=true;limit=t;
      vec3 scale=vec3(1.);
      if(c==4){float b=uParams.y-uParams.z*cos(lab.x/uParams.z);scale=vec3(1.,b,2.+b*cos(p.y+t*d.y));}
      gelN=unit(cross(ab*scale,ac*scale))*sign(det);
      gelD=unit(d*scale);
    }
 }
 return hit;
}
bool isGel=false;
vec3 gelColor(float path){
 isGel=true;
 float u=strainMode?plastic/.15:vm/stressMax;
 vec3 color=vec3(.026,.098,.745);
 color=mix(color,vec3(.02,.63,1.),min(1.,4.*u));
 color=mix(color,vec3(.14,.91,.70),clamp(4.*u-1.,0.,1.));
 color=mix(color,vec3(1.,.88,.12),clamp(4.*u-2.,0.,1.));
 color=mix(color,vec3(1.,.055,.03),clamp(4.*u-3.,0.,1.));
 float illum=.58+.40*max(dot(gelN,unit(vec3(-.43,.86,-.3))),0.)+.20*abs(dot(gelN,gelD));
 return color*illum+.038*pow(1.-abs(dot(gelN,gelD)),3.);
}
bool throat(vec3 q,vec3 v,int ch,float length_,float path){
 float lim=length_;
 return query(ch+1,q*vec3(-1,1,-1)-lead,v*vec3(-1,1,-1),path,lim);
}
vec3 rimCoords(vec3 q){return vec3(-q.x,q.y,atan(sin(q.z),-cos(q.z)));}
bool inBend(vec3 q,vec3 v,vec3 Q,vec3 V,float len,float dist){
 if(roots[4]<0)return false;
 vec3 a=rimCoords(q),b=rimCoords(Q);
 if(abs(a.z)>1.7&&abs(b.z)>1.7)return false;
 vec3 m=len*v*vec3(-1,1,-1),n=len*V*vec3(-1,1,-1);
 vec3 p=a;
 for(int i=1;i<=3;i++){
   float u=float(i)/3.,r=1.-u;
   vec3 x=mix(a,b,u*u*(3.-2.*u))+u*r*(r*m-u*n);
   float limit=1.000001;
   if(query(4,p,x-p,dist,limit))return true;
   p=x;
 }
 return false;
}
vec3 toCommon(int m,vec3 v){return v*(m==0?Arot:Brot);}
vec3 toWorld(int m,vec3 v){return (m==0?Arot:Brot)*v;}
uniform bool showCaps;
Hit exterior(Leg a,int skip,float path){
    Hit h=Hit(FAR,-1,vec3(0));
    if(a.d.y<0.)h=Hit((-3.5-a.p.y)/a.d.y,0,vec3(0,1,0));
    for(int i=1;i<5;i++)boxHit(a,obj(i,0).yzw,obj(i,5).xyz,i,h);
    for(int i=5;i<(showCaps?12:8);i++)roundHit(a,obj(i,0).yzw,0.,obj(i,5).x,i,h);
    for(int m=0;m<2;m++){
        vec3 center=m==0?cA:cB;
        vec3 p=toCommon(m,a.p-center),d=toCommon(m,a.d);
        Leg b=Leg(vec3(p.x,p.z,-p.y),vec3(d.x,d.z,-d.y),0.,dot(d.xy,d.xy),0.,false);
        Hit label=Hit(h.t,-1,vec3(0));
        plate(b,12+m,label);
        if(label.row>=0){h=label;h.n=toWorld(m,vec3(h.n.x,-h.n.z,h.n.y));}
        if(m==skip)continue;
        if(uParams.y>0.)roundHit(b,vec3(0.),uParams.x,uParams.y,14+m,h);
        else if(d.z!=0.){
            float t=-p.z/d.z;
            vec2 q=p.xy+t*d.xy;
            if(t>0.&&t<h.t&&dot(q,q)<4.)h=Hit(t,14+m,vec3(0.));
        }
    }
    if(preFlight){
        vec3 mid=cA+vec3(-2.,0.,.73)+lead;
        boxHit(a,mid,vec3(.44),16,h);
        if(h.row==16){vm=0.;gelN=h.n;gelD=a.d;}
    }
    if(query(1,a.p-cA-(roots[0]>=0?lead*vec3(-1,1,1):lead),a.d,path,h.t))h.row=16;
    if(query(0,a.p-cB+vec3(-6,0,0)-lead,a.d,path,h.t))h.row=16;
    return h;
}
vec3 localFrame(int row,vec3 v){
    return v*mat3(obj(row,2).yzw,obj(row,3).yzw,obj(row,4).yzw);
}
vec3 surface(Hit hit,vec3 p,vec3 d,float time,float distance){
    nearestRow=hit.row;
    nearestPosition=localFrame(hit.row,p-obj(hit.row,0).yzw);
    if(hit.row>=12)nearestPosition=toCommon(hit.row-12,p-(hit.row==12?cA:cB))-vec3(0.,(2.7+uParams.y)*(hit.row==12?1.:-1.),0.);
    nearestDirection=localFrame(hit.row,d);
    nearestNormal=localFrame(hit.row,hit.n);
    nearestReading=time-(distance+hit.t)*invC;
    vec3 c;
    shadeObjectHit(distance,hit.t,c);
    return c;
}

uniform mat3 Bframe;
vec3 fromGate(int m,vec3 v){return v*(m==0?Arot:Bframe);}
vec3 intoGate(int m,vec3 v){return (m==0?Arot:Bframe)*v;}
void enter(int m,inout vec3 q,inout vec3 v,inout float t,out int chart){
    vec3 x=fromGate(m,q-(m==0?cA:cB));v=fromGate(m,v);
    float kap=kappa(m),L=uParams.y,r=length(x.xy);
    
    if(r<=uParams.x){
        float sig=sign(x.z);chart=sig>0.?1:2;
        q=vec3(x.xy,kap*L);v.z*=kap*sig;
    }else{
        float phi=atan(x.y,x.x),beta=atan(x.z,r-uParams.x);
        vec3 er=vec3(x.xy/r,0.),ef=vec3(-er.y,er.x,0.);
        vec3 no=cos(beta)*er+vec3(0.,0.,sin(beta)),eb=-sin(beta)*er+vec3(0.,0.,cos(beta));
        q=vec3(kap*L,beta,phi);v=vec3(kap*dot(v,no),dot(v,eb),dot(v,ef));chart=3;
    }
}
void leave(inout vec3 q,inout vec3 v,inout float t,inout int chart){
    float kap=sign(chart==3?q.x:q.z),B=uParams.y;
    int m=kap>0.?1:0;
    vec3 x,w;
    if(chart==3){
        float cb=cos(q.y),sb=sin(q.y),cp=cos(q.z),sp=sin(q.z);
        vec3 er=vec3(cp,sp,0.),ef=vec3(-sp,cp,0.),no=cb*er+vec3(0.,0.,sb),eb=-sb*er+vec3(0.,0.,cb);
        x=(uParams.x+B*cb)*er+vec3(0.,0.,B*sb);w=kap*v.x*no+v.y*eb+v.z*ef;
    }else{
        float sig=chart==1?1.:-1.;x=vec3(q.xy,sig*B);w=vec3(v.xy,kap*sig*v.z);
    }
    q=intoGate(m,x)+(m==0?cA:cB);v=intoGate(m,w);
    
    chart=0;
}
uniform float seconds;

uniform float border,topTan;
uniform vec3 topEye;
void main(){
    float width=uResolution.x,cut=border*width;
    vec2 pixel=gl_FragCoord.xy+jitter;
    bool top=pixel.x<cut;
    vec2 uv=(2.*pixel-uResolution)/width;
    vec3 q,v;
    if(top){
      q=topEye;
      v=normalize(vec3((uv.x+1.-border)*topTan,-1.,-uv.y*topTan));
    }else{
      q=camera;
      v=normalize(forward+(uv.x*rightDir+uv.y*upDir)*uTanHalfFov);
    }
    float t=0.,dist=0.,error=0.,D=1.;
    int chart=0,hops=0,used=0,skip=-1;
    vec3 color=vec3(0.);
    bool done=false;
    forceOn=false;queryBend=roots[4]>=0;
    while(used<budget){
        used++;
        if(chart==0){
            Leg leg=Leg(q,v,0.,dot(v.xz,v.xz),0.,false);
            Hit hit=exterior(leg,skip,dist);
            if(hit.row<0){color=sky(v);done=true;break;}
            if(hit.row==16){color=gelColor(dist+hit.t);done=true;break;}
            q+=hit.t*v;
            if(hit.row<14){color=surface(hit,q,v,seconds,dist);done=true;break;}
            dist+=hit.t;
            int m=hit.row-14;
            hops++;
            enter(m,q,v,t,chart);
        }else{
            bool rim=chart==3;int si=rim?0:2;
            if(abs(q[si])>=uParams.y*(1.-1.e-6)&&q[si]*v[si]>0.){
                skip=q[si]>0.?1:0;
                leave(q,v,t,chart);v=normalize(v);continue;
            }
            if(rim&&abs(q.y)>=HALFPI-1.e-6&&q.y*v.y>0.){
                // At this seam r=R exactly. Work in radial and tangential
                // components so near-tangent chords keep their orientation.
                float sig=sign(q.y),vr=-sig*v.y,vt=v.z;
                float chord=(-2.*uParams.x*vr)/(vr*vr+vt*vt);
                float across=v.x==0.?FAR:(sign(v.x)*uParams.y-q.x)/v.x;
                if(roots[sig>0.?2:3]>=0){
                    vec3 r=q,d=v;int ch=chart;rimToFace(ch,r,d,sig);
                    if(throat(r,d,ch,min(chord,across),dist)){color=gelColor(dist);done=true;break;}
                }
                if(across<=chord){
                    rimToFace(chart,q,v,sig);
                    q.xy+=v.xy*across;q.z=sign(v.z)*uParams.y;dist+=across;
                    skip=q.z>0.?1:0;
                    leave(q,v,t,chart);v=normalize(v);
                }else{
                    q.x+=v.x*chord;q.y=sig*HALFPI;
                    q.z+=atan(vt*chord,uParams.x+vr*chord);
                    v.y=-v.y;dist+=chord;
                }
                continue;
            }
            if(!rim&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,v.xy)>0.){faceToRim(chart,q,v);continue;}
            if(!rim){
                // Straight geodesic in the flat part of the throat.
                float across=v.z==0.?FAR:(sign(v.z)*uParams.y-q.z)/v.z;
                float a=dot(v.xy,v.xy),b=dot(q.xy,v.xy),gap=4.-dot(q.xy,q.xy);
                float rt=sqrt(max(0.,b*b+a*gap));
                float end=a==0.?FAR:(b>0.?gap/(rt+b):(rt-b)/a);
                float stepLen=min(across,end);
                if(throat(q,v,chart,stepLen,dist)){color=gelColor(dist);done=true;break;}
                q+=v*stepLen;dist+=stepLen;
                if(across<=end)q.z=sign(v.z)*uParams.y;
                else faceToRim(chart,q,v);
                continue;
            }
            vec4 z=vec4(t,q),frame=vec4(-1.,v),Z,F,K;float ds;int count;
            PG G=pgMetric(0,chart,z);
            pgMotionTransit(0,chart,z,frame,G,pgCoord(G,frame),1.,budget-used+1,false,Z,F,K,ds,count);
            used+=count-1;
            float speed=length(F.yzw);
            error=max(error,abs(speed-1.));
            if(queryBend&&inBend(q,pgCoord(G,frame).yzw,Z.yzw,K.yzw,ds,dist)){color=gelColor(dist);done=true;break;}
            q=Z.yzw;t=Z.x;v=F.yzw/speed;dist+=ds;
            if(!finite3(q)||!finite3(v)){invalid=2;break;}
        }
    }
    if(!done&&invalid==0)invalid=3;
    color=shiftRGB(color,D)*(D*D*D);
    if(!isGel)color=displayCurve(pow(1.-exp(-color*uExposure),vec3(1./2.2)));
    if(!finite3(color))invalid=4;
    stats=vec4(float(invalid),float(hops),error,1.);
    frag=vec4(color,1.);
}
