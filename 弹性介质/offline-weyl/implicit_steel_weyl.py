"""Arnold–Brüls endpoint generalized-alpha on the stationary Weyl continuation.

Adapted from offline-rim/implicit_steel.py and steel_multigrid.py. On the
constant-lambda part of the ramp the extra drift and connection vanish. Keep
the transported natural scale b on every node, including detached fragments.
"""
import json, math
from pathlib import Path
import h5py
import numpy as np
from solver import Solver, cp, CFG, SIDE, C, FPS, reason, A
from wedge_multigrid import Hierarchy

AM=1/3
AF=4/9
BETA=.25*(1+AF-AM)**2
PER=CFG['solver'].get('steel_steps_per_frame',400)
DT=1/(FPS*PER)
TOL=CFG['solver'].get('steel_residual_m',2.e-9)
LIMIT=CFG['solver'].get('steel_iterations',60)
METHOD='generalized-alpha-D4-v2'
CONTACT_LIMIT=.45
ENERGY_FRACTION=CFG['solver']['energy_error_stop']

def subdivisions(dt,rate,ratio,previous):
    # Same dyadic contact resolution as offline-rim/implicit_steel.py.
    ratio=max(1.,ratio,dt*rate/CONTACT_LIMIT)
    return max(previous//2,1<<math.ceil(math.log2(ratio)))

class Steel(Solver):
    def __init__(self,checkpoint):
        super().__init__('steel',implicit=True)
        self.dx=SIDE/self.n
        self.vol=self.dx**3/6
        self.mass_gpu=cp.asarray(self.mass)
        # Bad bits, stale-list bit, maximum squared rate and residual (FP64).
        self.flags=cp.zeros(6,'i4')
        self.bad=self.flags[:1]
        self.rates=cp.empty(self.nn,'d')
        self.active_rate=self.predicted_rate=self.peak_phase=0.
        self.count=cp.empty(self.nn,'i4')
        self.capacity=16
        self.list=cp.empty((self.capacity,self.nn,4),'i4')
        self.multipliers=cp.empty((self.capacity,self.nn),'d')
        self.contact_tmp=cp.empty(3*self.nn,'f')
        self.anchor=cp.empty_like(self.a['q'])
        self.short_graphs={}
        self.w,self.wprev,self.sprev=[cp.empty(self.nn*3,'d') for _ in range(3)]
        self.df,self.change=[cp.empty((6,self.nn*3),'d') for _ in range(2)]
        self.gram=cp.empty((6,7),'d')
        self.coef=cp.empty(6,'d')
        self.iters=0
        self.residual=0.
        self.subcycles=1
        self.energy_error=0.
        m=self.config['parameters']
        self.k_contact=.25*(m['bulk']+4*m['mu']/3)*self.dx
        self.total_mass=float(self.mult*self.mass.sum())
        with h5py.File(checkpoint,'r') as f:
            cfg=json.loads(f.attrs['config'])
            continuing=cfg.get('integrator')==METHOD
            if cfg.get('integrator') and not continuing:
                raise ValueError('Old implicit state is invalid. Restore the explicit handoff.')
            for k,v in self.config.items():
                if k in ('dt','substeps') and continuing:continue
                if v!=cfg.get(k):raise ValueError('Incompatible steel parameters '+k)
            for k,v in self.a.items():v.set(f[k][:])
            g=self.a['g'].get()
            self.frame=int(f.attrs['frame'])
            self.time=float(g[5])
            self.tA=float(g[1])
            self.steps=int(g[4])
            self.alg=self.a['acc'].copy() if not continuing else cp.asarray(f['algorithmic'][:])
            self.alg[:,3]=0.
            self.other_alg=cp.empty_like(self.alg)
            if continuing:
                self.subcycles=int(f.attrs['subcycles'])
                self.config=cfg
                self.min_drift=float(f.attrs['min_drift_J'])
                self.peak_phase=float(f.attrs['peak_contact_phase'])
            else:
                if int(f.attrs['within'])!=0 or self.time!=self.frame/FPS or float(self.a['q'][:,2].min())<=A:
                    raise ValueError('Expected an exterior handoff at an output frame')
                initial,relative=self.energy(self.a)
                self.min_drift=0.
                self.config.update(integrator=METHOD,rho_infinity=.8,dt=DT,substeps=PER,
                    switch_frame=self.frame,switch_time=self.time,switch_steps=self.steps,explicit_dt=cfg['dt'],
                    explicit_substeps=cfg['substeps'],switch_tA=self.tA,energy_at_switch_J=initial,
                    contact_phase_limit=CONTACT_LIMIT,relative_kinetic_at_switch_J=relative,
                    energy_gain_limit_J=relative*ENERGY_FRACTION,
                    residual_m=TOL,adaptive_subdivision=True)
        if g[0]!=.5 or g[2]!=0 or g[3]<0 or not (0.<float(self.a['q'][:,3].min())<=float(self.a['q'][:,3].max())<2.01):
            raise ValueError('Continuation requires completed Weyl ramp')
        self.initial_energy=self.config['energy_at_switch_J']
        current,self.relative_kinetic=self.energy(self.a)
        self.drift=current-self.initial_energy
        self.energy_error=abs(self.drift)/self.initial_energy
        self.max_free_rate=math.sqrt(2*self.k_contact/float(self.mass.min()))/float(self.a['q'][:,3].min())
        self.hierarchy=Hierarchy(self)
        self.relist(self.a['q'])
        self.update_bounds()
        self.iterations=0
    def call(self,name,n,*args):
        self.k[name](((n+127)//128,),(128,),args)
    def update_bounds(self):
        a=self.a
        self.speed=float(cp.sqrt(cp.max(cp.sum(a['p'][:,:3]**2,axis=1))))
        self.acceleration=float(cp.sqrt(cp.max(cp.sum(a['acc'][:,:3]**2,axis=1))))
    def energy(self,a):
        p2=cp.sum(a['p'][:,:3]**2,axis=1)
        ke=cp.sum(self.mass_gpu*p2/(1+cp.sqrt(1+p2/(C*C))))
        ue=(cp.sum(a['diag'][:,3])+cp.sum(a['state'][:,13:15]))*self.vol
        # D4 cancels transverse momentum. Subtract only centre-of-mass
        # translation from the kinetic scale used by the gain check.
        pz=cp.sum(self.mass_gpu*a['p'][:,2])*self.mult
        energy,kinetic,momentum=cp.stack((self.mult*(ke+ue+cp.sum(a['acc'][:,3])),
                                           self.mult*ke,pz)).get()
        p=momentum/self.total_mass
        com=self.total_mass*p*p/(1+math.sqrt(1+p*p/(C*C)))
        return float(energy),float(kinetic-com)
    def audit(self,energy):
        drift=energy-self.initial_energy
        gain=drift-self.min_drift
        if not math.isfinite(energy) or abs(drift)>self.initial_energy*ENERGY_FRACTION:
            raise ArithmeticError(f'交接后能量偏差 {drift:.6g} J')
        if gain>self.config['energy_gain_limit_J']:
            raise ArithmeticError(f'能量自最低点增加 {gain:.6g} J，超出交接时相对动能的 {ENERGY_FRACTION:.1%}')
        return drift
    def relist(self,q):
        self.flags.fill(0)
        self.anchor[:]=q
        self.head.fill(-1)
        self.call('mirrorHash',self.next.size,q,self.transform_gpu,self.images,self.head,self.next,self.mask,self.bad)
        high=cp.zeros(1,'i4')
        while True:
            self.call('partners',self.nn,q,self.images,self.reps_gpu,self.head,self.next,self.mask,self.transform_gpu,
                        self.count,self.list,np.int32(self.capacity),high)
            maximum=int(high.get()[0])
            if maximum<=self.capacity:break
            self.capacity=maximum
            self.short_graphs.clear()
            self.list=cp.empty((maximum,self.nn,4),'i4')
            self.multipliers=cp.empty((maximum,self.nn),'d')
    def contact_rate(self,dt,travel):
        a=self.a
        # A list is valid at its anchor for a skin of .35 dx. Reserve
        # the predicted pair travel before testing candidate frequencies.
        delta=a['q'][:,:3]-self.anchor[:,:3]
        if 2*float(cp.sqrt(cp.max(cp.sum(delta*delta,axis=1))))+2*travel>=.35*self.dx:
            self.relist(a['q'])
        self.call('contactRates',self.nn,a['q'],a['p'],a['acc'],self.im,self.reps_gpu,
                  self.count,self.list,np.float64(dt),np.float64(self.k_contact),np.float64(travel),self.rates)
        rate=float(self.rates.max())
        if 2*travel>=.35*self.dx:rate=max(rate,self.max_free_rate)
        return rate
    def trial(self,h):
        a=self.a;b=self.arr[1-self.at]
        self.flags[2:].fill(0)
        self.call('trialPosition',self.nn,a['q'],a['p'],self.alg,self.w,b['q'],np.float64(h),self.anchor,self.flags)
        self.call('elementStep',self.nt,b['q'],self.ids,self.inv,a['state'],b['state'],self.ff,b['diag'],self.mat,a['g'],self.bad)
        self.call('equilibrium',self.nn,b['q'],self.ptr,self.conn,self.ff,self.im,self.mat,self.reps_gpu,
                  self.count,self.list,self.alg,a['acc'],self.w,np.float64(h),b['acc'],self.hierarchy.top.rhs,self.flags)
    def short_start(self,h):
        # Capture two corrections plus the full third force evaluation. The
        # parameters and storage are fixed for each dyadic h and buffer slot.
        stream=cp.cuda.get_current_stream()
        key=(self.at,h)
        if key not in self.short_graphs:
            stream.begin_capture()
            for _ in range(2):
                self.trial(h)
                raw=self.hierarchy.top.short_solve(6 if h>DT/64 else 4)
                step=self.adjust_contact(raw,4)
                self.w+=step
            self.trial(h)
            self.short_graphs[key]=stream.end_capture()
        self.short_graphs[key].launch(stream)
    def evaluate(self,h,short=False):
        self.flags.fill(0)
        if short:self.short_start(h)
        else:self.trial(h)
        flags=self.flags.get()
        bits,stale=flags[:2]
        if bits:raise ArithmeticError(reason(bits))
        if stale:
            self.relist(self.arr[1-self.at]['q'])
            self.trial(h)
            flags=self.flags.get()
            bits=int(flags[0])
            if bits:raise ArithmeticError(reason(bits))
        rate2,err=flags[2:].view('f8')
        self.active_rate=math.sqrt(float(rate2))
        return float(err)
    def adjust_contact(self,raw,sweeps):
        mg=self.hierarchy
        step=raw
        for sweep in range(sweeps):
            out=self.contact_tmp if sweep%2==0 else mg.top.tmp
            self.call('contactCorrection',self.nn,self.arr[1-self.at]['q'],self.reps_gpu,self.count,self.list,
                      mg.top.inv,raw,step,out,np.float64(mg.kappa*self.k_contact),self.multipliers,np.int32(sweep==0))
            step=out
        return step
    def correct(self,it):
        step=self.adjust_contact(self.hierarchy.cycle(),6)
        size=min(it,6)
        self.gram.fill(0.)
        self.call('secantGram',3*self.nn,self.w,step,self.wprev,self.sprev,self.df,self.change,
                  np.int32((it-1)%6),np.int32(size),self.gram)
        if size:
            gram=self.gram.get()
            mat=gram[:size,:size]
            co=np.zeros(6)
            co[:size]=np.linalg.lstsq(mat+np.triu(mat,1).T,gram[:size,size],rcond=1.e-12)[0]
            self.coef.set(co)
        self.call('secantUpdate',3*self.nn,self.w,step,self.change,np.int32(size),self.coef)
    def endpoint(self,h,*,debug=False):
        a=self.a;b=self.arr[1-self.at]
        kappa=BETA*h*h*(1-AF)/(1-AM)
        mg=self.hierarchy
        mg.update(kappa,self.time-mg.last>=.002)
        tol=TOL*min(1.,(h/DT)**2)
        self.w.reshape(-1,3)[:]=self.alg[:,:3]*(BETA*h*h)
        age=0
        short=h<=DT/32 and not debug and cp.cuda.get_current_stream().ptr!=0
        for it in range(2 if short else 0,LIMIT):
            err=self.evaluate(h,short and it==2)
            if debug:print(it,err,tol)
            if not math.isfinite(err):raise ArithmeticError('Nonfinite endpoint residual')
            if err<=tol:break
            if it in (18,36) and mg.last!=self.time:
                mg.update(kappa,True)
                age=0
            self.correct(age)
            age+=1
        else:raise ArithmeticError(f'隐式平衡未收敛，残差 {err:.6g} m，限值 {tol:.6g} m')
        phase=h*self.active_rate
        if phase>CONTACT_LIMIT*(1.+1.e-10):
            raise ArithmeticError(f'接触步长超限，ωΔt = {phase:.6g}，未提交该步')
        self.call('acceptStep',self.nn,a['p'],self.alg,self.w,np.float64(h),b['p'],self.other_alg,self.bad)
        bits=int(self.bad.get()[0])
        if bits:raise ArithmeticError(reason(bits))
        energy,relative=self.energy(b)
        drift=self.audit(energy)
        self.time+=h;self.steps+=1
        self.tA=self.config['switch_tA']+.5*(self.time-self.config['switch_time'])
        b['g'][:]=a['g']
        b['g'][1]=self.tA
        b['g'][4:7]=cp.asarray([self.steps,self.time,h],dtype='d')
        self.at=1-self.at
        self.alg,self.other_alg=self.other_alg,self.alg
        self.residual=err;self.iters=it+1;self.iterations+=self.iters
        self.drift=drift
        self.min_drift=min(self.min_drift,drift)
        self.energy_error=abs(drift)/self.initial_energy
        self.relative_kinetic=relative
        self.peak_phase=max(self.peak_phase,phase)
    def interval(self,target):
        # Implicit equilibrium alone cannot resolve the onset and release
        # of a unilateral contact. Predict the contact frequency first.
        self.update_bounds()
        dt=target-self.time
        if not 0<dt<=DT*(1+1.e-8):raise ValueError('Invalid nominal interval')
        travel=2*self.speed*dt+self.acceleration*dt*dt
        ratio=max(dt*math.sqrt(self.acceleration/(.003*self.dx)),2*travel/(.35*self.dx))
        self.predicted_rate=self.contact_rate(dt,travel)
        count=subdivisions(dt,self.predicted_rate,ratio,self.subcycles)
        h=(DT if abs(dt-DT)<2.e-15 else dt)/count
        for _ in range(count):
            self.endpoint(h)
            self.subcycles=count
        self.time=target
        self.a['g'][5]=target
    def status(self):
        return dict(**self.summary(),method=METHOD,dt=float(self.a['g'][6]),nominal_dt=DT,
                implicit_steps=self.steps-self.config['switch_steps'],iterations=self.iters,
                residual_m=self.residual,subcycles=self.subcycles,relative_energy_error=self.energy_error,
                peak_contact_phase=self.peak_phase,energy_drift_J=self.drift,
                energy_gain_J=self.drift-self.min_drift,relative_kinetic_J=self.relative_kinetic)
