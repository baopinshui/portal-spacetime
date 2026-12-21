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
