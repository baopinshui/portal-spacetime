"""Connected three-block GH transport through a flat part of the open disk.

The three disjoint arrays of components share a conforming Cartesian grid
in (x,y,xi). Outer components are laboratory tensors. Inner components are
throat tensors. At every RK stage all stencils, including mixed derivatives
across both interfaces, see one continuous metric in the shared clock basis.
No interface filter, new incident field or time extrapolation is used.

This vacuum strip only accepts columns that miss both incident annuli.
The transverse boundary is periodic, suitable for plane fronts and periodic
test data. Wider collision simulations must supply their actual boundary
jets and matter in columns outside the strip.
"""
import math
import numpy as np
if __package__:
    from .impact_atlas import Atlas, tensor, pullback, inverse_jet
    from .impact_geometry import ETA
else:
    from impact_atlas import Atlas, tensor, pullback, inverse_jet
    from impact_geometry import ETA


class Tube:
    """3D nonlinear vacuum strip. Stored fields are (delta_g, d_s delta_g).

    ends(s, xyz) returns both longitudinal halo planes in the throat tensor
    basis as (delta_g, d_tau delta_g), xyz.shape=(nx,ny,2,3). With no ends
    callback only the portion unaffected by the cold outer halos is valid.
    """
    def __init__(self,atlas=None,*,dx=.01,half=66,nx=1,ny=1,center=None,
                 s=0.,damping=.5,ends=None):
        self.atlas=a=Atlas() if atlas is None else atlas
        p=a.pair
        self.dx=float(dx)
        self.s=float(s)
        self.damping=float(damping)
        self.ends=ends
        self.steps=0
        if not (math.isfinite(dx) and dx>0. and math.isfinite(s)
                and math.isfinite(damping) and damping>=0.):
            raise ValueError('invalid shared time, pitch or damping')
        if not all(isinstance(k,int) and k>=1 for k in (half,nx,ny)):
            raise ValueError('need positive integer cell counts')
        if half*dx<=p.a or dx>=min(a.shoulder-a.core,p.a-a.shoulder):
            raise ValueError('need both affine exterior legs and a resolved shoulder')
        if center is None:
            center=(0.,.75*p.R)
        x,y=(v+dx*(np.arange(n)-.5*(n-1)) for n,v in zip((nx,ny),center))
        z=dx*np.arange(-half-1,half+2)
        # A cell, including a half-cell margin, must be in the flat host
        # and outside both opposite projected supports at all times.
        hx,hy=abs(center[0])+.5*nx*dx,abs(center[1])+.5*ny*dx
        if not (math.hypot(hx,hy)<p.R and
                math.hypot(max(0.,p.b-hx),max(0.,abs(center[1])-.5*ny*dx))>p.R+p.a):
            raise ValueError('tube intersects an incident support or host rim')
        self.xyz=np.stack(np.meshgrid(x,y,z[1:-1],indexing='ij'),axis=-1)
        self.halo_xyz=np.stack(np.meshgrid(x,y,z[[0,-1]],indexing='ij'),axis=-1)
        line=np.stack((np.zeros_like(z),np.zeros_like(z),z),axis=-1)
        _,M,H=a.event(0.,line)
        owner=a.owners(line)
        self.owner=owner[1:-1]
        L=np.broadcast_to(np.eye(4),M.shape).copy()
        for host in (-1,1):
            L[owner==host]=p.boost(host)
        self.L=L[1:-1]
        self.Linv=np.linalg.inv(self.L)
        self.J=L@M
        self.I,self.K=inverse_jet(self.J[1:-1],
                   np.einsum('nai,nijk->najk',self.L,H[1:-1]))
        self.halo_Linv=np.linalg.inv(L[[0,-1]])
        self.shape=(nx,ny,len(z)-2,4,4)
        self.state=np.zeros((2,)+self.shape)
        self.pad=np.empty((2,nx+2,ny+2,len(z),4,4))
        self.ref=np.broadcast_to(tensor(ETA,M),self.pad.shape[1:]).copy()
        self.zero=np.zeros_like(self.ref)

    def initialize(self,delta,velocity):
        """Take initial data from a throat calculation at the same events."""
        self.state[0]=tensor(delta,self.Linv)
        self.state[1]=tensor(velocity,self.Linv)

    def receive(self,history,host):
        """Load the owned segment of a physical donor on the shared slice.

        Each point queries its own spacetime event. A tilted or uncovered
        donor slice fails explicitly instead of carrying data forward.
        """
        a=self.atlas
        if host not in (-1,0,1) or history.pair!=(a.pair if host else a.throat):
            raise ValueError('history incompatible with receiving segment')
        mask=self.owner==host
        e,J,_=a.event(self.s,self.xyz[:,:,mask],host)
        g,dg=history.sample(e,residual=True)
        self.state[0][:,:,mask]=g
        self.state[1][:,:,mask]=np.einsum('...i,...iab->...ab',J[...,0],dg)

    def common(self,s,state):
        """Stage exchange, including both time and spatial tensor components."""
        pad=self.pad
        pad[:,1:-1,1:-1,1:-1]=state
        if self.ends is None:
            pad[:,1:-1,1:-1,::pad.shape[3]-1]=0.
        else:
            g,v=self.ends(s,self.halo_xyz)
            pad[0,1:-1,1:-1,::pad.shape[3]-1]=tensor(g,self.halo_Linv)
            pad[1,1:-1,1:-1,::pad.shape[3]-1]=tensor(v,self.halo_Linv)
        # The time-independent J maps the native tensor and its shared
        # evolution derivative identically. This also fills edge stencils.
        active=tensor(pad[:,1:-1,1:-1],self.J)
        pad[:,1:-1,1:-1]=active
        pad[:,0,1:-1]=pad[:,-2,1:-1]
        pad[:,-1,1:-1]=pad[:,1,1:-1]
        pad[:,:,0]=pad[:,:,-2]
        pad[:,:,-1]=pad[:,:,1]
        return pad

    def native_jet(self):
        """Return physical g,dg in each owner's inertial frame, derivative first."""
        g,v=self.common(self.s,self.state)
        d=np.empty(self.shape[:-2]+(4,4,4))
        d[...,0,:,:]=v[1:-1,1:-1,1:-1]
        for i in range(3):
            l=[slice(1,-1)]*3
            r=l.copy()
            l[i],r[i]=slice(None,-2),slice(2,None)
            d[...,i+1,:,:]=(g[tuple(r)]-g[tuple(l)])/(2.*self.dx)
        delta,dg=pullback(g[1:-1,1:-1,1:-1],d,self.I,self.K)
        return ETA+delta,dg

    def rhs(self,s,state):
        if __package__:
            from . import impact_gravity as gh
        else:
            import impact_gravity as gh
        g,v=self.common(s,state)
        # The prescribed connection is that of the *stationary* exact
        # common background. GH contracts it with the live inverse metric.
        acc,diag=gh.rhs(self.ref+g,v,self.zero,self.dx,
                        A=(self.ref,self.zero,self.zero,0.),damping=self.damping)
        derivative=np.empty_like(state)
        derivative[0]=state[1]
        derivative[1]=tensor(acc[1:-1,1:-1,1:-1],self.I)
        return derivative,diag

    def advance(self,until,cfl=.65):
        """One unconstrained Ralston RK3 step at the measured multidimensional CFL."""
        if not (math.isfinite(until) and self.s<until and 0.<cfl<1.):
            raise ValueError('bad final clock or CFL')
        t,y=self.s,self.state
        k1,info=self.rhs(t,y)
        h=min(until-t,self.dx*cfl/info['speed_max'])
        if not h>0. or t+h<=t:
            raise ArithmeticError('unresolved shared time step')
        k2,middle=self.rhs(t+.5*h,y+.5*h*k1)
        k3,last=self.rhs(t+.75*h,y+.75*h*k2)
        y+=h/9.*(2.*k1+3.*k2+4.*k3)
        self.s=t+h
        self.steps+=1
        return {key:max(info[key],middle[key],last[key]) for key in info}
