// Spatially discrete signed relativistic elasticity on Lagrangian grids.
// Per phase velocity mass matrix, actual sign restored only in T_ab.
// A quadrature point is attached to each vertex, with the average over
// available forward/backward edge triples used in the *action*.
#define F3(i) _Pragma("unroll") for(int i=0;i<3;++i)
#define F4(i) _Pragma("unroll") for(int i=0;i<4;++i)
#define FI __device__ __forceinline__
struct M3 { double a[3][3]; FI double* operator[](int i){return a[i];} };
struct Vec { double a[3]; FI double& operator[](int i){return a[i];} };
FI M3 tr(M3 a){M3 b;F3(i) F3(j) b[i][j]=a[j][i];return b;}
FI M3 mul(M3 a,M3 b){
 M3 c={};F3(i) F3(j) F3(k) c[i][j]+=a[i][k]*b[k][j];return c;
}
FI M3 add(M3 a,M3 b,double s=1.){F3(i) F3(j) a[i][j]+=s*b[i][j];return a;}
FI Vec mv(M3 a,Vec v){Vec b={};F3(i) F3(j) b[i]+=a[i][j]*v[j];return b;}
FI double dot(Vec a,Vec b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
FI double inv3(M3 a,M3 &b){
 F3(i) F3(j) b[i][j]=a[(j+1)%3][(i+1)%3]*a[(j+2)%3][(i+2)%3]
                     -a[(j+1)%3][(i+2)%3]*a[(j+2)%3][(i+1)%3];
 double d=a[0][0]*b[0][0]+a[0][1]*b[1][0]+a[0][2]*b[2][0];
 F3(i) F3(j) b[i][j]/=d;
 return d;
}
FI bool spd(M3 a,double det){
 return a[0][0]>0. && a[0][0]*a[1][1]>a[0][1]*a[1][0] && det>0. && isfinite(det);
}
#if defined(CHECK_SOUND) || defined(CAUSAL_LAW)
FI double detsym(M3 a){
 return a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[1][2])
       -a[0][1]*(a[0][1]*a[2][2]-a[1][2]*a[0][2])
       +a[0][2]*(a[0][1]*a[1][2]-a[1][1]*a[0][2]);
}
// Smallest root of the symmetric cubic. For the normalized traceless
// matrix C, ||C^2-rC-2I||_F^2/6 = 1-r^2. atan2 avoids loss of precision
// at a double root when r=det(C)/2 rounds to +/-1.
FI double mineig(M3 b){
 double m=(b[0][0]+b[1][1]+b[2][2])/3., p=0.;
 F3(i) b[i][i]-=m;
 F3(i) F3(j) p+=b[i][j]*b[i][j];
 p=sqrt(p/6.);
 if(p==0.)return m;
 F3(i) F3(j) b[i][j]/=p;
 double r=.5*detsym(b),s=0.;
 M3 u=mul(b,b);
 F3(i) F3(j){
   double q=u[i][j]-r*b[i][j]-(i==j?2.:0.);
   s+=q*q;
 }
 return m-2.*p*cos(atan2(sqrt(s/6.),-r)/3.);
}
#ifdef CHECK_SOUND
FI bool sound_spd(M3 t,double scale){
 F3(i)t[i][i]-=1.e-12*scale;
 if(!(t[0][0]>0.))return false;
 double a=t[0][1]/t[0][0],b=t[0][2]/t[0][0];
 double c=t[1][1]-a*t[0][1],d=t[1][2]-a*t[0][2];
 return c>0. && t[2][2]-b*t[0][2]-d*(d/c)>0.;
}
// K-A(n) positive for every rest-frame unit direction iff
// sqrt(2 sqrt(det B)) I - B is positive definite. A(n)>0 is checked
// separately via M + 3 w lambda_min(B) I, a sufficient condition.
FI int soundcheck(M3 b,M3 m,double w,double density){
 double h=sqrt(2.*density);
 M3 t;
 F3(i) F3(j) t[i][j]=(i==j?h:0.)-b[i][j];
 if(!sound_spd(t,h))return 11;
 if(!(w>0.))return 12;
 // A separating scalar must make both matrices positive. Recheck them
 // directly so that an approximate eigenvalue cannot license a bad state.
 double lo=.5*(mineig(b)-mineig(m)/(3.*w));
 F3(i) b[i][i]-=lo;
 F3(i) m[i][i]+=3.*w*lo;
 return sound_spd(b,h) && sound_spd(m,3.*w*h)?0:12;
}
#endif
#endif
FI double basis(double d){
 double x=fabs(d);
 return x<=.5?.75-x*x:.5*(1.5-x)*(1.5-x);
}
FI double deriv(double d){
 return fabs(d)<=.5?-2.*d:(d>0.?d-1.5:d+1.5);
}
// Exact integral of the grid hat over the inward half of a boundary
// vertex's transported dual cell. Split at grid knots, including the two
// sides of the peak. The derivative is the jump of endpoint values.
FI double tent(double t){return fmax(0.,1.-fabs(t));}
FI double primitive(double t){
  if(t<=-1.)return 0.;
  if(t<0.)return .5*(1.+t)*(1.+t);
  if(t<1.)return 1.-.5*(1.-t)*(1.-t);
  return 1.;
}
FI int side(int i,int size){return (i==0)-(i==size-1);}
FI double integrate(double t,int s){
#ifdef CUT_DUAL
  if(s)return 2.*s*(primitive(t+.5*s)-primitive(t));
#endif
  return basis(t);
}
FI double variation(double t,int s){
#ifdef CUT_DUAL
  if(s)return 2.*s*(tent(t+.5*s)-tent(t));
#endif
  return deriv(t);
}
// Periodic tangent direction: cardinal cubic instead of repeated
// smoothing of the angular spectrum at collocated angular nodes.
FI double azimuth(double d){
 double x=fabs(d);
 return x<1.?1.+x*x*(1.5*x-2.5):-.5*(x-1.)*(2.-x)*(2.-x);
}
FI double azimuth_d(double d){
 double x=fabs(d);
 return x<1.?d*(4.5*x-5.):copysign(.5,d)*(2.-x)*(3.*x-4.);
}
FI int sym(int i,int j){return i*4-i*(i-1)/2+j-i;}
FI int wrap(int z){return (z<0?z+Z:z>=Z?z-Z:z);}

