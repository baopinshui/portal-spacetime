"""Reproducible CPU scientific checks; no production simulation is launched."""
import copy,json,math,time
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from backend import Body,material,initial_state,geometry,frames
from implicit import Integrator,parameters,elastic_preconditioner

HERE=Path(__file__).resolve().parent
BASE=json.loads((HERE.parent/'offline-rim/config.json').read_text(encoding='utf-8-sig'))
REPORT={}

def config(n=2,side=.02,mode='normal_face'):
    c=copy.deepcopy(BASE);c['solver']['n']=n;c['solver']['contact']=False
    c['body'].update(side=side,center_x=0.,speed=3.,initial_mode=mode)
    return c

def materials():
    p=BASE['materials']['steel'];old=initial_state()[0]
    A=np.array([[1.1,.04,0],[.01,.95,.02],[0,0,1.02]]);C=A.T@A
    out,state=material(C,old,p,damage=False)
    rng=np.random.default_rng(21);direction=rng.normal(size=(3,3));direction=(direction+direction.T)/2
    eps=1e-6
    fd=(material(C+eps*direction,old,p,damage=False)[0][10]-material(C-eps*direction,old,p,damage=False)[0][10])/(2*eps)
    analytical=np.sum(out[:9].reshape(3,3)*direction)
    relative=abs(fd-analytical)/max(abs(analytical),1)
    assert relative<1e-6,(fd,analytical,relative)
    yield_error=abs(out[11]-(p['yield']+p['hardening']*state[9]))/p['yield']
    assert yield_error<1e-12
    assert abs(np.linalg.det(state[:9].reshape(3,3))-1)<1e-12
    R,_=np.linalg.qr(rng.normal(size=(3,3)))
    objective,_=material((R@A).T@(R@A),old,p,damage=False)
    assert np.allclose(out,objective,rtol=1e-10,atol=1e-5)
    assert np.array_equal(old,initial_state()[0])
    previous=old.copy();Ds=[];Q=[]
    for stretch in np.linspace(1,1.7,80):
        C=np.diag([stretch**2,1/stretch,1/stretch]);_,current=material(C,previous,p,ell=.01)
        assert current[9]>=previous[9] and current[10]>=previous[10]
        assert np.all(current[13:]>=previous[13:]);previous=current;Ds.append(current[10]);Q.append(current[13:].tolist())
    assert Ds[-1]==1
    # Post-initiation effective traction integrates to the configured Gf.
    sigma0=p['yield']+p['hardening']*p['onset'];wf=2*p['Gf']/sigma0;opening=np.linspace(0,wf,101)
    traction=[]
    for w in opening:
        alpha=p['onset']+w/.01
        z=initial_state()[0];z[9]=alpha
        target=p['yield']+p['hardening']*alpha;exponent=target/(3*p['mu'])
        C=np.diag(np.exp([2*exponent,-exponent,-exponent]))
        out,_=material(C,z,p,ell=.01,damage=True);traction.append(out[11])
    work=float(np.trapezoid(traction,opening));assert abs(work/p['Gf']-1)<1e-10
    REPORT['material']={'potential_gradient_relative_error':relative,'yield_relative_error':yield_error,
        'plastic_det_error':abs(np.linalg.det(state[:9].reshape(3,3))-1),'objectivity':True,
        'damage_monotone_and_complete':True,'trial_does_not_mutate_committed_state':True,
        'post_initiation_softening_work_J_m2':work}

def translation():
    b=Body(config());q=b.q.copy();v=b.v.copy();dt=.001
    integrator=Integrator(b,dt,tolerance=2e-10)
    rows=[integrator.step() for _ in range(5)]
    position=float(np.max(np.abs(b.q-(q+5*dt*v))));velocity=float(np.max(np.abs(b.v-v)))
    assert position<1e-9 and velocity<1e-6,(position,velocity)
    cp=math.sqrt((b.material['bulk']+4*b.material['mu']/3)/b.material['rho'])
    cfl=.12*min(b.host['ell'])/cp
    REPORT['steel_free_translation']={'position_error_m':position,'velocity_error_m_s':velocity,
        'implicit_dt_over_explicit_cfl':dt/cfl,'steps':rows}

class Particle:
    def __init__(self,s=-.04,speed=3.):
        self.config=config();h=BASE['geometry']['h'];a=BASE['geometry']['a']
        self.q=np.array([[0,0,a-h*np.cos(s/h),h*np.sin(s/h)]])
        self.v=np.array([[0,0,speed*np.sin(s/h),speed*np.cos(s/h)]])
        self.mass=np.ones(1);self.nn=1;self.state=initial_state()
    def trial(self,q,old):
        return dict(force=np.zeros_like(q),state=old.copy(),diag=np.zeros((1,8)),contact_J=0.)

