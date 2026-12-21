// Fixed local atlas, isoparametric intrinsic coordinates, exact new spatial
// metric at four volume quadrature points. No ambient retraction interpolation.
namespace fem {
#ifdef __CUDACC_RTC__
constexpr int ND=4;
#else
constexpr int ND=16;
#endif
struct J {double v,d[ND];HD J(double x=0):v(x),d{}{};};
HD J var(double x,int k){J a(x);a.d[k]=1;return a;}
HD J operator+(J a,J b){J c(a.v+b.v);for(int k=0;k<ND;k++)c.d[k]=a.d[k]+b.d[k];return c;}
HD J operator-(J a,J b){J c(a.v-b.v);for(int k=0;k<ND;k++)c.d[k]=a.d[k]-b.d[k];return c;}
HD J operator*(J a,J b){J c(a.v*b.v);for(int k=0;k<ND;k++)c.d[k]=a.d[k]*b.v+a.v*b.d[k];return c;}
HD J operator/(J a,J b){J c(a.v/b.v);for(int k=0;k<ND;k++)c.d[k]=(a.d[k]-c.v*b.d[k])/b.v;return c;}
HD J root(J a){J c(sqrt(a.v));for(int k=0;k<ND;k++)c.d[k]=a.d[k]/(2*c.v);return c;}
HD J sine(J a){J c(sin(a.v));for(int k=0;k<ND;k++)c.d[k]=cos(a.v)*a.d[k];return c;}
HD J cosine(J a){J c(cos(a.v));for(int k=0;k<ND;k++)c.d[k]=-sin(a.v)*a.d[k];return c;}
HD J angle(J y,J x){J c(atan2(y.v,x.v));for(int k=0;k<ND;k++)c.d[k]=(x.v*y.d[k]-y.v*x.d[k])/(x.v*x.v+y.v*y.v);return c;}
HD J absolute(J x){return x.v>=0?x:J(0)-x;}
HD J radius(J s,Geo g){return fabs(s.v)<PI*g.h/2?J(g.a)-J(g.h)*cosine(s/J(g.h)):J(g.a)+absolute(s)-J(PI*g.h/2);}
HD J prime(J s,Geo g){return fabs(s.v)<PI*g.h/2?sine(s/J(g.h)):J(s.v>=0?1:-1);}
HD bool coordinates(J* q,Geo g,bool flat,double phase,J* chi){
 J r2=q[0]*q[0]+q[1]*q[1];
 if(flat){
  if(r2.v>=g.R*g.R)return false;
  J d=absolute(q[2]);chi[0]=q[0];chi[1]=q[1];
  chi[2]=d.v<g.a?J(g.h)*angle(q[3],J(g.a)-d):J(q[3].v>=0?1:-1)*(J(PI*g.h/2)+d-J(g.a));return true;
 }
 if(!(r2.v>0))return false;
 J r=root(r2),u=r.v>g.R?r-J(g.R):J(0),d=root(u*u+q[2]*q[2]);
 if(!(d.v>0))return false;
 J s=d.v<g.a?J(g.h)*angle(q[3],J(g.a)-d):J(q[3].v>=0?1:-1)*(J(PI*g.h/2)+d-J(g.a));
 chi[0]=s;chi[1]=r.v>=g.R?angle(q[2],u):J(q[2].v>=0?1:-1)*(J(PI/2)+(J(g.R)-r)/radius(s,g));
 J phi=angle(q[1],q[0]);phi=phi-J(2*PI*floor((phi.v-phase+PI)/(2*PI)));chi[2]=phi;return true;
}
HD bool physical_gradient(J* chi,J gradient[3][3],Geo g,bool flat,J F[3][3]){
 if(flat){for(int i=0;i<3;i++)for(int j=0;j<3;j++)F[i][j]=gradient[i][j];return true;}
 J b=radius(chi[0],g),r;
 if(fabs(chi[1].v)<=PI/2){
  r=J(g.R)+b*cosine(chi[1]);
  for(int j=0;j<3;j++){F[0][j]=gradient[0][j];F[1][j]=b*gradient[1][j];}
 }else{
  J e=absolute(chi[1])-J(PI/2);r=J(g.R)-b*e;
  for(int j=0;j<3;j++){F[0][j]=gradient[0][j];F[1][j]=J(0)-prime(chi[0],g)*e*gradient[0][j]-b*J(chi[1].v>=0?1:-1)*gradient[1][j];}
 }
 if(!(r.v>0))return false;
 for(int j=0;j<3;j++)F[2][j]=r*gradient[2][j];return true;
}
}