#ifdef RIM_TRANSFER
#ifdef ADM_TRANSFER
// Dot products of rows form a symmetric Gram matrix without subtracting
// shift-dependent terms. Compute the upper triangle only.
FI M3 gram3(M3 r){
 M3 b;
 F3(i) _Pragma("unroll") for(int j=i;j<3;j++){
   double s=0.;
   F3(k)s+=r[i][k]*r[j][k];
   b[i][j]=b[j][i]=s;
 }
 return b;
}
// U=L^{-T}. Inverse of an SPD matrix is U U^T. Positivity of the
// last pivot is much better resolved here than in a cubic determinant.
FI M3 inverse_lt(double l11,double l21,double l31,double l22,double l32,double l33){
 M3 u={};
 u[0][0]=1./l11; u[1][1]=1./l22; u[2][2]=1./l33;
 u[0][1]=-l21*u[1][1]*u[0][0];
 u[1][2]=-l32*u[2][2]*u[1][1];
 u[0][2]=-(l31*u[2][2]+l21*u[1][2])*u[0][0];
 return u;
}
FI bool cholesky3(M3 b,M3* inverse=nullptr,double* root=nullptr){
 double x=sqrt(b[0][0]),y=b[0][1]/x,z=b[0][2]/x;
 double a=sqrt(fma(-y,y,b[1][1])),c=fma(-z,y,b[1][2])/a;
 double d=sqrt(fma(-c,c,fma(-z,z,b[2][2])));
 if(!(x>0. && a>0. && d>0. && isfinite(x+a+d)))return false;
 if(inverse)*inverse=gram3(inverse_lt(x,y,z,a,c,d));
 if(root)*root=x*a*d;
 return true;
}
// Evaluate alpha² - |L^T (V+beta)|² with the product and sum errors
// retained. This resolves small positive and negative margins identically.
FI double clock_margin(double a2,Vec v){
 double s=a2,e=0.;
 F3(i){
   double p=__dmul_rn(-v[i],v[i]),t=__dadd_rn(s,p),u=t-s;
   e+=((s-(t-u))+(p-u))+fma(-v[i],v[i],-p);
   s=t;
 }
 return s+e;
}
// Coordinates on the cone of metrics with spacelike t-slices. Packed as
// (log alpha, b_1,b_2,b_3, log L11,L21,L31,log L22,L32,log L33),
// b_i=g_0i, gamma=L L^T. Only X(g)-X(background) is interpolated.
// No lower bound or absolute value rescues a failed Cholesky pivot.
struct AdmBase {
 double g11,g12,g22,g33,l21,p22;
 FI void set(double a,double b,double c,double d){
   g11=a;g12=b;g22=c;g33=d;
   l21=g12*(1./sqrt(g11));
   p22=g22-l21*l21;
 }
 FI void grid(const double* ref,int k){
   const int n=NX*NY;
   set(ref[k],ref[n+k],ref[2*n+k],ref[3*n+k]);
 }
 FI void tangent(double v[4][4],double p[4][4]) const {
   // Background has unit lapse, zero shift and only gamma_12 off diagonal.
   p[1][1]=.5*v[1][1]/g11;
   p[1][2]=v[1][2]/sqrt(g11)-l21*p[1][1];
   p[2][2]=(.5*v[2][2]-l21*p[1][2])/p22;
   p[3][3]=.5*v[3][3]/g33;
 }
};
struct AdmMetric {
 double l11,l21,l31,l22,l32,l33,a2;
 Vec beta;
 FI bool regular() const {
   return l11>0. && l22>0. && l33>0. && a2>0. && isfinite(l11+l22+l33+a2);
 }
 // Solve L y=b, L^T beta=y. Then g00=y^T y-alpha^2.
 FI double shift(double b1,double b2,double b3,double i1,double i2,double i3){
   double u=b1*i1,v=(b2-l21*u)*i2,w=(b3-l31*u-l32*v)*i3;
   beta[2]=w*i3;
   beta[1]=(v-l32*beta[2])*i2;
   beta[0]=(u-l21*beta[1]-l31*beta[2])*i1;
   return u*u+v*v+w*w;
 }
 // d(b^T gamma^-1 b)=2 beta^i db_i - beta^i beta^j d gamma_ij.
 FI double dshift(const double v[10]) const {
   const double *b=beta.a;
   return b[0]*(2.*v[1]-b[0]*v[4]-2.*(b[1]*v[5]+b[2]*v[6]))
         +b[1]*(2.*v[2]-b[1]*v[7]-2.*b[2]*v[8])+b[2]*(2.*v[3]-b[2]*v[9]);
 }
 // Fixed Eulerian node. The source transpose also needs this factorization
 // but neither the logarithms nor the time derivative (both pointers null).
 FI void node(const double* U,int k,const AdmBase& r,double *q,double *qd){
   double p11=r.g11+U[4*GN+k];
   l11=sqrt(p11);
   double i1=1./l11;
   l21=(r.g12+U[5*GN+k])*i1;
   l31=U[6*GN+k]*i1;
   double p22=r.g22+U[7*GN+k]-l21*l21;
   l22=sqrt(p22);
   double i2=1./l22;
   l32=(U[8*GN+k]-l31*l21)*i2;
   double p33=r.g33+U[9*GN+k]-l31*l31-l32*l32;
   l33=sqrt(p33);
   double i3=1./l33;
   double b1=U[GN+k],b2=U[2*GN+k],b3=U[3*GN+k];
   double da2=shift(b1,b2,b3,i1,i2,i3)-U[k];
   a2=1.+da2;
   if(!q)return;
   // Form weak increments before adding the background. Rationalize
   // L11-L11_ref = delta(g11)/(L11+L11_ref) in the L21 increment.
   double db=(U[5*GN+k]-r.l21*U[4*GN+k]/(l11+sqrt(r.g11)))*i1;
   q[0]=.5*log1p(da2);
   q[1]=b1;q[2]=b2;q[3]=b3;
   q[4]=.5*log1p(U[4*GN+k]/r.g11);q[5]=db;q[6]=l31;
   q[7]=.5*log1p((U[7*GN+k]-db*(2.*r.l21+db))/r.p22);q[8]=l32;
   q[9]=.5*log1p((U[9*GN+k]-l31*l31-l32*l32)/r.g33);
   double v[10];
   #pragma unroll
   for(int l=0;l<10;l++)v[l]=U[(10+l)*GN+k];
   qd[0]=.5*(dshift(v)-v[0])/a2;
   qd[1]=v[1];qd[2]=v[2];qd[3]=v[3];
   qd[4]=.5*v[4]*i1*i1;
   qd[5]=v[5]*i1-l21*qd[4];
   qd[6]=v[6]*i1-l31*qd[4];
   qd[7]=(.5*v[7]-l21*qd[5])*i2*i2;
   qd[8]=(v[8]-l31*qd[5]-l21*qd[6])*i2-l32*qd[7];
   qd[9]=(.5*v[9]-l31*qd[6]-l32*qd[8])*i3*i3;
 }
 FI void reconstruct(const AdmBase& r,const double q[10],double g[4][4]){
   l11=sqrt(r.g11)*exp(q[4]);l21=r.l21+q[5];l31=q[6];
   l22=sqrt(r.p22)*exp(q[7]);l32=q[8];l33=sqrt(r.g33)*exp(q[9]);
   a2=exp(2.*q[0]);
   g[0][0]=shift(q[1],q[2],q[3],1./l11,1./l22,1./l33)-a2;
   g[0][1]=q[1];g[0][2]=q[2];g[0][3]=q[3];
   g[1][1]=l11*l11;g[1][2]=l11*l21;g[1][3]=l11*l31;
   g[2][2]=l21*l21+l22*l22;g[2][3]=l21*l31+l22*l32;
   g[3][3]=l31*l31+l32*l32+l33*l33;
 }
 // v is the orthonormal, unnormalized velocity L^T (V+beta). At fixed V
 // the worldline derivatives are taken in (log alpha,b,L) coordinates.
 FI double flow(Vec r,Vec &v,Vec &cov) const {
   v[0]=l11*r[0]+l21*r[1]+l31*r[2];
   v[1]=l22*r[1]+l32*r[2];
   v[2]=l33*r[2];
   cov[0]=l11*v[0];
   cov[1]=l21*v[0]+l22*v[1];
   cov[2]=l31*v[0]+l32*v[1]+l33*v[2];
   return clock_margin(a2,v);
 }
 // H = U (I - vv^T/alpha²) U^T, U=L^{-T}. Use its positive
 // square root in the orthonormal frame, including near the null cone.
 FI M3 spatial_frame(M3 U,Vec v,double s) const {
   double a=sqrt(a2*s),w=1./(a2+a);
   M3 R;
   F3(i) F3(j)R[i][j]=(i==j ? s+a+v[(i+1)%3]*v[(i+1)%3]
                                  +v[(i+2)%3]*v[(i+2)%3] : -v[i]*v[j])*w;
   return mul(U,R);
 }
 FI M3 spatial_tangent(double p[4][4]) const {
   M3 v;
   v[0][0]=2.*l11*l11*p[1][1];
   v[0][1]=v[1][0]=l11*(p[1][2]+l21*p[1][1]);
   v[0][2]=v[2][0]=l11*(p[1][3]+l31*p[1][1]);
   v[1][1]=2.*(l21*p[1][2]+l22*l22*p[2][2]);
   v[1][2]=v[2][1]=l31*p[1][2]+l21*p[1][3]+l22*(p[2][3]+l32*p[2][2]);
   v[2][2]=2.*(l31*p[1][3]+l32*p[2][3]+l33*l33*p[3][3]);
   return v;
 }
 // Direct variation of the signed action in X. The symmetric pairing
 // counts off-diagonal terms twice. k = sum(weight*volume*K), pressure
 // = sum(weight*volume*potential), f = dust + sum(bulk). For b_i fixed,
 // d beta = gamma^{-1}(db - d gamma beta), giving the two beta terms.
 FI void pull(M3 inv,Vec r,M3 k,double pressure,double f,double a[10]){
   Vec kr=mv(k,r),w=mv(inv,kr);
   M3 p=mul(mul(inv,k),inv);
   a[0]=-2.*(a2*f+pressure+dot(r,kr)/a2);
   F3(i)a[i+1]=f*r[i]+w[i]/a2;
   F3(i) F3(j)p[i][j]+=f*r[i]*r[j]-pressure*inv[i][j]
                             -a[i+1]*beta[j]-beta[i]*a[j+1];
   a[4]=2.*l11*(l11*p[0][0]+l21*p[0][1]+l31*p[0][2]);
   a[5]=l11*p[0][1]+l21*p[1][1]+l31*p[1][2];
   a[6]=l11*p[0][2]+l21*p[1][2]+l31*p[2][2];
   a[7]=2.*l22*(l22*p[1][1]+l32*p[1][2]);
   a[8]=l22*p[1][2]+l32*p[2][2];
   a[9]=2.*l33*l33*p[2][2];
 }
 FI void unpull(double a[10]){
   double i1=1./l11,i2=1./l22;
   a[0]*=-.5/a2;
   F3(i)a[i+1]-=a[0]*beta[i];
   a[9]*=.5/(l33*l33);
   a[8]=(a[8]-l32*a[9])*i2;
   a[7]=(.5*a[7]*i2-l32*a[8])*i2;
   a[6]=(a[6]-l21*a[8]-l31*a[9])*i1;
   a[5]=(a[5]-l21*a[7]-l31*a[8])*i1;
   a[4]=(.5*a[4]*i1-l21*a[5]-l31*a[6])*i1;
   F3(i) _Pragma("unroll") for(int j=i;j<3;j++)a[sym(i+1,j+1)]+=a[0]*beta[i]*beta[j];
 }
};
#endif
// All distances below are in original label-cell units. A gravity hat at
// node i may have different left/right slopes at a coarse/fine transition.
struct RimHat {
 int code;
 double a,b;
 FI void at(const int *codes,int n,int i,double outer){
   code=codes[i];
   a=i>0 && codes[i-1]>=0 ? .5*(code-codes[i-1]) : outer;
   b=i+1<n && codes[i+1]>=0 ? .5*(codes[i+1]-code) : outer;
 }
 // Integral over the segment from A to B, normalized by its length.
 // Integrating affine pieces avoids subtracting nearly equal primitives.
 // dA, dB integrate (1-t)*hat' and t*hat' exactly on each piece.
 FI double shape(double A,double B,double &dA,double &dB) const {
   bool flip=A>B;
   double l=flip?B:A,r=flip?A:B;
   if(r==l){
     double dl=(l> -a && l<=0.)?1./a:((l>0. && l<=b)?-1./b:0.);
     double dr=(l>=-a && l<0.)?1./a:((l>=0. && l<b)?-1./b:0.);
     dA=dB=.25*(dl+dr);
     return fmax(0.,1.+(l<0.?l/a:-l/b));
   }
   double w=0.,d0=0.,d1=0.;
   #pragma unroll
   for(int j=0;j<2;j++){
     double u=fmax(l,j?0.:-a),v=fmin(r,j?b:0.);
     if(v<=u)continue;
     double f=(v-u)/(r-l),t=.5*((u-l)+(v-l))/(r-l),s=j?-1./b:1./a;
     w+=f*(1.+.5*(u+v)*s);
     d0+=s*f*(1.-t);d1+=s*f*t;
   }
   dA=flip?d1:d0;dB=flip?d0:d1;
   return w;
 }
 FI double weight(double A,double B) const {
   double dA,dB;
   return shape(A,B,dA,dB);
 }
};
struct RimCell {
 int first[2],last[2];
 double edge[4],speed[4],change[4][10];
#ifdef ADM_TRANSFER
 AdmMetric metric;
#endif
};
#endif

