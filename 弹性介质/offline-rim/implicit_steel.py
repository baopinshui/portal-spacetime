"""Device-resident generalized-alpha solver for the static portal steel presets."""
import math
import numpy as np
from backend import Solver,cp,packed_geo,packed_material
from model import HERE,mesh

SOURCE=HERE.parent/'offline-steel'
SCHEMA='portal-steel-generalized-alpha-gp4-v1'

def tangent(v,n):
    return v-n*cp.sum(n*v,axis=1)[:,None]

class ImplicitSteel:
    schema=SCHEMA
    name='steel'
    launch=Solver.launch
    cached_contact=Solver.cached_contact
    check=Solver.check
    def __init__(self,c,*,coast=True):
        self.config=c
        self.material=p=c['materials']['steel']
        if p['kind']!=1 or p['muv']!=0:raise ValueError('Rate-independent multiplicative J2 steel required')
        self.iter_limit=c['solver'].get('steel_iterations',60)
        self.tolerance=c['solver'].get('steel_residual_m',2e-9)
        if not isinstance(self.iter_limit,int) or self.iter_limit<1 or not math.isfinite(self.tolerance) or self.tolerance<=0:
            raise ValueError('Steel iteration limit and residual tolerance must be positive')
        self.host=h=mesh(c,p,explicit_data=False);self.nn=len(h['q']);self.nt=len(h['tets']);self.ne=len(h['edges'])
        self.geo=packed_geo(c['geometry']);self.mat=packed_material(p)
        # Distance from the cut is positive on every finite sheet. Put the
        # rational continuation beyond the whole initial throat specimen so
        # both disk centres and the initial Cartesian cube are regular.
        self.chart_padding=np.float64(c['body']['side']/2+c['geometry']['a']
            if c['body'].get('initial_mode')=='interior_radial' else 0.)
        self.arr=a={key:cp.asarray(h[key]) for key in ('q','v','tets','inv','mass','edges','te')}
        self.initial_q=a['q'].copy();self.initial_v=a['v'].copy()
        fps=c['solver']['fps']
        self.coast_end=c['body']['front_clearance']/c['body']['speed'] if coast else 0.
        self.dx=c['body']['side']/c['solver']['n']
        self.diameter=c['solver']['contact_diameter_dx']*self.dx
        self.contact_k=c['solver']['contact_stiffness_factor']*(p['bulk']+4*p['mu']/3)*self.dx
        self.skin=.5*self.diameter;self.contact_anchor=None
        size=1<<(2*self.nn-1).bit_length();self.mask=np.uint32(size-1)
        a.update(head=cp.empty(size,cp.int32),next=cp.empty(self.nn,cp.int32),cell=cp.empty((self.nn,4),cp.int32),
                 force=cp.empty_like(a['q']),contact_energy=cp.zeros(self.nn),bad=cp.zeros(1,cp.int32),
                 audit=cp.empty((self.nn,5)),length=cp.empty(self.ne),grad=cp.empty((self.ne,8)),alive=cp.ones(self.ne,cp.int32))
        self.candidate_counts=cp.empty(self.nn,cp.int32);self.offsets=cp.zeros(self.nn+1,cp.int64);self.candidates=cp.empty(1,cp.int32)
        src='#define HD __device__ __forceinline__\n'+(HERE/'core.h').read_text()+'\n'+(HERE/'kernels.cu').read_text()+'\n'
        src+='\n'.join((SOURCE/k).read_text() for k in ['steel_law.h','pullback.h','steel_gpu.cu'])
        mod=cp.RawModule(code=src,options=('--std=c++17','--fmad=false'))
        self.k={key:mod.get_function(key) for key in ['steel_forces','steel_chart','steel_project','steel_nodal','steel_soft_rows','steel_contact_rate','audit','lengths',
                                                       'build_hash','contact_candidates','listed_contact']}
        self.reference=cp.empty((self.nt,4,9));self.weights=cp.empty((self.nt,4));self.altitude=cp.empty_like(self.weights)
        self.gp=cp.zeros((self.nt,4,15));self.gp[:,:,0:9:4]=1.;self.gp[:,:,11]=-1.
        self.next_gp=cp.empty_like(self.gp)
        self.flat_reference=cp.empty(self.nt,cp.uint8)
        self.uniform=cp.ones(self.nt,cp.uint8);self.next_uniform=cp.empty_like(self.uniform)
        self.diag=cp.empty((self.nt,9));self.trial_diag=cp.empty_like(self.diag)
        self.coords=cp.empty((self.nn,3));self.jac=cp.empty((self.nn,3,4));self.cf=cp.empty_like(self.coords)
        self.algorithmic=cp.zeros_like(a['q']);self.physical=cp.zeros_like(a['q'])
        self.contact_rate=cp.empty(self.nn)
        self.nominal_dt=1/(fps*c['solver'].get('steel_steps_per_frame',400))
        self.subcycles=1;self.hierarchies={}
        self.time=0.;self.steps=0;self.iterations=0;self.residual=0.
        # The undeformed cube reaches this position by an exact flat translation.
        # Construct the reference metric here to avoid pre-impact polar interpolation stress.
        a['mass'].fill(0)
        self.evaluate(self.initial_q+self.coast_end*self.initial_v,init=True,commit=True)
        self.check()
        self.diag,self.trial_diag=self.trial_diag,self.diag
        a['q']=self.initial_q.copy()
        self.host['mass']=a['mass'].get()
        self.min_mass=float(self.host['mass'].min())
        self.speed_bound=c['body']['speed']
        self.initial_energy=self.energy(a['v'],self.diag)

    def evaluate(self,q,init=False,commit=False):
        a=self.arr;a['q']=q
        a['bad'].fill(0);self.cf.fill(0)
        self.launch('steel_chart',self.nn,np.int32(self.nn),q,self.coords,self.jac,self.geo,self.chart_padding,a['bad'])
        self.launch('steel_forces',self.nt,np.int32(self.nt),a['tets'],self.coords,self.reference,self.weights,
                    self.altitude,a['mass'],self.gp,self.next_gp,self.cf,self.trial_diag,
                    self.flat_reference,self.uniform,self.next_uniform,self.geo,self.mat,
                    self.chart_padding,np.int32(init),np.int32(commit),a['bad'])
        self.launch('steel_nodal',self.nn,np.int32(self.nn),self.cf,self.jac,a['force'])
        if self.config['solver']['contact']:self.cached_contact()
        self.check()
        return a['force']

    def project(self,q):
        out=cp.empty_like(q);normal=cp.empty_like(q);a=self.arr
        self.launch('steel_project',self.nn,np.int32(self.nn),q,out,normal,self.geo,a['bad'])
        self.check()
        return out,normal

    def energy(self,v,diag):
        return float(.5*cp.sum(self.arr['mass'][:,None]*v*v)+cp.sum(diag[:,0])+cp.sum(diag[:,5:7])+cp.sum(self.arr['contact_energy']))

    def coast(self,target):
        self.arr['q']=self.initial_q+target*self.initial_v
        self.time=target;self.steps+=1
        return 0.

    def step_checked(self,dt,initial_energy):
        a=self.arr;count=1
        if self.config['solver']['contact']:
            self.launch('steel_contact_rate',self.nn,np.int32(self.nn),a['q'],a['v'],self.physical,a['mass'],
                self.offsets,self.candidates,np.float64(dt),np.float64(self.diameter),np.float64(self.contact_k),self.contact_rate)
            ratio=dt*float(self.contact_rate.max())/.45
            # Resolve the displacement of the elastic wave released by an
            # impact. Its acceleration can remain large after surfaces part.
            acceleration=float(cp.max(cp.sum(self.physical*self.physical,axis=1)))**.5
            ratio=max(ratio,dt*math.sqrt(acceleration/(.003*self.dx)))
            travel=2*self.speed_bound*dt+acceleration*dt*dt
            if travel>.5*self.skin:
                # A fast pair can enter from beyond the stored neighbour list
                # during this nominal interval. Resolve contact as well as travel.
                ratio=max(ratio,2*travel/self.skin,dt*math.sqrt(2*self.contact_k/self.min_mass)/.45)
            count=max(self.subcycles//2,2**max(0,math.ceil(math.log2(max(ratio,1.)))))
        substep=dt/count;worst=0.
        for _ in range(count):
            q=a['q'];contact=a['contact_energy'].copy()
            try:
                worst=max(worst,self._step(substep,initial_energy));self.subcycles=count
            except Exception as exc:
                a['q']=q;a['contact_energy']=contact;a['bad'].fill(0)
                if isinstance(exc,RuntimeError):exc.attempted_time=self.time+substep
                raise
        return worst

    def _step(self,dt,initial_energy):
        from steel_multigrid import Hierarchy
        # Arnold-Bruls endpoint equilibrium, rho_infinity=0.8.
        am=1/3;af=4/9;gamma=.5+af-am;beta=.25*(1+af-am)**2
        a=self.arr;q0=a['q'];v0=a['v'];acc=self.algorithmic
        pred=q0+dt*v0+dt*dt*(.5-beta)*acc
        target=pred+beta*dt*dt*(af*self.physical-am*acc)/(1-am)
        kappa=beta*dt*dt*(1-af)/(1-am)
        q,norm=self.project(q0+dt*v0+.5*dt*dt*acc)
        key=round(dt,14)
        if getattr(self,'mgdt',None)!=key:
            if hasattr(self,'hierarchy'):
                self.hierarchy.dynamic.clear();self.hierarchy.varying=False
            if key not in self.hierarchies:self.hierarchies[key]=Hierarchy(self.config['solver']['n']+1,self.dx,self.material,kappa)
            self.hierarchy=self.hierarchies[key];self.mgdt=key
        # Tangent material frame from the current discrete placement.
        grid=q.reshape((self.config['solver']['n']+1,)*3+(4,))
        basis=[]
        for axis in range(3):
            vec=tangent(cp.gradient(grid,axis=axis).reshape(-1,4),norm)
            for last in basis:vec-=last*cp.sum(last*vec,axis=1)[:,None]
            length=cp.linalg.norm(vec,axis=1)
            # Degenerate preconditioner frames are replaced by tangent coordinate
            # axes only; neither the residual nor the physical metric is altered.
            if float(length.min())<1e-12:
                for k in range(4):
                    alternate=tangent(cp.broadcast_to(cp.eye(4)[k],vec.shape),norm)
                    for last in basis:alternate-=last*cp.sum(last*alternate,axis=1)[:,None]
                    mask=(length<1e-12)&(cp.linalg.norm(alternate,axis=1)>1e-6)
                    vec=cp.where(mask[:,None],alternate,vec);length=cp.linalg.norm(vec,axis=1)
            basis.append(vec/length[:,None])
        frame=cp.stack(basis,axis=2)
        history=[];previous=None
        tol=self.tolerance*min(1.,(dt/self.nominal_dt)**2)
        for it in range(self.iter_limit):
            rebuild=(it==0 and self.hierarchy.varying) or it in (6,18,36)
            force=self.evaluate(q,commit=rebuild)
            residual=tangent((target-q)+kappa*force/a['mass'][:,None],norm)
            err=float(cp.max(cp.abs(residual)))
            if err<=tol:break
            if not math.isfinite(err):raise RuntimeError('Nonfinite steel equilibrium residual')
            if rebuild:
                was_varying=self.hierarchy.varying
                self.hierarchy.update_material(self)
                if self.hierarchy.varying or was_varying:history=[];previous=None
            rhs=cp.sum(residual[:,:,None]*frame,axis=1)*a['mass'][:,None]
            correction=self.hierarchy.cycle(rhs.astype('f')).astype('d')
            step=tangent(cp.sum(frame*correction[:,None,:],axis=2),norm)
            if previous is not None:
                dq=q-previous[0];df=step-previous[1]
                # Limited-memory multisecant correction; small least-squares
                # system only on CPU. All nodal vectors remain on the GPU.
                history.append((dq,df))
                if len(history)>6:history.pop(0)
            previous=(q,step)
            if history:
                differences=cp.stack([z[1].ravel() for z in history])
                # Accumulate tiny Gram system without requiring a cuBLAS install.
                gram=cp.stack([cp.sum(differences*u,axis=1) for u in differences]).get()
                right=cp.sum(differences*step.ravel(),axis=1).get()
                try:coeff=np.linalg.lstsq(gram,right,rcond=1e-12)[0]
                except np.linalg.LinAlgError as exc:raise RuntimeError('Steel multisecant system failed') from exc
                change=step.copy()
                for value,(dq,df) in zip(coeff,history):change-=value*(dq+df)
            else:change=step
            q,norm=self.project(q+tangent(change,norm))
        else:raise RuntimeError(f'Steel endpoint failed to converge: residual {err:g} m')
        if not rebuild:self.evaluate(q,commit=True)
        new_alg=(q-pred)/(beta*dt*dt)
        new_phys=((1-am)*new_alg+am*acc-af*self.physical)/(1-af)
        v=v0+dt*((1-gamma)*acc+gamma*new_alg)
        normal_error=float(cp.max(cp.abs(cp.sum(norm*v,axis=1))))
        energy=self.energy(v,self.trial_diag);error=abs(energy-initial_energy)/max(initial_energy,1e-30)
        speed=float(cp.max(cp.linalg.norm(v,axis=1)))
        if not math.isfinite(energy+speed+normal_error) or error>self.config['solver']['energy_error_stop'] or normal_error>.003 or speed>self.config['units']['c']*self.config['solver']['low_velocity_beta_limit']:
            raise RuntimeError(f'Steel audit: relative energy defect {error:g}, normal speed {normal_error:g}, speed {speed:g}')
        a['q']=q;a['v']=v;self.algorithmic=new_alg;self.physical=new_phys;self.speed_bound=speed
        self.diag,self.trial_diag=self.trial_diag,self.diag;self.gp,self.next_gp=self.next_gp,self.gp
        self.uniform,self.next_uniform=self.next_uniform,self.uniform
        self.time+=dt;self.steps+=1;self.iterations=it+1;self.residual=err
        return error

    def fields(self):
        d=self.diag
        # Fully failed only when every quadrature point has lost load capacity.
        damage=cp.where(d[:,8]>=1,1.,cp.minimum(d[:,7],float(np.nextafter(np.float32(1),np.float32(0)))))
        return cp.stack([damage,d[:,3],d[:,1],d[:,2]],axis=1).astype(cp.float32)

    def stats(self):
        a=self.arr;d=self.diag
        self.launch('audit',self.nn,a['q'],a['v'],a['mass'],a['audit'],np.int32(self.nn),self.geo)
        sums=a['audit'].sum(axis=0).get();maximum=a['audit'].max(axis=0).get()
        return dict(t=self.time,steps=self.steps,kinetic_J=float(sums[0]),elastic_J=float(d[:,0].sum()),
            heat_J=float(d[:,5].sum()),fracture_J=float(d[:,6].sum()),contact_J=float(a['contact_energy'].sum()),
            total_J=self.energy(a['v'],d),angular_momentum_z=float(sums[4]),max_speed_m_s=float(maximum[3]),
            normal_velocity_m_s=float(maximum[2]),manifold_residual_m=float(maximum[1]),failed_elements=int((d[:,8]>=1).sum()),
            damaged_elements=int((d[:,7]>0).sum()),damage_max=float(self.gp[:,:,10].max()),plastic_strain_max=float(d[:,3].max()),
            max_stretch=float(d[:,1].max()),max_kirchhoff_vm_Pa=float(d[:,2].max()),min_J=float(d[:,4].min()) if bool((d[:,8]<1).any()) else None,
            implicit_iterations=self.iterations,implicit_residual_m=self.residual,substeps_last_interval=self.subcycles)
    def settling_observables(self):
        a=self.arr;d=self.diag;edges=a['edges']
        a['alive'].fill(0);cp.maximum.at(a['alive'],a['te'].ravel(),cp.repeat((d[:,8]<1).astype(cp.int32),6))
        self.launch('lengths',self.ne,a['q'],edges,a['alive'],a['length'],a['grad'],np.int32(self.ne),self.geo,a['bad'])
        self.check()
        rate=cp.sum(a['grad'][:,:4]*a['v'][edges[:,0]]+a['grad'][:,4:]*a['v'][edges[:,1]],axis=1)/cp.where(a['alive'],a['length'],1)
        q=a['q'];g=self.config['geometry'];r=cp.hypot(q[:,0],q[:,1])
        rate=cp.where(a['alive'],rate,0.)
        return dict(max_log_length_rate_s=float(abs(rate).max()),rms_log_length_rate_s=float(cp.sqrt(cp.sum(rate**2)/cp.maximum(a['alive'].sum(),1))),
            nodes_in_curved_rim=int(cp.sum((r>g['R'])&((r-g['R'])**2+q[:,2]**2<g['a']**2))),
            volume_average_damage=float(cp.sum(self.weights*self.gp[:,:,10])/cp.sum(self.weights)))

    def snapshot(self):
        # Aggregate state is for existing readers; restart uses all four GP histories.
        fields=self.fields();summary=cp.zeros((self.nt,15));summary[:,10]=fields[:,0];summary[:,9]=self.diag[:,3]
        return {k:self.arr[k].get() for k in ('q','v')}|dict(state=summary.get(),gauss_state=self.gp.get(),
            physical=self.physical.get(),algorithmic=self.algorithmic.get(),steel_diag=self.diag.get(),subcycles=np.array([self.subcycles]))
    def restore(self,state,time,steps):
        for key in ('q','v'):self.arr[key].set(state[key])
        self.gp.set(state['gauss_state']);self.algorithmic.set(state['algorithmic']);self.physical.set(state['physical'])
        self.uniform.fill(1)
        for i in range(1,4):self.uniform &= cp.all(self.gp[:,i]==self.gp[:,0],axis=1)
        self.diag.set(state['steel_diag']);self.time=float(time);self.steps=int(steps)
        self.subcycles=int(state['subcycles'][0])
        self.speed_bound=float(cp.max(cp.linalg.norm(self.arr['v'],axis=1)))
        self.arr['force'].fill(0)
        if self.config['solver']['contact']:self.cached_contact()
