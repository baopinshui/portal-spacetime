#include <cmath>
#include <cstring>
#include <omp.h>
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

constexpr double EPS=1.0/(299792458.0*299792458.0);
// gradN stores c^2 grad(N); nu stores c^2(N^2-1), WITHOUT a subtraction.
struct Metric {double N,nu; V beta,gradN; M db;};
Metric metric(V q,bool flat=false,double speed=.4,double radius=3,double spin=.2,double eps=EPS){Metric g{};g.N=1;if(flat||q[2]<=-L)return g;
 double s=q[2],x=q[0],f=1,df=0,b=.3+s-L,bp=1,bpp=0,c2=0,dc2=0;
 if(s<L){double z=(s+L)/(2*L),S=sin(s/.12),C=cos(s/.12);f=z*z*z*(10+z*(-15+6*z));df=30*z*z*(1-z)*(1-z)/(2*L);b=.3-.12*C;bp=S;bpp=C/.12;c2=C*C;dc2=-2*C*S/.12;}
 double ac=radius>0?-speed*speed/(radius*(1-eps*speed*speed)):0,wc=radius>0?-speed/(radius*(1-eps*speed*speed)):-spin;
 double a=f*ac,ad=df*ac,w=f*wc,wd=df*wc,A=1+eps*a*x;
 g.nu=2*a*x+eps*a*a*x*x-w*w*x*x*c2;g.N=sqrt(1+eps*g.nu);g.beta={{w*b,0,-w*x*bp}};
 g.gradN={{(A*a-w*w*x*c2)/g.N,0,(A*ad*x-w*wd*x*x*c2-.5*w*w*x*x*dc2)/g.N}};
 g.db(0,2)=wd*b+w*bp;g.db(2,0)=-w*bp;g.db(2,2)=-x*(wd*bp+w*bpp);return g;
}

// State per independent X,Z reference label: x,s,px,ps,elapsed proper time.
// p is canonical momentum per unit rest mass (velocity units), not p/(mc).
// y=A_y, p_y=0 exactly. Metric has no tau or y dependence in this orbit.
// H-c^2 is evaluated by rationalization, never subtracting two O(c^2) terms.
void flow(const double* y,double* r,double eps){
 V q{{y[0],0,y[1]}},p{{y[2],0,y[3]}};
 Metric g=metric(q,false,.4,3,.2,eps);
 double e=sqrt(1+eps*dot(p,p));
 V v=p*(g.N/e)-g.beta,dp=g.gradN*(-e)+tr(g.db)*p;
 r[0]=v[0];r[1]=v[2];r[2]=dp[0];r[3]=dp[2];r[4]=g.N/e;
}
double energy(const double* y,double eps){
 V q{{y[0],0,y[1]}},p{{y[2],0,y[3]}};Metric g=metric(q,false,.4,3,.2,eps);
 double p2=dot(p,p),e=sqrt(1+eps*p2);
 return (g.nu+p2+eps*g.nu*p2)/(g.N*e+1)-dot(g.beta,p);
}
// Return failure rather than silently using the face chart at the rim.
bool valid(const double* y,double eps){
 if(!std::isfinite(y[0]+y[1]+y[2]+y[3]+y[4]))return false;
 if(fabs(y[1])<=L && fabs(y[0])>=2)return false;
 return true;
}
#define API extern "C" __declspec(dllexport)
API void dust_rhs(const double* y,double* r,double eps){flow(y,r,eps);}
API void dust_diagnostic(const double* y,double* out,int n,double eps){
 for(int i=0;i<n;i++){out[2*i]=energy(y+5*i,eps);double r[5];flow(y+5*i,r,eps);out[2*i+1]=hypot(r[0],r[1]);}
}
API int dust_advance(double* states,int n,double dt,int steps,double eps,int threads){
 int bad=0;omp_set_num_threads(threads);
 #pragma omp parallel for schedule(static) reduction(+:bad)
 for(int i=0;i<n;i++){
  double* y=states+5*i;
  for(int k=0;k<steps;k++){
   if(y[1]<=-L && y[3]<0){
    double e=sqrt(1+eps*(y[2]*y[2]+y[3]*y[3])),h=dt*(steps-k);
    y[0]+=h*y[2]/e;y[1]+=h*y[3]/e;y[4]+=h/e;break;
   }
   double a[5],b[5],c[5],d[5],z[5];flow(y,a,eps);
   for(int j=0;j<5;j++)z[j]=y[j]+.5*dt*a[j];
   if(!valid(z,eps)){bad++;break;}flow(z,b,eps);
   for(int j=0;j<5;j++)z[j]=y[j]+.5*dt*b[j];
   if(!valid(z,eps)){bad++;break;}flow(z,c,eps);
   for(int j=0;j<5;j++)z[j]=y[j]+dt*c[j];
   if(!valid(z,eps)){bad++;break;}flow(z,d,eps);
   for(int j=0;j<5;j++)y[j]+=dt*(a[j]+2*b[j]+2*c[j]+d[j])/6;
   if(!valid(y,eps)){bad++;break;}
  }
 }
 return bad;
}