#ifdef ADM_PACK
// Reuse T between deposits. Each projected cell may read tens of identical
// nodal factorizations, but the nodal data themselves are fixed for a stage.
extern "C" __global__ void pack_adm(const double *U,const double *ref,double *out){
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=PACK_N)return;
 int i=p/Z/PACK_Y+PACK_I,j=(p/Z)%PACK_Y+PACK_J,k=(i*NY+j)*Z+p%Z;
 AdmBase b; b.grid(ref,k/Z);
 AdmMetric node;
 double q[10],qd[10];
 node.node(U,k,b,q,qd);
 if(!node.regular())q[0]=0./0.;
 #pragma unroll
 for(int l=0;l<10;++l){
   out[l*PACK_N+p]=q[l];
   out[(l+10)*PACK_N+p]=qd[l];
 }
}
#ifdef ADM_FILTER
// First pass maps data to packed scratch, second pass returns to data.
// The forward field has PACK_N entries per channel. Densities have GN.
extern "C" __global__ void filter_adm(double *data,double *scratch,const double4 *coeff,
                                    int first,int back,int dual){
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=PACK_N)return;
 int x=p/Z/PACK_Y,y=(p/Z)%PACK_Y;
 int k=dual?((x+PACK_I)*NY+y+PACK_J)*Z+p%Z:p;
 int n=(first+blockIdx.y)*(dual?GN:PACK_N)+k;
 int m=blockIdx.y*PACK_N+p;
 bool alongY=back!=dual;
 int row=alongY?y:x;
 const int packX=NX-2*PACK_I;
 int size=alongY?PACK_Y:packX;
 double4 c=coeff[(alongY?packX:0)+row];
 int d=alongY?Z:PACK_Y*Z;
 const double *v=back?scratch+m:data+n;
 double mid=v[0],t=mid;
 if(row>=2)t+=c.x*(v[-2*d]-mid);
 if(row>=1)t+=c.y*(v[-d]-mid);
 if(row+1<size)t+=c.z*(v[d]-mid);
 if(row+2<size)t+=c.w*(v[2*d]-mid);
 if(back)data[n]=t;
 else scratch[m]=t;
}
extern "C" __global__ void unpull_adm(double *out,double *stored,const double *U,
                                    const double *adm_ref,int init){
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=PACK_N || (init && p%Z))return;
 int i=p/Z/PACK_Y+PACK_I,j=(p/Z)%PACK_Y+PACK_J,k=(i*NY+j)*Z+p%Z;
 double a[10];
 bool active=false;
 #pragma unroll
 for(int l=0;l<10;l++){
   a[l]=out[l*GN+k];
   active|=a[l]!=0.;
 }
 if(active){
   AdmBase ref;
   ref.grid(adm_ref,k/Z);
   AdmMetric node;
   node.node(U,k,ref,nullptr,nullptr);
   node.unpull(a);
 }
 #pragma unroll
 for(int l=0;l<10;l++){
   if(init)stored[l*NX*NY+k/Z]=a[l];
   else out[l*GN+k]=a[l];
 }
}
#endif
#endif

