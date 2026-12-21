"""FP64 CUDA generalized harmonic + two independent moving elastic bodies."""
from dataclasses import dataclass,asdict
import math,os,site,warnings
from pathlib import Path
import numpy as np
if __package__:
    from . import gravity,geometry,initial,constraints,slicing
else:
    import gravity,geometry,initial,constraints,slicing
HERE=Path(__file__).resolve().parent
_dll=[]
for folder in site.getsitepackages():
    nvidia=Path(folder)/'nvidia'
    if (nvidia/'cuda_runtime').exists():os.environ.setdefault('CUDA_PATH',str(nvidia/'cuda_runtime'))
    if os.name=='nt':
        for path in nvidia.glob('*/bin'):_dll.append(os.add_dll_directory(str(path)))
with warnings.catch_warnings():
    if _dll: warnings.filterwarnings('ignore',message='CUDA path could not be detected.*')
    import cupy as cp

L=np.pi/2
MODEL="two-elastic-gh-v2"
CAUSAL_MODEL="two-elastic-causal-gh-cut-v4"

@dataclass(frozen=True)
class Config:
    sx:int=32             # material intervals
    sy:int=32
    nz:int=24
    pad:float=1.3         # minimum vacuum coordinate width on all sides
    radius_m:float=2.
    a_m:float=.09
    cfl:float=.22
    damping:float=.5
    amp:float=.01
    mode:int=3
    cx:float=0.
    cy:float=0.
    radius:float=1.
    dt:float=0.           # optional smaller fixed step in units h/c
    def __post_init__(self):
        if not all(np.isfinite(v) for v in asdict(self).values()):raise ValueError('nonfinite configuration')
        if min(self.sx,self.sy,self.nz)<6 or self.nz<=2*(self.mode+2) and self.mode:
            raise ValueError('grid too small or aliases specified azimuthal modes')
        if not (self.a_m>0 and self.radius_m>self.a_m and 0.<self.cfl<=.45 and self.pad>0 and self.damping>=0 and self.dt>=0):
            raise ValueError('invalid physical or integration parameters')
        if self.radius<=0 or self.mode<0 or (self.amp and max(abs(self.cx),abs(self.cy))+self.radius>=L):
            raise ValueError('initial perturbation must lie inside the material')


def materials(x,y,D,dx,dy):
    # Weak corner quadrature for vanishing mass, with no pointwise division by w.
    def law(x,y):
        c=np.cos(x)
        z=np.cos(y)
        b=L-c
        p=1.+b*z/D
        a=c/b
        q=c*z/(D*p)
        h=np.hypot(c,L*z)
        v=h+8*c*L*z/h
        return np.broadcast_arrays(b,p,-.5*(a+q),.5*(-a+a*q),.5*(-q+a*q),v/(1+v-c))
    l=np.stack(law(x[:,None],y[None,:]))
    for i in (0,-1):
        for j in (0,-1):
            # Integrate material coefficients on the interior quarter-cell.
            uv,w=np.polynomial.legendre.leggauss(4)
            avg=np.zeros(4)
            for a,r in zip(uv,w):
                for b,s in zip(uv,w):
                    avg+=.25*r*s*np.array(law(L-(1+a)*dx/4,L-(1+b)*dy/4)[2:])
            l[2:,i,j]=avg
    vol=l[0]*l[1]
    vol[[0,-1],:]*=.5
    vol[:,[0,-1]]*=.5
    return np.concatenate([l,vol[None]])


