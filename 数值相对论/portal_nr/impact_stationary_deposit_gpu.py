"""Ordered deposition on 2×2×2 spline tiles. Read only the support rectangle."""
import numpy as np
from numba import njit
if __package__:
    from .solver import cp
else:
    from solver import cp


@njit(cache=not __package__,nogil=True)
def _tiles(x,origin,h,nx,ny,nz):
    # A three-cell spline intersects exactly two consecutive two-cell
    # tiles per direction. Append the eight tile jobs in label order.
    a,b,c=(nx+1)//2,(ny+1)//2,(nz+1)//2
    ptr=np.zeros(a*b*c+1,np.int32)
    code=np.empty(len(x),np.int32)
    base=np.empty(len(x),np.int32)
    frac=np.empty((len(x),3))
    x0,y0,x1,y1=nx,ny,0,0
    for i in range(len(x)):
        p=(x[i,0]-origin[0])/h
        q=(x[i,1]-origin[1])/h
        r=(x[i,2]-origin[2])/h
        j,k,l=int(np.floor(p+.5)),int(np.floor(q+.5)),int(np.floor(r+.5))
        if not (1<=j<nx-1 and 1<=k<ny-1 and 1<=l<nz-1):
            raise ArithmeticError('exterior donor unavailable')
        x0,y0,x1,y1=min(x0,j-1),min(y0,k-1),max(x1,j+2),max(y1,k+2)
        frac[i,0],frac[i,1],frac[i,2]=p-j,q-k,r-l
        code[i]=(j<<20)|(k<<10)|l
        cell=(((j-1)//2)*b+(k-1)//2)*c+(l-1)//2
        base[i]=cell
        for dx in range(2):
            for dy in range(2):
                s=cell+dx*b*c+dy*c
                ptr[s+1]+=1
                ptr[s+2]+=1
    for j in range(len(ptr)-1):ptr[j+1]+=ptr[j]
    jobs=np.empty(len(x)*8,np.int32)
    cursor=ptr.copy()
    for i in range(len(x)):
        for dx in range(2):
            for dy in range(2):
                s=base[i]+dx*b*c+dy*c
                jobs[cursor[s]]=i
                jobs[cursor[s+1]]=i
                cursor[s]+=1
                cursor[s+1]+=1
    return ptr,jobs,frac,code,x0,y0,x1,y1


_CODE=r"""
extern "C" __global__ void weights(const double *frac,double *w,int n){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=n)return;
    double d=frac[id],a=.5-d,b=.5+d;
    w[3*id]=.5*(a*a);
    w[3*id+1]=.75-d*d;
    w[3*id+2]=.5*(b*b);
}
extern "C" __global__ void deposit(const int *ptr,const int *jobs,const int *nodes,
    const double *w,const double *stress,int count,int y,int z,
    int x0,int y0,int x1,int y1,double *out){
    int t=(blockIdx.x*blockDim.x+threadIdx.x)>>5;
    if(t>=count||ptr[t]==ptr[t+1])return;
    // One warp owns eight cells, four columns per cell.
    int p=(threadIdx.x&31)>>2,c=threadIdx.x&3;
    int ny=(y+1)/2,nz=(z+1)/2;
    int i=2*(t/(ny*nz))+(p>>2),j=2*(t/nz%ny)+(p>>1&1),k=2*(t%nz)+(p&1);
    if(i<x0||i>=x1||j<y0||j>=y1||k>=z)return;
    double v[4]={};
    for(int a=ptr[t];a<ptr[t+1];a++){
        int b=jobs[a],d=nodes[b];
        int l=i+1-(d>>20),m=j+1-((d>>10)&1023),n=k+1-(d&1023);
        if((unsigned)l<3&&(unsigned)m<3&&(unsigned)n<3){
            double f=w[9*b+l]*w[9*b+3+m]*w[9*b+6+n];
            #pragma unroll
            for(int q=0;q<4;q++)v[q]+=stress[16*b+4*q+c]*f;
        }
    }
    int plane=(i-x0)*(y1-y0)+(j-y0);
    int at=k>=2&&k<z-2?plane*(z-4)+k-2:((x1-x0)*(y1-y0)*(z-4)+plane*4+(k<2?k:k-z+4));
    #pragma unroll
    for(int q=0;q<4;q++)out[at*16+4*q+c]=v[q];
}
extern "C" __global__ void fold(double *out,int planes,int z){
    int id=blockIdx.x*blockDim.x+threadIdx.x;
    if(id>=64*planes)return;
    int k=(id>>4)&3;
    int plane=id>>6;
    int at=plane*z+(k<2?z+k-2:k-2);
    out[16*at+(id&15)]+=out[16*planes*z+id];
}
"""
_module=cp.RawModule(code=_CODE,options=('--fmad=false',))


def _launch(name,count,*args):
    _module.get_function(name)(((count+127)//128,),(128,),args)


def gpu_deposit(shape,points,h,origin,stress,*,device=False):
    nx,ny,nz=shape
    if not len(points):return (cp if device else np).zeros((nx,ny,nz,4,4),np.float64)
    if not (4<=nz<=1020 and nx<=1024 and ny<=1024 and nx*ny*(nz+4)<2**27):
        raise ValueError('unsupported GPU tile dimensions')
    if points.shape!=(len(points),3) or stress.size!=16*len(points):
        raise ValueError('expected a four-tensor per material vertex')
    # Upload the stress before constructing the tile list. The next
    # kernel remains on the caller's CUDA stream, including the halo.
    values=cp.asarray(stress,dtype=cp.float64,order='C')
    data=cp.zeros((nx*ny*(nz+4),4,4),cp.float64) if device else None
    ptr,jobs,frac,code,x0,y0,x1,y1=_tiles(points,origin,h,nx,ny,nz+4)
    weights=cp.empty((len(points),9),cp.float64)
    _launch('weights',3*len(points),cp.asarray(frac),weights,np.int32(3*len(points)))
    if device:x0,y0,x1,y1=0,0,nx,ny
    n=(x1-x0)*(y1-y0)
    if data is None:data=cp.zeros((n*(nz+4),4,4),cp.float64)
    _launch('deposit',32*(len(ptr)-1),cp.asarray(ptr),cp.asarray(jobs),cp.asarray(code),weights,
            values,
            *map(np.int32,(len(ptr)-1,ny,nz+4,x0,y0,x1,y1)),data)
    _launch('fold',64*n,data,np.int32(n),np.int32(nz))
    if device:return data[:n*nz].reshape(nx,ny,nz,4,4)
    out=np.zeros((nx,ny,nz,4,4))
    out[x0:x1,y0:y1]=data[:n*nz].get().reshape(x1-x0,y1-y0,nz,4,4)
    return out