// Reference metric is evaluated at the actual location. Assignment and
// interpolation of the perturbation use mutually adjoint C1 stencils.
FI bool sample(const double* __restrict__ U, double x,double y,double D,
 int center[3],Vec f,int mx,int my,double G[4][4],double P[4][4][4]
#ifdef RIM_TRANSFER
 ,RimCell &cell
#endif
#ifdef ADM_TRANSFER
 ,const double* __restrict__ adm_ref
#endif
 ){
 double R[2][4][4]={};
 reference(x,y,D,G,R);
#ifdef ADM_TRANSFER
 double delta[10]={};
 AdmBase local;
 local.set(G[1][1],G[1][2],G[2][2],G[3][3]);
 local.tangent(R[0],P[1]);
 local.tangent(R[1],P[2]);
#else
 F4(i) F4(j){P[1][i][j]=R[0][i][j];P[2][i][j]=R[1][i][j];}
#endif
#ifdef RIM_TRANSFER
 double zw[4],zd[4];
 F4(i){double t=f[2]+(1-i);zw[i]=azimuth(t);zd[i]=azimuth_d(t)/DZ;}
 #pragma unroll 1
 for(int ix=cell.first[0];ix<=cell.last[0];ix++){
   RimHat hx; hx.at(rim_code_X,NX,ix,RIM_OUT_X);
   double dx=center[0]-.5*hx.code,lx,rx;
   double wx=hx.shape(dx+cell.edge[0],dx+cell.edge[1],lx,rx);
   #pragma unroll 1
   for(int iy=cell.first[1];iy<=cell.last[1];iy++){
     RimHat hy; hy.at(rim_code_Y,NY,iy,RIM_OUT_Y);
     double dy=center[1]-.5*hy.code,ly,ry;
     double wy=hy.shape(dy+cell.edge[2],dy+cell.edge[3],ly,ry);
#if defined(ADM_TRANSFER) && !defined(ADM_PACK)
     AdmBase ref;
     ref.grid(adm_ref,ix*NY+iy);
#endif
     #pragma unroll 1
     for(int iz=0;iz<4;iz++){
       int grid=(ix*NY+iy)*Z+wrap(center[2]+iz-1);
       double w=wx*wy*zw[iz],wz=wx*wy*zd[iz];
       double shapes[4]={lx*wy*zw[iz]/DX,rx*wy*zw[iz]/DX,ly*wx*zw[iz]/DY,ry*wx*zw[iz]/DY};
#ifdef ADM_PACK
       int packed=((ix-PACK_I)*PACK_Y+iy-PACK_J)*Z+grid%Z;
       double q[10],qd[10];
       #pragma unroll
       for(int l=0;l<10;l++){
         q[l]=U[l*PACK_N+packed];
         qd[l]=U[(10+l)*PACK_N+packed];
       }
       if(!isfinite(q[0]))return false;
#elif defined(ADM_TRANSFER)
       AdmMetric node;
       double q[10],qd[10];
       node.node(U,grid,ref,q,qd);
       if(!node.regular())return false;
#endif
       F4(b) _Pragma("unroll") for(int c=b;c<4;c++){
#ifdef ADM_TRANSFER
         int l=sym(b,c);
         double v=q[l];
         delta[l]+=w*v;
         P[0][b][c]+=w*qd[l];
#else
         int l=sym(b,c),n=l*GN+grid;
         double v=U[n];
         G[b][c]+=w*v;
         P[0][b][c]+=w*U[n+10*GN];
#endif
         P[3][b][c]+=wz*v;
         F4(k)cell.change[k][l]+=shapes[k]*v;
       }
     }
   }
 }
 // P[axis] uses rigid translation of this footprint. Relative endpoint
 // speeds supply the remainder of dG/dtau. The same splitting is used
 // below in the discrete variation with respect to each neighbor.
 F4(b) _Pragma("unroll") for(int c=b;c<4;c++){
   F4(k){
     double u=cell.change[k][sym(b,c)];
     P[1+k/2][b][c]+=u;
     P[0][b][c]+=cell.speed[k]*u;
   }
 }
#ifdef ADM_TRANSFER
 // All derivatives and endpoint variations stay in X coordinates.
 // Their dual will be the direct action variation AdmMetric::pull.
 cell.metric.reconstruct(local,delta,G);
 if(!cell.metric.regular())return false;
#endif
#else
 double dx[2]={DX,DY},W[3][4],dW[3][4];
 for(int a=0;a<2;a++) F3(i){double t=f[a]+(1-i); int s=a?side(my,MY):side(mx,MX);
   W[a][i]=integrate(t,s);dW[a][i]=variation(t,s)/dx[a];}
 F4(i){double t=f[2]+(1-i);W[2][i]=azimuth(t);dW[2][i]=azimuth_d(t)/DZ;}
 #pragma unroll 1
 for(int a=0;a<36;a++){
   int i=a/12,j=(a%12)/4,k=a%4;
   int grid=((center[0]+i-1)*NY+center[1]+j-1)*Z+wrap(center[2]+k-1);
   double w=W[0][i]*W[1][j]*W[2][k];
   double wx=dW[0][i]*W[1][j]*W[2][k];
   double wy=W[0][i]*dW[1][j]*W[2][k];
   double wz=W[0][i]*W[1][j]*dW[2][k];
   F4(b) _Pragma("unroll") for(int c=b;c<4;c++){
      int n=sym(b,c)*GN+grid;
      double v=U[n];
      G[b][c]+=w*v;
      P[0][b][c]+=w*U[n+10*GN];
      P[1][b][c]+=wx*v; P[2][b][c]+=wy*v; P[3][b][c]+=wz*v;
   }
 }
#endif
 F4(b) _Pragma("unroll") for(int c=0;c<b;c++){
    G[b][c]=G[c][b];F4(a) P[a][b][c]=P[a][c][b];
 }
 return true;
}

// Sorted bins make the reduction order independent of CUDA scheduling,
// including when multiple material nodes move into the same bin.
FI void insert(int* head,int* next,int key,int n){
 int* cur=head+key;
 int p=atomicAdd(cur,0);
 while(true){
   if(p<0||p>n){
      next[n]=p;
      __threadfence();
      int old=atomicCAS(cur,p,n);
      if(old==p) return;
      p=old;
   }else{
      cur=next+p;
      p=atomicAdd(cur,0);
   }
 }
}
#define MAT(i,n) m[(i)*PN+(n)]
#define WBUF(i,n) buf[(i)*PN+(n)]
#define REF(i) coef[(i)*MX*MY+idx]
// Forward/backward edge triples shared by the action and its Legendre map.
// At free faces only the inward edge exists. Labels are fixed during RK
// stages and the synchronized correction, including on rezoned grids.
FI bool label_quad(int n,int x,int y,int z,int idx,int quad,const double* coef,
 const double* m,const double* scale,int* plus,double* h,double& weight,
 M3& C,M3& Qdot,double& jac){
 F3(j)plus[j]=(quad>>j)&1;
 if((x==0&&!plus[0])||(x==MX-1&&plus[0])||
    (y==0&&!plus[1])||(y==MY-1&&plus[1]))return false;
 int nb[3]={n+(2*plus[0]-1)*MY*Z,n+(2*plus[1]-1)*Z,n-z+wrap(z+2*plus[2]-1)};
#ifdef ALE_LABELS
 h[0]=plus[0]?REF(11):REF(9);
 h[1]=plus[1]?REF(12):REF(10);
 h[2]=DZ;
 weight=h[0]*h[1]*REF(13);
#else
 h[0]=DX;h[1]=DY;h[2]=DZ;
 weight=1.;
#endif
 M3 Q;
 F3(i) F3(j){
   double fac=(2.*plus[j]-1.)/h[j];
   Q[i][j]=((i==j?1.:0.)+fac*(MAT(i,nb[j])-MAT(i,n)))/scale[j];
   Qdot[i][j]=fac*(MAT(3+i,nb[j])-MAT(3+i,n))/scale[j];
 }
 jac=inv3(Q,C);
 return true;
}

#if defined(ADM_CLOCK) && defined(CAUSAL_LAW)
// Legendre map of the same discrete signed action used below. Work per
// unsigned reference volume: the phase sign and that volume never change
// during projection. With v=(V+beta)/alpha, G=1/sqrt(1-v^T gamma v),
// p=[6w G gamma + A gamma / sqrt(det gamma) + sqrt(det gamma) K] v.
// A,K depend only on the fixed particle positions and label quadrature.
FI void transport_p(int n,int x,int y,int z,int idx,int sign,
 const double* m,const double* coef,const double* buf,M3 g,double det,
 Vec beta,double a2,double* out){
 double w=REF(5),dust=6.*w,bulk=0.;
 double scale[3]={1.,REF(0),REF(1)};
 int count=(x>0&&x<MX-1?2:1)*(y>0&&y<MY-1?2:1)*2;
 M3 K={};
 #pragma unroll 1
 for(int quad=0;quad<8;quad++){
   int plus[3];double h[3],weight,jac;
   M3 C,unused;
   if(!label_quad(n,x,y,z,idx,quad,coef,m,scale,plus,h,weight,C,unused,jac))continue;
   weight/=count;
   bulk+=weight*3.*w/jac;
   F3(i) F3(j) F3(k) K[i][j]+=weight*jac*C[k][i]*(3.*w+sign*REF(2+k))*C[k][j];
 }
 M3 old,inv;
 Vec b;
 F3(i){
   b[i]=WBUF(57+i,n)/sqrt(WBUF(56,n));
   _Pragma("unroll") for(int j=i;j<3;j++)old[i][j]=old[j][i]=WBUF(56+sym(i+1,j+1),n);
 }
 double r0,r=sqrt(det);
 if(!cholesky3(old,&inv,&r0)){out[3*PN+n]=1./0.;return;}
 Vec v0=mv(inv,b),p=mv(K,v0);
 double G0=sqrt(WBUF(56,n)/WBUF(42,n));
 F3(i)p[i]=r0*p[i]+(dust*G0+bulk/r0)*b[i];
 // The only unknown is G. H(G)=1/G^2+|v(G)|_g^2 is strictly decreasing.
 // Solve 1/sqrt(H)=1. This negative power mean of positive affine
 // functions is concave. Newton from 1 approaches the root from below.
 // A fixed number of GPU sweeps, no search or RK retry.
 double G=1.;
 Vec v;
 #pragma unroll 1
 for(int it=0;it<8;it++){
   M3 D;
   F3(i) F3(j) D[i][j]=(dust*G+bulk/r)*g[i][j]+r*K[i][j];
   if(!cholesky3(D,&inv)){out[3*PN+n]=1./0.;return;}
   v=mv(inv,p);
   if(it==7)break;
   Vec gv=mv(g,v);
   double h=1./(G*G)+dot(gv,v);
   double slope=1./(G*G*G)+dust*dot(gv,mv(inv,gv));
   G+=h*(sqrt(h)-1.)/slope;
 }
 // Spatial proper velocity is unconstrained. The conversion to V is
 // timelike by construction, including before the defect check.
 Vec u;
 F3(i)u[i]=G*v[i];
 double gamma=sqrt(1.+dot(u,mv(g,u)));
 F3(i){
   double V=sqrt(a2)*u[i]/gamma-beta[i];
   out[i*PN+n]=V;
   v[i]=(V+beta[i])/sqrt(a2);
 }
 // Verify actual stored velocity, not just the scalar root.
 Vec gv=mv(g,v),diff=mv(K,v);
 double speed2=dot(gv,v),margin=1.-speed2;
 F3(i)diff[i]=r*diff[i]+(dust/sqrt(margin)+bulk/r)*gv[i]-p[i];
 double defect=sqrt(dot(diff,diff)/(dust*dust+dot(p,p)));
 out[3*PN+n]=(margin>0. && isfinite(defect))?defect:1./0.;
 out[4*PN+n]=margin;
 // Subtract squared normal speeds directly. Two nearly unit margins
 // can round to the same number while these small speeds still differ.
 out[5*PN+n]=fabs(speed2-dot(b,v0));
}
#endif

