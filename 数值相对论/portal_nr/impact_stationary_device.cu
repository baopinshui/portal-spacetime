// FP64 corner quadrature on the periodic rim. Keep one writer per vertex.
// No fast math or implicit contractions: the fixed block order also applies
// to the adjoint. Only the two 3x3 BLAS products use explicit FMA.
#define EACH(i) _Pragma("unroll") for (int i=0;i<3;++i)
using M = double[3][3];
using V = double[3];

struct Label {
    double scale[3], w, coeff[3], volume, pitch[4], weight[8];
};

__device__ inline double dot(const V x, const V y) {
    return x[0]*y[0]+x[1]*y[1]+x[2]*y[2];
}

// NumPy contracts the two contiguous lanes of a length-three einsum
// separately. A strided last index instead uses a left-to-right sum.
__device__ inline double contiguous(const V x, const V y) {
    return x[0]*y[0]+x[2]*y[2]+x[1]*y[1];
}

__device__ inline double det_inverse(const M a,M inv) {
    double x=a[1][1]*a[2][2]-a[1][2]*a[2][1];
    double y=a[1][2]*a[2][0]-a[1][0]*a[2][2];
    double z=a[1][0]*a[2][1]-a[1][1]*a[2][0];
    double d=a[0][0]*x+a[0][1]*y+a[0][2]*z;
    inv[0][0]=x/d;
    inv[1][0]=y/d;
    inv[2][0]=z/d;
    inv[0][1]=(a[0][2]*a[2][1]-a[0][1]*a[2][2])/d;
    inv[1][1]=(a[0][0]*a[2][2]-a[0][2]*a[2][0])/d;
    inv[2][1]=(a[0][1]*a[2][0]-a[0][0]*a[2][1])/d;
    inv[0][2]=(a[0][1]*a[1][2]-a[0][2]*a[1][1])/d;
    inv[1][2]=(a[0][2]*a[1][0]-a[0][0]*a[1][2])/d;
    inv[2][2]=(a[0][0]*a[1][1]-a[0][1]*a[1][0])/d;
    return d;
}

__device__ inline double metric(const double* g,M gamma,M gi,V beta,double& det) {
    V shift;
    EACH(i) {
        shift[i]=g[4*(i+1)];
        EACH(j) gamma[i][j]=g[4*(i+1)+j+1];
    }
    det=det_inverse(gamma,gi);
    EACH(i) beta[i]=dot(gi[i],shift);
    return dot(shift,beta)-g[0];
}

// d contains displacements, not wrapped positions. At the seam use the
// forward or backward edge in the lift, then divide by the label pitch.
__device__ inline double corner(int id,int side,int n,int nz,double dx,
                                const double* d,const Label& label,M F) {
    int k=id%nz;
    int ix=side>>2,iy=(side>>1)&1,iz=side&1;
    const int edge[3]={(1-2*ix)*n*nz,(1-2*iy)*nz,
        iz?(k==0?nz-1:-1):(k==nz-1?1-nz:1)};
    const double step[3]={label.pitch[ix],label.pitch[2+iy],dx};
    M Q;
    EACH(i) EACH(j) {
        double a=d[3*id+i],b=d[3*(id+edge[j])+i];
        double col=((side&(4>>j))?a-b:b-a)/step[j];
        Q[i][j]=(i==j?label.scale[j]:0.)+col*label.scale[j];
    }
    // Check the same column triple as Solid.corners before inversion.
    // The row expansion in det_inverse may round differently near a fold.
    double t=(Q[1][0]*Q[2][1]-Q[2][0]*Q[1][1])*Q[0][2]+
             (Q[2][0]*Q[0][1]-Q[0][0]*Q[2][1])*Q[1][2]+
             (Q[0][0]*Q[1][1]-Q[1][0]*Q[0][1])*Q[2][2];
    if(!(t>0.))return 0.;
    return det_inverse(Q,F);
}

__device__ inline void stiffness(const M F,const Label& label,double sign,M K) {
    V rho;
    EACH(i) rho[i]=3.*label.w+sign*label.coeff[i];
    EACH(i) for(int j=0;j<=i;++j) {
        K[i][j]=K[j][i]=F[0][i]*(rho[0]*F[0][j])+F[1][i]*(rho[1]*F[1][j])
                           +F[2][i]*(rho[2]*F[2][j]);
    }
}

