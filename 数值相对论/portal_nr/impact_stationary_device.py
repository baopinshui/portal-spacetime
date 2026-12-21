"""Resident reference quadrature and deterministic device operations for v17.

The mass buffers must be available on the host for contact and heat. Keep
the displacements and metric used to build them on the device through the
corresponding action call. Eight deformations and their tractions never
need a host copy.
"""
from pathlib import Path
import os
import numpy as np

if __package__:
    from .solver import cp
    from . import impact_material as mat
else:
    from solver import cp
    import impact_material as mat

from numba import njit

_sources=('impact_stationary_device.cu','impact_stationary_extra.cu','impact_stationary_heat.cu')
_module=cp.RawModule(code='\n'.join(Path(__file__).with_name(f).read_text(encoding='utf8')
                                    for f in _sources),
                     options=('--fmad=false','--prec-div=true','--prec-sqrt=true'))
if __package__:
    from .impact_stationary_solid import _certificate
else:
    from impact_stationary_solid import _certificate


@njit(cache=not __package__, nogil=True)
def _exact_cells(poly):
    work=np.empty((125,4))
    lower=np.inf
    rate=0.
    for j in range(len(poly)):
        d,q=_certificate(poly[j],work)
        lower=min(lower,d)
        rate=max(rate,q)
    return lower,rate


