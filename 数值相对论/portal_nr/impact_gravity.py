"""Local inertial Cartesian grid, full nonlinear generalized harmonic RHS.

All lengths (including ct) are in metres. Each reference is (g, gt, T, vz),
with full covariant g and T, G_ab=T_ab. The signed constant lab translation
speed vz can be replaced by an explicit gtt field. The reference connection
is Gamma_A + Gamma_B in this particular affine chart. It is prescribed,
never fitted to the evolving solution.

For a trial second derivative Q = gtt_A + gtt_B the reduced Einstein
residual E changes by -g^00/2 times a change in Q. Evaluate all three
residuals at their respective trial derivatives, then subtract the two
single-body accelerations. Q cancels. In particular a single translating
reference has exactly zero relative acceleration, while overlap terms
in the inverse, connection, Ricci and trace of T survive.
"""
import numpy as np

if __package__:
    from .solver import cp
else:
    from solver import cp


_SOURCE=r"""
typedef double M[4][4];
typedef M D[4];

// Symmetric spatial Schur complement. Check the spacelike slice and lapse.
__device__ bool inverse(const double *g,M b) {
    double a=g[5],c=g[6],d=g[7],e=g[10],f=g[11],h=g[15];
    double A=e*h-f*f, B=d*f-c*h, C=c*f-d*e;
    double det=a*A+c*B+d*C;
    if(!(a>0. && a*e>c*c && det>0.))return false;
    b[1][1]=A/det;
    b[1][2]=b[2][1]=B/det;
    b[1][3]=b[3][1]=C/det;
    b[2][2]=(a*h-d*d)/det;
    b[2][3]=b[3][2]=(c*d-a*f)/det;
    b[3][3]=(a*e-c*c)/det;
    double shift[4],s=g[0];
    #pragma unroll
    for(int i=1;i<4;i++){
        shift[i]=b[i][1]*g[1]+b[i][2]*g[2]+b[i][3]*g[3];
        s-=shift[i]*g[i];
    }
    if(!(s<0. && isfinite(s)))return false;
    b[0][0]=1./s;
    #pragma unroll
    for(int i=1;i<4;i++){
        b[0][i]=b[i][0]=-shift[i]/s;
        #pragma unroll
        for(int j=i;j<4;j++)b[j][i]=b[i][j]=b[i][j]+shift[i]*shift[j]/s;
    }
    return true;
}

__device__ void gradient(const double *g,const double *gt,const int *step,double r,D d){
    #pragma unroll
    for(int n=0;n<4;n++){
        #pragma unroll
        for(int i=0;i<4;i++){
            #pragma unroll
            for(int j=0;j<4;j++){
                int k=4*i+j;
                d[n][i][j]=n==0 ? gt[k] : .5*r*(g[k+step[n]]-g[k-step[n]]);
            }
        }
    }
}

__device__ void refine(D grad,const double *a,const double *b){
    if(a || b){
        for(int d=1;d<4;d++)for(int m=0;m<4;m++)for(int n=0;n<4;n++){
            int k=(d-1)*16+4*m+n;
            if(a)grad[d][m][n]+=a[k];
            if(b)grad[d][m][n]+=b[k];
        }
    }
}

struct Result {
    M acceleration;
    double constraint[4],H[4];
    M dH;
};

// Compute one geometry's Ricci and contracted connection. All cases
// use the *live* inverse u in H^a = u^ij Gamma^a_ij and its derivative.
__device__ __noinline__ bool evaluate(const double *g,const double *gt,const double *T,
    const M trial,const int *step,double r,const M u,const D du,D gamma,Result *out,const double *da,const double *db){
    M b;
    if(!inverse(g,b))return false;
    D d,lower;
    gradient(g,gt,step,r,d);
    refine(d,da,db);
    D q[4];
    #pragma unroll 1
    for(int i=0;i<4;i++)for(int j=i;j<4;j++){
        int k=4*i+j;
        q[0][0][i][j]=q[0][0][j][i]=trial[i][j];
        #pragma unroll
        for(int p=1;p<4;p++){
            int a=step[p];
            double x=.5*r*(gt[k+a]-gt[k-a]);
            q[p][0][i][j]=q[p][0][j][i]=q[0][p][i][j]=q[0][p][j][i]=x;
            x=r*r*((g[k+a]-g[k])+(g[k-a]-g[k]));
            q[p][p][i][j]=q[p][p][j][i]=x;
            #pragma unroll
            for(int m=p+1;m<4;m++){
                int w=step[m];
                x=.25*r*r*((g[k+a+w]-g[k-a+w])-(g[k+a-w]-g[k-a-w]));
                q[p][m][i][j]=q[p][m][j][i]=q[m][p][i][j]=q[m][p][j][i]=x;
            }
        }
    }
    #pragma unroll
    for(int k=0;k<4;k++)for(int i=0;i<4;i++)for(int j=0;j<4;j++)
        lower[k][i][j]=.5*(d[i][k][j]+d[j][k][i]-d[k][i][j]);
    #pragma unroll 1
    for(int k=0;k<4;k++){
        double H=0.;
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            double x=0.;
            #pragma unroll
            for(int l=0;l<4;l++)x+=b[k][l]*lower[l][i][j];
            gamma[k][i][j]=x;
            H+=u[i][j]*x;
        }
        out->H[k]=H;
    }
    #pragma unroll 1
    for(int p=0;p<4;p++){
        double z[4];
        #pragma unroll 1
        for(int k=0;k<4;k++){
            double value=0.;
            #pragma unroll
            for(int i=0;i<4;i++){
                value-=d[p][k][i]*out->H[i];
                #pragma unroll
                for(int j=0;j<4;j++){
                    value+=du[p][i][j]*lower[k][i][j];
                    value+=u[i][j]*(q[p][i][k][j]-.5*q[p][k][i][j]);
                }
            }
            z[k]=value;
        }
        #pragma unroll
        for(int k=0;k<4;k++){
            double value=0.;
            #pragma unroll
            for(int l=0;l<4;l++)value+=b[k][l]*z[l];
            out->dH[p][k]=value;
        }
    }

    // R_ij = b^la R_liaj. The antisymmetric index pairs reduce the
    // contraction to 6x6 components and keep the constraints independent
    // of the reduced evolution equations.
    M ric={};
    #pragma unroll 1
    for(int l=0;l<3;l++)for(int i=l+1;i<4;i++){
        #pragma unroll 1
        for(int a=0;a<3;a++)for(int j=a+1;j<4;j++){
            double x=.5*(q[a][i][l][j]+q[j][l][i][a]-q[a][l][i][j]-q[j][i][l][a]);
            #pragma unroll
            for(int k=0;k<4;k++)
                x+=gamma[k][i][a]*lower[k][l][j]-gamma[k][i][j]*lower[k][l][a];
            ric[i][j]+=b[l][a]*x;
            ric[l][j]-=b[i][a]*x;
            ric[i][a]-=b[l][j]*x;
            ric[l][a]+=b[i][j]*x;
        }
    }
    double t=0.,R=0.;
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=0;j<4;j++){
        t+=b[i][j]*T[4*i+j];
        R+=b[i][j]*ric[i][j];
    }
    #pragma unroll
    for(int i=0;i<4;i++){
        double z=i==0?-.5*R:0.;
        #pragma unroll
        for(int j=0;j<4;j++){
            z+=b[0][j]*(ric[j][i]-T[4*j+i]);
            double residual=.5*(ric[i][j]+ric[j][i])-T[4*i+j]+.5*t*g[4*i+j];
            out->acceleration[i][j]=(2./b[0][0])*residual;
        }
        out->constraint[i]=z;
    }
    return true;
}

extern "C" __global__ void combine(const double *ga,const double *gat,const double *Ta,
    const double *gb,const double *gbt,const double *Tb,int size,double *cold){
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k>=size)return;
    int i=k%16;
    double eta=i==0?-1.:(i%5==0?1.:0.);
    cold[k]=ga[k]+(gb[k]-eta);
    cold[size+k]=gat[k]+gbt[k];
    cold[2*size+k]=Ta[k]+Tb[k];
}

__device__ bool vacuum(const double *g,const double *gt,const double *T){
    #pragma unroll
    for(int i=0;i<16;i++){
        double eta=i==0?-1.:(i%5==0?1.:0.);
        if(g[i]!=eta || gt[i]!=0. || T[i]!=0.)return false;
    }
    return true;
}

extern "C" __global__ void local_gh(
    const double *g,const double *gt,const double *T,
    const double *ga,const double *gat,const double *Ta,const double *Qa,double va,
    const double *gb,const double *gbt,const double *Tb,const double *Qb,double vb,
    int nx,int ny,int nz,double r,double damping,const double *cold,double *acc,double *diag,const double *da,const double *db,int stationary,double mu,int balance,
    const int *interior,int count){
    int row=blockIdx.x*blockDim.x+threadIdx.x;
    if(row>=count)return;
    int id=interior?interior[row]:row;
    int z=id%(nz-2)+1,y=id/(nz-2)%(ny-2)+1,x=id/((ny-2)*(nz-2))+1;
    int k=16*((x*ny+y)*nz+z);
    const int step[4]={0,16*ny*nz,16*nz,16};
    g+=k; gt+=k; T+=k; acc+=k; diag+=(stationary?6:4)*row;
    diag[3]=-1.;
    M u;
    if(!inverse(g,u))return;
    D d,du;
    gradient(g,gt,step,r,d);
    if(da)da+=3*k;
    if(db)db+=3*k;
    refine(d,da,db);
    #pragma unroll 1
    for(int p=0;p<4;p++){
        M w;
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            double value=0.;
            #pragma unroll
            for(int l=0;l<4;l++)value-=u[i][l]*d[p][l][j];
            w[i][j]=value;
        }
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            double value=0.;
            #pragma unroll
            for(int l=0;l<4;l++)value+=w[i][l]*u[l][j];
            du[p][i][j]=value;
        }
    }
    D gamma;
    Result a={},b={},live;
    M trial={},q;
    // Disjoint compact supports can meet in the same discrete stencil,
    // before they meet in spacetime. At a cold vacuum point of either
    // reference use the joint reference stencil, retaining the full live
    // Jacobian. Never use the live field to choose this branch.
    bool joint=cold && (vacuum(ga+k,gat+k,Ta+k) || vacuum(gb+k,gbt+k,Tb+k));
    if(ga){
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            int n=k+4*i+j;
            trial[i][j]=Qa?Qa[n]:-.5*va*r*(gat[n+16]-gat[n-16]);
        }
        if(!joint && !evaluate(ga+k,gat+k,Ta+k,trial,step,r,u,du,gamma,&a,da,0))return;
    }
    if(gb){
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            int n=k+4*i+j;
            q[i][j]=Qb?Qb[n]:-.5*vb*r*(gbt[n+16]-gbt[n-16]);
            trial[i][j]+=q[i][j];
        }
        if(!joint && !evaluate(gb+k,gbt+k,Tb+k,q,step,r,u,du,gamma,&b,0,db))return;
    }
    if(joint){
        int size=nx*ny*nz*16;
        if(!evaluate(cold+k,cold+k+size,cold+k+2*size,trial,step,r,u,du,gamma,&a,da,db))return;
    }
    // A saved connection on a product atlas is independent of s. Its
    // contraction still differentiates the live inverse. Reusing the
    // incoming time derivative here would impose a drifting gauge.
    if(stationary){
        for(int l=0;l<4;l++){
            double z=0.;
            for(int i=0;i<4;i++)for(int j=0;j<4;j++)z+=du[0][i][j]*gamma[l][i][j];
            a.dH[0][l]=z;
        }
    }
    if(!evaluate(g,gt,T,trial,step,r,u,du,gamma,&live,da,db))return;

    double C[4],lower[4],gauge=0.,raw=0.,defect=0.;
    M cov;
    // Damped harmonic gauge relative to the spatial volume, lapse
    // and shift at the handoff.  The vector vanishes on that slice.
    // Differentiate the reference in space only, holding it fixed in s.
    if(stationary && mu>0.){
        M v;
        if(!inverse(ga+k,v))return;
        double L=sqrt(-u[0][0]),M0=sqrt(-v[0][0]);
        const double *a0=ga+k;
        auto det3=[](const double *x){
            return x[5]*(x[10]*x[15]-x[11]*x[11])+x[6]*(x[11]*x[7]-x[6]*x[15])
                  +x[7]*(x[6]*x[11]-x[10]*x[7]);
        };
        double R=.5*log(det3(g)/det3(a0))+log(L/M0);
        double A[4]={},B[4]={};
        for(int i=1;i<4;i++){
            A[i]=-u[0][i]/u[0][0];
            B[i]=-v[0][i]/v[0][0];
        }
        a.H[0]-=mu*L*R;
        for(int i=1;i<4;i++)a.H[i]+=mu*L*(A[i]*R+(A[i]-B[i]));
        for(int p=0;p<4;p++){
            double Dl=0.,Dr=0.,dA[4]={},dB[4]={};
            for(int i=0;i<4;i++)for(int j=0;j<4;j++){
                double dg=d[p][i][j];
                double dh=p==0?0.:.5*r*(a0[4*i+j+step[p]]-a0[4*i+j-step[p]]);
                double dl=-.5*u[0][i]*u[0][j]/u[0][0]*dg;
                double dm=-.5*v[0][i]*v[0][j]/v[0][0]*dh;
                Dl+=dl;
                Dr+=.5*(u[i][j]*dg-v[i][j]*dh)+2.*(dl-dm);
                for(int l=1;l<4;l++){
                    dA[l]+=u[0][i]*(u[j][l]+A[l]*u[j][0])/u[0][0]*dg;
                    dB[l]+=v[0][i]*(v[j][l]+B[l]*v[j][0])/v[0][0]*dh;
                }
            }
            a.dH[p][0]-=mu*L*(Dl*R+Dr);
            for(int i=1;i<4;i++)a.dH[p][i]+=mu*L*((A[i]*R+(A[i]-B[i]))*Dl+
                (1.+R)*dA[i]+A[i]*Dr-dB[i]);
        }
    }
    #pragma unroll
    for(int i=0;i<4;i++){
        C[i]=live.H[i]-(a.H[i]+b.H[i]);
        raw=fmax(raw,fabs(live.constraint[i]));
        defect=fmax(defect,fabs(live.constraint[i]-(a.constraint[i]+b.constraint[i])));
    }
    #pragma unroll
    for(int i=0;i<4;i++){
        double h=0.;
        #pragma unroll
        for(int j=0;j<4;j++)h+=g[4*i+j]*C[j];
        lower[i]=h;
        gauge+=h*h;
    }
    // cov[p][i] = g_ik nabla_p C^k
    #pragma unroll 1
    for(int p=0;p<4;p++){
        double v[4];
        #pragma unroll
        for(int i=0;i<4;i++){
            double x=live.dH[p][i]-(a.dH[p][i]+b.dH[p][i]);
            #pragma unroll
            for(int j=0;j<4;j++)x+=gamma[i][p][j]*C[j];
            v[i]=x;
        }
        #pragma unroll
        for(int i=0;i<4;i++){
            double x=0.;
            #pragma unroll
            for(int j=0;j<4;j++)x+=g[4*i+j]*v[j];
            cov[p][i]=x;
        }
    }
    double alpha=1./sqrt(-u[0][0]);
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=i;j<4;j++){
        double drag=g[4*i+j]*C[0]-(i==0?lower[j]:0.)-(j==0?lower[i]:0.);
        double correction=(damping*alpha*drag-cov[i][j]-cov[j][i])/u[0][0];
        double value=(live.acceleration[i][j]-(a.acceleration[i][j]+b.acceleration[i][j]))+correction;
        if(!isfinite(value))return;
        // The stationary unknown is the absolute time derivative.
        // Retain the analytic reference acceleration itself, removing
        // the anchor's discrete residual only for balanced evolution.
        if(stationary)value+=trial[i][j]+(balance?0.:a.acceleration[i][j]);
        acc[4*i+j]=acc[4*j+i]=value;
    }
    double shift=0.,speed2=0.;
    #pragma unroll
    for(int i=1;i<4;i++){
        double beta=u[0][i]/u[0][0];
        shift+=fabs(beta);
        #pragma unroll
        for(int j=1;j<4;j++)speed2+=fabs(u[i][j]-beta*u[0][j]);
    }
    diag[0]=sqrt(gauge);
    diag[1]=defect;
    diag[2]=raw;
    diag[3]=shift+alpha*sqrt(speed2);
    if(stationary){
        // C_nu=G^s_nu-T^s_nu. Project into a proper normal energy
        // and the length of the momentum covector on this slice.
        double E=live.constraint[0],S2=0.;
        for(int i=1;i<4;i++){
            double b=u[0][i]/u[0][0];
            E+=b*live.constraint[i];
            for(int j=1;j<4;j++)
                S2+=live.constraint[i]*(u[i][j]-b*u[0][j])*live.constraint[j];
        }
        diag[4]=E;
        diag[5]=alpha*alpha*S2;
    }
}
"""

