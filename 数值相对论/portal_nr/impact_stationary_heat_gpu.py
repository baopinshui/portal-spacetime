"""Deterministic periodic thermal stress, one warp owns each overlapping tile."""
import numpy as np
from numba import njit
if __package__:
    from .solver import cp
    from . import impact_bond as bond
    from .impact_stationary_heat import _slabs
else:
    from solver import cp
    import impact_bond as bond
    from impact_stationary_heat import _slabs


@njit(cache=not __package__,nogil=True)
def _group(x,y,origin,h,n,z,a,b,c,width=None):
    """Linear paths visit spline centres between their endpoint centres.
    Stable binning gives each destination its original FP64 accumulation order.
    """
    m=n if width is None else width
    nx,ny,nz=(n+a-1)//a,(m+b-1)//b,(z+c-1)//c
    ptr=np.zeros(nx*ny*nz+1,np.int32)
    ij=np.empty((len(x),6),np.int32)
    off=np.zeros(len(x)+1,np.int32)
    for i in range(len(x)):
        visits=0
        for d in range(3):
            start=(x[i,d]-origin[d])/h
            end=start+(y[i,d]-x[i,d])/h
            j,k=int(np.floor(start+.5)),int(np.floor(end+.5))
            visits+=abs(j-k)
            lo,hi=min(j,k)-1,max(j,k)+1
            if d==2:
                # _transfer wraps the head and retains the lifted endpoint.
                if j<1 or j>=z-1:return None
                ij[i,4],ij[i,5]=_slabs(lo,hi,z,nz,nz*c)
            else:
                if lo<0 or hi>=(n,m)[d]:return None
                size=(a,b)[d]
                ij[i,2*d],ij[i,2*d+1]=lo//size,hi//size
        off[i+1]=off[i]+6+4*visits
        i0,i1,j0,j1,k0,k1=ij[i]
        if (1+i1-i0)*(1+j1-j0)*(1+k1-k0)>65536:return None
        for ii in range(i0,i1+1):
            for jj in range(j0,j1+1):
                for kk in range(k0,k1+1):ptr[(ii*ny+jj)*nz+kk%nz+1]+=1
    # Strongly stretched bonds can span many voxels. Their pointwise
    # CPU quadrature has bounded scratch and avoids a large tile list.
    for i in range(len(ptr)-1):
        ptr[i+1]+=ptr[i]
        if ptr[i+1]>40*len(x):return None
    if off[-1]>24*len(x):return None
    jobs=np.empty(ptr[-1],np.int32)
    cursor=ptr.copy()
    for i in range(len(x)):
        i0,i1,j0,j1,k0,k1=ij[i]
        for ii in range(i0,i1+1):
            for jj in range(j0,j1+1):
                for kk in range(k0,k1+1):
                    cell=(ii*ny+jj)*nz+kk%nz
                    jobs[cursor[cell]]=i
                    cursor[cell]+=1
    return ptr,jobs,off


