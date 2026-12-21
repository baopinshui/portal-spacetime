"""Binary64 material reference frames on the fixed collar.

Keep the certified meridian solve, platform trigonometric functions and
irregular portal crossings in the host atlas. Transfer the nonzero rows
of the clock and flow jets. Apply the two time shifts, metric pullbacks,
opposite-disk retiming and full spatial derivatives directly on device.
"""
from types import SimpleNamespace
import numpy as np
if __package__:
    from . import impact_stationary_map as base
    from .solver import cp
else:
    import impact_stationary_map as base
    from solver import cp


_CODE=r"""
struct M {
    double a[4][4];
    // The two anchor clocks have J=I+e0*d^T. For a continuation through
    // the opposite cut J00 is not necessarily one. Vectors t contain the
    // entire first row. Each matrix product retains the original ordering.
    __device__ void tilt(const double t[4]){
        #pragma unroll
        for(int j=0;j<4;j++){
            double c=a[0][j];
            #pragma unroll
            for(int i=1;i<4;i++) a[i][j]+=t[i]*c;
            a[0][j]=t[0]*c;
        }
        #pragma unroll
        for(int i=0;i<4;i++){
            double c=a[i][0];
            #pragma unroll
            for(int j=1;j<4;j++) a[i][j]+=c*t[j];
            a[i][0]=c*t[0];
        }
    }
    __device__ void extra(const double h[4],const double row[4]){
        #pragma unroll
        for(int i=0;i<4;i++)for(int j=0;j<4;j++)
            a[i][j]+=h[i]*row[j]+h[j]*row[i];
    }
    __device__ void scale(double b,int k){
        #pragma unroll
        for(int i=0;i<4;i++) a[3][i]*=b;
        #pragma unroll
        for(int i=0;i<4;i++) a[i][3]*=b;
        if(k==3){
            #pragma unroll
            for(int i=0;i<4;i++)for(int j=0;j<4;j++) a[i][j]*=b;
        }
    }
    __device__ void flow(const double v[4]){
        #pragma unroll
        for(int j=0;j<4;j++){
            double s=0.;
            #pragma unroll
            for(int i=0;i<4;i++) s=fma(v[i],a[i][j],s);
            a[0][j]=s;
        }
        #pragma unroll
        for(int i=0;i<4;i++){
            double s=0.;
            #pragma unroll
            for(int j=0;j<4;j++) s=fma(a[i][j],v[j],s);
            a[i][0]=s;
        }
    }
};
__device__ __forceinline__ void row(double w[4],const double t[4]){
    #pragma unroll
    for(int j=1;j<4;j++) w[j]+=w[0]*t[j];
    w[0]*=t[0];
}

extern "C" __global__ void velocity(double *p,int n,int jet,int *bad){
    int m=blockIdx.x*blockDim.x+threadIdx.x;
    if(m>=n)return;
    #define Q(col) p[(col)*n+m]
    int l=jet?61:17;
    // The curved core, disk lifts and outer inertial transition already
    // have their physical frame. Other points use the meridian inverse.
    if(!Q(l))return;
    double x=Q(l+1),y=Q(l+2),z=Q(l+3),w=Q(l+4);
    double det=x*w-y*z;
    if(!(isfinite(det) && det!=0.)){atomicOr(bad,2);return;}
    double a=w/det,b=-y/det,c=-z/det,d=x/det;
    double u=b*Q(l+5),v=d*Q(l+5);
    Q(14)=u;Q(15)=v;
    if(jet){
        #pragma unroll
        for(int i=0;i<2;i++){
            double dr=-(Q(l+9+i)*u+Q(l+10+i)*v);
            double dz=-(Q(l+12+i)*u+Q(l+13+i)*v);
            dz+=Q(l+6)*Q(l+3+i)+Q(l+7)*Q(l+1+i);
            Q(50+4*i)=fma(b,dz,a*dr);
            Q(51+4*i)=fma(d,dz,c*dr);
        }
        Q(58)=b*Q(l+8);
        Q(59)=d*Q(l+8);
    }
    #undef Q
}

extern "C" __global__ void metric(const double *p,int n,double rate,int jet,
                                  double *out,int *bad){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    int k=id/n;
    if(k>jet*3)return;
    int m=id-k*n;
    #define Q(col) p[(col)*n+m]
    const double first[]={1.,Q(4),Q(5),0.}, second[]={1.,Q(6),Q(7),Q(8)};
    const double remote[]={Q(9),Q(10),Q(11),Q(12)}, v[]={Q(13),Q(14),Q(15),Q(16)};
    M a={};
    if(k!=3){
        const int l=k?17+4*(k-1):0;
        a.a[0][0]=k?0.:-1.;
        a.a[1][1]=Q(l);a.a[1][2]=a.a[2][1]=Q(l+1);
        a.a[2][2]=Q(l+2);a.a[3][3]=Q(l+3);
    }
    double r[4]={-1.,0.,0.,0.};
    a.tilt(first);
    if(k){
        row(r,first);
        double h[4]={0.,0.,0.,0.};
        if(k<3){h[1]=Q(24+k);h[2]=Q(25+k);}
        a.extra(h,r);
    }
    a.tilt(second);
    if(k){
        row(r,second);
        int j=28+3*(k-1);
        double h[]={0.,Q(j),Q(j+1),Q(j+2)};
        a.extra(h,r);
        r[3]*=rate;
    }else{
        // The clock changes have unit determinant. Since det(g)<0,
        // -g^00>0 is equivalent to a positive spatial principal minor.
        double b=a.a[1][1],c=a.a[1][2],d=a.a[1][3],e=a.a[2][2],f=a.a[2][3],h=a.a[3][3];
        double det=b*(e*h-f*f)+c*(d*f-c*h)+d*(c*f-d*e);
        if(!(det>0. && isfinite(det)))atomicOr(bad,1);
    }
    a.scale(rate,k);
    a.tilt(remote);
    if(k){
        row(r,remote);
        int j=37+4*(k-1);
        double h[]={Q(j),Q(j+1),Q(j+2),Q(j+3)};
        a.extra(h,r);
    }
    if(!k && jet){
        double *right=out+64*n+4*m;
        double s=0.;
        #pragma unroll
        for(int j=0;j<4;j++)s=fma(a.a[0][j],v[j],s);
        right[0]=s;
        #pragma unroll
        for(int j=1;j<4;j++)right[j]=a.a[0][j];
    }
    a.flow(v);
    double *dst=out+16*(k?n+3*m+k-1:m);
    #pragma unroll
    for(int i=0;i<4;i++)for(int j=0;j<4;j++)dst[4*i+j]=a.a[i][j];
    #undef Q
}
extern "C" __global__ void mixed(const double *p,int n,double *a){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=3*n)return;
    int k=id/n,m=id-k*n;
    const double *g=a+16*m;
    double *d=a+16*(n+3*m+k);
    // On the spatial rows g retains the right multiplication. The
    // first row of g_old*J was not retained, so read it from the metric pass.
    #pragma unroll
    for(int j=0;j<4;j++){
        double v=0.;
        #pragma unroll
        for(int i=0;i<4;i++)v=fma(p[(49+4*k+i)*n+m],i?g[4*i+j]:a[64*n+4*m+j],v);
        d[j]+=v;d[4*j]+=v;
    }
}
"""
_kernels=cp.RawModule(code=_CODE,options=('--fmad=false',))