_kernel=cp.RawKernel(_SOURCE,'local_gh')
_combine=cp.RawKernel(_SOURCE,'combine')


def cold_corrections(A,B,dx,spatial):
    if spatial is None:return (np.uint64(0),np.uint64(0))
    if len(spatial)!=2:raise ValueError('need derivatives of both reference branches')
    def correction(g,d):
        if d.shape!=g.shape[:3]+(3,4,4):raise ValueError('invalid cold derivative')
        r=d.copy()
        for i in range(3):
            u=np.moveaxis(g,i,0)
            np.moveaxis(r[...,i,:,:],i,0)[1:-1]-=(u[2:]-u[:-2])/(2.*dx)
        return cp.asarray(r,dtype=cp.float64,order='C')
    return tuple(correction(ref[0],q) for ref,q in zip((A,B),spatial))


def rhs(g,gt,T,dx,A=None,B=None,damping=.5,*,compact=False,spatial=None,stationary=False,active=None,gauge_rate=0.,balance=True,interior=None,device=False):
    """Return (relative g_tt, diagnostics). Outer one-cell halo is caller-owned.

    Inputs are full numpy tensors (nx,ny,nz,4,4), symmetric, in order t,x,y,z.
    A and B may be None for Minkowski. Speed is the 3-D CFL bound per dt/dx.
    The constraint is max |G^0_mu - T^0_mu|, raw or with isolated errors removed.
    For compact cold backgrounds equal to eta outside their material, set
    compact=True. For bitwise balance assemble g as gA + (gB - eta) + u.
    At any site where one reference vanishes identically, its continuum
    cross terms are zero. There a joint reference stencil removes numerical
    mixing across a subcell gap. At overlap sites both references stay separate.
    """
    if not 0.<=gauge_rate<np.inf:raise ValueError("invalid gauge rate")
    if stationary and (A is None or B is not None or np.ndim(A[3])==0):
        raise ValueError('fixed atlas needs a single complete reference second jet')
    shape=np.shape(g)
    if len(shape)!=5 or shape[-2:]!=(4,4) or min(shape[:3])<3:
        raise ValueError('need (nx,ny,nz,4,4) with a one-cell ghost layer')
    if not (np.isfinite(dx) and dx>0 and np.isfinite(damping) and damping>=0):
        raise ValueError('invalid spacing or GH damping')
    if np.prod(shape)>=2**31:
        raise ValueError('grid too large for 32-bit CUDA indexing')

    def field(x):
        if np.shape(x)!=shape:
            raise ValueError('inconsistent lab tensor shape')
        return cp.asarray(x,dtype=cp.float64,order='C')

    def reference(ref):
        null=np.uint64(0)
        if ref is None:
            return null,null,null,null,np.float64(0.)
        m,v,t,q=ref
        if np.ndim(q)==0:
            if not abs(q)<1.:
                raise ValueError('need a subluminal signed translation speed')
            return field(m),field(v),field(t),null,np.float64(q)
        return field(m),field(v),field(t),field(q),np.float64(0.)

    count=int(np.prod(np.array(shape[:3])-2))
    # An immutable atlas can compact its owned interior once, in the
    # original C order. Halo samples remain available for all derivatives.
    if interior is not None:
        if (active is not None or not stationary or not isinstance(interior,cp.ndarray)
                or interior.dtype!=np.int32 or interior.ndim!=1 or not 0<len(interior)<=count):
            raise ValueError('invalid compact GH interior')
        count=len(interior)
    acc=cp.zeros(shape,dtype=cp.float64)
    monitor=cp.empty((count,6 if stationary else 4),dtype=cp.float64)
    a,b=reference(A),reference(B)
    cold=np.uint64(0)
    if compact and A is not None and B is not None:
        n=int(np.prod(shape))
        cold=cp.empty((3,n),dtype=cp.float64)
        _combine(((n+255)//256,),(256,),(*a[:3],*b[:3],np.int32(n),cold))
    args=(field(g),field(gt),field(T),*a,*b,
          *map(np.int32,shape[:3]),np.float64(1./dx),np.float64(damping),cold,acc,monitor,*cold_corrections(A,B,dx,spatial),np.int32(stationary),np.float64(gauge_rate),np.int32(balance))
    _kernel(((count+63)//64,),(64,),args+(np.uint64(0) if interior is None else interior,np.int32(count)))
    values=monitor.get()
    if active is not None:
        if active.shape!=shape[:3] or active.dtype!=bool:raise ValueError('invalid GH activity mask')
        # Only interior sites own an equation. Ghost equations and
        # padding have no physical diagnostic or characteristic speed.
        values=values[active[1:-1,1:-1,1:-1].ravel()]
        if not len(values):raise ValueError('empty GH active set')
    if not np.all(values[:,3]>0.) or not np.isfinite(values).all():
        raise FloatingPointError('invalid lab metric, foliation or nonfinite GH RHS')
    labels=('gauge_max','constraint_max','constraint_raw_max','speed_max')
    stats=dict(zip(labels,map(float,values[:,:4].max(axis=0))))
    if stationary:
        E,S2=values[:,4],values[:,5]
        stats.update(energy_raw_max=float(abs(E).max()),momentum_raw_max=float(np.sqrt(S2.max())),
                     energy_raw_rms=float(np.sqrt(np.mean(E*E))),
                     momentum_raw_rms=float(np.sqrt(np.mean(S2))))
    return (acc if device else acc.get()),stats