_CODE=r"""
__device__ __constant__ double gauss[4]={GAUSS};
__device__ __constant__ double weight[4]={WEIGHT};
struct Sample {
    int2 cell;
    double x[3],y[3],z[3];
};
__device__ int basis(double x,double s,double *w){
    int k=(int)floor(x+.5);
    double u=x-k;
    w[0]=s*(.5*((.5-u)*(.5-u)));
    w[1]=s*(.75-u*u);
    w[2]=s*(.5*((.5+u)*(.5+u)));
    return k;
}
__device__ void sample(Sample *out,double x,double y,double z,double scale,int period){
    int i=basis(x,scale,out->x);
    int j=basis(y,1.,out->y);
    int k=basis(z,1.,out->z);
    if(k<1||k>=period+5){
        k=(k-3)%period;
        k+=k<0?period+3:3;
    }
    out->cell=make_int2((i<<16)+j,k);
}
extern "C" __global__ void prepare(const double *x,const double *y,const double *J,
    const int *offset,int n,int period,double ox,double oy,double oz,double h,double scale,
    Sample *samples,int *used,double *tensor){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    x+=3*i;y+=3*i;J+=3*i;
    double o[3]={ox,oy,oz},head[3],step[3],knot[3],spacing[3];
    int base=offset[i];
    int crossed=(offset[i+1]-base-6)/4;
    #pragma unroll
    for(int d=0;d<3;d++){
        double r=y[d]-x[d];
        head[d]=(x[d]-o[d])/h;step[d]=r/h;
        #pragma unroll
        for(int j=0;j<3;j++)tensor[9*i+3*j+d]=(-scale*J[j])*r;
        if(r==0.)knot[d]=spacing[d]=2.;
        else{
            knot[d]=(floor(head[d]+.5)+(r>0.?.5:-.5)-head[d])/step[d];
            spacing[d]=1./fabs(step[d]);
        }
    }
    double X=head[0],Y=head[1],Z=head[2],start=0.;
    int pos=base;
    sample(samples+pos++,X,Y,Z,-1.,period);
    for(int l=0;l<=crossed;l++){
        int d=knot[1]<knot[0]?1:0;
        if(knot[2]<knot[d])d=2;
        double stop=l==crossed?1.:fmin(1.,knot[d]);
        if(stop>start){
            double mid=.5*(stop+start),rad=.5*(stop-start);
            #pragma unroll
            for(int j=0;j<4;j++){
                double s=mid+rad*gauss[j];
                sample(samples+pos++,X+s*step[0],Y+s*step[1],Z+s*step[2],rad*weight[j],period);
            }
        }
        start=stop;
        knot[d]+=spacing[d];
    }
    sample(samples+pos++,X,Y,Z,1.,period);
    used[i]=pos;
}
#define A 2
#define B 2
#define C 2
extern "C" __global__ void scatter(const int *ptr,const int *jobs,const int *offset,
        const int *used,const Sample *samples,const double *tensor,int n,int m,int z,int tiles,double *raw){
    int t=(blockIdx.x*blockDim.x+threadIdx.x)>>5;
    int lane=(threadIdx.x&31)/3, row=(threadIdx.x&31)%3;
    if(t>=tiles||lane>=A*B*C||ptr[t]==ptr[t+1])return;
    int ny=(m+B-1)/B,nz=(z+C-1)/C;
    int i=t/(ny*nz)*A+lane/(B*C);
    int j=t/nz%ny*B+lane/C%B;
    int k=t%nz*C+lane%C;
    if(i>=n||j>=m||k>=z)return;
    int at=((i*m+j)*z+k)*9;
    double value[3];
    #pragma unroll
    for(int p=0;p<3;p++)value[p]=raw[at+3*row+p];
    int end=ptr[t+1];
    for(int pos=ptr[t];pos<end;pos++){
        int u=jobs[pos];
        double f[3];
        #pragma unroll
        for(int p=0;p<3;p++)f[p]=tensor[u*9+row*3+p];
        int last=used[u];
        for(int s=offset[u];s<last;s++){
            const Sample *a=samples+s;
            int2 id=a->cell;
            int di=i+1-(id.x>>16),dj=j+1-(id.x&65535),dk=k+1-id.y;
            if((unsigned)di<3&&(unsigned)dj<3&&(unsigned)dk<3){
                double w=a->x[di]*a->y[dj]*a->z[dk];
                #pragma unroll
                for(int p=0;p<3;p++)value[p]+=w*f[p];
            }
        }
    }
    #pragma unroll
    for(int p=0;p<3;p++)raw[at+3*row+p]=value[p];
}
extern "C" __global__ void fold(const double *raw,int total,int z,double *out){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=total)return;
    int k=i%z;
    const double *a=raw+9*(i/z*(z+6)+k+3);
    double u[9];
    #pragma unroll
    for(int p=0;p<9;p++){
        u[p]=a[p];
        if(k<3)u[p]+=a[z*9+p];
        if(k>=z-3)u[p]+=a[-z*9+p];
    }
    #pragma unroll
    for(int p=0;p<16;p++){
        int j=p/4-1,l=p%4-1;
        out[16*i+p]=(j>=0&&l>=0)?.5*(u[3*j+l]+u[3*l+j]):0.;
    }
}
"""
_CODE=_CODE.replace('GAUSS',','.join(map(str,bond._X.tolist()))).replace('WEIGHT',','.join(map(str,bond._W.tolist())))
_module=cp.RawModule(code=_CODE,options=('--fmad=false',))


def _launch(name,count,*args):
    _module.get_function(name)(((count+127)//128,),(128,),args)


def _batches(bonds,capacity=65536):
    parts=[]
    count=0
    for x,y,J in bonds:
        start=0
        while start<len(x):
            stop=min(start+capacity-count,len(x))
            parts.append((x[start:stop],y[start:stop],J[start:stop]))
            count+=stop-start
            if count==capacity:
                yield parts
                count=0
                parts=[]
            start=stop
    if parts:yield parts


def stress(grid,bonds,*,device=False):
    """Use the same signed 4-point rule as impact_bond._integrate.

    Each warp owns a 2×2×2 tile. Three lanes per vertex update the
    three rows independently. Preserve path order across batches, both
    endpoint corrections, then fold the angular halo and symmetrize.
    """
    n,z,h=grid.size,grid.nz,grid.dx
    n,m,z=getattr(grid,'shape',(n,n,z))
    origin=grid.origin-np.array([0.,0.,3*h])
    scale=1./(grid.rim.h**2*h**3)
    raw=cp.zeros((n,m,z+6,3,3),cp.float64)
    for rows in _batches(bonds):
        x,y,J=(np.ascontiguousarray(np.concatenate(part),np.float64) for part in zip(*rows))
        layout=_group(x,y,origin,h,n,z+6,2,2,2,m)
        if layout is None:return None
        ptr,jobs,off=layout
        count=len(x)
        samples=cp.empty((int(off[-1]),10),cp.float64)
        used=cp.empty(count,cp.int32)
        tensor=cp.empty((count,9),cp.float64)
        offset=cp.asarray(off)
        _launch('prepare',count,cp.asarray(x),cp.asarray(y),cp.asarray(J),offset,np.int32(count),np.int32(z),
                *origin,np.float64(h),np.float64(scale),samples,used,tensor)
        _launch('scatter',32*(len(ptr)-1),cp.asarray(ptr),cp.asarray(jobs),offset,used,samples,
                tensor,np.int32(n),np.int32(m),np.int32(z+6),np.int32(len(ptr)-1),raw)
        del samples,used,tensor,offset
    out=cp.empty((n,m,z,4,4),cp.float64)
    _launch('fold',n*m*z,raw,np.int32(n*m*z),np.int32(z),out)
    return out if device else out.get()