def _inverse(g,p,D,b,r):
    """Device Legendre map with the same residual check as the CPU solver."""
    count=p.size//3
    if not (count and p.size==count*3 and g.size==count*16 and
            D.size==count*9 and b.size==count*3 and r.size==count):
        raise ValueError('invalid inverse shape')
    v=cp.empty(p.shape,dtype=cp.float64)
    h=cp.empty(p.shape[:-1],dtype=cp.float64)
    err=cp.zeros(1,dtype=cp.int32)
    args=tuple(cp.asarray(x,dtype=cp.float64,order='C') for x in (g,p,D,b,r))
    _module.get_function('velocity')(((count+127)//128,),(128,),(np.int32(count),*args,v,h,err))
    code=int(err.get()[0])
    if code&1:raise ValueError("zero weight has no inverse momentum map")
    if code&2:raise ValueError("invalid spatial metric or lapse")
    if code&4:raise ValueError("material velocity is not timelike")
    if code&8:raise ArithmeticError("momentum inversion lost accuracy")
    return v,h


def device_for(m):
    if 2*m.vol.size<8192 or os.getenv('PORTAL_NR_V17_BACKEND')=='reference' or not cp.is_available():
        return None
    return Quadrature(m)


class Quadrature:
    def __init__(self,m):
        self.shape=m.state0.heat.shape
        if m.n<2 or m.nz<2 or self.shape!=(2,m.n,m.n,m.nz):
            raise ValueError('invalid periodic material shape')
        # The analytic material does not depend on the azimuthal label.
        # Each record is a Label in the CUDA source.
        labels=np.zeros((m.n,m.n,20))
        labels[...,:3]=np.diagonal(m.Q0[:,:,0],axis1=-2,axis2=-1)
        labels[...,3]=m.w[:,:,0]
        labels[...,4:7]=m.coeff[:,:,0]
        labels[...,7]=m.vol[:,:,0]
        widths=np.diff(m.nodes)
        labels[:-1,:,8]=labels[1:,:,9]=widths[:,None]
        labels[:,:-1,10]=labels[:,1:,11]=widths[None,:]
        # Only exterior blocks can be absent. Their slots in the flux
        # array are neither written nor read by the open-edge adjoint.
        for side,(i,j,k,a) in enumerate(m.blocks):
            if not np.all(a>0.):raise ValueError('invalid corner weights')
            labels[i,j,12+side]=a[...,0]
        if not np.isfinite(labels).all():raise ValueError('invalid material reference')
        count=m.state0.heat.size
        if 72*count>=2**31:raise ValueError('corner flux exceeds CUDA index range')
        self.common=(np.int32(count),np.int32(m.n),np.int32(m.nz),np.float64(m.dx),
                     cp.asarray(labels))
        # Probe which lanes the host BLAS contracts for (3 x n) @ (n x n).
        # (1+eps)*(1-eps)-1 rounds to zero except with a fused add.
        x=np.zeros((m.n,3))
        x[0],x[1]=-1.,1.+2.**-27
        a=np.zeros_like(m.D)
        a[:,0],a[:,1]=1.,1.-2.**-27
        self.derivative=cp.asarray(np.vstack((m.D.max(axis=1),x.T@a.T!=0.)))
        self.ref=cp.asarray(m.ref.dQ,order='C')
        self.launch=((count+127)//128,),(128,)
        self.form_mass,self.action,self.adjoint=(_module.get_function(k)
                                                  for k in ('mass','action','adjoint'))

    def mass(self,m,X,g,e):
        def send(x):return cp.asarray(x,dtype=cp.float64,order='C')
        if X.shape!=self.shape+(3,) or e.shape!=self.shape:raise ValueError('invalid element shape')
        pair=send(X-m.xyz),send(np.broadcast_to(g,self.shape+(4,4)))
        arrays=tuple(cp.empty(self.shape+s,dtype=cp.float64) for s in ((3,3),(3,),()))
        status=cp.zeros(1,dtype=cp.int32)
        self.form_mass(*self.launch,(*self.common,*pair,send(e),*arrays,status))
        error=int(status.get()[0])
        if error&1:raise ValueError('invalid metric in material quadrature')
        if error&2:raise ValueError('invalid internal energy')
        if error&4:raise ArithmeticError('folded trilinear material corner')
        return pair,mat.Mass(*(a.get() for a in arrays))

    def inverse(self,pair,P,mass):
        return _inverse(pair[1],P,*mass)

    def direction(self,m,X):
        if X.shape!=self.shape+(3,):raise ValueError('invalid material map')
        Q=cp.empty(self.shape+(3,3),dtype=cp.float64)
        err=cp.zeros(1,dtype=cp.int32)
        d=cp.asarray(X-m.xyz,dtype=cp.float64,order='C')
        _module.get_function('direction')(*self.launch,(*self.common,d,self.derivative,Q,err))
        if int(err.get()[0]):raise ArithmeticError('folded periodic material')
        return Q.get()

    def cells(self,pair,v):
        count,n,nz=map(int,self.common[:3])
        ncells=2*(n-1)**2*nz
        # Bound workspace to 81 MiB of controls plus a worst-case second
        # copy for tied extrema. Each slab contributes its own exact max.
        size=98304
        slabs=[self._cell_slab(pair,v,start,min(size,ncells-start))
               for start in range(0,ncells,size)]
        lower=min(s[0] for s in slabs)
        return dict(cell_volume_lower=lower,cell_corner_ratio=min(s[1] for s in slabs),
                    cell_rate=max(s[2] for s in slabs),cell_certified=lower>0.)

    def _cell_slab(self,pair,v,start,ncells):
        poly=cp.empty((ncells,27,4),dtype=cp.float64)
        info=cp.empty((ncells,3),dtype=cp.float64)
        _module.get_function('cells')((ncells,),(128,),(*self.common,np.int32(start),pair[0],v,poly,info))
        rows=info.get()
        # A corner is itself one sample. corner <= 2*lower proves that
        # _certificate does not require further de Casteljau subdivision.
        # Device pow and CRT pow may differ in their last bits. Re-evaluate
        # the potentially limiting controls in the original FP64 library.
        ambiguous=(rows[:,0]<=0.) | (rows[:,1]>2.*rows[:,0])
        regular=~ambiguous
        maximum=rows[regular,2].max(initial=0.)
        take=ambiguous | ((rows[:,2]>0.) & (rows[:,2]>=maximum*(1.-1.e-12)))
        selected=np.flatnonzero(take)
        lower=rows[regular,0].min(initial=np.inf)
        rate=0.
        if len(selected):
            slab=cp.empty((len(selected),27,4),dtype=cp.float64)
            _module.get_function('controls')((len(selected),),(128,),
                 (poly,cp.asarray(selected,dtype=cp.int32),slab))
            lo,rate=_exact_cells(slab.get())
            lower=min(lower,lo)
        return float(lower),float(rows[:,1].min()),float(rate)

    def finish(self,pair,v,proper,e,force):
        """Return None only for the separate, high-Lorentz-factor action."""
        if v.shape!=self.shape+(3,) or proper.shape!=self.shape or e.shape!=self.shape:
            raise ValueError('invalid element shape')
        def empty(*s):return cp.empty(self.shape+s,dtype=cp.float64)
        fields=empty(),empty(3),empty(3,3),empty(4,4)
        edges=empty(72) if force else np.uint64(0)
        info=empty(5)
        status=cp.zeros(1,dtype=cp.int32)
        self.action(*self.launch,(*self.common,*pair,cp.asarray(e,dtype=cp.float64,order='C'),
                    cp.asarray(v,dtype=cp.float64,order='C'),cp.asarray(proper,dtype=cp.float64,order='C'),self.ref,
                    *fields,edges,info,status))
        error=int(status.get()[0])
        if error&2:raise ValueError('invalid internal energy')
        if error&4:raise ArithmeticError('folded trilinear material corner')
        if error&16:raise ArithmeticError('noncausal trilinear material')
        if error&8:return None
        if force:
            f=empty(3)
            self.adjoint(*self.launch,(*self.common,edges,f))
        q=info.get().reshape(-1,5)
        a=mat.State(*(x.get() for x in fields))
        bounds=dict(rate=float(q[:,0].max()),min_clock=float(q[:,1].min()),
                    max_speed=float(np.sqrt(q[:,2].max())),min_det=float(q[:,3].min()),
                    min_proper_volume=float(q[:,4].min()))
        return a,f.get() if force else None,bounds