template<bool transport>
FI void material_site(const double* __restrict__ U,const double* __restrict__ m,
 double* __restrict__ buf, int* heads,int* next,const double* coef,int* fail,double D
#ifdef CAUSAL_MONITOR
 ,double* __restrict__ faces,double dt,int report
#endif
#ifdef ADM_TRANSFER
 ,const double * __restrict__ adm_ref
#endif
 ,double *proposal
 ){
 int n=blockDim.x*blockIdx.x+threadIdx.x;
 if(n>=PN)return;
 const int sign=n<MN?1:-1,z=n%Z,y=n/Z%MY,x=(n/Z/MY)%MX, idx=x*MY+y;
#ifdef RIM_TRANSFER
 int base[3]={x+RIM_GX,y+RIM_GY,z};
#else
 int base[3]={x+OX,y+OY,z};
#endif
 const double dx[3]={DX,DY,DZ};
#ifdef ALE_LABELS
 const double label_offset[3]={REF(7),REF(8),0.};
#endif
 Vec f,V;
 F3(i){
#ifdef ALE_LABELS
   double shift=(MAT(i,n)+label_offset[i])/dx[i];
#else
   double shift=MAT(i,n)/dx[i];
#endif
   if(!isfinite(shift)||fabs(shift)>1.e8){atomicCAS(fail,0,2);return;}
   int step=(int)floor(shift+(i==2?0.:.5));
   base[i]+=step;
   f[i]=shift-step;
   WBUF(43+i,n)=f[i];
   V[i]=MAT(i+3,n);
 }
 base[2]=(base[2]%Z+Z)%Z;
#ifdef RIM_TRANSFER
 if(base[0]<1||base[0]>=RIM_NX-1||base[1]<1||base[1]>=RIM_NY-1){
   atomicCAS(fail,0,3); return;
 }
#else
#ifdef UX
 if(base[0]<=OX-UX||base[0]>=OX+MX-1+UX||base[1]<=OY-UY||base[1]>=OY+MY-1+UY){
   atomicCAS(fail,0,3); return;
 }
#endif
 if(base[0]<1||base[0]>=NX-1||base[1]<1||base[1]>=NY-1){
   atomicCAS(fail,0,3); return;
 }
#endif
#ifdef RIM_TRANSFER
 RimCell cell={};
 // Each projected endpoint is the midpoint shared by two actual
 // neighboring worldlines. At a free face the material point is the end.
 #pragma unroll
 for(int axis=0;axis<2;axis++){
   int coord=axis?y:x, size=axis?MY:MX, stride=axis?Z:MY*Z;
   const int *bins=axis?rim_bin_Y:rim_bin_X;
   for(int plus=0;plus<2;plus++){
     int k=2*axis+plus;
     cell.edge[k]=f[axis];
     if(plus?coord<size-1:coord>0){
       int nb=n+(2*plus-1)*stride;
#ifdef ALE_LABELS
       double h=REF(9+k/2+2*plus);
#else
       double h=dx[axis];
#endif
       cell.edge[k]+=.5*((2*plus-1)*h+MAT(axis,nb)-MAT(axis,n))/dx[axis];
       cell.speed[k]=.5*(MAT(3+axis,nb)-V[axis]);
     }
     WBUF(51+k,n)=cell.edge[k];
   }
   double a=cell.edge[2*axis],b=cell.edge[2*axis+1];
   int center=base[axis],size_g=axis?RIM_NY:RIM_NX;
   if(!(a>=-center && b>=-center && a<=size_g-1-center && b<=size_g-1-center)){
     atomicCAS(fail,0,3); return;
   }
   int lo=(int)floor(fmin(a,b)),hi=(int)ceil(fmax(a,b));
   cell.first[axis]=bins[center+lo];
   cell.last[axis]=bins[center+hi];
   // A projected interval can collapse under rotation. At a coarse knot
   // include both adjacent hats for the symmetric derivative of a point.
   if(lo==hi){
     if(center+lo==0||center+hi==size_g-1){atomicCAS(fail,0,3);return;}
     --cell.first[axis]; ++cell.last[axis];
   }
   // Enlarge the receiver search only when a footprint reaches beyond
   // the normal three bins. Extra counters are reset with heads each stage.
   if(lo< -1)atomicMax(heads+GN+2*axis,-lo);
   if(hi>  1)atomicMax(heads+GN+2*axis+1,hi);
 }
#ifdef LOCAL_SEARCH
 if(!transport)next[PN+n]=base[0]*NY+base[1];
#endif
#endif
 double G[4][4]={},P[4][4][4]={};
#ifdef ALE_LABELS
 double sx=(x-(MX-1)*.5)*DX+label_offset[0]+MAT(0,n);
 double sy=(y-(MY-1)*.5)*DY+label_offset[1]+MAT(1,n);
#else
 double sx=(x-(MX-1)*.5)*DX+MAT(0,n);
 double sy=(y-(MY-1)*.5)*DY+MAT(1,n);
#endif
 if(!sample(U,sx,sy,D,base,f,x,y,G,P
#ifdef RIM_TRANSFER
          ,cell
#endif
#ifdef ADM_TRANSFER
          ,adm_ref
#endif
          )){atomicCAS(fail,0,4);return;}
 // ADM transfer already supplies the Cholesky factor and positive lapse.
 M3 spatial,isp;
 Vec shift;
 F3(i){
   shift[i]=G[0][i+1];
   F3(j) spatial[i][j]=G[i+1][j+1];
 }
#ifdef ADM_TRANSFER
 AdmMetric &adm=cell.metric;
 M3 Uinv=inverse_lt(adm.l11,adm.l21,adm.l31,adm.l22,adm.l32,adm.l33);
 isp=gram3(Uinv);
 double root_det=adm.l11*adm.l22*adm.l33,det=root_det*root_det;
 Vec beta=cell.metric.beta;
 double a2=cell.metric.a2;
 if(!(det>0. && isfinite(det) && cholesky3(spatial))){atomicCAS(fail,0,4);return;}
#else
 double det=inv3(spatial,isp);
 Vec beta=mv(isp,shift);
 double a2=dot(beta,shift)-G[0][0];
 if(!spd(spatial,det)||!(a2>0.)){atomicCAS(fail,0,4);return;}
#endif
#if defined(ADM_CLOCK) && defined(CAUSAL_LAW)
 if(transport){
   transport_p(n,x,y,z,idx,sign,m,coef,buf,spatial,det,beta,a2,proposal);
   return;
 }
#endif
 double root=sqrt(a2*det);
 Vec d,dd;
 double cov[4]={},dcov[4]={},s=0.,sd=0.,logVol=0.;
#ifdef ADM_TRANSFER
 Vec r,v,spatial_cov;
 F3(i)r[i]=V[i]+beta[i];
 s=adm.flow(r,v,spatial_cov);
 if(!(s>0. && isfinite(s))){atomicCAS(fail,0,5);return;}
 M3 frame=adm.spatial_frame(Uinv,v,s),H=gram3(frame);
 double Xdot[4][4]={};
 F4(i) _Pragma("unroll") for(int j=i;j<4;++j){
   Xdot[i][j]=P[0][i][j];
   F3(k) Xdot[i][j]+=V[k]*P[k+1][i][j];
 }
 F4(i)logVol+=Xdot[i][i];
 M3 gd=adm.spatial_tangent(Xdot);
 Vec gdv=mv(gd,V),gdr=mv(gd,r),db;
 sd=2.*a2*Xdot[0][0];
 F3(i){
   cov[i+1]=spatial_cov[i];
   dcov[i+1]=Xdot[0][i+1]+gdv[i];
   db[i]=dcov[i+1]-gdr[i];
   sd-=r[i]*(dcov[i+1]+db[i]);
 }
 Vec dbeta=mv(isp,db);
 F3(i){
   d[i]=r[i]/a2;
   dd[i]=(dbeta[i]-2.*r[i]*Xdot[0][0])/a2;
 }
#else
 double gi[4][4],gdot[4][4],giDot[4][4]={};
 gi[0][0]=-1./a2;
 F3(i){
   gi[0][i+1]=gi[i+1][0]=beta[i]/a2;
   F3(j) gi[i+1][j+1]=isp[i][j]-beta[i]*beta[j]/a2;
 }
 double four[4]={1.,V[0],V[1],V[2]};
 F4(i) F4(j){
   double v=0.;
   F4(k) v+=four[k]*P[k][i][j];
   gdot[i][j]=v;
   logVol+=.5*gi[i][j]*v;
   cov[i]+=G[i][j]*four[j];
   dcov[i]+=v*four[j];
   s-=G[i][j]*four[i]*four[j];sd-=v*four[i]*four[j];
 }
 if(!(s>0.)){atomicCAS(fail,0,5);return;}
 F4(i) F4(j) F4(a) F4(b) giDot[i][j]-=gi[i][a]*gdot[a][b]*gi[b][j];
 M3 H,Hd;
 F3(i){
   d[i]=gi[i+1][0]-V[i]*gi[0][0];
   dd[i]=giDot[i+1][0]-V[i]*giDot[0][0];
   F3(j){
     H[i][j]=gi[i+1][j+1]-V[i]*gi[0][j+1]-V[j]*d[i];
     Hd[i][j]=giDot[i+1][j+1]-V[i]*giDot[0][j+1]-V[j]*dd[i];
   }
 }
#endif
#ifdef ADM_CLOCK
 // sd excludes acceleration. After forces(), ds/dtau=sd-2 cov_i a^i.
 WBUF(55,n)=sd;WBUF(56,n)=a2;
 F3(i){
   WBUF(57+i,n)=cov[i+1];
   _Pragma("unroll") for(int j=i;j<3;j++)WBUF(56+sym(i+1,j+1),n)=spatial[i][j];
 }
#endif
 double scale[3]={1.,REF(0),REF(1)},rho[3]={sign*REF(2),sign*REF(3),sign*REF(4)};
 double w=REF(5),vol=REF(6),mu=3.*w;
#ifdef CAUSAL_LAW
 // Exact pullback: -6w sqrt(s) - mu*s/(2*volume)
 //                 - volume*tr(diag(rho+mu) B)/2.
 double dust=6.*w/sqrt(s);
 F3(i) rho[i]+=mu;
 if(!(rho[0]>0. && rho[1]>0. && rho[2]>0. && w>0.)){atomicCAS(fail,0,13);return;}
#ifdef CAUSAL_MONITOR
 double minv=1.,maxv=0.,maxnu=0.;
#ifdef CHARACTERISTIC_CFL
 double maxsoundnu=0.;
 int lightquad=0,soundquad=0;
#endif
#endif
#else
 double dust=12.*w/sqrt(s);
#endif
 M3 mass;
 Vec pt;
#ifdef ADM_TRANSFER
 M3 sumK={};
 double pressure=0.,sumDustBulk=dust;
#else
 double stress[4][4];
 F4(i) F4(j) stress[i][j]=dust*cov[i]*cov[j];
#endif
 F3(i){
    pt[i]=dust*(dcov[i+1]-.5*cov[i+1]*sd/s);
    F3(j) mass[i][j]=dust*(G[i+1][j+1]+cov[i+1]*cov[j+1]/s);
 }
 double flux[2][3][3]={};
 double dev=0.,jmin=1.e100;
 int count=(x>0&&x<MX-1?2:1)*(y>0&&y<MY-1?2:1)*2;
 #pragma unroll 1
 for(int quad=0;quad<8;quad++){
   int plus[3];double h[3],quad_weight,jac;
   M3 Qdot,C;
   if(!label_quad(n,x,y,z,idx,quad,coef,m,scale,plus,h,quad_weight,C,Qdot,jac))continue;
   if(!(jac>0.)){atomicCAS(fail,0,6);return;}
   jmin=fmin(jmin,jac*scale[1]*scale[2]);
   double factor=jac*root/count;
#ifdef ALE_LABELS
   factor*=quad_weight;
#endif
   M3 ct=tr(C),N=mul(C,Qdot);
#ifdef ADM_TRANSFER
   M3 B=gram3(mul(C,frame));
#else
   M3 B=mul(mul(C,H),ct);
#endif
#ifndef CAUSAL_LAW
   M3 Bdot=add(add(mul(mul(C,Hd),ct),mul(N,B),-1.),mul(B,tr(N)),-1.);
#endif
   double potential=0.,norm2=0.,logJ=logVol;
#ifndef CAUSAL_LAW
   M3 M,Mdot;
#endif
   F3(i){
     logJ+=N[i][i];
     potential+=.5*rho[i]*B[i][i];
     F3(j){
       double strain=B[i][j]-(i==j?1.:0.);
       norm2+=strain*strain;
#ifndef CAUSAL_LAW
       M[i][j]=mu*strain+(i==j?rho[i]:0.);
       Mdot[i][j]=mu*Bdot[i][j];
#endif
     }
   }
   if(!isfinite(norm2)){atomicCAS(fail,0,7);return;}
#ifdef CHECK_SOUND
   // Weyl bounds are already strictly positive for norm <= 0.24.
   if(norm2>.24*.24){
     int status=soundcheck(B,M,w,sqrt(s)/(root*jac));
     if(status){
       if(atomicCAS(fail,0,status)==0){
         fail[1]=n; fail[2]=quad;
         double *record=(double*)(fail+4);
         F3(i) F3(j){
           record[3*i+j]=B[i][j];
           record[9+3*i+j]=M[i][j]/w;
         }
         record[18]=sqrt(s)/(root*jac);
       }
       return;
     }
   }
#endif
   dev=fmax(dev,norm2);
#ifdef CAUSAL_LAW
   double volume=jac*root,J2=s/(volume*volume);
#ifdef ADM_TRANSFER
   // J² = det(B) follows from det(I-vv^T/a²)=s/a². Independently
   // require positive numerical pivots of the actual strain matrix.
   if(!(J2>0. && isfinite(J2) && cholesky3(B))){atomicCAS(fail,0,13);return;}
#else
   if(!(J2>0. && isfinite(J2) && spd(B,detsym(B)))){atomicCAS(fail,0,13);return;}
#endif
#ifdef CAUSAL_MONITOR
   // Upper bound on the coordinate light speed in the moving label mesh.
   // H = gamma^{-1} - (beta+V)(beta+V)^T/alpha^2.
   double adv2=0.,trb=0.;
   F3(i){
     double u=0.;
     F3(j) u+=C[i][j]*(beta[j]+V[j]);
     double ih=1./(scale[i]*h[i]);
     adv2+=u*u*ih*ih; trb+=B[i][i]*ih*ih;
   }
   double nu=dt*(sqrt(adv2)+sqrt(a2*trb+adv2));
   // A synchronized first RHS is linear in the old dt and can still be
   // rescaled. It must report a finite speed even when dt will shrink.
   const bool measure_cfl=(report&2)!=0;
   if(!(nu>0. && isfinite(nu) && (measure_cfl || nu<=.65))){
     if(atomicCAS(fail,0,14)==0){
       fail[1]=n;fail[2]=quad;((double*)(fail+4))[0]=nu;
     }
     return;
   }
#ifdef CHARACTERISTIC_CFL
   // All rest-frame characteristic sheets lie inside the isotropic cone
   // with c^2=(y+3J^2)/(y+3J^2+6J). Bound the largest eigenvalue y of
   // B diag(rho/w) by both trace (positive spectrum) and max row sum.
   // Work in units of w to retain the weak corner quadrature.
   double trY=0.,rowY=0.;
   F3(i){
     trY+=B[i][i]*rho[i];
     double row=0.;
     F3(j) row+=fabs(B[i][j])*rho[j];
     rowY=fmax(rowY,row);
   }
   // In comoving coordinates u^a=(1/sqrt(s),0), so the acoustic
   // inverse metric changes only its time-time entry. This is not
   // a multiplication of the coordinate light speed by a rest speed.
   const double top=fmin(trY,rowY)+3.*w*J2;
   const double invmu=top/(top+(6.*w*sqrt(J2))*(a2/s));
   const double soundnu=dt*(invmu*sqrt(adv2)+sqrt(invmu*(a2*trb+invmu*adv2)));
   if(!(invmu>0. && invmu<=1. && soundnu>0. && isfinite(soundnu))){
     atomicCAS(fail,0,13);return;
   }
   if(nu>maxnu) lightquad=quad;
   if(soundnu>maxsoundnu){maxsoundnu=soundnu;soundquad=quad;}
#endif
   maxnu=fmax(maxnu,nu);
   if(report&1){
     M3 Y;
     F3(i) F3(j) Y[i][j]=B[i][j]*sqrt(rho[i]*rho[j])/w;
     double lo=mineig(Y);
     F3(i) F3(j) Y[i][j]=-Y[i][j];
     double hi=-mineig(Y),m3=3.*J2,d6=6.*sqrt(J2);
     minv=fmin(minv,lo/(lo+m3+d6));
     maxv=fmax(maxv,(hi+m3)/(hi+m3+d6));
   }
   bool xf=(x==0||x==MX-1),yf=(y==0||y==MY-1);
   if(xf||yf){
     // Store the actual one-sided strain for traction and exact directional
     // checks. A failed sufficient bound requests a host check, never a veto.
     int border=xf?y+(x?MY:0):2*MY+x+(y?MX:0);
     int slot=xf?(yf?quad>>2:quad>>1):((quad&1)+2*(quad>>2));
     int addr=(((n/MN*2*(MX+MY)+border)*Z+z)*4+slot)*6;
     int l=0;
     F3(i) for(int j=i;j<3;j++)faces[addr+l++]=B[i][j];
     if(!(xf&&yf)){
       int a=xf?0:1,b=1-a;
       double l00=B[b][b]-B[a][b]*B[a][b]/B[a][a];
       double l11=B[2][2]-B[a][2]*B[a][2]/B[a][a];
       double l01=B[b][2]-B[a][b]*B[a][2]/B[a][a];
       double ratio=mu*(l00*l11-l01*l01)/rho[a];
       double k=0.4142135623730951;
       double v=k*ratio/(1.+ratio)*(rho[b]*l00+rho[2]*l11);
       double d0=rho[b]*l00-v,d1=rho[2]*l11-v;
       if(!(ratio>0. && k*ratio<1. && d0>0. && d0*d1>rho[b]*rho[2]*l01*l01))
         atomicExch(fail+42,1);
     }
   }
#endif
   // Pressure-like scalar enters the covariant stress and reference flux.
   // The J^2 term also contributes mu*V_i V_j / volume to the stress.
   potential-=.5*mu*J2;
   double bulk=mu/(volume*count);
#ifdef ALE_LABELS
   bulk*=quad_weight;
#endif
   M3 K={};
   F3(i) F3(j) F3(k) K[i][j]+=C[k][i]*rho[k]*C[k][j];
   M3 L=mul(Qdot,C);
   Vec kv=mv(K,d),kd=mv(K,dd),a1=mv(tr(L),kv),a2v=mv(K,mv(L,d));
   M3 KH=mul(K,H);
   F3(i){
     pt[i]+=factor*(logJ*kv[i]-a1[i]-a2v[i]+kd[i])
             +bulk*(dcov[i+1]-logJ*cov[i+1]);
     KH[i][i]-=potential;
     F3(j) mass[i][j]+=bulk*G[i+1][j+1]+factor*(1./a2)*K[i][j];
   }
#ifdef ADM_TRANSFER
   sumDustBulk+=bulk;
   pressure+=factor*potential;
   F3(i) F3(j)sumK[i][j]+=factor*K[i][j];
#else
   F4(i) F4(j) stress[i][j]+=bulk*cov[i]*cov[j];
#endif
#else
   potential+=.25*mu*norm2;
   M3 K=mul(mul(ct,M),C);
   M3 Kdot=mul(mul(ct,add(add(Mdot,mul(tr(N),M),-1.),mul(M,N),-1.)),C);
   Vec kv=mv(K,d),kd=mv(K,dd),dk=mv(Kdot,d);
   M3 metric=mul(ct,C);
   Vec md=mv(metric,d);
   double dmd=dot(d,md);
   M3 KH=mul(K,H);
   F3(i){
     pt[i]+=factor*(logJ*kv[i]+dk[i]+kd[i]);
     KH[i][i]-=potential;
     F3(j) mass[i][j]+=factor*(-gi[0][0]*K[i][j]-mu*(dmd*metric[i][j]+md[i]*md[j]));
   }
#endif
   M3 F=mul(KH,ct);
   F3(i) F3(j) flux[plus[j]][i][j]+=factor*F[i][j]/scale[j];
#ifndef ADM_TRANSFER
   Vec vK=mv(K,V);
   stress[0][0]+=factor*(dot(V,vK)-potential*G[0][0]);
   F3(i){
     double cross=factor*(-vK[i]-potential*G[0][i+1]);
     stress[0][1+i]+=cross;stress[1+i][0]+=cross;
     F3(j) stress[1+i][1+j]+=factor*(K[i][j]-potential*G[i+1][j+1]);
   }
#endif
 }
 M3 invmass;
#ifdef ADM_TRANSFER
 if(!cholesky3(mass,&invmass)){atomicCAS(fail,0,8);return;}
 double pull[10];
 adm.pull(isp,r,sumK,pressure,sumDustBulk,pull);
#else
 double dm=inv3(mass,invmass);
 if(!spd(mass,dm)){atomicCAS(fail,0,8);return;}
 double up[4][4]={},tmp[4][4]={};
 F4(i) F4(j) F4(k) tmp[i][j]+=gi[i][k]*stress[k][j];
 F4(i) F4(j) F4(k) up[i][j]+=tmp[i][k]*gi[k][j];
#endif
 F3(i){
    double a=-pt[i];
#ifdef ADM_TRANSFER
    F4(j) _Pragma("unroll") for(int k=j;k<4;k++){
      a+=(j==k?.5:1.)*pull[sym(j,k)]*P[i+1][j][k];
    }
#else
    F4(j) F4(k) a+=.5*up[j][k]*P[i+1][j][k];
#endif
    WBUF(18+i,n)=a*vol;
    F3(j){
#ifdef ALE_LABELS
       // Keep the edge transpose in forces() exact. Both ends of any
       // material edge use the same inverse label length.
       if(j<2){
          flux[0][i][j]*=dx[j]/REF(9+j);
          flux[1][i][j]*=dx[j]/REF(11+j);
       }
#endif
       WBUF(3*i+j,n)=flux[0][i][j]*vol;WBUF(9+3*i+j,n)=flux[1][i][j]*vol;
       WBUF(21+3*i+j,n)=invmass[i][j]/vol;
    }
 }
#ifdef RIM_TRANSFER
 // Variation of moving endpoints. The rigid-translation P term already
 // assigns their full force to n. Move half to each existing neighbor
 // with the exact transpose of (Y_neighbor-Y_n)/2 in forces().
 F4(k){
   int i=k/2, plus=k%2,coord=i?y:x,size=i?MY:MX;
   if(plus?coord<size-1:coord>0){
      double work=0.;
#ifdef ADM_TRANSFER
      F4(b) _Pragma("unroll") for(int c=b;c<4;c++){
        int l=sym(b,c);
        work+=(b==c?1.:2.)*pull[l]*cell.change[k][l];
      }
#else
      F4(b) F4(c)work+=up[b][c]*cell.change[k][sym(b<c?b:c,b<c?c:b)];
#endif
      WBUF(9*plus+4*i,n)+=(plus?.25:-.25)*dx[i]*vol*work;
   }
 }
#ifdef ADM_TRANSFER
 #pragma unroll
 for(int l=0;l<10;l++)WBUF(30+l,n)=vol*sign*pull[l];
#else
 F4(i) _Pragma("unroll") for(int j=i;j<4;j++) WBUF(30+sym(i,j),n)=vol*sign*up[i][j];
#endif
#else
 F4(i) _Pragma("unroll") for(int j=i;j<4;j++) WBUF(30+sym(i,j),n)=vol*sign*stress[i][j];
#endif
 WBUF(40,n)=dev;
 WBUF(41,n)=jmin;
 WBUF(42,n)=s;
#ifdef CAUSAL_MONITOR
 WBUF(46,n)=minv;WBUF(47,n)=maxv;WBUF(48,n)=maxnu;
#ifdef CHARACTERISTIC_CFL
 WBUF(49,n)=maxsoundnu;
 WBUF(50,n)=lightquad+8*soundquad;
#endif
#endif
 insert(heads,next,(base[0]*NY+base[1])*Z+base[2],n);
}

