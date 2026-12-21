"""Two-rate Williamson RK3 for the coupled graded collar.

One macro step H=2h produces two ordinary physical frames. The inner
gravity stencil and both elastic phases share every small RK stage.
The exterior is source free. No RK stage interpolates across rates.

Let d be signed outward distance in bands of TWO cells, rounded up.
The transfer stencil lies at d<=-3, including its uniform guard. One
gravity evaluation increases the dependency radius by at most one band,
including the composed shift differences. On the two small steps advance successively
d<=5,4,3,2,1,0 and keep d<=0. In parallel in mathematical time, the
large step advances d>=-1,0,1 and keeps d>=1. The common initial RHS
is used once. Thus each retained value is exactly its own RK update
from synchronized data up to floating point arithmetic.

Midpoint output is only for diagnostics and archiving. At d<=3 use
the actual first small step. Farther out reconstruct v=dg/dt with
Hermite data v0,v1,a0,a1 using one extra outer acceleration evaluation.
For g, write Rg,Rv for the last Williamson residuals and define
D=Rg/H-(15/32)v1. Then (16/255)D+(24/85)Rv equals
H*a0/8 + 5*H**2*da0/dt/48 + O(H**3), by the three RK stage moments.
Consequently g1-H*v1/2+H*((16/255)D+(24/85)Rv) gives gmid+O(H**4)
without retaining a second full frame. The supplied outermost boundary
uses Hermite g,v data from both ends. The midpoint never contributes
an interpolated value to an inner or outer update.
"""
from pathlib import Path
import numpy as np
if __package__:
    from . import gravity
    from .solver import cp
else:
    import gravity
    from solver import cp


def distance(q):
    """Signed two-cell bands. None means use simultaneous stages."""
    if not q.graded or not q.info.get('clock'):
        return None
    ux,uy=q.info['guard']
    x0,y0=q.ox-ux-6,q.oy-uy-6
    if min(x0,y0)<11:
        return None  # whole fine dependency cone must avoid the outer boundary
    x=np.arange(q.nx)
    y=np.arange(q.ny)
    cells=np.maximum(np.maximum(x0-x,x-(q.nx-1-x0))[:,None],
                     np.maximum(y0-y,y-(q.ny-1-y0))[None,:])
    return (cells+1)//2


def device_bytes(q):
    d=distance(q)
    if d is None:return 0
    strip=int(np.count_nonzero((d>=-1)&(d<=5)))*q.c.nz
    return q.nx*q.ny*4+strip*40*8+8


# Low-storage coefficients (residual coefficient, state weight, stage time).
RK=((0.,1./3.,0.),(-5./9.,15./16.,1./3.),(-153./128.,8./15.,.75))

# A plain CUDA kernel also works when NVRTC cannot locate the bundled
# CuPy headers along a non-ASCII installation path on Windows.
_rescale=cp.RawKernel(r'''
extern "C" __global__ void rescale(double* u, int count, double scale){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count)u[i]*=scale;
}
''','rescale')


