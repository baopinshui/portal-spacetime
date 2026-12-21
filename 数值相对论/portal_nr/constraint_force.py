"""Continuous fixed-metric Einstein constraint feedback on the inner collar.

Let H=R0-beta^i Ri, S_i=alpha Ri, R_mu=G^0_mu-T^0_mu with the usual
discrete background subtraction. Minimize 1/2 sum V (H^2+G^ij S_i S_j),
G=gamma^-1, at fixed metric, labels, positions and material velocities.
The control acts on *accelerations only*. It is neither a state replacement
nor a change in the material equations. The instantaneous derivative of
this objective due to the velocity gradient alone is -grad^T P grad
(nonpositive). The optional trace-free Hessian response is a separate
restoring term. Neither that term nor the coupled evolution is covered
by this descent argument or by the velocity-gradient bound below.

For gamma=L L^T the six independent variations of d_tau gamma are measured
in the Frobenius norm in the orthonormal frame L^-1. Their metric adjoint
therefore maps the symmetric gradient J to gamma J gamma. If A is the
velocity-to-constraint Jacobian on the seven affected rows, let B be A
in the local orthonormal frames, weighted by sqrt(Vq) and by 2 alpha/sqrt(Vp)
on the input. The trace t=||B||_F^2 has units of inverse length squared.
For d=sum G^ii/(h_i- h_i+), sqrt(d*t)/max(d,t) <= 1, so

  ||L^-1 a L^-T||_F <= 2 gain window alpha^2 ||(H,S)||_V,neighbors / sqrt(Vp).

Here a is the spatial acceleration correction, not the measurement of H.
There is no additional inverse small spatial eigenvalue in this bound.

measure(s) requires the covariant stress at the same RK stage as the metric
on the supported region. Hold the acceleration only until the next stage.
apply(s,dt) adds dt times that acceleration to each low-storage RK residual
and recomputes its gauge completion at the actual stage metric.
"""
import math
import numpy as np
if __package__:
    from . import geometry, constraints
    from .solver import cp
else:
    import geometry, constraints
    from solver import cp

_BLOCK=128
_TABLE=10+2*10+3*10+2+2*4+3+1


def _bounds(q):
    """One compact residual halo outside a C2 control taper; no physical boundary data."""
    bands=None
    if getattr(q,'graded',False) and q.info.get('clock'):
        if __package__:from .subcycle import distance
        else:from subcycle import distance
        bands=distance(q)
    bounds=[]
    for axis,a in enumerate((q.x,q.y)):
        # The gradient consumes the residual one site out, itself requiring
        # one further site. Small non-production test grids have less halo.
        r=min(2.5,-a[2],a[-3])
        if bands is not None:
            # At d >= -1 the coarse step shares the first RHS and later
            # reuses Gacc as an endpoint buffer. Reserve d=-2 for the
            # radius-two dependency stencil of the feedback.
            lo,hi=np.flatnonzero(np.any(bands<-2,axis=1-axis))[[0,-1]]
            r=min(r,-a[lo-1],a[hi+1])
        if not r>0.:raise ValueError('insufficient collar for constraint control')
        i,j=np.flatnonzero(np.abs(a)<r)[[0,-1]]
        bounds.append((int(i-1),int(j+2),float(r)))
    return bounds