#ifdef LOCAL_SEARCH
extern "C" __global__ void local_radius(const double *buf,const int *next,int *heads,const int *fail){
 int n=blockDim.x*blockIdx.x+threadIdx.x;
 if(n>=PN || fail[0])return;
 double edge[4];
 F4(i)edge[i]=WBUF(51+i,n);
 // Record exceptional bin radii only at receivers that can see this
 // footprint. The common 3 x 3 gather and the summation order are exact.
 if(fmin(edge[0],edge[1])< -1.||fmax(edge[0],edge[1])>1.||
    fmin(edge[2],edge[3])< -1.||fmax(edge[2],edge[3])>1.){
   int idx=next[PN+n],base[2]={idx/NY,idx%NY};
   int x0=rim_bin_X[base[0]+(int)floor(fmin(edge[0],edge[1]))];
   int x1=rim_bin_X[base[0]+(int)ceil(fmax(edge[0],edge[1]))];
   int y0=rim_bin_Y[base[1]+(int)floor(fmin(edge[2],edge[3]))];
   int y1=rim_bin_Y[base[1]+(int)ceil(fmax(edge[2],edge[3]))];
   for(int i=x0;i<=x1;++i){
     int xcode=rim_code_X[i];
     for(int j=y0;j<=y1;++j){
       int ycode=rim_code_Y[j];
       int *b=heads+GN+4+4*(i*NY+j);
       int L=(xcode+1)/2-base[0],R=base[0]-xcode/2;
       int B=(ycode+1)/2-base[1],T=base[1]-ycode/2;
       if(L>1)atomicMax(b,L);
       if(R>1)atomicMax(b+1,R);
       if(B>1)atomicMax(b+2,B);
       if(T>1)atomicMax(b+3,T);
     }
   }
 }
}
#endif