extern "C" __global__ void mass(int count,int n,int nz,double dx,const Label* labels,
        const double* d,const double* g,const double* heat,double* D,double* b,
        double* r,int* error) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    double sign=id<count/2?1.:-1.;
    const Label& label=labels[(id/nz)%(n*n)];
    M gamma,gi,avg={}; V beta,shift={};
    double det,rest=0.;
    double a2=metric(g+16*id,gamma,gi,beta,det);
    if(!(gamma[0][0]>0. && gamma[0][0]*gamma[1][1]>gamma[0][1]*gamma[1][0]
            && det>0. && a2>0.)) {atomicOr(error,1);return;}
    if(!(heat[id]>=0. && isfinite(heat[id]))) {atomicOr(error,2);return;}
    #pragma unroll 1
    for(int side=0;side<8;++side) {
        double weight=label.weight[side];
        if(weight==0.)continue;
        M F,K;
        double jac=corner(id,side,n,nz,dx,d,label,F);
        if(!(jac>0. && isfinite(jac))) {atomicOr(error,4);return;}
        stiffness(F,label,sign,K);
        double measure=jac*sqrt(det*a2);
        EACH(i) {
            V row;
            EACH(j) {
                row[j]=(3.*sign*label.w/measure)*gamma[i][j]+(sign*measure/a2)*K[i][j];
                avg[i][j]+=weight*row[j];
            }
            shift[i]+=weight*dot(row,beta);
        }
        rest+=weight*(6.*sign*label.w+sign*heat[id]);
    }
    EACH(i) {
        b[3*id+i]=shift[i];
        EACH(j) D[9*id+3*i+j]=avg[i][j];
    }
    r[id]=rest;
}

// CFL for the current corner. The diagonal reference map is known exactly.
__device__ inline double bound(const M F,const M gi,const V z,const Label& label,
                              int side,double dx,double a2) {
    V pitch={label.pitch[side>>2],label.pitch[2+((side>>1)&1)],dx};
    M A,B,C;
    double adv=0.;
    EACH(i) {
        EACH(j) A[i][j]=label.scale[i]*F[i][j]/pitch[i];
        adv+=fabs(contiguous(A[i],z));
        EACH(j) B[i][j]=__fma_rn(A[i][2],gi[2][j],
                      __fma_rn(A[i][1],gi[1][j],A[i][0]*gi[0][j]));
    }
    EACH(i) EACH(j) C[i][j]=fabs(__fma_rn(B[i][2],A[j][2],
                        __fma_rn(B[i][1],A[j][1],B[i][0]*A[j][0])));
    double w=((C[0][0]+C[0][1])+(C[0][2]+C[1][0]))+
             ((C[1][1]+C[1][2])+(C[2][0]+C[2][1]))+C[2][2];
    return adv+sqrt(a2*w);
}