def _pack(frame,x,gradient):
    n=len(x)
    r=frame.rim
    X=x@frame.grid.basis[1:,1:]
    prepared=SimpleNamespace(physical=X,meridian=r.meridian(X))
    q,rho,_,_=prepared.meridian
    mask=frame._mask(0,frame.s0,x,prepared)
    # Column-major packet, one warp at a time along the marker axis.
    data=np.zeros((76 if gradient else 23,n))
    G,d=base.bridge.geometry.metric(X[:,0]/r.h,X[:,1]/r.h,r.D)
    data[0:4]=G[1,1],G[1,2],G[2,2],G[3,3]
    data[4:6]=-r.pair.v*q[:,1:3].T
    if gradient:
        for i in (0,1):
            data[17+i*4:21+i*4]=d[i,1,1],d[i,1,2],d[i,2,2],d[i,3,3]
        data[17:25]/=r.h
        data[25:28]=-r.pair.v*q[:,3:6].T
    inv=1./r.pair.R
    phi=X[:,2]*inv
    sn=np.sin(phi)
    cs=np.cos(phi)*inv
    y=rho[:,0]*sn
    _,slope,curvature=r.slicing.profile(y)
    dy=np.stack((rho[:,1]*sn,rho[:,2]*sn,rho[:,0]*cs))
    data[6:9]=slope*dy
    if gradient:
        d2=data[28:37].reshape(3,3,n)
        d2[0,0],d2[0,1],d2[1,1]=rho[:,3:6].T*sn
        d2[0,2],d2[1,2]=rho[:,1:3].T*cs
        d2[2,2]=-y*inv**2
        d2[1,0],d2[2,0],d2[2,1]=d2[0,1],d2[0,2],d2[1,2]
        d2[:]=curvature*dy[None,:]*dy[:,None]+slope*d2
    data[9]=1.
    if mask.any():
        prepared.transfer=base.inset.jets(frame.grid,frame.s0,x[mask],
            meridian=tuple(a[mask] for a in prepared.meridian))
        C,D=prepared.transfer[-2:]
        data[9:13,mask]=C[:,0].T
        if gradient:data[37:49,mask]=D[:,0,1:].reshape(-1,12).T
    # Preserve the transcendental and polynomial evaluations used by
    # the original clock. The inverse meridian and gradient use FP64 on
    # the device, including both sides of the mixed velocity derivative.
    scale=frame.grid.basis[3,3]
    _,_,xi,valid=prepared.meridian
    phi=X[:,2]/r.pair.R
    sn=np.sin(phi)
    special=mask.copy()
    if frame.inertial:
        special|=valid&(abs(rho[:,0]*sn)>r.pair.R+r.pair.a)
    data[13]=1.
    if special.any():
        special_data=SimpleNamespace(physical=X[special],
            meridian=tuple(a[special] for a in prepared.meridian))
        if mask.any():special_data.transfer=prepared.transfer
        J,H=frame._jet(0,frame.s0,x[special],False,mask[special],1.,None,None,special_data)
        data[13:17,special]=J[:,:,0].T
        if gradient:data[49:61,special]=H[:,:,0,1:].transpose(0,2,1).reshape(-1,12).T
    active=valid&~special&(abs(xi[:,0])>r.atlas.core)
    flow=data[61 if gradient else 17:]
    flow[0]=active
    flow[1:3]=rho[:,1:3].T
    flow[3:5]=xi[:,1:3].T
    if active.any():
        rad=rho[active,0]
        side=np.where(X[active,0]<0.,-1.,1.)
        cos=np.cos(phi[active]);sine=sn[active]
        V,Lx,Y,Z,_=frame._axial(frame.s0,rad*sine,xi[active,0],side,
                              rad*cos+side*r.pair.b*.5)
        flow[5,active]=V
        if gradient:
            flow[6,active]=Z
            flow[7,active]=Y*sine+Lx*cos
            flow[8,active]=(Y*cos-Lx*sine)*rad*scale/r.pair.R
            flow[9:12]=rho[:,3:6].T
            flow[12:15]=xi[:,3:6].T
    return data