def geodesic():
    rows=[];duration=.02;h=BASE['geometry']['h'];a=BASE['geometry']['a'];s=-.04+3*duration
    exact=np.array([[0,0,a-h*np.cos(s/h),h*np.sin(s/h)]])
    for dt in [.001,.0005,.00025]:
        b=Particle();i=Integrator(b,dt,rho=.8,tolerance=2e-13,precondition=False)
        for _ in range(round(duration/dt)):last=i.step()
        rows.append({'dt':dt,'position_error_m':float(np.linalg.norm(b.q-exact)),
            'speed_error_m_s':float(abs(np.linalg.norm(b.v)-3)),
            'normal_velocity_m_s':last['normal_velocity_m_s'],'constraint_m':last['constraint_m'],
            'energy_defect_J':last['numerical_energy_defect_J']})
    ratio=rows[0]['position_error_m']/rows[1]['position_error_m']
    assert 3.5<ratio<4.5,rows
    assert max(r['constraint_m'] for r in rows)<1e-12
    REPORT['new_metric_free_geodesic']=rows

def oscillator():
    rows=[];omega=6000.;duration=.002
    for dt in [.0005,.00005,.000025,.0000125]:
        am,af,beta,gamma=parameters(.8);x=1.;v=0.;physical=-omega**2*x;alg=physical
        initial=.5*omega**2;maximum=initial
        for _ in range(round(duration/dt)):
            pred=x+dt*v+dt*dt*(.5-beta)*alg
            target=pred+beta*dt*dt*(af*physical-am*alg)/(1-am)
            kappa=beta*dt*dt*(1-af)/(1-am)
            q=target/(1+kappa*omega**2);an=(q-pred)/(beta*dt*dt)
            vn=v+dt*((1-gamma)*alg+gamma*an);physical=-omega**2*q;x=q;v=vn;alg=an
            maximum=max(maximum,.5*(v*v+omega**2*x*x))
        error=math.hypot(x-math.cos(omega*duration),v/omega+math.sin(omega*duration))
        rows.append({'dt':dt,'omega_dt':omega*dt,'phase_space_error':error,'final_energy_ratio':(.5*(v*v+omega**2*x*x))/initial,'maximum_energy_ratio':maximum/initial})
    assert rows[0]['maximum_energy_ratio']<1.01
    assert rows[-2]['phase_space_error']/rows[-1]['phase_space_error']>3.5
    REPORT['stiff_oscillator_stability_is_not_accuracy']=rows

def rollback():
    b=Body(config());i=Integrator(b,.001);before=[b.q.copy(),b.v.copy(),b.state.copy(),i.algorithmic.copy(),i.physical.copy()]
    original=b.trial
    def invalid(q,old):raise ValueError('deliberate invalid candidate')
    b.trial=invalid
    try:i.step()
    except ValueError:pass
    else:raise AssertionError('failure was not propagated')
    for a,z in zip(before,[b.q,b.v,b.state,i.algorithmic,i.physical]):assert np.array_equal(a,z)
    assert i.time==0 and i.steps==0
    b.trial=original;REPORT['failure_rollback']=True

def vibration():
    """Small-amplitude whole-body mode against independent eigenmode solution."""
    b=Body(config());b.v[:]=0.;b.damage=False
    q=b.q.copy();n=geometry(q,b.config['geometry'])[1];B=frames(n)
    # The actual force Jacobian is independently differenced, not the preconditioner.
    N=b.nn*3;eps=1e-7;K=np.empty((N,N))
    for j in range(N):
        dq=np.zeros((b.nn,3));dq.ravel()[j]=eps;dQ=np.einsum('nij,nj->ni',B,dq)
        fp=b.trial(q+dQ,b.state)['force'];fm=b.trial(q-dQ,b.state)['force']
        K[:,j]=-np.einsum('nij,ni->nj',B,(fp-fm)/(2*eps)).ravel()
    asym=float(np.linalg.norm(K-K.T)/np.linalg.norm(K));assert asym<1e-7,asym
    mass=np.repeat(b.mass,3);values,modes=eigh((K+K.T)/2,np.diag(mass))
    selected=np.flatnonzero(values>values[-1]*1e-6)[0];omega=np.sqrt(values[selected]);mode=modes[:,selected]
    mode*=1e-9/np.max(np.abs(mode));dQ=np.einsum('nij,nj->ni',B,mode.reshape(-1,3))
    duration=1/omega;rows=[]
    for count in [10,20,40]:
        body=Body(config());body.v[:]=0.;body.damage=False;body.q+=dQ
        integrator=Integrator(body,duration/count,rho=.8,tolerance=1e-15,max_newton=12)
        for _ in range(count):last=integrator.step()
        displacement=np.einsum('nij,ni->nj',B,body.q-q).ravel()
        amplitude=float(np.sum(mass*mode*displacement)/np.sum(mass*mode*mode))
        error=abs(amplitude-np.cos(omega*duration))
        rows.append({'steps':count,'dt':duration/count,'amplitude_error':error,'energy_defect_J':last['numerical_energy_defect_J']})
    assert rows[0]['amplitude_error']/rows[1]['amplitude_error']>3,rows
    REPORT['steel_fem_eigenmode']={'omega_rad_s':float(omega),'force_jacobian_asymmetry':asym,'refinement':rows}