extern "C" __global__ void solids(const double* U,const double* m,double* buf,
 int* heads,int* next,const double* coef,int* fail,double D
#ifdef CAUSAL_MONITOR
 ,double* faces,double dt,int report
#endif
#ifdef ADM_TRANSFER
 ,const double *adm_ref
#endif
 ){
 material_site<false>(U,m,buf,heads,next,coef,fail,D
#ifdef CAUSAL_MONITOR
 ,faces,dt,report
#endif
#ifdef ADM_TRANSFER
 ,adm_ref
#endif
 ,nullptr);
}

#if defined(ADM_CLOCK) && defined(CAUSAL_LAW)
extern "C" __global__ void retarget(const double* U,const double* m,double* buf,
 int* heads,const double* coef,int* fail,double D,const double* adm_ref,double* proposal){
 material_site<true>(U,m,buf,heads,nullptr,coef,fail,D,nullptr,0.,0,adm_ref,proposal);
}
#endif

// Negative transpose of one-sided edge differencing. A missing edge on
// a face contributes no flux. Each phase has its own weak free surface.
extern "C" __global__ void forces(const double* __restrict__ m,const double* __restrict__ buf,
  double* __restrict__ acc,double* __restrict__ rest,double dt,double coeff,int init){
 int n=blockIdx.x*blockDim.x+threadIdx.x;
 if(n>=PN) return;
 int y=n/Z%MY,x=(n/Z/MY)%MX,z=n%Z;
 int left[3]={x?n-MY*Z:-1,y?n-Z:-1,n-z+wrap(z-1)};
 int right[3]={x==MX-1?-1:n+MY*Z,y==MY-1?-1:n+Z,n-z+wrap(z+1)};
 double dx[3]={DX,DY,DZ};
 Vec f;
 F3(i){
   double a=WBUF(18+i,n);
   F3(j){
     int k=i*3+j;
     double r=WBUF(k,n)-WBUF(9+k,n);
     if(left[j]>=0) r+=WBUF(9+k,left[j]);
     if(right[j]>=0) r-=WBUF(k,right[j]);
     a+=r/dx[j];
   }
   int idx=i*PN/Z+n/Z;
   if(init){if(z==0)rest[idx]=a;}
   else f[i]=a-rest[idx];
 }
 if(init)return;
 F3(i){
   double a=0.;
   F3(j) a+=WBUF(21+i*3+j,n)*f[j];
   acc[i*PN+n]=coeff*acc[i*PN+n]+dt*MAT(i+3,n);
   acc[(i+3)*PN+n]=coeff*acc[(i+3)*PN+n]+dt*a;
 }
}
extern "C" __global__ void deposit(const double* __restrict__ buf,const int* heads,const int* next,
  double *out,double* stored,int init
#ifdef ADM_TRANSFER
  ,const double* __restrict__ U,const double* __restrict__ adm_ref
#endif
  ){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>=GN)return;
 int x=k/Z/NY,y=k/Z%NY,z=k%Z;
