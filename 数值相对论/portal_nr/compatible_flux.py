"""Diagonal energy-flux compatibility shared by the two laboratory charts.

The integral I_i is an independently integrated unknown, dI_i/dt = delta
S^ii (no summation), with S^ab = sqrt(-g) T^ab. Applying the divergence
twice would yield C_i C_i I_i in the energy density rate. Replace just
this term with the three-point operator L_i used by the wave equation.
The identity L-C*C = -dx^2 L*L/4 holds on a uniform mesh. At grading
transitions use the actual operator difference, never a local dx proxy.
"""
import numpy as np


def match_energy(rate,integral,dx,*,operator=None):
    """Add sum_i (L_i - C_i*C_i) I_i to rate in place.

    Default layout is NumPy (nx,ny,nz) and (nx,ny,nz,3) with uniform dx
    and one integrated diagonal stress for each direction. The caller
    supplies a two-cell guard. A collar passes its cached CUDA operator
    and component-first arrays with its graded metric and periodic angle.
    """
    if operator is not None:
        operator(rate,integral)
        return
    if (rate.ndim!=3 or integral.shape!=rate.shape+(3,) or
            not np.isfinite(dx) or dx<=0.):
        raise ValueError('need a uniform grid and three diagonal stress histories')
    for i in range(3):
        row=np.moveaxis(integral[...,i],i,0)
        np.moveaxis(rate,i,0)[2:-2]-=np.diff(row,n=4,axis=0)/(4.*dx**2)


_CUDA=r"""
// C is the conservative centered difference in dual cell volumes.
__device__ __forceinline__ double defect(const double *a,int step,const double *x){
    double m=x[0]-x[-1],p=x[1]-x[0];
    double lap=2.*((a[step]-a[0])/p-(a[0]-a[-step])/m);
    double cc=(a[2*step]-a[0])/(x[2]-x[0])-(a[0]-a[-2*step])/(x[0]-x[-2]);
    return (lap-cc)/(p+m);
}
extern "C" __global__ void compatible(double *rate,const double *I,const double *xy){
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k>=GN)return;
    int i=k/(NY*Z),j=k/Z%NY,l=k%Z;
    if(i==0 || j==0 || i==NX-1 || j==NY-1)return;
    const double *a=I+2*GN+k;
    int p=(l+1==Z?1-Z:1),m=(l==0?Z-1:-1),pp=(l>=Z-2?2-Z:2),mm=(l<2?Z-2:-2);
    double x=-.25*((a[pp]-a[p])-(a[p]-a[0])-2.*((a[p]-a[0])-(a[0]-a[m]))
                    +((a[0]-a[m])-(a[m]-a[mm])))/(DZ*DZ);
    if(i>=2 && i<NX-2)x+=defect(I+k,NY*Z,xy+i);
    if(j>=2 && j<NY-2)x+=defect(I+GN+k,Z,xy+NX+j);
    rate[k]+=x;
}
"""


class CollarOperator:
    def __init__(self,q):
        if __package__:
            from .solver import cp
        else:
            from solver import cp
        self.q=q
        self.xy=cp.asarray(np.concatenate((q.x,q.y)),dtype=np.float64)
        self.kernel=cp.RawKernel(q.header+_CUDA,'compatible')

    def __call__(self,rate,integral):
        if (rate.shape!=self.q.shape or integral.shape!=(3,*self.q.shape) or
                not rate.flags.c_contiguous or not integral.flags.c_contiguous or
                rate.dtype!=np.float64 or integral.dtype!=np.float64):
            raise ValueError('need packed FP64 collar rate and integrated stresses')
        self.kernel(((self.q.gn+127)//128,),(128,),(rate,integral,self.xy))