class Subcycle:
    """Advance one physical h per evolve(), with optional exterior patches.

    external(s, delta) receives the ordinary collar before stage 1,
    then its outer band at H/3, 3H/4 and H. It writes only the boundary
    ring of s.U and may sample nearby vacuum. H=self.span is selected
    after the initial CFL measurement. While pending, only this class
    may prepare the next stage. Regrid or change h at sync points only.
    """
    def __init__(self,s,external=None,*,adaptive_cfl=False):
        self.s=s
        self.external=external
        self.adaptive_cfl=adaptive_cfl
        self.exterior_rate=0.
        self.outer_budget=.5
        self.pending=False
        self.span=s.dt
        self.bytes_device=0
        self._prepared=False
        q=s.mesh
        self.v10=None
        cfg=q.info.get('continuous',{}).get('adaptive_v10')
        if cfg:
            if not adaptive_cfl:raise ValueError('v10 requires measured CFL')
            if __package__:from .adaptive_v10 import Adaptive
            else:from adaptive_v10 import Adaptive
            self.v10=Adaptive(s,cfg)
            self.bytes_device=self.v10.probe.nbytes+sum(x.nbytes for x in self.v10.samples)
        d=distance(q)
        self.enabled=d is not None
        if not self.enabled:return
        self.nz=q.c.nz
        self.cut={i:int(np.count_nonzero(d<=i)) for i in range(-2,6)}
        self.strip=(self.cut[5]-self.cut[-2])*self.nz
        if 40*self.strip>=2**31:
            raise ValueError('subcycle overlap exceeds CUDA indexing range')
        self.rows=cp.asarray(np.argsort(d.ravel(),kind='stable').astype(np.int32))
        self.outer=self.rows[self.cut[-2]:]
        self.nouter=self.outer.size*self.nz
        self.scratch=cp.empty((2,20,self.strip),dtype=cp.float64)
        self.maxnu=cp.zeros(1,dtype=cp.float64)
        self.bytes_device+=self.rows.nbytes+self.scratch.nbytes+self.maxnu.nbytes
        code=Path(__file__).with_suffix('.cu').read_text(encoding='utf8')
        module=cp.RawModule(code=q.header+code)
        self._start,self._done,self._update,self._restore,self._maximum=[
            module.get_function(name) for name in ('coarse_start','coarse_done','update_rows','restore','outer_max')]
        self.grav=cp.RawKernel(q.header+s.gh_header+'#define TRACK_CFL\n'+
            ('#define TRACK_CFL_EVENT\n' if s.causal else '')+gravity.source(
            s.gravity_names,indexed=True,normal_halo=s.normal_halo is not None),'gravity')
        self.grav.compile()

    def _rhs(self,rows,h,a,mode=0,check=False,*,offset=0.):
        s=self.s
        n=rows.size*self.nz
        s.launch(self.grav,n,(s.bg,s.U,s.Gacc,s.T,s.restT,np.float64(h),np.float64(a),
                 np.float64(s.gh_rate(offset)),s.monitor,s.fail,
                 *s.gravity_args(check or (mode==0 and s.feedback is not None),offset,sample_normal=mode in (1,2)),
                 rows,np.int32(n),np.int32(mode)))
        if mode==0 and s.feedback:
            # On a prepared second fine step, only the inner accelerations
            # are real. The outer Gacc is dense-output scratch. Refresh the
            # force diagnostics but never include that scratch in a norm.
            midpoint=self.pending and a==0. and s.mesh.info['continuous'].get('version',1)>=2
            s.feedback.stage(s,'midpoint' if midpoint else False)

    def _advance(self,rows,b):
        s=self.s
        n=rows.size*self.nz
        s.launch(self._update,20*n,(s.U,s.Gacc,rows,np.int32(n),np.float64(b),s.fail),256)

    def _couple(self,delta):
        if self.external is not None:self.external(self.s,delta)

    def stage(self,check=False,*,conserved=None):
        """Prepare the first small-scale RHS, preserving any pending end data."""
        if self.pending and conserved is not None:
            raise ValueError('conserved collar needs synchronous stages')
        s=self.s
        if self.pending:
            if s.dt*2!=self.span:raise RuntimeError('dt changed inside subcycle')
            s._matter(0.,report=check)
            self._rhs(self.rows[:self.cut[2]],s.dt,0.,check=check)
            # Signature and CFL at all published points even on non-reporting
            # steps. Diagnostics mode skips the RHS and never touches Gacc.
            self._rhs(self.rows[self.cut[2]:],s.dt,0.,mode=3,check=check)
        else:
            self._couple(0.)
            if conserved is None:
                s.stage(check=check,measure_cfl=self.adaptive_cfl)
            else:
                s.stage(check=check,measure_cfl=self.adaptive_cfl,conserved=conserved)
            if hasattr(self.external,'courant_rate'):
                self.exterior_rate=self.external.courant_rate(s)
        if self.v10 is not None:self.v10.prepare(self.pending)
        self._prepared=True

    def change_dt(self,h):
        """Rescale the already prepared first RHS at a synchronized knot."""
        if self.pending or not self._prepared:
            raise RuntimeError('change_dt requires a prepared synchronized stage')
        s=self.s
        if not np.isfinite(h) or h<=0:raise ValueError('invalid step')
        if h==s.dt:return
        scale=h/s.dt
        fields=[s.Gacc,s.Macc]
        if s.clock:fields.append(s.monitor[1])
        if s.causal:fields.append(s.buf[48:50])
        for field in fields:
            s.launch(_rescale,field.size,(field,np.int32(field.size),np.float64(scale)),256)
        s.dt=s.mesh.dt=float(h)

    def _can_pair(self):
        s=self.s
        if 2.*s.dt*self.exterior_rate>.5:return False
        self.maxnu.fill(0.)
        s.launch(self._maximum,self.nouter,(s.monitor[1],self.outer,np.int32(self.nouter),self.maxnu),256)
        # This is a measured predictor, not permission to exceed .65 at
        # any stage. The Cartesian chart retains the separate .5 ceiling.
        return 2.*float(self.maxnu.get()[0])<=self.outer_budget

    def _coarse(self):
        s=self.s
        args=(s.U,s.Gacc,s.T,self.scratch,self.outer,np.int32(self.nouter),np.int32(self.strip))
        s.launch(self._start,10*self.nouter,(*args,s.fail),256)
        for k,(a,b,t) in enumerate(RK[1:]):
            self._couple(t*self.span)
            rows=self.rows[self.cut[k-1]:]
            self._rhs(rows,self.span,a,mode=1,offset=t*self.span)
            s._check(f'outer RK stage {k+2}')
            self._advance(rows,b)
        self._couple(self.span)
        self._rhs(self.rows[self.cut[3]:],self.span,0.,mode=2,offset=self.span)
        s._check('outer dense output')
        s.launch(self._done,20*self.nouter,args,256)

    def _fine(self):
        s=self.s
        for k,(a,b,t) in enumerate(RK):
            rows=self.rows[:self.cut[(2 if self.pending else 5)-k]]
            if k:
                s._matter(a)
                self._rhs(rows,s.dt,a,offset=t*s.dt)
                s._check(f'inner RK stage {k+1}')
            self._advance(rows,b)
            s.launch(s.advance,s.M.size,(s.M,s.Macc,np.int32(s.M.size),np.float64(b),s.fail),256)
        s._check('inner RK3')
        # At h restore only d=4,5. At 2h restore the entire d>=1 exterior.
        offset=(self.cut[0 if self.pending else 3]-self.cut[-2])*self.nz
        n=(self.nouter if self.pending else self.strip)-offset
        s.launch(self._restore,20*n,(s.U,s.Gacc,self.scratch,self.outer,np.int32(n),
                 np.int32(self.strip),np.int32(offset),np.int32(not self.pending)),256)
        self.pending=not self.pending
        s.step+=1

    def _single(self):
        s=self.s
        active=self.v10 is not None and self.v10.strength>0.
        if self.external is None and not active:
            s.evolve(prepared=True)
            return
        for a,b,t in RK:
            if t:
                self._couple(t*self.span)
                if active:self.v10.remember()
                s.stage(a,offset=t*self.span)
                if active:self.v10.correct(a,t*self.span)
                s._check(f'coupled RK stage {t}')
            for state,acc in ((s.U,s.Gacc),(s.M,s.Macc)):
                s.launch(s.advance,state.size,(state,acc,np.int32(state.size),np.float64(b),s.fail),256)
        self._couple(self.span)
        s._check('coupled RK3')
        s.step+=1

    def evolve(self,*,prepared=False,pair=True):
        """Advance h. pair=False forces one synchronous step at a sync point."""
        s=self.s
        if not prepared:self.stage()
        if not self._prepared:raise RuntimeError('missing subcycle stage')
        if s.dt>s._cfl_limit:
            raise RuntimeError('adaptive RHS requires control.prepare before advance')
        self._prepared=False
        s._check('initial RK stage')
        if self.pending:
            if s.dt*2!=self.span:raise RuntimeError('dt changed inside subcycle')
            self._fine()
            return
        active=self.v10 is not None and self.v10.strength>0.
        paired=pair and self.enabled and not active and self._can_pair()
        self.span=(2 if paired else 1)*s.dt
        if paired:
            self._coarse()
            self._fine()
        else:self._single()