def device_bytes(q):
    (a,b,_),(c,d,_)=_bounds(q)
    m=(b-a)*(d-c)
    n=m*q.c.nz
    return 8*(10*n+_TABLE*m+6*((n+_BLOCK-1)//_BLOCK))


def _table(q):
    """Static jets and *discrete* E0 plus analytic T0, on the supported rows."""
    (a,b,r),(c,d,t)=_bounds(q)
    x,y,D=q.x,q.y,q.D
    i,j=np.mgrid[a:b,c:d].reshape(2,-1)
    g,p=geometry.metric(x[:,None],y[None,:],D)
    packed=g[np.triu_indices(4)]
    def ref(dx,dy):return packed[:,i+dx,j+dy]
    wx=constraints._weights(x,i)
    wy=constraints._weights(y,j)
    jets=np.zeros((4,4,10,len(i)))
    jets[1,1]=constraints._d2(wx,ref(-1,0),ref(0,0),ref(1,0))
    jets[2,2]=constraints._d2(wy,ref(0,-1),ref(0,0),ref(0,1))
    jets[1,2]=jets[2,1]=constraints._d1(wy,*(constraints._d1(wx,ref(-1,k),ref(0,k),ref(1,k)) for k in (-1,0,1)))
    grad=np.zeros((4,4,4,len(i)))
    grad[1:3]=p[:,:,:,i,j]
    E0=constraints._project(g[:,:,i,j],grad,jets)[0][0]
    U,V=np.cos(x[i]),np.cos(y[j])
    L=np.pi/2
    B=L-U
    J,T=U/B,U*V/(D+B*V)
    t0=np.where((np.abs(x[i])<=L+1.e-12)&(np.abs(y[j])<=L+1.e-12),J+T-J*T,0.)
    def taper(points,r):
        u=np.clip((r-np.abs(points))/(r-min(1.8,.8*r)),0.,1.)
        return u**3*(10.+u*(-15.+6.*u))
    plane=np.gradient(x)[i]*np.gradient(y)[j]*q.dz
    window=taper(x[i],r)*taper(y[j],t)
    h2x=(x[i]-x[i-1])*(x[i+1]-x[i])
    h2y=(y[j]-y[j-1])*(y[j+1]-y[j])
    data=np.vstack((ref(0,0),*(grad[k][np.triu_indices(4)] for k in (1,2)),
                    jets[1,1],jets[1,2],jets[2,2],E0,t0,*wx,*wy,plane,window,1/h2x,1/h2y))
    assert data.shape==(_TABLE,len(i))
    return np.ascontiguousarray(data)


# The three kernels use read-only U,T, the additive velocity RHS, and
# the solver's nonfinite flag. All indexing into the caller's full arrays
# is separated from indexing into the compact scratch.
_CUDA=r"""
#define FI __device__ __forceinline__
#define UNR _Pragma("unroll")
#define TAB(l,r) table[(l)*FROWS+(r)]
#ifdef PACKED_PROBE
// Only force_residual is launched in this variant. Geometry has a one-site
// halo, stress is pointwise. All derivatives use the ordinary physical table.
#define U(l,p) field[(l)*PAD_N+(p)]
#define JET_NY (FY+2)
#define STRESS(l) stress[(l)*FN+n]
#else
#define U(l,p) field[(l)*GN+(p)]
#define JET_NY NY
#define STRESS(l) stress[(l)*GN+p]
#endif
#define SLOT(i,j) ((i)<=(j)?((i)*(9-(i))/2+(j)-(i)):((j)*(9-(j))/2+(i)-(j)))
#define SP(i,j) (SLOT((i)+1,(j)+1)-4)
#define DOT(a,b) ((a)[0]*(b)[0]+(a)[1]*(b)[1]+(a)[2]*(b)[2])

FI int full(int p){
 int i=p/(FY*Z), j=(p/Z)%FY;
#ifdef PACKED_PROBE
 return ((i+1)*(FY+2)+j+1)*Z+p%Z;
#else
 return ((i+FI0)*NY+j+FJ0)*Z+p%Z;
#endif
}
FI int offset(int p,int a,int side,int ny){
 if(a==0) return side*ny*Z;
 if(a==1) return side*Z;
 return (p%Z+side+Z)%Z-p%Z;
}
FI double dweight(const double *table,int r,int a,int side){
 if(a==2)return side*(.5/DZ);
 // D c = wm(c-l)+wp(r-c); transpose uses the neighbor's coefficients.
 return side<0 ? -TAB(62+4*a,r) : side>0 ? TAB(63+4*a,r) :
          TAB(62+4*a,r)-TAB(63+4*a,r);
}
FI double first(const double* field,const double* table,int p,int r,int s,int a){
 const int m=p+offset(p,a,-1,JET_NY), h=p+offset(p,a,1,JET_NY);
 if(a==2) return (.5/DZ)*(U(s,h)-U(s,m));
 return TAB(62+4*a,r)*(U(s,p)-U(s,m))+TAB(63+4*a,r)*(U(s,h)-U(s,p));
}
FI double dd(const double* field,const double* table,int p,int r,int i,int j,int k,int l){
 int a=min(i,j), b=max(i,j), s=SLOT(k,l);
 if(a==0)return first(field,table,p,r,s+10,b-1);
 a--;b--;
 const int m=p+offset(p,b,-1,JET_NY), h=p+offset(p,b,1,JET_NY);
 if(a==b){
   if(b==2)return (U(s,m)+U(s,h)-2.*U(s,p))/(DZ*DZ);
   return TAB(30+20*b+s,r)+TAB(65+4*b,r)*(U(s,h)-U(s,p))-TAB(64+4*b,r)*(U(s,p)-U(s,m));
 }
 const double fm=first(field,table,m,r,s,a),fp=first(field,table,h,r,s,a);
 if(b==2)return (.5/DZ)*(fp-fm);
 const double f=first(field,table,p,r,s,a);
 return TAB(40+s,r)+TAB(66,r)*(f-fm)+TAB(67,r)*(fp-f);
}
struct ADM {
 double I[3][3], b[3], a, vol;
 FI void load(const double* field,const double* table,int p,int r){
   const double x=U(4,p)+TAB(4,r),y=U(5,p)+TAB(5,r),z=U(6,p)+TAB(6,r);
   const double d=U(7,p)+TAB(7,r),e=U(8,p)+TAB(8,r),f=U(9,p)+TAB(9,r);
   const double v[3]={U(1,p),U(2,p),U(3,p)};
   const double A=d*f-e*e,B=e*z-y*f,C=e*y-d*z;
   const double det=x*A+y*B+z*C, inv=1./det;
   I[0][0]=A*inv;I[0][1]=I[1][0]=B*inv;I[0][2]=I[2][0]=C*inv;
   I[1][1]=(x*f-z*z)*inv;I[1][2]=I[2][1]=(z*y-x*e)*inv;
   I[2][2]=(x*d-y*y)*inv;
   UNR for(int i=0;i<3;i++) b[i]=DOT(I[i],v);
   a=sqrt(1.-U(0,p)+DOT(v,b));
   vol=sqrt(det)*TAB(70,r);
 }
 FI double form(const double *x) const {
   return x[0]*DOT(I[0],x)+x[1]*DOT(I[1],x)+x[2]*DOT(I[2],x);
 }
};
template<bool peaks=false> FI void reduce(double *stats,double a,double b,double c){
 // Each output block is completed independently in deterministic order.
 __shared__ double shared[3][4];
 int t=threadIdx.x;
 for(int m=16;m;m/=2){
   a+=__shfl_down_sync(0xffffffff,a,m);
   const double v=__shfl_down_sync(0xffffffff,b,m),w=__shfl_down_sync(0xffffffff,c,m);
   b=peaks?fmax(b,v):b+v;
   c=peaks?fmax(c,w):c+w;
 }
 if(!(t%32)){shared[0][t/32]=a;shared[1][t/32]=b;shared[2][t/32]=c;}
 __syncthreads();
 if(t<3){
   const double *v=shared[t];
   stats[3*blockIdx.x+t]=(peaks && t)?fmax(fmax(v[0],v[1]),fmax(v[2],v[3])):v[0]+v[1]+v[2]+v[3];
 }
}
FI void jets(const double *field,const double *table,int p,int r,double D[4][10]){
 UNR for(int s=0;s<10;s++){
   D[0][s]=U(s+10,p);
   UNR for(int a=0;a<3;a++)
    D[a+1][s]=first(field,table,p,r,s,a)+(a<2?TAB(10+10*a+s,r):0.);
 }
}

extern "C" __global__ void force_residual(const double* field,const double* table,
                                          const double* stress,double* res,double* stats,
                                          int *fail,int report){
 int n=blockIdx.x*blockDim.x+threadIdx.x;
 double H2=0.,M2=0.,T2=0.;
 if(n<FN){
   int r=n/Z,p=full(n);
   ADM g; g.load(field,table,p,r);
   // Contract directly in the normal frame. In H, all shift-dependent
   // inverse-metric products cancel before evaluation. In S, the wedge
   // g^(0[u) g^(v]j) contains only one shift. This also works at g00=0.
   double D[4][10],L[4][4][4];
   jets(field,table,p,r,D);
   UNR for(int j=0;j<4;j++) UNR for(int k=1;k<4;k++){
     UNR for(int i=0;i<4;i++) L[j][k][i]=.5*(D[j][SLOT(i,k)]+D[k][SLOT(i,j)]-D[i][SLOT(j,k)]);
     L[j][k][0]=(L[j][k][0]-DOT(g.b,L[j][k]+1))/g.a;
   }
   double R[4]={};
   UNR for(int i=1;i<4;i++) UNR for(int j=i+1;j<4;j++)
   UNR for(int u=0;u<4;u++) UNR for(int v=u+1;v<4;v++){
     double h=.5*(dd(field,table,p,r,v,i,u,j)+dd(field,table,p,r,u,j,v,i)
                 -dd(field,table,p,r,v,j,u,i)-dd(field,table,p,r,u,i,v,j));
     h+=L[u][i][0]*L[v][j][0]-L[u][j][0]*L[v][i][0];
     UNR for(int a=0;a<3;a++){
       h+=L[u][j][a+1]*DOT(g.I[a],L[v][i]+1)-L[u][i][a+1]*DOT(g.I[a],L[v][j]+1);
     }
     if(u==0){
       R[i]-=h*g.I[j-1][v-1];
       R[j]+=h*g.I[i-1][v-1];
     }else{
       R[0]-=h*(g.I[i-1][u-1]*g.I[j-1][v-1]-g.I[i-1][v-1]*g.I[j-1][u-1]);
       R[i]+=h*(g.b[u-1]*g.I[j-1][v-1]-g.b[v-1]*g.I[j-1][u-1]);
       R[j]-=h*(g.b[u-1]*g.I[i-1][v-1]-g.b[v-1]*g.I[i-1][u-1]);
     }
   }
   double T[4]={};
   const double inva2=1./(g.a*g.a);
   UNR for(int i=0;i<4;i++){
     T[i]=-STRESS(i);
     UNR for(int j=1;j<4;j++)T[i]+=g.b[j-1]*STRESS(SLOT(i,j));
     T[i]*=inva2;
   }
   const double t=T[0]-DOT(g.b,T+1),H=R[0]-TAB(60,r)-(t-TAB(61,r));
   UNR for(int i=1;i<4;i++) R[i]=R[i]*inva2-T[i];
   H2=g.vol*H*H;
   M2=g.vol*g.a*g.a*g.form(R+1);
   if(report) T2=g.vol*(t*t+g.a*g.a*g.form(T+1));
   if(!isfinite(H2+M2+T2))atomicCAS(fail,0,9);
   res[n]=H;
   // Store vol * (-1/(2 alpha)) * G S, alpha cancels exactly.
   UNR for(int i=0;i<3;i++) res[(i+1)*FN+n]=-.5*g.vol*DOT(g.I[i],R+1);
 }
 if(report)reduce(stats,H2,M2,T2);
}


FI bool interior(int n) {
 const int i=n/(FY*Z), j=n/Z%FY;
 return i>0 && i<FX-1 && j>0 && j<FY-1;
}

// Use orthonormal components W=P^-1 w P^-T for the six independent
// velocity variations, gamma=P P^T, E=P^-1. The physical control tensor
// is then -4 alpha^2 scale gamma J gamma / V, J symmetric (off-diagonals
// half the packed gradient). Powers and norms are evaluated before
// transforming back, so collapsing coordinate axes cannot amplify them.
FI void triad(const double* field,const double* table,int p,int r,double P[3][3],double E[3][3]){
 const double x=U(4,p)+TAB(4,r),y=U(5,p)+TAB(5,r),z=U(6,p)+TAB(6,r);
 const double d=U(7,p)+TAB(7,r),e=U(8,p)+TAB(8,r),f=U(9,p)+TAB(9,r);
 P[0][1]=P[0][2]=P[1][2]=0.;
 E[0][1]=E[0][2]=E[1][2]=0.;
 P[0][0]=sqrt(x); E[0][0]=1./P[0][0];
 P[1][0]=y*E[0][0];P[2][0]=z*E[0][0];
 P[1][1]=sqrt(d-P[1][0]*P[1][0]);E[1][1]=1./P[1][1];
 E[1][0]=-P[1][0]*E[0][0]*E[1][1];
 P[2][1]=(e-P[1][0]*P[2][0])*E[1][1];
 P[2][2]=sqrt((f-P[2][0]*P[2][0])-P[2][1]*P[2][1]);E[2][2]=1./P[2][2];
 E[2][0]=-(P[2][0]*E[0][0]+P[2][1]*E[1][0])*E[2][2];
 E[2][1]=-P[2][1]*E[1][1]*E[2][2];
}

FI void lower(const double E[3][3],const double t[6],double X[6]){
 double tmp[3][3];
 UNR for(int i=0;i<3;i++) UNR for(int j=0;j<3;j++){
   double v=0.;
   UNR for(int l=0;l<=i;l++)v+=E[i][l]*t[SP(l,j)];
   tmp[i][j]=v;
 }
 UNR for(int i=0;i<3;i++) UNR for(int j=i;j<3;j++)
   X[SP(i,j)]=DOT(tmp[i],E[j]);
}

// Gather (d(H,S)/dW)^T V (H,G S) and the trace of its normal matrix.
extern "C" __global__ void force_gradient(const double* field,const double* table,
                                          const double* res,double* force,double* stats,
                                          int *fail,int report,double gain){
 const int n=blockIdx.x*blockDim.x+threadIdx.x;
 double power=0.,bound=0.,peak=0.;
 if(n<FN && interior(n)){
   const int r=n/Z,p=full(n);
   ADM g; g.load(field,table,p,r);
   double D[4][10],P[3][3],E[3][3],K[6],A[3],B[3];
   triad(field,table,p,r,P,E);
   jets(field,table,p,r,D);
   double C[3][6],kw[6];
   UNR for(int i=0;i<3;i++){
     double v=-D[i+1][0];
     UNR for(int j=0;j<3;j++){
       v+=2.*g.b[j]*D[i+1][j+1];
       double h=D[i+1][j+1]+D[j+1][i+1]-D[0][SP(i,j)+4];
       UNR for(int k=0;k<3;k++){
         v-=g.b[j]*g.b[k]*D[i+1][SP(j,k)+4];
         h-=g.b[k]*(D[i+1][SP(j,k)+4]+D[j+1][SP(i,k)+4]-D[k+1][SP(i,j)+4]);
       }
       if(i<=j)K[SP(i,j)]=h/(2.*g.a);
     }
     A[i]=v/(2.*g.a*g.a)-dweight(table,r,i,0);
     lower(E,D[i+1]+4,C[i]);
   }
   lower(E,K,kw);
   const double tr=kw[0]+kw[3]+kw[5];
   // b=P^T (G grad(ln alpha) + G^jk Gamma^i_jk); the nonzero
   // central coefficient of a graded difference is included in A.
   UNR for(int i=0;i<3;i++){
     double v=0.;
     UNR for(int j=0;j<3;j++){
       v+=E[i][j]*(A[j]-.5*(C[j][0]+C[j][3]+C[j][5]));
       UNR for(int m=0;m<3;m++)v+=E[m][j]*C[j][SP(i,m)];
     }
     B[i]=v;
   }
   double J[6],trace=0.;
   const double m0=4.*g.a*g.a/g.vol;
   UNR for(int l=0;l<3;l++) UNR for(int m=l;m<3;m++){
     const int s=SP(l,m);
     const double mul=l==m?1.:2.;
     const double h=((l==m?tr:0.)-kw[s])*mul/(2.*g.a);
       double v[3],h2=0.,j=g.vol*res[n]*h;
     UNR for(int i=0;i<3;i++){
       v[i]=.5*mul*C[i][s]+(l==m?A[i]:0.)-P[i][m]*B[l]-(l==m?0.:P[i][l]*B[m]);
       j+=v[i]*res[(i+1)*FN+n];
     }
     J[s]=j;
     UNR for(int i=0;i<3;i++){double t=DOT(E[i],v);h2+=t*t;}
     trace+=(4.*g.a*g.a*h*h+h2)/mul;
   }
   UNR for(int a=0;a<3;a++){
     #pragma unroll 1
     for(int side=-1;side<=1;side+=2){
       const int q=n+offset(n,a,side,FY);
       ADM z; z.load(field,table,full(q),q/Z);
       const double w=dweight(table,q/Z,a,-side);
       // Principal map at neighbor q: W -> P W u - e_a (M:W),
       // where u=P^T Gq e_a, M=P^T Gq P. Its exact squared Frobenius
       // norm in the q output metric appears below.
       double Gp[3][3],M[3][3],v[3],u[3];
       UNR for(int i=0;i<3;i++){
         v[i]=0.;
         UNR for(int k=i;k<3;k++)v[i]+=P[k][i]*res[(k+1)*FN+q];
         UNR for(int j=0;j<3;j++){
           double tmp=0.;
           UNR for(int k=i;k<3;k++)tmp+=P[k][i]*z.I[k][j];
           Gp[i][j]=tmp;
         }
         u[i]=Gp[i][a];
       }
       double tr2=0.,vMv=0.;
       UNR for(int l=0;l<3;l++) UNR for(int m=l;m<3;m++){
         const int s=SP(l,m);
         const double mul=l==m?1.:2.;
         double t=0.;
         UNR for(int k=m;k<3;k++)t+=Gp[l][k]*P[k][m];
         M[l][m]=t;
         J[s]+=w*(u[l]*v[m]+(l==m?0.:u[m]*v[l])-mul*t*res[(a+1)*FN+q]);
         tr2+=mul*t*t;
         vMv+=mul*t*u[l]*u[m];
       }
       const double trM=M[0][0]+M[1][1]+M[2][2];
       const double tn=.5*trM*DOT(u,u)-1.5*vMv+z.I[a][a]*tr2;
       trace+=.25*m0*w*w*z.vol*tn/(z.a*z.a);
     }
   }
   // At most seven sites feed a residual. Bound by seven times
   // the largest local trace after symmetric-tensor normalization.
   const double d=g.I[0][0]*TAB(72,r)+g.I[1][1]*TAB(73,r)+g.I[2][2]/(DZ*DZ);
   const double scale=gain*TAB(71,r)*g.a*sqrt(d)/fmax(d,trace);
   bound=7.*scale*trace;
   double w[6],out[6];
   UNR for(int l=0;l<3;l++) UNR for(int m=l;m<3;m++){
     const int s=SP(l,m);
     w[s]=-scale*m0*J[s]*(l==m?1.:.5);
   }
#ifdef SHEAR_CONTROL
   // Work in the orthonormal frame. Orthogonal projection of the velocity
   // gradient preserves descent while leaving lapse/shift acceleration
   // unchanged. Evaluate its power separately from the restoring term.
   double mean=(w[0]+w[3]+w[5])/3.;
   w[0]-=mean;w[3]-=mean;w[5]-=mean;
#endif
   UNR for(int s=0;s<6;s++) power-=w[s]*J[s];
#ifdef H_RESTORE
   // Spatial Hessian principal part of H in the same discrete chart.
   // At frozen coefficients the *full* symbol Q=-D_ij is positive
   // semidefinite, including the diagonal correction at Nyquist.
   // H_tt gains -xi alpha^2 ||TF(E Q E^T)||^2 H/(2 d).
   double R[6],X[6];
   UNR for(int i=0;i<3;i++){
     const int m=offset(n,i,-1,FY),p1=offset(n,i,1,FY);
     const double lm=i==2?1./(DZ*DZ):TAB(64+4*i,r);
     const double lp=i==2?1./(DZ*DZ):TAB(65+4*i,r);
     R[SP(i,i)]=lm*(res[n+m]-res[n])+lp*(res[n+p1]-res[n]);
     UNR for(int j=i+1;j<3;j++){
       double h=0.;
       UNR for(int si=-1;si<=1;si+=2) UNR for(int sj=-1;sj<=1;sj+=2){
         const int u=offset(n,i,si,FY),v=offset(n,j,sj,FY);
         h+=dweight(table,r,i,si)*dweight(table,r,j,sj)*
            ((res[n+u+v]-res[n+u])-(res[n+v]-res[n]));
       }
       R[SP(i,j)]=h;
     }
   }
   lower(E,R,X);
   const double mt=(X[0]+X[3]+X[5])/3.;
   X[0]-=mt;X[3]-=mt;X[5]-=mt;
   UNR for(int s=0;s<6;s++) w[s]+=H_RESTORE*g.a*g.a*TAB(71,r)*X[s]/d;
#endif
   lower(P,w,out);
   UNR for(int s=0;s<6;s++){
     force[s*FN+n]=out[s];
     peak=fmax(peak,fabs(out[s]));
   }
   if(!isfinite(power+bound+peak))atomicCAS(fail,0,9);
 }
 if(report)reduce<true>(stats+3*gridDim.x,power,bound,peak);
}

extern "C" __global__ void force_apply(const double* field,const double* table,
                                       const double* force,double* rhs,double dt){
 const int n=blockIdx.x*blockDim.x+threadIdx.x;
 if(n>=FN || !interior(n)) return;
 const int p=full(n);
 ADM g; g.load(field,table,p,n/Z);
 // Gauge completion holds all four contracted connection components
 // fixed under the instantaneous velocity response, even at g00 = 0.
 double t=0.,w[6];
 UNR for(int s=0;s<6;s++){
   w[s]=dt*force[s*FN+n];
   rhs[(14+s)*GN+p]+=w[s];
 }
 UNR for(int i=0;i<3;i++){
   double h=0.;
   UNR for(int j=0;j<3;j++){
     h+=g.b[j]*w[SP(i,j)];
#ifndef SHEAR_CONTROL
     t-=g.a*g.a*g.I[i][j]*w[SP(i,j)];
#endif
   }
   rhs[(11+i)*GN+p]+=h;
   t+=g.b[i]*h;
 }
 rhs[10*GN+p]+=t;
}
"""


class ConstraintForce:
    """Bounded-rate acceleration feedback. Rebuild on chart changes.

    For the frozen Jacobian, a hold time h satisfying h*force_bound <= 1
    gives nonoscillatory decay in the controlled modes. This is not a
    stability estimate for all of GR. Hamiltonian modes with K=0 and
    centered-difference momentum null modes are outside this control.
    """
    def __init__(self,s,gain,*,shear=False,restore=0.):
        if not (math.isfinite(gain) and gain>=0.):
            raise ValueError('nonnegative finite constraint feedback gain required')
        self.gain=float(gain)
        q=self.mesh=s.mesh
        (a,b,_),(c,d,_)=_bounds(q)
        lines=(b-a)*(d-c)
        n=lines*q.c.nz
        header=q.header+''.join(f'#define {k} ({v})\n' for k,v in
            dict(FI0=a,FJ0=c,FX=b-a,FY=d-c,FROWS=lines,FN=n).items())
        if shear:header+='#define SHEAR_CONTROL\n'
        if not 0.<=restore<=.5:raise ValueError('invalid Hamiltonian response')
        if restore:header+=f'#define H_RESTORE ({float(restore)!r})\n'
        module=cp.RawModule(code=header+_CUDA,options=('--std=c++17',))
        self._residual=module.get_function('force_residual')
        self._gradient=module.get_function('force_gradient')
        self._apply=module.get_function('force_apply')
        self.table=cp.asarray(_table(q))
        self.workspace=cp.zeros((10,n),dtype=np.float64)
        self.res=self.workspace[:4]
        self.force=self.workspace[4:]
        self.grid=((n+_BLOCK-1)//_BLOCK,)
        self.stats=cp.empty((2,self.grid[0],3),dtype=np.float64)
        self.prepared=False

    def measure(self,s,report=True):
        """Prepare the force at a stage; report=False avoids a host sync."""
        if s.mesh is not self.mesh:raise ValueError('constraint feedback mesh changed')
        self.prepared=False
        common=(self.stats,s.fail,np.int32(report))
        self._residual(self.grid,(_BLOCK,),(s.U,self.table,s.T,self.res,*common))
        self._gradient(self.grid,(_BLOCK,),(s.U,self.table,self.res,self.force,*common,np.float64(self.gain)))
        if not report:
            self.prepared=True
            return {}
        norm,control=self.stats.get()
        H2,M2,T2=norm.sum(axis=0)
        power=control[:,0].sum()
        bound,peak=control[:,1:].max(axis=0)
        if not all(0.<=x<math.inf for x in (H2,M2,T2,power,bound,peak)):
            raise FloatingPointError('invalid inner constraint force or slice')
        self.prepared=True
        return dict(force_H=math.sqrt(H2),force_M=math.sqrt(M2),force_source=math.sqrt(T2),
                    force_ratio=math.sqrt((H2+M2)/T2) if T2>0. else None,
                    force_power=float(power),force_bound=float(bound),force_peak=float(peak))

    def apply(self,s,dt):
        if not self.prepared or s.mesh is not self.mesh:
            raise RuntimeError('measure constraint force on current mesh before applying')
        self._apply(self.grid,(_BLOCK,),(s.U,self.table,self.force,s.Gacc,np.float64(dt)))
