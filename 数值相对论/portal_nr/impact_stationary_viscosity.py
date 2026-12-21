"""Frozen-coefficient face dissipation for the Cartesian vacuum field.

Use the local GH coordinate speed, with the same Schur complement as
the gravity kernel. Blend the background viscosity in quadrature with
the local Lax-Friedrichs coefficient c/2. Both applications of D in
the RK stage use the same face weights, including the exchanged D u.
"""
import math
import numpy as np
from numba import njit


@njit(cache=not __package__)
def speeds(base,u,active,nu):
    out=np.zeros(active.shape)
    peak=0.
    for i,j,k in np.ndindex(active.shape):
        if not active[i,j,k]:continue
        g=base[i,j,k]+u[i,j,k]
        a,c,d,e,f,h=g[1,1],g[1,2],g[1,3],g[2,2],g[2,3],g[3,3]
        A,B,C=e*h-f*f,d*f-c*h,c*f-d*e
        D,E,F=a*h-d*d,c*d-a*f,a*e-c*c
        det=a*A+c*B+d*C
        if not (a>0. and F>0. and det>0.):raise ArithmeticError('nonpositive spatial metric')
        x,y,z=g[0,1],g[0,2],g[0,3]
        p=(A*x+B*y+C*z)/det
        q=(B*x+D*y+E*z)/det
        r=(C*x+E*y+F*z)/det
        lapse2=p*x+q*y+r*z-g[0,0]
        if not lapse2>0.:raise ArithmeticError('no regular common time')
        s=abs(p)+abs(q)+abs(r)+math.sqrt(lapse2*(A+D+F+2.*(abs(B)+abs(C)+abs(E)))/det)
        t=math.hypot(nu,.5*s)
        if not math.isfinite(t):raise ArithmeticError('nonfinite local speed')
        out[i,j,k]=t
        peak=max(peak,t)
    return out,peak


@njit(inline='always')
def _face(x,y,upwind):
    return max(x,y) if upwind else (.5*(x+y) if y else x)


@njit(cache=not __package__)
def _divergence(v,a,active,nu,L,periodic,upwind):
    nx,ny,nz=active.shape
    for i in range(1,nx-1):
        for j in range(1,ny-1):
            for k in range(0 if periodic else 1,nz if periodic else nz-1):
                if not active[i,j,k]:continue
                low,high=(k-1)%nz,(k+1)%nz
                c=nu[i,j,k]
                l,r=_face(c,nu[i-1,j,k],upwind),_face(c,nu[i+1,j,k],upwind)
                b,t=_face(c,nu[i,j-1,k],upwind),_face(c,nu[i,j+1,k],upwind)
                f,g=_face(c,nu[i,j,low],upwind),_face(c,nu[i,j,high],upwind)
                for m in range(4):
                    for n in range(m,4):
                        z=v[i,j,k,m,n]
                        w=(l*(v[i-1,j,k,m,n]-z)+r*(v[i+1,j,k,m,n]-z)
                           +b*(v[i,j-1,k,m,n]-z)+t*(v[i,j+1,k,m,n]-z)
                           +f*(v[i,j,low,m,n]-z)+g*(v[i,j,high,m,n]-z))
                        a[i,j,k,m,n]+=L*w
                        a[i,j,k,n,m]=a[i,j,k,m,n]


class FaceOperator:
    def __init__(self,viscosity,frame=None,*,face_max=False):
        self.face_max=face_max
        self.frame=frame
        if not 0.<viscosity<np.inf:raise ValueError('positive background viscosity required')
        self.nu=viscosity

    def prepare(self,G,u,active):
        self.weights,self.peak=speeds(G,u,active,self.nu)

    def __call__(self,x,a,active,periodic,L):
        if self.frame is None:
            _divergence(x,a,active,self.weights,L/self.nu,periodic,self.face_max)
        else:
            frame=self.frame
            y=np.zeros_like(x)
            _divergence(frame.transform(x,frame.inv),y,active,self.weights,L/self.nu,periodic,self.face_max)
            a+=frame.transform(y,frame.L)