def sample(frame,x,value_only=False,device=False,drift=None):
    """The live fields are gathered separately at exactly these points."""
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=3 or not len(x) or not np.isfinite(x).all():
        raise ValueError('expected finite xyz')
    n=len(x)
    p=cp.asarray(_pack(frame,x,not value_only))
    out=cp.empty((16 if value_only else 68)*n,dtype=cp.float64)
    bad=cp.zeros(1,dtype=cp.int32)
    threads=128
    count=n if value_only else 4*n
    _kernels.get_function('velocity')(((n+threads-1)//threads,),(threads,),
        (p,np.int32(n),np.int32(not value_only),bad))
    _kernels.get_function('metric')(((count+threads-1)//threads,),(threads,),
        (p,np.int32(n),np.float64(frame.grid.basis[3,3]),np.int32(not value_only),out,bad))
    if not value_only:
        _kernels.get_function('mixed')(((3*n+threads-1)//threads,),(threads,),(p,np.int32(n),out))
    status=bad.get()[0]
    if status&2:raise ValueError('singular meridian on axial overlap')
    if status&1:
        raise ValueError('collar slicing is no longer spacelike')
    if drift is not None:
        # The thermal stencil needs exactly -J[i,0] at the same endpoint.
        drift.append(-p[14:17].get().T)
    a=out[:count*16]
    if not device:a=a.get()
    g=a[:16*n].reshape(n,4,4)
    if value_only:return g
    return g,a[16*n:].reshape(n,3,4,4)

