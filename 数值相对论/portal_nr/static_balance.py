"""Discrete exact-equilibrium subtraction on a *fixed*, comoving collar.

The known reference is U=0, M=0. Evaluate the ordinary physical stage once
on that state. Subtract only its nonzero gravitational round-off remainder
from every subsequent h*F, independent of the live state. Neither the raw
stress, the matter RHS, nor an accepted field is ever overwritten. This
operator leaves the Jacobian of the physical semi-discretization intact.
It cannot stabilize an unstable physical or discrete mode.

Use after a pure checked stage (coefficient 0), before RK accumulation.
The same fixed dt, coordinate frame and frozen slicing are required.
"""
import numpy as np
if __package__:
    from .solver import cp
else:
    from solver import cp

_subtract=cp.RawKernel(r"""
extern "C" __global__ void balanced_rhs(double *rhs,const double *ref,int size){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<size)rhs[i]-=ref[i];
}
""","balanced_rhs")

class Balance:
    def __init__(self,s):
        q=s.mesh
        if 'atlas' in q.info or s.step or q.info.get('times')!=[0.]:
            raise ValueError("need the new, isolated reference collar at time zero")
        if s.c.amp!=0. or np.any(s.U.get()) or np.any(s.M.get()):
            raise ValueError("generic initial data cannot be treated as equilibrium")
        sl=q.info.get('slicing')
        if sl and sl['start']+sl['rise']>0.:
            raise ValueError("freeze the slicing coefficients before reference assembly")
        self.mesh=q
        self.dt=s.dt
        self.gauge=s.gauge_args()
        self.feedback=s.feedback
        s.stage(a=0.,check=True,measure_cfl=True)
        s._check('reference balance')
        if np.any(s.Macc.get()) or np.any(s.Gacc[:10].get()):
            raise ValueError("material or kinematic RHS does not balance at rest")
        self.reference=cp.empty_like(s.Gacc[10:])
        self.reference[:]=s.Gacc[10:]
        self.seed=float(abs(self.reference.get()).max()/s.dt)
        if not np.isfinite(self.seed) or self.seed>1.e-8:
            raise FloatingPointError("reference gravity residual exceeds roundoff budget")

    def apply(self,s):
        """Subtract the reference h*F after a pure stage and before accumulation."""
        if (s.mesh is not self.mesh or s.feedback is not self.feedback or
                s.dt!=self.dt or s.mesh.dt!=self.dt or s.gauge_args()!=self.gauge):
            raise ValueError("stale static balance reference")
        n=self.reference.size
        _subtract(((n+255)//256,),(256,),(s.Gacc[10:],self.reference,np.int32(n)))