def rim():
    rows=[];solutions=[];duration=.004
    for dt in [2e-5,1e-5,5e-6]:
        c=config(mode='exterior_radial');c['body']['front_clearance']=.0001
        b=Body(c);i=Integrator(b,dt,tolerance=1e-11,max_newton=16)
        maxnormal=0.;maxdefect=0.;calls=0;iterations=0;wall=0.
        for _ in range(round(duration/dt)):
            last=i.step();maxnormal=max(maxnormal,last['normal_velocity_m_s'])
            maxdefect=max(maxdefect,abs(last['numerical_energy_defect_J']/i.initial_total))
            calls+=last['residual_evaluations'];iterations+=last['newton_iterations'];wall+=last['wall_s']
        solutions.append(b.q.copy())
        cp=np.sqrt((b.material['bulk']+4*b.material['mu']/3)/b.material['rho'])
        rows.append({'dt':dt,'steps':i.steps,'cfl_ratio':float(dt/(.12*min(b.host['ell'])/cp)),
            'maximum_relative_energy_defect':maxdefect,'maximum_normal_velocity_m_s':maxnormal,
            'final_damage':float(b.state[:,10].max()),'final_max_plastic_strain':float(b.state[:,9].max()),
            'newton_iterations_mean':iterations/i.steps,'residual_evaluations_mean':calls/i.steps,'cpu_wall_seconds':wall,
            'mass_error_relative':float(abs(b.mass.sum()/(b.material['rho']*.02**3)-1))})
    differences=[float(np.linalg.norm(solutions[j]-solutions[j+1])) for j in range(2)]
    assert differences[1]<differences[0],differences
    assert max(row['maximum_relative_energy_defect'] for row in rows)<.001,rows
    REPORT['steel_rim_time_refinement']={'geometry':BASE['geometry'],'side_m':.02,'n':2,'speed_m_s':3,
        'duration_s':duration,'runs':rows,'successive_position_differences_l2_m':differences,
        'note':'Small reference body; no claim of full cube fracture convergence or production speedup.'}

def curved_force():
    c=config(mode='exterior_radial');c['body']['front_clearance']=.0001
    b=Body(c);q=b.q.copy();q[:,0]-=.004;q=geometry(q,c['geometry'],retract=True)[0]
    b.damage=False;r=b.trial(q,b.state);B=frames(geometry(q,c['geometry'])[1])
    rng=np.random.default_rng(23);direction=np.einsum('nij,nj->ni',B,rng.normal(size=(b.nn,3)))
    eps=3e-9
    qp=geometry(q+eps*direction,c['geometry'],retract=True)[0]
    qm=geometry(q-eps*direction,c['geometry'],retract=True)[0]
    fd=(np.sum(b.trial(qp,b.state)['diag'][:,6])-np.sum(b.trial(qm,b.state)['diag'][:,6]))/(2*eps)
    exact=-np.sum(r['force']*direction);error=abs(fd-exact)/abs(exact)
    assert error<2e-6,(fd,exact,error)
    REPORT['curved_material_force_potential_gradient_relative_error']=float(error)

def other_directions_and_restart():
    from run_reference import save,restore,hashes
    rows=[]
    for mode in ['normal_face','interior_radial']:
        c=config(mode=mode);c['body'].update(front_clearance=.0001,center_x=2.)
        b=Body(c);i=Integrator(b,1e-5,tolerance=1e-11)
        for _ in range(100):last=i.step()
        rows.append(dict(mode=mode,final=last))
    folder=HERE/'checks';folder.mkdir(exist_ok=True);path=folder/'restart.npz'
    save(path,i,hashes());restored=restore(path);i.step();restored.step()
    for a,b in [(i.body.q,restored.body.q),(i.body.v,restored.body.v),(i.body.state,restored.body.state)]:assert np.array_equal(a,b)
    REPORT['other_directions_small_reference']=rows;REPORT['checkpoint_resume_bitwise_equal']=True

def spatial_reference():
    rows=[]
    for n in [2,4,8]:
        c=config(n=n,mode='exterior_radial');c['body']['front_clearance']=.0001;b=Body(c)
        rows.append({'n':n,'mass_relative_error':float(abs(b.mass.sum()/(b.material['rho']*.02**3)-1))})
    assert rows[0]['mass_relative_error']/rows[1]['mass_relative_error']>3.5
    assert rows[1]['mass_relative_error']/rows[2]['mass_relative_error']>3.5
    REPORT['initial_chart_volume_spatial_refinement']=rows

if __name__=='__main__':
    started=time.perf_counter()
    for test in [materials,translation,geodesic,oscillator,rollback,vibration,curved_force,rim,other_directions_and_restart,spatial_reference]:
        print(test.__name__,flush=True);test()
    REPORT['wall_seconds']=time.perf_counter()-started
    (HERE/'validation.json').write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
    print(json.dumps(REPORT,indent=2))
