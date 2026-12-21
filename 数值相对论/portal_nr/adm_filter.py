"""Variational meridional filter for the packed ADM matter transfer.

With dual volumes V, L is the three-point Laplacian. The interior rows
have W_i = 1/(s_i max(s_{i-1},s_i,s_{i+1})), s_i = 4/(h_- h_+).
At either end W=0, while the outer L uses the actual receiving dual
volume. Thus V F = V - f L^T V W L on the finite interval. For uniform
spacing the interior multiplier is 1-f sin^4(theta/2). Space and time
channels use the same linear map. The corresponding ADM action densities
must go through the weighted adjoint *before* the nodal Jacobian.
"""
import numpy as np


def strength(q):
    f=float((q.info.get('continuous') or {}).get('filter',0.))
    if not 0. <= f <= 1.:
        raise ValueError('ADM filter strength must lie between zero and one')
    return f


def _coefficients(axis,guard,h,f):
    """Four off-center weights in the order -2,-1,+1,+2."""
    delta=np.diff(axis)
    sl=slice(guard,len(axis)-guard)
    hm=np.r_[h,delta][sl]
    hp=np.r_[delta,h][sl]
    a=2./(hm*(hm+hp))
    b=2./(hp*(hm+hp))
    s=2.*(a+b)
    w=np.zeros_like(s)
    w[1:-1]=f/(s[1:-1]*np.maximum(np.maximum(s[:-2],s[2:]),s[1:-1]))
    t=w*(a+b)
    return np.column_stack((-a*np.r_[0.,(w*a)[:-1]],a*(t+np.r_[0.,t[:-1]]),
                            b*(t+np.r_[t[1:],0.]),-b*np.r_[(w*b)[1:],0.]))


def weights(q):
    return tuple(_coefficients(axis,guard,h,strength(q)) for axis,guard,h in
                 zip((q.x,q.y),q.info['rim']['limits'],(q.dx,q.dy)))


def apply_cpu(q,data):
    """In-place on encoded grid channels, preserving all unpacked cells."""
    if not strength(q):return
    i,j=q.info['rim']['limits']
    compact=data[:,i:len(q.x)-i,j:len(q.y)-j]
    for axis,w in enumerate(weights(q),1):
        for dst in np.moveaxis(compact,axis,1):
            src=dst.copy()
            for col,step in enumerate((-2,-1,1,2)):
                a=slice(-step,None) if step<0 else slice(None,-step)
                b=slice(None,step) if step<0 else slice(step,None)
                dst[a]+=w[a,col,None,None]*(src[b]-src[a])


def _dimensions(q):
    i,j=q.info['rim']['limits']
    x,y=len(q.x)-2*i,len(q.y)-2*j
    return x,y,x*y*q.c.nz


def device_bytes(q):
    if not strength(q):return 0
    x,y,n=_dimensions(q)
    return 8*(4*(x+y)+(20*n if 2*n>q.gn else 0))


class Transfer:
    """Share a stage's scratch with constraint control, never its inputs."""
    def __init__(self,s,module):
        if __package__:from .solver import cp
        else:from solver import cp
        q=s.mesh
        x,y,self.n=_dimensions(q)
        self.coeff=cp.asarray(np.concatenate(weights(q)))
        self.extra=cp.empty((20,self.n),cp.float64) if 2*self.n>q.gn else None
        self.scratch=s.feedback.force.workspace
        self.channels=min(20,self.scratch.size//self.n)
        if not self.channels:raise ValueError('ADM filter has no stage workspace')
        self.kernel=module.get_function('filter_adm')
        self.unpull=module.get_function('unpull_adm')

    def apply(self,data,dual=False):
        # Reverse the order for the adjoint. Each directional filter is
        # self-adjoint with the actual nodal areas, including the endpoints.
        count=10 if dual else 20
        for first in range(0,count,self.channels):
            grid=((self.n+127)//128,min(count-first,self.channels))
            for back in (0,1):
                self.kernel(grid,(128,),(data,self.scratch,self.coeff,
                            np.int32(first),np.int32(back),np.int32(dual)))

    def deposit(self,s,init):
        self.apply(s.T,dual=True)
        s.launch(self.unpull,self.n,(s.T,s.restT,s.U,s.adm_ref,np.int32(init)))
