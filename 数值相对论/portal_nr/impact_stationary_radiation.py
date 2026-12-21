"""Outgoing boundary for an exterior carrying intrinsic tangential motion.

Let q=-beta+alpha gamma^{-1}n/sqrt(n gamma^{-1}n) be the outgoing
characteristic of the frozen principal symbol. Impose the Sommerfeld
condition (partial_s + q.grad + (q.n)/r) on the normal difference of
the metric rate V. Equivalently subtract the interior Sommerfeld
residual at equal tangential coordinates. The common acceleration
therefore comes from the actual GH equations, including the nonlinear
gauge and all tangential derivatives. A wave independent of the normal
coordinate satisfies this condition identically, even if V is large.

For a plane mode with nonzero normal wave number the extra normal
difference is a common factor in the incoming and outgoing symbols.
The ordinary outgoing condition is retained, without introducing an
artificial radiative loss of the shared tangential field.
"""
import numpy as np
if __package__:from . import impact_material as mat
else:import impact_material as mat


class Boundary:
    """Index geometry shared by every stage. The cone is evaluated live."""
    def __init__(self,site):
        self.edge=i=site.edge
        self.n=n=site.normal
        self.h=float(site.dx)
        step=np.sign(n).astype(np.int64)
        self.first=tuple(j-d for j,d in zip(i,step.T))
        self.second=tuple(j-2*d for j,d in zip(i,step.T))
        self.spacing=self.h*np.linalg.norm(step,axis=1)
        self.radius=np.linalg.norm(site.xyz[i],axis=1)
        if not (np.all(self.radius>0.) and np.all(self.spacing>0.)):
            raise ValueError('invalid exterior boundary')
        # On a box edge use the diagonal into the volume and advect
        # along the edge. Its two face normals are already accounted
        # for by this diagonal. A corner has no free transverse axis.
        self.tangent=tuple(np.flatnonzero(y==0) for y in n.T)

    def response(self,G,V,a):
        i,j,k=self.edge,self.first,self.second
        _,inv,beta,lapse,_=mat._metric(G[i])
        normal=mat._mv(inv,self.n)
        norm=mat._dot(self.n,normal)
        q=-beta+np.sqrt(lapse/norm)[:,None]*normal
        speed=mat._dot(q,self.n)
        if not np.all(speed>0.):
            raise ArithmeticError('far box has no outward coordinate cone')
        inner=V[j]
        d=V[i]-inner
        gradient=(d-(inner-V[k]))/self.spacing[:,None,None]
        result=a[j]-speed[:,None,None]*(gradient+d/self.radius[:,None,None])
        for axis,ids in enumerate(self.tangent):
            rows=ids[q[ids,axis]!=0.]
            if not len(rows):continue
            # One-sided upwind tangential derivative of the same normal
            # difference. No extrapolated metric and no off-box sample.
            drift=q[rows,axis]
            step=np.sign(drift).astype(np.int64)
            left=[v[rows] for v in i]
            right=[v[rows] for v in j]
            left[axis]-=step
            right[axis]-=step
            old=V[tuple(left)]-V[tuple(right)]
            result[rows]-=(abs(drift)/self.h)[:,None,None]*(d[rows]-old)
        a[i]=result


def response(site,G,V,a):
    """Write the complete exterior boundary acceleration in place."""
    boundary=getattr(site,'_stationary_radiation',None)
    if boundary is None:
        boundary=site._stationary_radiation=Boundary(site)
    boundary.response(G,V,a)