class Mesh:
    graded=False
    def __init__(self,c):
        self.c=c
        self.h=2*c.a_m/np.pi
        self.D=c.radius_m/self.h
        self.dx,self.dy,self.dz=np.pi/c.sx,np.pi/c.sy,2*np.pi*self.D/c.nz
        self.ox,self.oy=max(3,math.ceil(c.pad/self.dx)),max(3,math.ceil(c.pad/self.dy))
        self.mx,self.my=c.sx+1,c.sy+1
        self.nx,self.ny=self.mx+2*self.ox,self.my+2*self.oy
        self.shape=(self.nx,self.ny,c.nz)
        self.body=(self.mx,self.my,c.nz)
        self.gn,self.mn=math.prod(self.shape),math.prod(self.body)
        if max(self.gn*20,self.mn*92)>=2**31: raise ValueError('CUDA indexing exceeds int32')
        self.x=(np.arange(self.nx)-self.ox-.5*c.sx)*self.dx
        self.y=(np.arange(self.ny)-self.oy-.5*c.sy)*self.dy
        self.z=np.arange(c.nz)*self.dz
        if max(self.x[-1],self.y[-1])>5. or self.D<7.:
            raise ValueError('outside certified collar |x|, |y| <= 5 and D >= 7')
        self.rx=self.x[self.ox:-self.ox]
        self.ry=self.y[self.oy:-self.oy]
        g,_=geometry.metric(self.x[:,None],self.y[None,:],self.D)
        b=np.linalg.inv(g[1:,1:].transpose(2,3,0,1))
        invstep=np.reciprocal([self.dx,self.dy,self.dz])
        self.ref_speed=float(np.max(np.sqrt(np.einsum("...ii,i->...",b,invstep**2)+
                                               2*abs(b[...,0,1])*invstep[0]*invstep[1])))
        self.dt=c.dt or c.cfl/self.ref_speed
        if self.dt*self.ref_speed>.45:raise ValueError('dt exceeds reference CFL range')
        self.info=dict(model=MODEL,config=asdict(c),D=self.D,h_m=self.h,
            spacing=[self.dt,self.dx,self.dy,self.dz],origin=[0.,self.x[0],self.y[0],0.],
            shape=[20,*self.shape],pairs=gravity.pairs,periodic=['z'],
            background='geometry.metric v1, (tau,x,y,D phi)',components=['delta_g','d_tau_delta_g'],
            material_shape=list(self.body),offset=[self.ox,self.oy,0],
            transfer='quadratic B-spline x,y; interpolating cardinal cubic z',
            support='two free signed solids d=12 mu=3, H=Rc+8XY/Rc',
            boundary='outgoing normal transport of dt delta_g on finite vacuum collar')
        self.header=''.join(f'#define {k} ({v})\n' for k,v in dict(NX=self.nx,NY=self.ny,Z=c.nz,
            GN=self.gn,MX=self.mx,MY=self.my,MN=self.mn,PN=2*self.mn,OX=self.ox,OY=self.oy,
            DX=self.dx,DY=self.dy,DZ=self.dz).items())

    def adapt(self,x,y):
        """Install gravity axes while retaining the original material labels."""
        if __package__:from . import far_chart
        else:import far_chart
        x,y=np.asarray(x,float),np.asarray(y,float)
        far_chart.validate(x[-1],y[-1],self.D)
        if x[-1]>=self.D: raise ValueError('x-axis outside radial table range')
        margins=[]
        rim=bool(self.info.get('rim'))
        for a,ref,h in (() if rim else ((x,self.rx,self.dx),(y,self.ry,self.dy))):
            p=(len(a)-len(ref))//2
            if (p<3 or len(a)!=2*p+len(ref) or not np.isfinite(a).all() or
                not np.allclose(a,-a[::-1],rtol=0,atol=1e-12) or
                not np.allclose(a[p:-p],ref,rtol=0,atol=1e-12) or np.any(np.diff(a)<h*(1.-1.e-10))):
                raise ValueError('invalid adaptive grid or changed material reference nodes')
            j=p
            while j and abs(a[j]-a[j-1]-h)<1e-12:j-=1
            if p-j<3:raise ValueError('material requires a uniform guard')
            margins.append(p-j)
        self.graded=True
        self.x,self.y=x,y
        self.nx,self.ny=len(x),len(y)
        self.ox,self.oy=(self.nx-self.mx)//2,(self.ny-self.my)//2
        if rim:
            if __package__:from . import rim_transfer
            else:import rim_transfer
            margins=rim_transfer.configure(self)
        self.shape=(self.nx,self.ny,self.c.nz)
        self.gn=math.prod(self.shape)
        if self.gn*20>=2**31: raise ValueError('CUDA indexing exceeds int32')
        self.header=''.join(f'#define {k} ({v})\n' for k,v in dict(NX=self.nx,NY=self.ny,Z=self.c.nz,
            GN=self.gn,MX=self.mx,MY=self.my,MN=self.mn,PN=2*self.mn,OX=self.ox,OY=self.oy,
            DX=self.dx,DY=self.dy,DZ=self.dz,UX=margins[0],UY=margins[1]).items())
        self.info.update(shape=[20,*self.shape],origin=[0.,x[0],y[0],0.],
            axes_xy=[x.tolist(),y.tolist()],offset=[self.ox,self.oy,0],
            boundary='static exterior beyond compact causal support',guard=margins)
        return self


