// Static new-metric solid mechanics. Shared verbatim by CPU verification and CUDA.
// SI units. This is the low-velocity limit, NOT the old moving-face metric.
#ifndef __CUDACC_RTC__
#include <math.h>
#endif
#ifndef HD
#define HD inline
#endif
constexpr double PI=3.1415926535897932384626433832795;
struct V { double x[4]; HD double& operator[](int i){return x[i];} HD double operator[](int i)const{return x[i];} };
HD V operator+(V a,V b){for(int i=0;i<4;i++)a[i]+=b[i];return a;}
HD V operator-(V a,V b){for(int i=0;i<4;i++)a[i]-=b[i];return a;}
HD V operator*(V a,double b){for(int i=0;i<4;i++)a[i]*=b;return a;}
HD double dot(V a,V b){double r=0;for(int i=0;i<4;i++)r+=a[i]*b[i];return r;}
HD V read4(const double* p){return V{{p[0],p[1],p[2],p[3]}};}
HD void write4(double* p,V v){for(int i=0;i<4;i++)p[i]=v[i];}
struct Geo { double R,a,h; };
struct Surface {V normal; double residual,curvature;};
HD Surface surface(V q,V v,Geo g){
 double r=hypot(q[0],q[1]),u=r>g.R?r-g.R:0,d=hypot(u,q[2]);
 Surface o{};
 if(d>=g.a){o.normal[3]=q[3]>=0?1:-1;o.residual=fabs(q[3])-g.h;return o;}
 double vr=r>g.R?(q[0]*v[0]+q[1]*v[1])/r:0;
 double dd=(u*vr+q[2]*v[2])/d,dd2=0;
 if(r>g.R)dd2=(vr*vr+v[2]*v[2]-dd*dd+u/r*(v[0]*v[0]+v[1]*v[1]-vr*vr))/d;
 double c=hypot(d-g.a,q[3]),A=(d-g.a)/c,B=q[3]/c;
 if(r>g.R){o.normal[0]=A*u*q[0]/(d*r);o.normal[1]=A*u*q[1]/(d*r);}
 o.normal[2]=A*q[2]/d;o.normal[3]=B;o.residual=c-g.h;
 double nd=A*dd+B*v[3];o.curvature=(dd*dd+v[3]*v[3]-nd*nd)/c+A*dd2;
 return o;
}
HD V project(V q,Geo g){
 double r=hypot(q[0],q[1]),u=r>g.R?r-g.R:0,d=hypot(u,q[2]);
 if(d>=g.a){q[3]=q[3]>=0?g.h:-g.h;return q;}
 double c=hypot(d-g.a,q[3]),dn=g.a+g.h*(d-g.a)/c;
 if(r>g.R){double rn=g.R+u*dn/d;q[0]*=rn/r;q[1]*=rn/r;}
 q[2]*=dn/d;q[3]*=g.h/c;return q;
}
HD V tangent(V q,V v,Geo g){V n=surface(q,V{},g).normal;return v-n*dot(n,v);}
HD V geodesic_acc(V q,V v,Geo g){Surface p=surface(q,v,g);return p.normal*(-p.curvature);}
// Fixed-work RK4 geodesic drift, then exact algebraic retraction. Flat drift is exact.
HD void drift(V& q,V& v,double dt,Geo g){
 // Entirely within a flat face: exact affine (X,Y,s) motion, including both mouths.
 if(hypot(q[0],q[1])<=g.R&&hypot(q[0]+dt*v[0],q[1]+dt*v[1])<=g.R){
  double d=fabs(q[2]),sg=q[2]>=0?1:-1,L=PI*g.h/2;
  double s=d<g.a?g.h*atan2(q[3],g.a-d):(q[3]>=0?1:-1)*(L+d-g.a);
  double bp=fabs(s)<L?sin(s/g.h):(s>=0?1:-1),wp=fabs(s)<L?cos(s/g.h):0;
  double vs=sg*bp*v[2]+wp*v[3];s+=dt*vs;
  bp=fabs(s)<L?sin(s/g.h):(s>=0?1:-1);wp=fabs(s)<L?cos(s/g.h):0;
  q[0]+=dt*v[0];q[1]+=dt*v[1];q[2]=sg*(fabs(s)<L?g.a-g.h*cos(s/g.h):g.a+fabs(s)-L);
  q[3]=fabs(s)<L?g.h*sin(s/g.h):(s>=0?g.h:-g.h);v[2]=sg*bp*vs;v[3]=wp*vs;return;
 }
 V a=geodesic_acc(q,v,g),q2=q+v*(dt/2),v2=v+a*(dt/2),b=geodesic_acc(q2,v2,g);
 V q3=q+v2*(dt/2),v3=v+b*(dt/2),c=geodesic_acc(q3,v3,g);
 V q4=q+v3*dt,v4=v+c*dt,d=geodesic_acc(q4,v4,g);
 q=project(q+(v+v2*2+v3*2+v4)*(dt/6),g);
 v=tangent(q,v+(a+b*2+c*2+d)*(dt/6),g);
}
// Forward differentiation with respect to the two embedded endpoints.
struct D {double v,d[8]; HD D(double x=0):v(x),d{}{} };
HD D variable(double x,int i){D a(x);a.d[i]=1;return a;}
HD D operator+(D a,D b){D c(a.v+b.v);for(int i=0;i<8;i++)c.d[i]=a.d[i]+b.d[i];return c;}
HD D operator-(D a,D b){D c(a.v-b.v);for(int i=0;i<8;i++)c.d[i]=a.d[i]-b.d[i];return c;}
HD D operator-(D a){return D(0)-a;}
HD D operator*(D a,D b){D c(a.v*b.v);for(int i=0;i<8;i++)c.d[i]=a.d[i]*b.v+a.v*b.d[i];return c;}
HD D operator/(D a,D b){D c(a.v/b.v);for(int i=0;i<8;i++)c.d[i]=(a.d[i]-c.v*b.d[i])/b.v;return c;}
HD D dsqrt(D a){D c(sqrt(a.v));for(int i=0;i<8;i++)c.d[i]=a.d[i]/(2*c.v);return c;}
HD D dsin(D a){D c(sin(a.v));for(int i=0;i<8;i++)c.d[i]=cos(a.v)*a.d[i];return c;}
HD D dcos(D a){D c(cos(a.v));for(int i=0;i<8;i++)c.d[i]=-sin(a.v)*a.d[i];return c;}
HD D datan2(D y,D x){D c(atan2(y.v,x.v));for(int i=0;i<8;i++)c.d[i]=(x.v*y.d[i]-y.v*x.d[i])/(x.v*x.v+y.v*y.v);return c;}
HD D dabs(D x){return x.v>=0?x:-x;}
HD D bfun(D s,Geo g){return fabs(s.v)<PI*g.h/2?D(g.a)-D(g.h)*dcos(s/D(g.h)):D(g.a)+dabs(s)-D(PI*g.h/2);}
HD D bprime(D s,Geo g){return fabs(s.v)<PI*g.h/2?dsin(s/D(g.h)):D(s.v>=0?1:-1);}
HD void coordinates(D* q,Geo g,D& s,D& eta,D& phi){
 D r=dsqrt(q[0]*q[0]+q[1]*q[1]),u=r.v>g.R?r-D(g.R):D(0),d=dsqrt(u*u+q[2]*q[2]);
 s=d.v<g.a?D(g.h)*datan2(q[3],D(g.a)-d):D(q[3].v>=0?1:-1)*(D(PI*g.h/2)+d-D(g.a));
 eta=r.v>=g.R?datan2(q[2],u):D(q[2].v>=0?1:-1)*(D(PI/2)+(D(g.R)-r)/bfun(s,g));
 phi=datan2(q[1],q[0]);
}
HD D intrinsic_edge(V p,V q,Geo g){
 D A[4],B[4];for(int i=0;i<4;i++){A[i]=variable(p[i],i);B[i]=variable(q[i],i+4);}
 double rp=hypot(p[0],p[1]),rq=hypot(q[0],q[1]);
 // Each face is exactly flat in (X,Y,s), even through the whole throat.
 if(rp<=g.R&&rq<=g.R&&p[2]*q[2]>0){
  D sp,sq;
  // Avoid polar coordinates on the disk axis entirely.
  D dp=dabs(A[2]),dq=dabs(B[2]);
  sp=dp.v<g.a?D(g.h)*datan2(A[3],D(g.a)-dp):D(p[3]>=0?1:-1)*(D(PI*g.h/2)+dp-D(g.a));
  sq=dq.v<g.a?D(g.h)*datan2(B[3],D(g.a)-dq):D(q[3]>=0?1:-1)*(D(PI*g.h/2)+dq-D(g.a));
  D x=B[0]-A[0],y=B[1]-A[1],z=sq-sp;return dsqrt(x*x+y*y+z*z);
 }
 // Certified straight exterior chord: a lower bound on distance to the filled disk.
 double vx=q[0]-p[0],vy=q[1]-p[1],vv=vx*vx+vy*vy,t=vv>0?-(p[0]*vx+p[1]*vy)/vv:0;
 t=fmax(0.,fmin(1.,t));double rmin=hypot(p[0]+t*vx,p[1]+t*vy);
 double zmin=p[2]*q[2]>0?fmin(fabs(p[2]),fabs(q[2])):0;
 if(p[3]*q[3]>0&&hypot(fmax(rmin-g.R,0.),zmin)>=g.a){
  D v(0);for(int i=0;i<3;i++){D d=B[i]-A[i];v=v+d*d;}return dsqrt(v);
 }
 // Fixed intrinsic path quadrature. This converges to the local metric as mesh -> 0.
 // It is NOT an ambient chord and never joins different mouths through the embedding.
 D s0,e0,f0,s1,e1,f1;coordinates(A,g,s0,e0,f0);coordinates(B,g,s1,e1,f1);
 double turn=2*PI*floor((f1.v-f0.v+PI)/(2*PI));f1=f1-D(turn);
 D ds=s1-s0,de=e1-e0,df=f1-f0,bounds[6];int nb=2;bounds[0]=D(0);bounds[1]=D(1);
 double seams[2]={-PI*g.h/2,PI*g.h/2};
 for(int k=0;k<2;k++)if(ds.v!=0){D t0=(D(seams[k])-s0)/ds;if(t0.v>0&&t0.v<1)bounds[nb++]=t0;}
 for(int k=0;k<2;k++)if(de.v!=0){D t0=(D(k?PI/2:-PI/2)-e0)/de;if(t0.v>0&&t0.v<1)bounds[nb++]=t0;}
 for(int i=1;i<nb;i++)for(int j=i;j>0&&bounds[j].v<bounds[j-1].v;j--){D z=bounds[j];bounds[j]=bounds[j-1];bounds[j-1]=z;}
 const double X[4]={-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526};
 const double W[4]={.3478548451374539,.6521451548625461,.6521451548625461,.3478548451374539};
 D length(0);
 for(int j=1;j<nb;j++)for(int k=0;k<4;k++){
  D half=(bounds[j]-bounds[j-1])/D(2),tt=(bounds[j]+bounds[j-1])/D(2)+half*D(X[k]);
  D s=s0+tt*ds,e=e0+tt*de,b=bfun(s,g),r,m;
  if(fabs(e.v)<=PI/2){r=D(g.R)+b*dcos(e);m=b*de;}
  else{D ee=dabs(e)-D(PI/2);r=D(g.R)-b*ee;m=-(bprime(s,g)*ee*ds+b*D(e.v>=0?1:-1)*de);}
  length=length+half*D(W[k])*dsqrt(ds*ds+m*m+r*r*df*df);
 }
 return length;
}
struct M {double a[9]; HD double& operator()(int i,int j){return a[3*i+j];} HD double operator()(int i,int j)const{return a[3*i+j];}};
HD M eye(){M a{};for(int i=0;i<3;i++)a(i,i)=1;return a;}
HD M add(M a,M b){for(int i=0;i<9;i++)a.a[i]+=b.a[i];return a;}
HD M sub(M a,M b){for(int i=0;i<9;i++)a.a[i]-=b.a[i];return a;}
HD M scale(M a,double s){for(int i=0;i<9;i++)a.a[i]*=s;return a;}
HD M trans(M a){M b{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)b(i,j)=a(j,i);return b;}
HD M mul(M a,M b){M c{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)c(i,j)+=a(i,k)*b(k,j);return c;}
HD double trace(M a){return a(0,0)+a(1,1)+a(2,2);}
HD double norm2(M a){double r=0;for(int i=0;i<9;i++)r+=a.a[i]*a.a[i];return r;}
HD double det3(M a){return a(0,0)*(a(1,1)*a(2,2)-a(1,2)*a(2,1))-a(0,1)*(a(1,0)*a(2,2)-a(1,2)*a(2,0))+a(0,2)*(a(1,0)*a(2,1)-a(1,1)*a(2,0));}
HD double oriented_volume6(V a,V b,V c,V n){
 double sum=0;for(int row=0;row<4;row++){M z{};int j=0;for(int i=0;i<4;i++)if(i!=row){z(j,0)=a[i];z(j,1)=b[i];z(j,2)=c[i];j++;}sum+=(row%2?1:-1)*n[row]*det3(z);}return sum;
}
HD M dev(M a){double t=trace(a)/3;for(int i=0;i<3;i++)a(i,i)-=t;return a;}
HD M read9(const double* p){M a{};for(int i=0;i<9;i++)a.a[i]=p[i];return a;}
HD void write9(double* p,M a){for(int i=0;i<9;i++)p[i]=a.a[i];}
// Fixed cyclic Jacobi diagonalization: no eigenvector derivative and no eigenvalue clamp.
HD void eigen(M a,M& u,double* l){
 u=eye();for(int sweep=0;sweep<9;sweep++)for(int p=0;p<2;p++)for(int q=p+1;q<3;q++){
  if(a(p,q)==0)continue;double tau=(a(q,q)-a(p,p))/(2*a(p,q));
  double t=copysign(1.,tau)/(fabs(tau)+hypot(1.,tau)),c=1/sqrt(1+t*t),s=t*c;
  double app=a(p,p),aqq=a(q,q),apq=a(p,q);a(p,p)=app-t*apq;a(q,q)=aqq+t*apq;a(p,q)=a(q,p)=0;
  for(int k=0;k<3;k++)if(k!=p&&k!=q){double x=a(k,p),y=a(k,q);a(k,p)=a(p,k)=c*x-s*y;a(k,q)=a(q,k)=s*x+c*y;}
  for(int k=0;k<3;k++){double x=u(k,p),y=u(k,q);u(k,p)=c*x-s*y;u(k,q)=s*x+c*y;}
 }for(int i=0;i<3;i++)l[i]=a(i,i);
}
struct Material {double rho,mu,bulk,muv,relax,yield,hardening,onset,Gf;int kind;};
// 0..8: plastic log strain (steel) or deviatoric Maxwell strain (gel).
// 9: equivalent plastic strain, 10: damage, 11: onset alpha (-1 before initiation),
// 12: max gel energy-equivalent strain, 13: plastic/viscous heat, 14: fracture heat.
constexpr int NS=15;
struct Response {M dWdC;double energy,stretch,vm,pressure,J;int valid;};
HD Response constitutive(M C,double* state,Material p,double ell,double dt,bool update){
 Response o{};M U;double l[3];eigen(C,U,l);
 if(!(l[0]>0&&l[1]>0&&l[2]>0)){o.valid=0;return o;}
 M h{};for(int i=0;i<3;i++)h(i,i)=.5*log(l[i]);M e=mul(mul(U,h),trans(U)),ed=dev(e),z=read9(state);
 double tr=trace(e),D0=state[10],alpha=state[9];M ee=sub(ed,z);
 if(update&&D0<1){
  if(p.kind==1){
   double q=sqrt(6*p.mu*p.mu*norm2(ee)),Y=p.yield+p.hardening*alpha;
   if(q>Y){
    double da=(q-Y)/(3*p.mu+p.hardening),before=p.mu*norm2(ee)+.5*p.hardening*alpha*alpha;
    z=add(z,scale(ee,3*p.mu*da/q));alpha+=da;ee=sub(ed,z);
    double after=p.mu*norm2(ee)+.5*p.hardening*alpha*alpha;
    state[13]+=(1-D0)*(before-after);state[9]=alpha;write9(state,z);
   }
  }else if(p.muv>0&&dt>0){
   double f=exp(-dt/p.relax),before=p.muv*norm2(ee);z=sub(ed,scale(ee,f));ee=sub(ed,z);
   state[13]+=(1-D0)*(before-p.muv*norm2(ee));write9(state,z);
  }
 }
 M shear=p.kind==1?scale(ee,2*p.mu):add(scale(ed,2*p.mu),scale(ee,2*p.muv));
 double elastic=(p.kind==1?p.mu*norm2(ee):p.mu*norm2(ed)+p.muv*norm2(ee))+.5*p.bulk*tr*tr;
 double hard=p.kind==1?.5*p.hardening*alpha*alpha:0;
 double D=D0;
 if(update&&D<1){
  if(p.kind==0){
   double young=9*p.bulk*(p.mu+p.muv)/(3*p.bulk+p.mu+p.muv);
   double tensile=(p.mu*norm2(ed)+p.muv*norm2(ee))+.5*p.bulk*fmax(tr,0.)*fmax(tr,0.);
   double k=sqrt(2*tensile/young);state[12]=fmax(state[12],k);
   double k0=p.onset,kf=2*p.Gf/(young*k0*ell);
   if(!(kf>k0)){o.valid=0;return o;}
   if(state[12]>=kf)D=1;
   else if(state[12]>k0)D=fmax(D,kf*(state[12]-k0)/(state[12]*(kf-k0)));
  }else{
   if(state[11]<0&&alpha>=p.onset)state[11]=p.onset;
   if(state[11]>=0){double sigma0=p.yield+p.hardening*state[11],wf=2*p.Gf/sigma0;D=fmax(D,fmin(1.,ell*(alpha-state[11])/wf));}
  }
  state[14]+=(D-D0)*(elastic+hard);state[10]=D;
 }
 M T=add(shear,scale(eye(),p.bulk*tr)),Tlocal=mul(mul(trans(U),T),U),S{};
 for(int i=0;i<3;i++)for(int j=0;j<3;j++){
  double d=l[i]-l[j],f;
  if(i==j||d==0)f=1/l[i];
  else if(fabs(d)<.01*l[j])f=log1p(d/l[j])/d;
  else f=(log(l[i])-log(l[j]))/d;
  S(i,j)=.5*(1-D)*f*Tlocal(i,j);
 }
 o.dWdC=mul(mul(U,S),trans(U));o.energy=(1-D)*(elastic+hard);
 o.stretch=sqrt(fmax(l[0],fmax(l[1],l[2])));o.vm=(1-D)*sqrt(1.5*norm2(shear));
 o.pressure=-(1-D)*p.bulk*tr;o.J=sqrt(l[0]*l[1]*l[2]);o.valid=isfinite(o.energy);return o;
}
HD M edge_gram(const double* ll){
 M G{};G(0,0)=ll[0]*ll[0];G(1,1)=ll[1]*ll[1];G(2,2)=ll[2]*ll[2];
 G(0,1)=G(1,0)=.5*(G(0,0)+G(1,1)-ll[3]*ll[3]);
 G(0,2)=G(2,0)=.5*(G(0,0)+G(2,2)-ll[4]*ll[4]);
 G(1,2)=G(2,1)=.5*(G(1,1)+G(2,2)-ll[5]*ll[5]);return G;
}
HD void edge_derivatives(M S,const double* ll,double* out){
 out[0]=2*ll[0]*(S(0,0)+S(0,1)+S(0,2));out[1]=2*ll[1]*(S(1,1)+S(0,1)+S(1,2));
 out[2]=2*ll[2]*(S(2,2)+S(0,2)+S(1,2));out[3]=-2*ll[3]*S(0,1);out[4]=-2*ll[4]*S(0,2);out[5]=-2*ll[5]*S(1,2);
}
