// Relativistic, total-Lagrangian, trilinear hexahedra; vertex quadrature.
// c=1, signature -+++. All simulation arithmetic is IEEE float64.
#include <cmath>
#include <vector>
#include <algorithm>
#include <string>
#include <cstring>
#include <omp.h>
using std::vector;
constexpr double PI=3.1415926535897932384626433832795, L=PI*.12/2;
struct V {double x[3]{}; double& operator[](int i){return x[i];} double operator[](int i)const{return x[i];}};
struct M {double x[9]{}; double& operator()(int i,int j){return x[3*i+j];} double operator()(int i,int j)const{return x[3*i+j];}};
V operator+(V a,V b){for(int i=0;i<3;i++)a[i]+=b[i];return a;}
V operator-(V a,V b){for(int i=0;i<3;i++)a[i]-=b[i];return a;}
V operator*(V a,double b){for(double& x:a.x)x*=b;return a;}
M operator+(M a,M b){for(int i=0;i<9;i++)a.x[i]+=b.x[i];return a;}
M operator-(M a,M b){for(int i=0;i<9;i++)a.x[i]-=b.x[i];return a;}
M operator*(M a,double b){for(double& x:a.x)x*=b;return a;}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
M ident(){M a;for(int i=0;i<3;i++)a(i,i)=1;return a;}
M tr(M a){M b;for(int i=0;i<3;i++)for(int j=0;j<3;j++)b(i,j)=a(j,i);return b;}
double trace(M a){return a(0,0)+a(1,1)+a(2,2);}
V operator*(M a,V b){V c;for(int i=0;i<3;i++)for(int j=0;j<3;j++)c[i]+=a(i,j)*b[j];return c;}
M operator*(M a,M b){M c;for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)c(i,j)+=a(i,k)*b(k,j);return c;}
M outer(V a,V b){M c;for(int i=0;i<3;i++)for(int j=0;j<3;j++)c(i,j)=a[i]*b[j];return c;}
double det(M a){return a(0,0)*(a(1,1)*a(2,2)-a(1,2)*a(2,1))-a(0,1)*(a(1,0)*a(2,2)-a(1,2)*a(2,0))+a(0,2)*(a(1,0)*a(2,1)-a(1,1)*a(2,0));}
M inv(M a){M b;double d=det(a);for(int i=0;i<3;i++)for(int j=0;j<3;j++)b(j,i)=(a((i+1)%3,(j+1)%3)*a((i+2)%3,(j+2)%3)-a((i+1)%3,(j+2)%3)*a((i+2)%3,(j+1)%3))/d;return b;}
V vec(const double* p){V a;std::memcpy(a.x,p,24);return a;}
M mat(const double* p){M a;std::memcpy(a.x,p,72);return a;}
struct Metric {double N; V beta,gradN; M db;};
Metric metric(V q,bool flat=false,double speed=.5,double radius=6,double spin=.2){Metric g{};g.N=1;if(flat||q[2]<=-L)return g;
 double s=q[2],x=q[0],f=1,df=0,b=.3+s-L,bp=1,bpp=0,c2=0,dc2=0;
 if(s<L){double z=(s+L)/(2*L),S=sin(s/.12),C=cos(s/.12);f=z*z*z*(10+z*(-15+6*z));df=30*z*z*(1-z)*(1-z)/(2*L);b=.3-.12*C;bp=S;bpp=C/.12;c2=C*C;dc2=-2*C*S/.12;}
 // Axial roll. N=1 identically, with a spatially varying angular shift.
 if(radius<0){double y=q[1];g.beta={{spin*f*y,-spin*f*x,0}};
  g.db(0,1)=spin*f;g.db(1,0)=-spin*f;g.db(0,2)=spin*df*y;g.db(1,2)=-spin*df*x;return g;}
 double ac=radius>0?-speed*speed/(radius*(1-speed*speed)):0,wc=radius>0?-speed/(radius*(1-speed*speed)):-spin;
 double a=f*ac,ad=df*ac,w=f*wc,wd=df*wc,A=1+a*x,N2=A*A-w*w*x*x*c2;
 g.N=sqrt(N2);g.beta={{w*b,0,-w*x*bp}};
 g.gradN={{(A*a-w*w*x*c2)/g.N,0,(A*ad*x-w*wd*x*x*c2-.5*w*w*x*x*dc2)/g.N}};
 g.db(0,2)=wd*b+w*bp;g.db(2,0)=-w*bp;g.db(2,2)=-x*(wd*bp+w*bpp);return g;
}
struct Material {double mu=.12,lambda=.12,muv=.08,relax=.4;int law=0;};
struct Eval {M mass,P,Zdot,C; V momentum,drift,metricForce;double heatdot,energy,properRate,J,lagrangian,speed2;};
Eval causalEvaluate(M F,M Fdot,V q,V v,M Z,double heat,Material par,bool flat,double speed,double radius,double spin){
 Eval o{};Metric g=metric(q,flat,speed,radius,spin);V z=v+g.beta;double l2=g.N*g.N-dot(z,z),l=sqrt(l2),D=fabs(det(F)),J=D*g.N/l,Jz=sqrt(det(Z)),Je=J/Jz;
 M Ft=tr(F),Zi=inv(Z),Bv=F*Zi*Ft,G0=(F*Ft)*par.mu+Bv*(par.muv*Jz),H=ident()+outer(z,z)*(1/l2);
 double dust=1+heat-2*(par.mu+par.muv),B=par.mu+par.muv/Jz,T=(trace(G0)+dot(z,G0*z)/l2)/J,kap=.5*(B*J-T);
 o.C=Ft*H*F;o.J=J;o.properRate=l;o.speed2=dot(z,z)/(g.N*g.N);o.energy=dust+.5*(T+B*J);o.lagrangian=-o.energy*l;
 M K0=ident()*trace(G0)-G0,K=K0*(1/(D*g.N));o.momentum=z*(dust/l)+K*z;
 o.mass=(ident()*(1/l)+outer(z,z)*(1/(l*l2)))*dust+K;
 M KF=(F*par.mu+(F*Zi)*(par.muv*Jz))*(1/J);o.P=(H*KF+tr(inv(F))*kap)*(-l);
 double hh=.5*(trace(o.C*Zi)-Je*Je);M A=o.C-Z*hh;o.Zdot=A*(l/par.relax);M ZA=Zi*A;o.heatdot=par.muv*l/(2*Je*par.relax)*trace(ZA*ZA);
 double LN=-dust*g.N/l-.5*(trace(G0)/D+dot(z,K0*z)/(D*g.N*g.N)+B*D);o.metricForce=g.gradN*LN+tr(g.db)*o.momentum;
 V zd=g.db*v;double Nd=dot(g.gradN,v),ld=(g.N*Nd-dot(z,zd))/l,dlogD=trace(inv(F)*Fdot),dlogJz=.5*trace(Zi*o.Zdot);
 M Gd=(Fdot*Ft+F*tr(Fdot))*par.mu+(Fdot*Zi*Ft+F*Zi*tr(Fdot)-F*Zi*o.Zdot*Zi*Ft+Bv*dlogJz)*(par.muv*Jz);
 M Kd=(ident()*trace(Gd)-Gd)*(1/(D*g.N))-K*(dlogD+Nd/g.N);
 o.drift=z*(o.heatdot/l-dust*ld/l2)+zd*(dust/l)+Kd*z+K*zd;return o;
}
Eval evaluate(M F,M Fdot,V q,V v,M Z,double heat,Material par,bool flat,double speed=.5,double radius=6,double spin=.2){
 if(par.law)return causalEvaluate(F,Fdot,q,v,Z,heat,par,flat,speed,radius,spin);
 Eval o{};Metric g=metric(q,flat,speed,radius,spin);V z=v+g.beta;double l2=g.N*g.N-dot(z,z),l=sqrt(l2);M Ft=tr(F),Zi=inv(Z),G=(F*Ft)*par.mu+(F*Zi*Ft)*par.muv;V Gz=G*z;
 double r=dot(z,Gz),lnJ=log(std::abs(det(F)))+log(g.N/l),kap=par.lambda*lnJ-par.mu-par.muv;
 double e=1+heat+.5*(trace(G)+r/l2-3*(par.mu+par.muv))-(par.mu+par.muv)*lnJ+.5*par.lambda*lnJ*lnJ+.5*par.muv*log(det(Z));
 double aa=e-kap-r/l2;V p=(z*aa-Gz)*(1/l);o.momentum=p;o.properRate=l;o.J=exp(lnJ);o.energy=e;o.lagrangian=-e*l;o.speed2=dot(z,z)/(g.N*g.N);
 o.mass=(ident()*aa-G)*(1/l)+(outer(z,z)*(e-par.lambda-2*r/l2)-outer(z,Gz)-outer(Gz,z))*(1/(l*l2));
 M H=ident()+outer(z,z)*(1/l2),K=F*par.mu+(F*Zi)*par.muv;
 o.C=Ft*H*F;o.P=(H*K+tr(inv(F))*kap)*(-l);
 o.Zdot=(o.C-Z)*(l/par.relax);M d=Zi*o.C-ident();o.heatdot=.5*par.muv*l/par.relax*trace(d*d);
 double LN=-aa*g.N/l-l*kap/g.N;o.metricForce=g.gradN*LN+tr(g.db)*p;
 // Directional derivative dp/dt with acceleration held zero. This includes
 // the deformation-rate, connection, internal-strain and heat contributions.
 V zd=g.db*v;double Nd=dot(g.gradN,v),ld=(g.N*Nd-dot(z,zd))/l;
 M Gd=(Fdot*Ft+F*tr(Fdot))*par.mu+(Fdot*Zi*Ft+F*Zi*tr(Fdot)-F*Zi*o.Zdot*Zi*Ft)*par.muv;
 double jd=trace(inv(F)*Fdot)+Nd/g.N-ld/l,rd=2*dot(zd,Gz)+dot(z,Gd*z);
 double ed=o.heatdot+.5*trace(Gd)+.5*rd/l2-r*ld/(l*l2)+kap*jd+.5*par.muv*trace(Zi*o.Zdot);
 double aad=ed-par.lambda*jd-rd/l2+2*r*ld/(l*l2);
 o.drift=(z*aad+zd*aa-Gd*z-G*zd)*(1/l)-p*(ld/l);return o;
}
struct Solid {
 int n,nv,nc,nt;size_t qoff,voff,zoff,hoff,sz;double dx,t=-3,speed=.5,offset=0,radius=6,spin=.2,bodySpeed=.5;Material par;bool flat=false;
 vector<double> y,old,tmp,k,cf,cm,diagnostic,pnodes,enodes;vector<int> ids;std::string error;double lastMinDet=1,lastMaxV=0;
 Solid(int nn,int threads):n(nn),nt(threads){omp_set_num_threads(nt);nv=(n+1)*(n+1)*(n+1);nc=n*n*n;dx=.88/n;qoff=0;voff=3ull*nv;zoff=6ull*nv;hoff=zoff+72ull*nc;sz=hoff+8ull*nc;y.resize(sz);old.resize(sz);tmp.resize(sz);k.resize(sz);cf.resize(24ull*nc);cm.resize(72ull*nc);ids.resize(8ull*nc);pnodes.resize(3ull*nv);enodes.resize(nv);
  for(int z=0;z<n;z++)for(int j=0;j<n;j++)for(int i=0;i<n;i++){int e=i+n*(j+n*z);for(int b=0;b<8;b++)ids[8*e+b]=i+(b&1)+(n+1)*(j+((b>>1)&1)+(n+1)*(z+(b>>2)));}
 }
 void initialize(double time,int mode){t=time;flat=mode!=0;std::fill(y.begin(),y.end(),0);double gamma=1/sqrt(1-speed*speed),omega=speed/(radius>0?radius:6),theta=gamma*t*omega;
  for(int iz=0;iz<=n;iz++)for(int iy=0;iy<=n;iy++)for(int ix=0;ix<=n;ix++){int i=ix+(n+1)*(iy+(n+1)*iz);V A={{-.44+dx*ix,-.44+dx*iy,-.44+dx*iz}},q=A,v{};
   if(!flat&&radius>0){double x=cos(theta)*(radius+offset+A[0])-sin(theta)*A[2]-radius,z=(-sin(theta)*(radius+offset+A[0])-cos(theta)*A[2])/gamma;q={{x,A[1],L+z-.3}};v={{gamma*gamma*omega*z,0,-omega*(radius+x)}};}
   if(!flat&&radius==0){double ang=spin*t,Z=bodySpeed*t-(.3+.44*sqrt(1-bodySpeed*bodySpeed))+A[2]*sqrt(1-bodySpeed*bodySpeed),X=offset+A[0],x=cos(ang)*X-sin(ang)*Z,z=-sin(ang)*X-cos(ang)*Z;q={{x,A[1],L+z-.3}};v={{spin*z-bodySpeed*sin(ang),0,-spin*x-bodySpeed*cos(ang)}};}
   if(!flat&&radius<0){double ang=spin*t,cc=cos(ang),ss=sin(ang);
    q={{-cc*A[0]-ss*A[1],-ss*A[0]+cc*A[1],L-.3+A[2]*sqrt(1-1*bodySpeed*bodySpeed)-bodySpeed*t}};
    v={{-spin*q[1],spin*q[0],-bodySpeed}};}
   if(mode==2){q[0]*=1.04;q[2]/=1.02;}
   if(mode==3){q[0]/=gamma;v[0]=.5;}
   std::memcpy(y.data()+3*i,q.x,24);std::memcpy(y.data()+voff+3*i,v.x,24);
  }
  for(int e=0;e<nc*8;e++){M I=ident();std::memcpy(y.data()+zoff+9ull*e,I.x,72);}
 }
 bool rhs(const vector<double>& state,vector<double>& out,bool diag=false){
  int bad=0;double mindet=1,maxv=0;const double* q=state.data(),*v=q+voff,*Z=q+zoff,*heat=q+hoff;double* dv=out.data()+voff,*dZ=out.data()+zoff,*dh=out.data()+hoff;
  std::memcpy(out.data(),v,24ull*nv);if(diag)diagnostic.assign(20ull*nc*8,0);
  #pragma omp parallel for schedule(static) reduction(+:bad) reduction(min:mindet) reduction(max:maxv)
  for(int e=0;e<nc;e++){
   V X[8],Vv[8],forces[8]{};for(int b=0;b<8;b++){int i=ids[8*e+b];X[b]=vec(q+3*i);Vv[b]=vec(v+3*i);}
   for(int b=0;b<8;b++){
    M F,Fd;for(int j=0;j<3;j++){V col=(X[b|(1<<j)]-X[b&~(1<<j)])*(1/dx),vc=(Vv[b|(1<<j)]-Vv[b&~(1<<j)])*(1/dx);for(int i=0;i<3;i++){F(i,j)=col[i];Fd(i,j)=vc[i];}}
    size_t qi=8ull*e+b;Eval r=evaluate(F,Fd,X[b],Vv[b],mat(Z+9*qi),heat[qi],par,flat,speed,radius,spin);
    double dd=det(F)*(flat?1:-1);mindet=std::min(mindet,dd);maxv=std::max(maxv,r.speed2);
    if(!(dd>1e-5&&r.speed2<.995&&std::isfinite(r.energy)&&det(mat(Z+9*qi))>1e-8)){bad++;continue;}
    std::memcpy(dZ+9*qi,r.Zdot.x,72);dh[qi]=r.heatdot;std::memcpy(cm.data()+9*qi,r.mass.x,72);forces[b]=forces[b]+r.metricForce-r.drift;
    for(int j=0;j<3;j++){V f={{r.P(0,j)/dx,r.P(1,j)/dx,r.P(2,j)/dx}};forces[b|(1<<j)]=forces[b|(1<<j)]+f;forces[b&~(1<<j)]=forces[b&~(1<<j)]-f;}
    if(diag){double* d=diagnostic.data()+20*qi;std::memcpy(d,r.C.x,72);d[9]=r.J;d[10]=r.speed2;d[11]=r.energy;d[12]=heat[qi];d[13]=dot(r.momentum,Vv[b])-r.lagrangian;std::memcpy(d+14,r.momentum.x,24);d[17]=dd;d[18]=r.properRate;d[19]=det(r.mass);}
   }
   for(int b=0;b<8;b++)std::memcpy(cf.data()+24ull*e+3*b,forces[b].x,24);
  }
  lastMinDet=mindet;lastMaxV=maxv;if(bad){error="inadmissible state at "+std::to_string(bad)+" quadrature points; determinant="+std::to_string(mindet)+", speed2="+std::to_string(maxv);return false;}
  #pragma omp parallel for schedule(static) reduction(+:bad)
  for(int i=0;i<nv;i++){
   int ix=i%(n+1),iy=(i/(n+1))%(n+1),iz=i/((n+1)*(n+1));M mass;V force,p;double energy=0;
   for(int b=0;b<8;b++){int x=ix-(b&1),yy=iy-((b>>1)&1),z=iz-(b>>2);if(x<0||x>=n||yy<0||yy>=n||z<0||z>=n)continue;int e=x+n*(yy+n*z);mass=mass+mat(cm.data()+72ull*e+9*b);force=force+vec(cf.data()+24ull*e+3*b);if(diag){const double* d=diagnostic.data()+20ull*(8*e+b);p=p+vec(d+14);energy+=d[13];}}
   double d0=mass(0,0),d1=mass(0,0)*mass(1,1)-mass(0,1)*mass(1,0),d2=det(mass);if(!(d0>0&&d1>0&&d2>0)){bad++;continue;}V a=inv(mass)*force;std::memcpy(dv+3*i,a.x,24);if(diag){p=p*(dx*dx*dx/8);std::memcpy(pnodes.data()+3*i,p.x,24);enodes[i]=energy*dx*dx*dx/8;}
  }
  if(bad){error="non-positive local Legendre matrix";return false;}return true;
 }
 bool step(double dt){
  // Third-order SSP Runge--Kutta. Accuracy checked by independent dt halving.
  old=y;if(!rhs(y,k))return false;
  #pragma omp parallel for schedule(static)
  for(long long i=0;i<(long long)sz;i++)tmp[i]=old[i]+dt*k[i];
  if(!rhs(tmp,k))return false;
  #pragma omp parallel for schedule(static)
  for(long long i=0;i<(long long)sz;i++)tmp[i]=.75*old[i]+.25*(tmp[i]+dt*k[i]);
  if(!rhs(tmp,k))return false;
  #pragma omp parallel for schedule(static)
  for(long long i=0;i<(long long)sz;i++)y[i]=old[i]/3+(2./3)*(tmp[i]+dt*k[i]);
  t+=dt;return true;
 }
};
#define API extern "C" __declspec(dllexport)
API void* solid_create(int n,int threads){return new Solid(n,threads);}
API void solid_destroy(void* p){delete (Solid*)p;}
API void solid_init(void* p,double t,int mode){((Solid*)p)->initialize(t,mode);}
API void solid_orbit(void* p,double speed,double offset){Solid* s=(Solid*)p;s->speed=speed;s->offset=offset;}
API void solid_geometry(void* p,double radius,double spin,double bodySpeed){Solid* s=(Solid*)p;s->radius=radius;s->spin=spin;s->bodySpeed=bodySpeed;}
API void solid_material(void* p,double mu,double lambda,double muv,double relax){((Solid*)p)->par={mu,lambda,muv,relax};}
API void solid_law(void* p,int law){((Solid*)p)->par.law=law;}
API double* solid_state(void* p){return ((Solid*)p)->y.data();}
API size_t solid_size(void* p){return ((Solid*)p)->sz;}
API double solid_time(void* p){return ((Solid*)p)->t;}
API void solid_settime(void* p,double t){((Solid*)p)->t=t;}
API int solid_steps(void* p,double dt,int count){Solid* s=(Solid*)p;for(int i=0;i<count;i++)if(!s->step(dt))return i;return count;}
API const char* solid_error(void* p){return ((Solid*)p)->error.c_str();}
API int solid_diagnose(void* p){Solid* s=(Solid*)p;return s->rhs(s->y,s->k,true);}
API double* solid_diagnostics(void* p){return ((Solid*)p)->diagnostic.data();}
API double* solid_momenta(void* p){return ((Solid*)p)->pnodes.data();}
API double* solid_energies(void* p){return ((Solid*)p)->enodes.data();}
API double* solid_rhs(void* p){Solid* s=(Solid*)p;s->rhs(s->y,s->k,false);return s->k.data();}
API void solid_metric(const double* q,double* out){Metric g=metric(vec(q));out[0]=g.N;std::memcpy(out+1,g.beta.x,24);std::memcpy(out+4,g.gradN.x,24);std::memcpy(out+7,g.db.x,72);}
API void solid_eval(const double* x,double* out){M F=mat(x),Fd=mat(x+9),Z=mat(x+24);V q=vec(x+18),v=vec(x+21);Eval e=evaluate(F,Fd,q,v,Z,x[33],Material{},false);std::memcpy(out,e.momentum.x,24);std::memcpy(out+3,e.mass.x,72);std::memcpy(out+12,e.P.x,72);std::memcpy(out+21,e.metricForce.x,24);std::memcpy(out+24,e.drift.x,24);std::memcpy(out+27,e.Zdot.x,72);out[36]=e.heatdot;out[37]=e.lagrangian;}
API void solid_eval_causal(const double* x,double* out){M F=mat(x),Fd=mat(x+9),Z=mat(x+24);V q=vec(x+18),v=vec(x+21);Eval e=evaluate(F,Fd,q,v,Z,x[33],Material{.18,0,.10,.4,1},false);std::memcpy(out,e.momentum.x,24);std::memcpy(out+3,e.mass.x,72);std::memcpy(out+12,e.P.x,72);std::memcpy(out+21,e.metricForce.x,24);std::memcpy(out+24,e.drift.x,24);std::memcpy(out+27,e.Zdot.x,72);out[36]=e.heatdot;out[37]=e.lagrangian;}