FAIL={1:'non-spacelike slice or invalid Lorentz signature',2:'material coordinates',3:'material left gravity grid',
      4:'metric at material node',5:'material worldline not timelike',6:'deformation orientation',
      7:'nonfinite strain',8:'loss of positive kinetic block',9:'nonfinite update',
      10:'left fixed-step light-cone CFL envelope',11:'local subluminal sound margin exhausted',
      12:'insufficient positive bulk acoustic bound',13:'degenerate strain or causal material coefficients',
      14:'material-grid CFL bound exceeded',15:'negative projected surface impedance',
      16:'shift requires a second normal donor at the collar edge'}


class Solver:
    def __init__(self,config,checkpoint=None,step=0,*,mesh=None,cut=False,check_sound=False,causal=False,
                 warn_surface=False):
        self.mesh=q=Mesh(config) if mesh is None else mesh
        self.causal=causal
        q.info['gravity_stencil']='GH shift split v1: directional W/normal blend, radius 2'
        self.warn_surface=warn_surface
        self.surface_warning=None
        self.clock=q.info.get('clock')
        if causal and not cut:raise ValueError('the v4 model requires cut=True')
        header=q.header
        ale_labels='ale_axes' in q.info
        if ale_labels:
            if not (cut and causal):raise ValueError('ALE labels require v4 cut material')
            if __package__:from . import ale
            else:import ale
            header+='#define ALE_LABELS\n'
        if cut:
            header+='#define CUT_DUAL\n'
            q.info['transfer']='integrated moving dual cells, clipped at free faces; cardinal cubic z'
            q.info['model']='two-elastic-gh-cut-v3'
        rim=bool(q.info.get('rim'))
        if rim:
            if not (causal and cut and q.graded):raise ValueError('rim transfer requires causal graded mesh')
            if __package__:from . import rim_transfer
            else:import rim_transfer
            header+=rim_transfer.header(q)
            q.info['transfer']='v6: moving projected dual cells, nonuniform hats, adjoint contravariant stress density'
        self.adm=bool(q.info.get('adm_transfer'))
        if self.adm:
            if not (rim and q.info.get('smart_time')):raise ValueError('ADM transfer requires graded time and rim grids')
            header+='#define ADM_TRANSFER\n#define ADM_CLOCK\n'
            ref=geometry.metric(q.x[:,None],q.y[None,:],q.D)[0]
            self.adm_ref=cp.asarray(np.ascontiguousarray(ref[[1,1,2,3],[1,2,2,3]]))
            self.clock_scale=cp.empty((2,2*q.mn),cp.float64)
            del ref
            q.info['transfer']='v7: log lapse, covariant shift, log Cholesky, adjoint transfer'
        if causal:
            header+='#define CAUSAL_LAW\n#define CAUSAL_MONITOR\n'
            if q.info.get('smart_time'):header+='#define CHARACTERISTIC_CFL\n'
            q.info.update(model=CAUSAL_MODEL,support='two signed solids; h=tr(CB)/2+6J+1.5J^2; C=3I+sigma W/(2w)',
                          nonpositive_surface='warn' if warn_surface else 'stop',
                          sound_check='analytic bulk bounds; moving-mesh CFL and projected free surfaces each stage')
        elif check_sound:
            header+='#define CHECK_SOUND\n'
            q.info['sound_check']='rest-frame local acoustic and causal bounds at each stage'
        self.c=config
        self.step=step
        self.dt=q.dt
        table=gravity.background(q.x,q.y,q.D,q.graded,contravariant=rim)
        self.dynamic='slicing' in q.info
        control=q.info.get('continuous')
        self.feedback=None
        self.damping=config.damping
        self.gh_header=''
        self.force_stats={}
        if control:
            if not (self.adm and self.dynamic and self.clock):
                raise ValueError('continuous control requires ADM transfer and active slicing')
            if __package__:from . import continuum
            else:import continuum
            self.damping=control['damping']
            self.gh_header=f'#define GH_BACKGROUND ({float(config.damping)!r})\n'
        if self.dynamic:table.update(slicing.table(q.x,q.y))
        self.gravity_names=tuple(table)
        if control:self.feedback=continuum.Control(self,control)
        self.bg=cp.asarray(np.stack(list(table.values())))
        coeff=ale.coefficients(q) if ale_labels else materials(q.rx,q.ry,q.D,q.dx,q.dy)
        self.coef=cp.asarray(coeff)
        if causal:
            self.reference_R=(coeff[2:5]/coeff[5]).transpose(1,2,0)
            self.faces=cp.empty((2,2*(q.mx+q.my),q.c.nz,4,6))
        self.pack_size=0
        self.adm_filter=None
        if control:
            if __package__:from . import adm_filter
            else:import adm_filter
            filtered=adm_filter.strength(q)>0.
            header+='#define LOCAL_SEARCH\n'
            i,j=q.info['rim']['limits']
            ny=q.ny-2*j
            size=(q.nx-2*i)*ny*q.c.nz
            if filtered or size*2<=q.gn:
                self.pack_size=size
                header+=f'#define ADM_PACK\n#define PACK_I {i}\n#define PACK_J {j}\n#define PACK_Y {ny}\n#define PACK_N {size}\n'
            if filtered:
                header+='#define ADM_FILTER\n'
                q.info['transfer']='v9: self-adjoint filtered ADM, moving projected dual cells'
        module=cp.RawModule(code=header+geometry.cuda+(HERE/'elastic.cu').read_text(encoding='utf8'),
                            options=('--std=c++17',))
        self.solid,self.force,self.deposit,self.advance=[module.get_function(k)
                                for k in ('solids','forces','deposit','advance')]
        if self.adm:self.retarget=module.get_function('retarget')
        if self.pack_size:self.pack=module.get_function('pack_adm')
        if control and filtered:self.adm_filter=adm_filter.Transfer(self,module)
        self.radius_kernel=module.get_function('local_radius') if control else None
        if control:q.info['cached_adm_nodes']=self.pack_size
        self.normal_halo=None
        self.normal_updates=[]
        if 'atlas' in q.info:
            if __package__:from . import normal_donor
            else:import normal_donor
            self.normal_halo=cp.zeros((11,normal_donor.size(q)))
        self.grav=cp.RawKernel(q.header+self.gh_header+('#define TRACK_CFL\n' if self.clock else '')+
                ('#define TRACK_CFL_EVENT\n' if causal else '')+
                gravity.source(table,normal_halo=self.normal_halo is not None),'gravity')
        self.grav.compile()
        self.U=cp.zeros((20,*q.shape))
        self.M=cp.zeros((6,2,*q.body))
        self.Gacc=cp.zeros_like(self.U)
        self.Macc=cp.zeros_like(self.M)
        self.T=cp.zeros((10,*q.shape))
        channels=66 if self.adm else 55 if rim else (51 if q.info.get('smart_time') else 49) if causal else 46
        self.buf=cp.zeros((channels,2,*q.body))
        self.monitor=cp.zeros((2+3*int(self.dynamic),*q.shape) if self.clock else q.shape)
        self.heads=cp.empty(q.gn+(4 if rim else 0)+(4*q.nx*q.ny if control else 0),cp.int32)
        self.next=cp.empty((4 if control else 2)*q.mn,cp.int32)
        self.restF=cp.zeros((3,2,q.mx,q.my))
        self.restT=cp.zeros((10,q.nx,q.ny))
        self.fail=cp.zeros(43 if causal else 42 if check_sound else 1,cp.int32)
        self.event=None
        self._cfl_limit=math.inf
        self._matter(0.,True,report=2 if q.info.get('smart_time') else 0)
        self._check('static assembly')
        if checkpoint is None:
            k,v,w=initial.data(q.rx[:,None,None],q.ry[None,:,None],q.z[None,None,:],q.D,config.amp,config.mode,
                               config.cx,config.cy,config.radius,causal=causal)
            self.M[3:].set(np.stack((v,w),axis=1))
            # Lapse=1 and shift=0. C_mu=0 fixes the remaining four time derivatives.
            block=np.zeros(q.shape)
            if rim and (q.nx-2*q.ox!=q.mx or q.ny-2*q.oy!=q.my):
                # Material initial velocities belong to the original labels.
                # Evaluate the same compact K_xx on every inserted gravity node.
                k=initial.data(q.x[q.ox:-q.ox,None,None],q.y[None,q.oy:-q.oy,None],
                               q.z[None,None,:],q.D,config.amp,config.mode,config.cx,
                               config.cy,config.radius,causal=True)[0]
            block[q.ox:-q.ox,q.oy:-q.oy]=2*k
            self.U[10].set(block)
            self.U[14].set(-block)
        else:
            for name,dst in [('metric',self.U),('material',self.M)]:
                v=checkpoint[name]
                if v.shape!=dst.shape or v.dtype!=np.float64 or not np.all(np.isfinite(v)):
                    raise ValueError(f'invalid {name} checkpoint')
                dst.set(v)
        self.bytes_device=sum(a.nbytes for a in vars(self).values() if isinstance(a,cp.ndarray))
        if self.adm_filter:self.bytes_device+=adm_filter.device_bytes(q)

    def _surface(self,where):
        if __package__:from . import fast_surface
        else:import fast_surface
        out,hit,stop=fast_surface.inspect(self.faces.get(),self.reference_R,strict=not self.warn_surface)
        if hit is not None:
            ev=dict(reason=FAIL[15],code=15,step=self.step,where=where,**hit)
            if stop:
                self.event=ev
                raise FloatingPointError(f'{where}: {FAIL[15]}')
            if self.surface_warning is None:self.surface_warning=ev
        return out

    def _check(self,where):
        flag=self.fail.get()
        code=int(flag[0])
        if not code and self.causal and flag[42]:
            self._surface(where)
            self.fail.fill(0)
        if code==10 and self.causal and flag[2]==1:
            q=self.mesh
            i,j,k=map(int,np.unravel_index(int(flag[1]),q.shape))
            courant,dtau=map(float,flag[4:8].view(np.float64))
            self.event=dict(step=self.step,where=where,code=code,reason=FAIL[code],
                            chart='collar',node=[i,j,k],xyz=[q.x[i],q.y[j],q.z[k]],
                            courant=courant if np.isfinite(courant) else None,dtau=dtau)
        if code==14:
            q=self.mesh
            ph,x,y,z=map(int,np.unravel_index(int(flag[1]),(2,*q.body)))
            self.event=dict(step=self.step,where=where,code=code,reason=FAIL[code],phase=1-2*ph,
                            node=[x,y,z],quad=int(flag[2]),courant=float(flag[4:6].view(np.float64)[0]))
        if code in (11,12):
            n,quad=map(int,flag[1:3])
            q=self.mesh
            ph,x,y,z=map(int,np.unravel_index(n,(2,*q.body)))
            a=flag[4:].view(np.float64)
            B=a[:9].reshape(3,3)
            M=a[9:18].reshape(3,3)
            eig,r=np.linalg.eigh(B)
            b=eig[-1]
            mu=r[:,-1]@M@r[:,-1]
            self.event=dict(step=self.step,where=where,reason=FAIL[code],code=code,
                 phase=1-2*ph,node=[x,y,z],quad=quad,
                 reference=[q.rx[x],q.ry[y],q.z[z]/q.D],
                 eigenvalues=eig.tolist(),B=B.tolist(),M_over_w=M.tolist(),
                 acoustic_lower=float(np.linalg.eigvalsh(M)[0]+3.*eig[0]),
                 light_margin=float(12.*a[18]/b-6.*b),
                 longitudinal_ratio_sq=float((mu+6.*b)/(mu+12.*a[18]/b)))
        if code:
            if self.event is None:
                self.event=dict(step=self.step,where=where,code=code,reason=FAIL[code])
            raise FloatingPointError(f'{where}, after step {self.step}: {FAIL[code]}')

    @staticmethod
    def launch(fn,n,args,threads=128):
        fn(((n+threads-1)//threads,),(threads,),args)

    def _gather_input(self):
        if not self.pack_size:return self.U
        # The same stream finishes the gather before deposit reuses T.
        data=self.T
        if self.adm_filter and self.adm_filter.extra is not None:data=self.adm_filter.extra
        self.launch(self.pack,self.pack_size,(self.U,self.adm_ref,data))
        if self.adm_filter:self.adm_filter.apply(data)
        return data

    def projected_velocity(self):
        """Read prepared old material buffers, sample the new ADM metric.

        Macc holds the proposal until the next full stage. No particle has
        been changed on return. At a projection the stage must be recomputed
        for either the accepted state or the unchanged physical endpoint.
        """
        q=self.mesh
        self.launch(self.retarget,2*q.mn,(self._gather_input(),self.M,self.buf,self.heads,self.coef,
                    self.fail,np.float64(q.D),self.adm_ref,self.Macc))
        self._check('projection metric gather')
        err=float(self.Macc[3].max().get())
        margin=float(self.Macc[4].min().get())
        delta=float(self.Macc[5].max().get())
        if not (np.isfinite(err) and err<=1.e-10 and margin>0. and np.isfinite(delta)):
            raise FloatingPointError(f'projection momentum defect {err}, minimum 1-v^2 {margin}')
        return dict(max_scaled_defect=err,min_normal_margin=margin,max_abs_delta_v2=delta)

    def _matter(self,a,init=False,report=False):
        q=self.mesh
        cp.cuda.runtime.memsetAsync(self.heads.data.ptr,255,self.heads.nbytes,cp.cuda.get_current_stream().ptr)
        extra=(self.faces,np.float64(q.dt),np.int32(report)) if self.causal else ()
        if self.adm:extra+=(self.adm_ref,)
        self.launch(self.solid,2*q.mn,(self._gather_input(),self.M,self.buf,self.heads,self.next,self.coef,self.fail,np.float64(q.D),*extra))
        if self.radius_kernel:
            self.launch(self.radius_kernel,2*q.mn,(self.buf,self.next,self.heads,self.fail),256)
        self.launch(self.force,2*q.mn,(self.M,self.buf,self.Macc,self.restF,np.float64(q.dt),np.float64(a),np.int32(init)))
        args=(self.buf,self.heads,self.next,self.T,self.restT,np.int32(init))
        if self.adm:args+=(self.U,self.adm_ref)
        self.launch(self.deposit,q.gn,args)
        if self.adm_filter:self.adm_filter.deposit(self,init)

    def gauge_args(self,offset=0.):
        if not self.dynamic:return ()
        info=self.mesh.info
        tau=info['times'][self.step-self.clock['step']]
        return tuple(map(np.float64,slicing.strengths(info,tau+offset)))

    def gravity_args(self,flags,offset,*,sample_normal):
        args=self.gauge_args(offset)
        if self.normal_halo is not None:
            if sample_normal:
                for update in self.normal_updates:update()
            args+=(self.normal_halo,)
        return (*args,np.int32(flags))

    def gh_rate(self,offset=0.):
        if not self.feedback:return self.damping
        # Use the same C² onset as the live gauge source. Neither source
        # makes a finite jump upon first activation on a v6 checkpoint.
        u=self.gauge_args(offset)[0]/self.mesh.info['slicing']['rate']
        return self.c.damping+(self.damping-self.c.damping)*u

    def stage(self,a=0.,check=False,*,offset=0.,measure_cfl=False,stress_only=False,conserved=None):
        # check bit 0 publishes stress/diagnostics, bit 1 measures speeds
        # with the previous dt. Only control.prepare can arm that RHS.
        if measure_cfl and (a!=0. or offset!=0. or not self.mesh.info.get('smart_time')):
            raise ValueError('CFL measurement requires the adaptive first stage')
        if stress_only and not (measure_cfl and check):
            raise ValueError('stress assembly needs a non-advancing measurement')
        if conserved is not None and (a!=0. or stress_only):
            raise ValueError('conserved sources require a pure physical stage')
        self._cfl_limit=0. if measure_cfl else math.inf
        flags=int(bool(check))|2*int(measure_cfl)
        self._matter(a,report=flags)
        if conserved is not None:
            conserved.stage(self)
        self.launch(self.grav,self.mesh.gn,(self.bg,self.U,self.Gacc,self.T,self.restT,
            np.float64(self.dt),np.float64(a),np.float64(self.gh_rate(offset)),self.monitor,self.fail,
            *self.gravity_args(flags|4*int(stress_only)|int(self.feedback is not None),
                               offset,sample_normal=not stress_only)))
        if self.feedback and not stress_only:
            self.feedback.stage(self,measure_cfl)

    def evolve(self,*,prepared=False):
        if prepared and self.dt>self._cfl_limit:
            raise RuntimeError('adaptive RHS requires control.prepare before advance')
        # Williamson low-storage third order RK, shared stage states.
        if self.mesh.info.get('smart_time') and 'times' in self.mesh.info:
            tau=self.mesh.info['times'][self.step-self.clock['step']]
        else:
            tau=(self.clock['tau']+(self.step-self.clock['step'])*self.dt
                 if self.clock else self.step*self.dt)
        for a,b,t in ((0.,1/3,0.),(-5/9,15/16,1/3),(-153/128,8/15,.75)):
            if a!=0. or not prepared:self.stage(a,offset=t*self.dt)
            if self.fail.size>1:self._check(f'RK stage at tau={tau+t*self.dt:.12g}')
            for state,acc in ((self.U,self.Gacc),(self.M,self.Macc)):
                self.launch(self.advance,state.size,(state,acc,np.int32(state.size),np.float64(b),self.fail),256)
        self._check('RK3')
        self.step+=1

    def snapshot(self,frame=None):
        return dict(metric=self.U.get() if frame is None else frame, material=self.M.get())

    def diagnostics(self,frame=None,stride=1,*,prepared=False):
        if not prepared:self.stage(check=True)
        self._check('diagnostics')
        if frame is None:frame=self.U.get()
        stress=self.T.get()
        compiled=self.mesh.info.get('continuous',{}).get('version')==2
        out=constraints.check(frame,stress,self.mesh.info,stride,compiled=compiled)
        if self.mesh.graded:
            out.update(constraints.face_residual(frame,stress,self.mesh.info,stride))
            if self.mesh.info.get('rim'):
                if __package__:from . import rim_checks
                else:import rim_checks
                out['rim_common']=rim_checks.common(frame,stress,self.mesh.info,stride)
        del stress
        out.update(max_delta_g=float(abs(frame[:10]).max()),max_dt_g=float(abs(frame[10:]).max()),
            strain_frob=float(np.sqrt(np.max(self.buf[40].get()))),min_det_map=float(np.min(self.buf[41].get())),
            min_clock_sq=float(np.min(self.buf[42].get())),displacement=float(np.max(abs(self.M[:3].get()))),
            velocity=float(np.max(abs(self.M[3:].get()))),gauge_all=float((self.monitor[0] if self.clock else self.monitor).max().get()))
        if self.causal:
            v2=self.buf[46:49].get()
            out.update(min_sound=float(np.sqrt(v2[0].min())),max_sound=float(np.sqrt(v2[1].max())),
                       material_courant=float(v2[2].max()))
            out.update(self._surface('diagnostics'))
            if self.mesh.info.get('smart_time'):
                if __package__:from .characteristic import diagnostics
                else:from characteristic import diagnostics
                out.update(diagnostics(self))
            return out
        # Weyl's eigenvalue bound. A non-positive lower estimate is inconclusive,
        # not a measurement of loss of hyperbolicity or a fracture criterion.
        dev=out['strain_frob']
        out['acoustic_lower_bound']=3.*(1.-2.*dev)-1.781/2
        out['subluminal_lower_bound']=12.*(1.-dev)/np.sqrt(1.+dev)-6.*(1.+dev)
        return out
