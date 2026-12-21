"""Float64 CUDA solver; no hidden subprocess, background job or production autorun."""
import os,site,math,warnings
from pathlib import Path
import numpy as np
from model import HERE,NS,PAR_KEYS,mesh,plan

_dll=[]
for folder in site.getsitepackages():
    runtime=Path(folder,'nvidia','cuda_runtime')
    if runtime.exists():os.environ.setdefault('CUDA_PATH',str(runtime))
    for p in Path(folder,'nvidia').glob('*/bin'):
        if os.name=='nt':_dll.append(os.add_dll_directory(str(p)))
with warnings.catch_warnings():
    # NVRTC and cudart are explicitly installed as wheels above; nvcc is not needed.
    warnings.filterwarnings('ignore',message='CUDA path could not be detected.*',category=UserWarning)
    import cupy as cp

def packed_geo(g):
    dtype=np.dtype([(k,'f8') for k in ['R','a','h']],align=True)
    return np.array((g['R'],g['a'],g['h']),dtype=dtype)[()]

def packed_material(p):
    dtype=np.dtype([(k,'f8') for k in PAR_KEYS[:-1]]+[('kind','i4')],align=True)
    return np.array(tuple(p[k] for k in PAR_KEYS),dtype=dtype)[()]

class Solver:
    def __init__(self,c,name,data=None,*,cache_contact=None):
        self.config=c;self.name=name;self.material=c['materials'][name]
        self.host=mesh(c,self.material) if data is None else data
        self.nn=len(self.host['q']);self.nt=len(self.host['tets']);self.ne=len(self.host['edges'])
        self.arr={k:cp.asarray(v) for k,v in self.host.items() if k!='reference'}
        self.geo=packed_geo(c['geometry']);self.mat=packed_material(self.material)
        self.arr.update(length=cp.zeros(self.ne),grad=cp.zeros((self.ne,8)),ef=cp.zeros((self.nt,6)),
            diag=cp.zeros((self.nt,5)),alive=cp.ones(self.ne,dtype=cp.int32),sum=cp.zeros(self.ne),
            force=cp.zeros((self.nn,4)),contact_energy=cp.zeros(self.nn),audit=cp.zeros((self.nn,5)),bad=cp.zeros(1,dtype=cp.int32))
        size=1<<int(math.ceil(math.log2(max(16,2*self.nn))))
        self.mask=np.uint32(size-1)
        self.arr.update(head=cp.full(size,-1,dtype=cp.int32),next=cp.empty(self.nn,dtype=cp.int32),cell=cp.empty((self.nn,4),dtype=cp.int32))
        source='#define HD __device__ __forceinline__\n'+(HERE/'core.h').read_text()+'\n'+(HERE/'kernels.cu').read_text().replace('#define HD __device__ __forceinline__','')
        self.module=cp.RawModule(code=source,options=('--std=c++17','--fmad=false'))
        self.k={k:self.module.get_function(k) for k in ['lengths','elements','gather_edges','gather_nodes','move','kick','build_hash','contact','audit','contact_candidates','listed_contact']}
        self.time=0.;self.steps=0
        dx=c['body']['side']/c['solver']['n']
        self.diameter=c['solver']['contact_diameter_dx']*dx
        self.contact_k=c['solver']['contact_stiffness_factor']*(self.material['bulk']+4*(self.material['mu']+self.material['muv'])/3)*dx
        self.cache_contact=name=='gel' if cache_contact is None else cache_contact
        self.contact_anchor=None
        if self.cache_contact and c['solver']['contact']:
            self.skin=.5*self.diameter
            self.candidate_counts=cp.empty(self.nn,dtype=cp.int32)
            self.offsets=cp.zeros(self.nn+1,dtype=cp.int64)
            self.candidates=cp.empty(1,dtype=cp.int32)
        self.forces(0.,False);self.check()

    def cached_contact(self):
        a=self.arr
        # At half the skin distance per node, a previously excluded pair can
        # just reach the force cutoff. Rebuild BEFORE evaluating that state.
        if self.contact_anchor is None or float(cp.max(cp.sum((a['q']-self.contact_anchor)**2,axis=1))) >= (.5*self.skin)**2:
            radius=np.float64(self.diameter+self.skin)
            a['head'].fill(-1)
            self.launch('build_hash',self.nn,a['q'],a['head'],a['next'],a['cell'],np.int32(self.nn),radius,self.mask)
            def candidates(fill):
                self.launch('contact_candidates',self.nn,a['q'],a['head'],a['next'],a['cell'],self.candidate_counts,
                    self.offsets,self.candidates,np.int32(self.nn),radius,self.mask,np.int32(fill))
            candidates(False)
            cp.cumsum(self.candidate_counts,dtype=cp.int64,out=self.offsets[1:])
            size=int(self.offsets[-1])
            if size>self.candidates.size:self.candidates=cp.empty(size,dtype=cp.int32)
            candidates(True)
            if self.contact_anchor is None:self.contact_anchor=cp.empty_like(a['q'])
            cp.copyto(self.contact_anchor,a['q'])
        self.launch('listed_contact',self.nn,a['q'],self.offsets,self.candidates,a['force'],a['contact_energy'],
            np.int32(self.nn),np.float64(self.diameter),np.float64(self.contact_k),a['bad'])

    def launch(self,name,n,*args):
        self.k[name](((n+127)//128,),(128,),args)

    def forces(self,dt,update):
        a=self.arr
        self.launch('lengths',self.ne,a['q'],a['edges'],a['alive'],a['length'],a['grad'],np.int32(self.ne),self.geo,a['bad'])
        a['alive'].fill(0)
        self.launch('elements',self.nt,a['q'],a['tets'],a['length'],a['te'],a['inv'],a['vol'],a['ell'],a['state'],a['ef'],a['diag'],a['alive'],np.int32(self.nt),self.geo,self.mat,np.float64(dt),np.int32(update),a['bad'])
        self.launch('gather_edges',self.ne,a['eptr'],a['eids'],a['ef'],a['sum'],np.int32(self.ne))
        self.launch('gather_nodes',self.nn,a['nptr'],a['nids'],a['grad'],a['sum'],a['force'],np.int32(self.nn))
        if self.config['solver']['contact']:
            if self.cache_contact:
                self.cached_contact()
                return
            a['head'].fill(-1)
            self.launch('build_hash',self.nn,a['q'],a['head'],a['next'],a['cell'],np.int32(self.nn),np.float64(self.diameter),self.mask)
            self.launch('contact',self.nn,a['q'],a['head'],a['next'],a['cell'],a['force'],a['contact_energy'],np.int32(self.nn),np.float64(self.diameter),np.float64(self.contact_k),self.mask,a['bad'])

    def step(self,dt):
        a=self.arr
        self.launch('move',self.nn,a['q'],a['v'],a['force'],a['mass'],np.int32(self.nn),np.float64(dt),self.geo,a['bad'])
        self.forces(dt,True)
        self.launch('kick',self.nn,a['v'],a['q'],a['force'],a['mass'],np.int32(self.nn),np.float64(dt),self.geo)
        self.time+=dt;self.steps+=1

    def save_valid_state(self):
        if not hasattr(self,'last_valid'):
            self.last_valid={k:cp.empty_like(self.arr[k]) for k in ['q','v','state']}
        for k,v in self.last_valid.items():cp.copyto(v,self.arr[k])
        self.last_valid_clock=(self.time,self.steps)

    def restore_valid_state(self):
        for k,v in self.last_valid.items():cp.copyto(self.arr[k],v)
        self.time,self.steps=self.last_valid_clock
        self.arr['bad'].fill(0);self.arr['alive'].fill(1)
        self.forces(0.,False);self.check()

    def audit_step(self,initial_energy):
        """Validate every evolved step, not merely output frames or checkpoint intervals."""
        a=self.arr;self.check()
        self.launch('audit',self.nn,a['q'],a['v'],a['mass'],a['audit'],np.int32(self.nn),self.geo)
        total=(cp.sum(a['audit'][:,0])+cp.sum(a['diag'][:,0])+cp.sum(a['contact_energy'])
               +cp.sum((a['state'][:,13]+a['state'][:,14])*a['vol']))
        values=cp.stack([total,cp.max(a['audit'][:,1]),cp.max(a['audit'][:,3])]).get()
        if not np.isfinite(values).all():raise RuntimeError('Nonfinite step energy or geometry')
        if values[1]>1e-9:raise RuntimeError('Manifold constraint lost')
        if values[2]>self.config['units']['c']*self.config['solver']['low_velocity_beta_limit']:
            raise RuntimeError('Low-velocity approximation exceeded')
        error=abs(float(values[0])-initial_energy)/max(abs(initial_energy),1e-30)
        if error>self.config['solver']['energy_error_stop']:
            raise RuntimeError(f'Energy audit failed ({error:.6%})')
        return error

    def settling_observables(self):
        a=self.arr;e=a['edges'];length=a['length'];active=a['alive']>0
        relative=cp.sum(a['grad'][:,:4]*a['v'][e[:,0]]+a['grad'][:,4:]*a['v'][e[:,1]],axis=1)
        # Logarithmic length rate removes rigid translation/rotation without a Euclidean fit.
        rate=cp.where(active,relative/cp.where(active,length,1.),0.)
        r=cp.sqrt(a['q'][:,0]**2+a['q'][:,1]**2)
        d=cp.sqrt(cp.maximum(r-self.config['geometry']['R'],0.)**2+a['q'][:,2]**2)
        vals=cp.stack([cp.max(cp.abs(rate)),cp.sqrt(cp.sum(rate**2)/cp.maximum(cp.sum(active),1)),
            cp.sum((r>self.config['geometry']['R'])&(d<self.config['geometry']['a'])),
            cp.sum(a['state'][:,10]*a['vol'])/cp.sum(a['vol'])]).get()
        return dict(max_log_length_rate_s=float(vals[0]),rms_log_length_rate_s=float(vals[1]),
                    nodes_in_curved_rim=int(vals[2]),volume_average_damage=float(vals[3]))

    def occupies_rim(self):
        q=self.arr['q'];g=self.config['geometry'];r=cp.hypot(q[:,0],q[:,1])
        return bool(cp.any((r>g['R']) & ((r-g['R'])**2+q[:,2]**2<g['a']**2)))

    def advance(self,target,dt):
        count=max(0,int(round((target-self.time)/dt)))
        if abs(self.time+count*dt-target)>dt*1e-4:raise ValueError('Target is not on the fixed time grid')
        for _ in range(count):self.step(dt)
        self.time=target;self.check()

    def check(self):
        code=int(self.arr['bad'].get()[0])
        if code:
            messages={1:'invalid intrinsic edge',2:'invalid element metric or constitutive state',4:'invalid manifold state',8:'coincident contact particles',16:'active tetrahedron inverted; no clamp or automatic erosion'}
            raise RuntimeError('; '.join(v for k,v in messages.items() if code&k))

    def stats(self):
        a=self.arr;self.check()
        self.launch('audit',self.nn,a['q'],a['v'],a['mass'],a['audit'],np.int32(self.nn),self.geo)
        sums=cp.sum(a['audit'],axis=0).get();maxs=cp.max(a['audit'],axis=0).get()
        st=a['state'];diag=a['diag'];alive=st[:,10]<1
        heat=cp.sum(st[:,13]*a['vol']).item();fracture=cp.sum(st[:,14]*a['vol']).item()
        elastic=cp.sum(diag[:,0]).item();contact=cp.sum(a['contact_energy']).item()
        row=dict(t=self.time,steps=self.steps,kinetic_J=float(sums[0]),elastic_J=elastic,contact_J=contact,
            heat_J=heat,fracture_J=fracture,total_J=float(sums[0])+elastic+contact+heat+fracture,
            angular_momentum_z=float(sums[4]),manifold_residual_m=float(maxs[1]),normal_velocity_m_s=float(maxs[2]),max_speed_m_s=float(maxs[3]),
            damage_max=cp.max(st[:,10]).item(),failed_elements=int(cp.sum(~alive).item()),
            damaged_elements=int(cp.sum(st[:,10]>0).item()),plastic_strain_max=cp.max(st[:,9]).item(),
            min_J=float(cp.min(cp.where(alive,diag[:,4],cp.inf)).item()) if bool(cp.any(alive).item()) else None,
            max_stretch=float(cp.max(diag[:,1]).item()),max_kirchhoff_vm_Pa=float(cp.max(diag[:,2]).item()))
        if not all(np.isfinite(v) for v in row.values() if v is not None):raise RuntimeError('Nonfinite diagnostic')
        if row['max_speed_m_s']/self.config['units']['c']>self.config['solver']['low_velocity_beta_limit']:
            raise RuntimeError('The SI low-velocity approximation is no longer valid')
        if row['manifold_residual_m']>1e-9:raise RuntimeError('Manifold constraint lost')
        return row

    def snapshot(self):
        return {k:self.arr[k].get() for k in ['q','v','state']}

    def restore(self,state,time,steps):
        for k in ['q','v','state']:
            if self.arr[k].shape!=state[k].shape:raise ValueError('Checkpoint shape mismatch')
            self.arr[k].set(state[k])
        self.arr['bad'].fill(0);self.arr['alive'].fill(1)
        self.time=float(time);self.steps=int(steps);self.forces(0.,False);self.check()