extern "C" __global__ void action(int count,int n,int nz,double dx,const Label* labels,
        const double* d,const double* g,const double* heat,const double* velocity,
        const double* proper,const double* ref,double* L,double* p,double* dQ,double* dg,
        double* edges,double* info,int* error) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    double sign=id<count/2?1.:-1.;
    const Label& label=labels[(id/nz)%(n*n)];
    M gamma,gi,H,R; V beta,z,u,q;
    const double* v=velocity+3*id;
    double det;
    double a2=metric(g+16*id,gamma,gi,beta,det);
    if(!(heat[id]>=0. && isfinite(heat[id]))) {atomicOr(error,2);return;}
    // At extreme boosts the common Legendre code uses two Gram products
    // instead of the trace below. Request that exact implementation.
    if(proper[id]*proper[id]*4096.<a2) {atomicOr(error,8);return;}
    EACH(i) {
        z[i]=v[i]+beta[i];
        q[i]=z[i]/a2;
    }
    V speed;
    EACH(i) {
        u[i]=dot(gamma[i],z);
        speed[i]=contiguous(gamma[i],z);
        EACH(j) {
            H[i][j]=gi[i][j]-z[i]*q[j];
            R[i][j]=gi[i][j]-q[i]*beta[j];
        }
    }
    double s=a2-dot(z,u),v2=contiguous(z,speed)/a2,clock=a2*(1.-v2);
    if(!(s>0. && v2<1.)) {atomicOr(error,16);return;}
    double root=sqrt(s),rest=6.*label.w+heat[id];
    double least=1.7976931348623157e308,rate=0.;
    double value=0.,stress[4][4]={};
    V momentum={}; M grad={};
    #pragma unroll 1
    for(int side=0;side<8;++side) {
        double weight=label.weight[side];
        if(weight==0.)continue;
        M F,K,flux,KR;
        V Kq;
        double jac=corner(id,side,n,nz,dx,d,label,F);
        if(!(jac>0. && isfinite(jac))) {atomicOr(error,4);return;}
        least=fmin(least,jac);
        rate=fmax(rate,bound(F,gi,z,label,side,dx,a2));
        stiffness(F,label,sign,K);
        double measure=jac*sqrt(det*a2);
        double trace=0.;
        EACH(i) {
            Kq[i]=dot(K[i],q);
            EACH(j) trace+=K[i][j]*H[i][j];
        }
        double bulk=3.*label.w/measure;
        double pressure=.5*(measure*trace-bulk*s);
        double dust=rest/root+bulk;
        value+=weight*(-sign*(rest*root+.5*(bulk*s+measure*trace)));
        EACH(i) {
            momentum[i]+=weight*(sign*(dust*u[i]+measure*Kq[i]));
            EACH(j) {
                flux[i][j]=measure*(K[i][0]*H[0][j]+K[i][1]*H[1][j]+K[i][2]*H[2][j]);
                KR[i][j]=K[i][0]*R[0][j]+K[i][1]*R[1][j]+K[i][2]*R[2][j];
            }
            flux[i][i]-=pressure;
        }
        double half=.5*sign;
        stress[0][0]+=weight*(half*(dust+measure*dot(q,Kq)+pressure/a2));
        EACH(i) {
            double cross=dust*v[i]+measure*(R[0][i]*Kq[0]+R[1][i]*Kq[1]+R[2][i]*Kq[2])
                         -pressure/a2*beta[i];
            stress[i+1][0]+=weight*(half*cross);
            EACH(j) {
                double x=sign*dot(flux[i],F[j]);
                grad[i][j]+=weight*x;
                if(edges) edges[(9*side+3*i+j)*count+id]=
                   (x-ref[9*id+3*i+j])*(weight*label.volume)*label.scale[j];
            }
            for(int j=0;j<=i;++j) {
                double gij=gi[i][j]-beta[i]*(beta[j]/a2);
                double rk=R[0][i]*KR[0][j]+R[1][i]*KR[1][j]+R[2][i]*KR[2][j];
                stress[i+1][j+1]+=weight*(half*(dust*(v[i]*v[j])+measure*rk-pressure*gij));
            }
        }
    }
    L[id]=value;
    EACH(i) {
        p[3*id+i]=momentum[i];
        EACH(j) dQ[9*id+3*i+j]=grad[i][j];
    }
    #pragma unroll
    for(int i=0;i<4;++i)for(int j=0;j<=i;++j)
        dg[16*id+4*i+j]=dg[16*id+4*j+i]=stress[i][j];
    info[5*id]=rate; info[5*id+1]=clock; info[5*id+2]=v2;
    info[5*id+3]=least; info[5*id+4]=least*sqrt(det*a2/clock);
}

// Each open edge belongs to the two vertices in its direction. Traverse
// the eight incident corners in the same order as the forward quadrature.
extern "C" __global__ void adjoint(int count,int n,int nz,double dx,const Label* labels,
                                  const double* edges,double* result) {
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=count)return;
    int y=(id/nz)%n,x=(id/nz/n)%n,z=id%nz;
    int next=z==nz-1?1-nz:1,prev=z==0?nz-1:-1;
    const Label& label=labels[x*n+y];
    V xm={},xp={},ym={},yp={},zm={},zp={};
    #pragma unroll 1
    for(int side=0;side<8;++side) {
        int i=side>>2,j=(side>>1)&1,k=side&1;
        EACH(t) {
            const double* f=edges+(9*side+3*t)*count+id;
            if(y>=j && y<n-1+j) {
                if(x>0)xm[t]+=f[(i-1)*n*nz];
                if(x<n-1)xp[t]+=f[i*n*nz];
            }
            if(x>=i && x<n-1+i) {
                if(y>0)ym[t]+=f[count+(j-1)*nz];
                if(y<n-1)yp[t]+=f[count+j*nz];
                if(y>=j && y<n-1+j) {
                    zm[t]+=f[2*count+(k?0:prev)];
                    zp[t]+=f[2*count+(k?next:0)];
                }
            }
        }
    }
    EACH(t) {
        double f=(zm[t]-zp[t])/dx;
        if(x>0)f+=xm[t]/label.pitch[1];
        if(x<n-1)f-=xp[t]/label.pitch[0];
        if(y>0)f+=ym[t]/label.pitch[3];
        if(y<n-1)f-=yp[t]/label.pitch[2];
        result[3*id+t]=f/label.volume;
    }
}