#ifndef ADM_FILTER
 if(init&&z!=0)return;
#endif
 double a[10]={};
#ifdef RIM_TRANSFER
 // Heads index the coarse bins, not the receiving gravity nodes. A
 // midpoint sees two bins, an original node three, before stretching.
 if(rim_code_X[x]>=0 && rim_code_Y[y]>=0){
   RimHat hx,hy;
   hx.at(rim_code_X,NX,x,RIM_OUT_X); hy.at(rim_code_Y,NY,y,RIM_OUT_Y);
#ifdef LOCAL_SEARCH
   const int *b=heads+GN+4+4*(x*NY+y);
   int xl=max(1,b[0]),xr=max(1,b[1]),yl=max(1,b[2]),yr=max(1,b[3]);
#else
   int xl=heads[GN+1]>1?heads[GN+1]:1,xr=heads[GN]>1?heads[GN]:1;
   int yl=heads[GN+3]>1?heads[GN+3]:1,yr=heads[GN+2]>1?heads[GN+2]:1;
#endif
   for(int i=(hx.code+1)/2-xl;i<=hx.code/2+xr;i++){
     if(i<1||i>=RIM_NX-1)continue;
     for(int j=(hy.code+1)/2-yl;j<=hy.code/2+yr;j++){
       if(j<1||j>=RIM_NY-1)continue;
       for(int t=-2;t<=1;t++){
         int q=(i*NY+j)*Z+wrap(z+t);
         for(int n=heads[q];n>=0;n=next[n]){
           double dx=i-.5*hx.code,dy=j-.5*hy.code;
           double w=hx.weight(dx+WBUF(51,n),dx+WBUF(52,n))
                   *hy.weight(dy+WBUF(53,n),dy+WBUF(54,n))*azimuth(t+WBUF(45,n));
           #pragma unroll
           for(int l=0;l<10;l++)a[l]+=w*WBUF(30+l,n);
         }
       }
     }
   }
   // Divide by the actual nodal dual area, in units of DX*DY. Apply
   // identically to the static assembly and to the moving source.
   double scale=4./((hx.a+hx.b)*(hy.a+hy.b));
   #pragma unroll
   for(int l=0;l<10;l++)a[l]*=scale;
#if defined(ADM_TRANSFER) && !defined(ADM_FILTER)
   bool active=false;
   #pragma unroll
   for(int l=0;l<10;l++)active|=a[l]!=0.;
   if(active){
     AdmBase ref;
     ref.grid(adm_ref,x*NY+y);
     AdmMetric node;
     node.node(U,k,ref,nullptr,nullptr);
     node.unpull(a);
   }
#endif
 }
#else
 #pragma unroll 1
 for(int i=-1;i<=1;i++){
   if(x+i<0||x+i>=NX)continue;
   for(int j=-1;j<=1;j++){
     if(y+j<0||y+j>=NY)continue;
     for(int t=-2;t<=1;t++){
       int q=((x+i)*NY+y+j)*Z+wrap(z+t);
       for(int n=heads[q];n>=0;n=next[n]){
         double b=integrate(i+WBUF(43,n),side(n/Z/MY%MX,MX))
                 *integrate(j+WBUF(44,n),side(n/Z%MY,MY))*azimuth(t+WBUF(45,n));
         #pragma unroll
         for(int l=0;l<10;l++) a[l]+=b*WBUF(30+l,n);
       }
     }
   }
 }
#endif
 #pragma unroll
 for(int l=0;l<10;l++){
#ifdef ADM_FILTER
   out[l*GN+k]=a[l];  // ADM densities, including the static assembly
#else
   if(init) stored[l*NX*NY+k/Z]=a[l];
   else out[l*GN+k]=a[l];
#endif
 }
}
extern "C" __global__ void advance(double *u,const double *acc,int n,double c,int* fail){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>=n)return;
 double v=u[k]+c*acc[k];
 if(!isfinite(v))atomicCAS(fail,0,9);
 u[k]=v;
}
