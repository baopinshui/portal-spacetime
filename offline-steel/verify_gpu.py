"""Reproduce the steel CUDA constitutive, metric, restart and export checks."""
import importlib.util
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RIM=ROOT/'offline-rim'
CASES=RIM/'experiments/gel-steel-four'
sys.path.insert(0,str(RIM))
from implicit_steel import ImplicitSteel,cp
from model import load_config,mesh,plan,production_plan
from storage import Results
from run import run_one,checked_step


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def config(mode,n):
    c=load_config(CASES/f'steel_{mode}.json')
    c['solver']['n']=n;c['body']['side']=n*.01375
    return c


def material():
    cpu=module('steel_cpu_reference',ROOT/'offline-steel/backend.py')
    c=config('normal_face',4);c['body']['center_x']=0.
    b=cpu.Body(c);s=ImplicitSteel(c,coast=False)
    errors=[];damage=[]
    for stretch in (1.0001,1.02,1.145,1.23,1.18):
        q=b.q.copy();q[:,0]*=stretch;q[:,1]/=np.sqrt(stretch)
        q[:,2]=b.q[:,2].mean()+(q[:,2]-b.q[:,2].mean())/np.sqrt(stretch)
        ref=b.trial(q,b.state)
        f=s.evaluate(cp.asarray(q),commit=True).get()
        # Two independently assembled virtual-work forces (CPU AD and CUDA).
        force=np.max(abs(f-ref['force']))/max(1.,np.max(abs(ref['force'])))
        stress=s.trial_diag[:,2].get()
        np.testing.assert_allclose(stress,ref['diag'][:,3].reshape(-1,4).max(axis=1),rtol=2e-9,atol=.15)
        np.testing.assert_allclose(s.next_gp.get().reshape(-1,15),ref['state'],rtol=2e-9,atol=1e-8)
        assert force<2e-8,(stretch,force)
        damage.append(float(s.next_gp[:,:,10].max()));errors.append(force)
        b.state=ref['state'];s.gp,s.next_gp=s.next_gp,s.gp;s.uniform,s.next_uniform=s.next_uniform,s.uniform
    assert damage[0]==0 and 0<damage[2]<1 and damage[-1]==1,damage
    return dict(force_relative_errors=errors,damage=damage)


def metric():
    # Read the actual nodal chart and coframe compiled into the production force kernel.
    c=config('normal_face',4);s=ImplicitSteel(c,coast=False)
    source='#define HD __device__ __forceinline__\n'+'\n'.join(
        path.read_text() for path in (RIM/'core.h',ROOT/'offline-steel/steel_law.h',
            ROOT/'offline-steel/pullback.h',ROOT/'offline-steel/steel_gpu.cu'))
    probe=cp.RawKernel(source+r"""
    extern "C" __global__ void metric_at(double padding,const double* x,Geo g,double* out){
        M H{},derivative[3]{};double q[3]={x[0],x[1],x[2]};
        exterior_frame(q,g,padding,H,derivative);
        for(int i=0;i<9;i++)out[i]=H.a[i];
    }""",'metric_at',options=('--std=c++17',))
    g=c['geometry'];R,a,h=(g[k] for k in ('R','a','h'));L=np.pi*h/2;errors=[]
    for arc in (-.71,-.16,-.061,-.016,.031,.072,.15):
        b=a-h*np.cos(arc/h) if abs(arc)<L else a+abs(arc)-L
        w=h*np.sin(arc/h) if abs(arc)<L else np.sign(arc)*h
        bp=np.sin(arc/h) if abs(arc)<L else np.sign(arc)
        wp=np.cos(arc/h) if abs(arc)<L else 0
        for theta in (-1.,.42,1.1,-2.,2.2,-3.,3.):
            if abs(theta)<=np.pi/2:
                r=R+b*np.cos(theta);z=b*np.sin(theta)
                ds=[bp*np.cos(theta),0,bp*np.sin(theta),wp]
                dm=[-np.sin(theta),0,np.cos(theta),0]
            else:
                r=0. if abs(theta)==3 else R-.38;z=np.sign(theta)*b
                ds=[0,0,np.sign(theta)*bp,wp];dm=[1,0,0,0]
            Q=cp.asarray([[r,0,z,w]]);B=np.array([ds,dm,[0,1,0,0]]).T
            for padding in (0.,.53):
                x=cp.empty(3);J=cp.empty((3,4));H=cp.empty((3,3))
                s.launch('steel_chart',1,np.int32(1),Q,x,J,s.geo,np.float64(padding),s.arr['bad']);s.check()
                probe((1,),(1,),(np.float64(padding),x,s.geo,H))
                A=H.get()@J.get()@B
                errors.append(float(np.max(abs(A.T@A-np.eye(3)))))
    assert max(errors)<2e-10,max(errors)
    return dict(samples=len(errors),max_metric_error=max(errors))


def curved_work():
    rows={}
    for mode in ('normal_face','interior_radial'):
        c=config(mode,4);c['body']['front_clearance']=.0001
        c['materials']['steel']['yield']=1e20;c['solver']['contact']=False
        s=ImplicitSteel(c)
        q,normal=s.project(s.arr['q']+.002*s.arr['v'])
        u=cp.asarray(np.random.default_rng(42).normal(size=q.shape))
        u-=normal*cp.sum(u*normal,axis=1)[:,None]
        force=s.evaluate(q,commit=True);work=-float(cp.sum(u*force))
        energies=[];eps=1e-8
        for sign in (-1,1):
            candidate,_=s.project(q+sign*eps*u);s.evaluate(candidate,commit=True)
            energies.append(float(s.trial_diag[:,0].sum()))
        difference=(energies[1]-energies[0])/(2*eps)
        rows[mode]=abs(work-difference)/max(abs(work),abs(difference),1.)
        assert rows[mode]<1e-5,(mode,work,difference)
    return rows


def restart(root):
    c=config('normal_face',8);c['body']['front_clearance']=.0001
    s=ImplicitSteel(c);dt=1/24000
    for _ in range(125):s.step_checked(dt,s.initial_energy)
    assert s.stats()['plastic_strain_max']>0
    with_h5=root/'restart.h5'
    out=Results(with_h5,s);out.checkpoint(out.frame());out.close()
    r=ImplicitSteel(c);out=Results(with_h5,r,True);out.close()
    for k in ('gauss_state','physical','algorithmic','steel_diag','q','v'):
        np.testing.assert_array_equal(s.snapshot()[k],r.snapshot()[k])
    for _ in range(3):
        s.step_checked(dt,s.initial_energy);r.step_checked(dt,r.initial_energy)
    delta=float(cp.abs(s.arr['q']-r.arr['q']).max())
    assert delta<5e-9,delta
    # A deliberately impossible energy budget exercises transactional cutoff.
    before=r.snapshot();clock=r.time
    try:r.step_checked(dt,r.initial_energy*2)
    except RuntimeError:pass
    else:raise AssertionError('Missing energy cutoff')
    assert r.time==clock
    for key,val in r.snapshot().items():np.testing.assert_array_equal(val,before[key])
    return dict(time=r.time,max_position_difference_m=delta,alpha=s.stats()['plastic_strain_max'])


def export(root,n=16):
    c=config('normal_face',n);c['body']['front_clearance']=.09975
    c['solver'].update(duration=2/60,diagnostic_seconds=1/60)
    # Pause at the first free-flight frame and run the normal resume and export paths.
    folder=root/'steel_normal_face';stop=root/'PAUSE';stop.touch()
    try:run_one(c,'steel',folder,False,queue_stop=stop)
    except InterruptedError:pass
    else:raise AssertionError('Missing pause')
    stop.unlink()
    result=run_one(c,'steel',folder,True)
    assert result['t']==2/60 and not result['cutoff'],result
    ui=module('steel_queue',CASES/'queue_ui.py');ui.display_files(root,folder.name,'钢铁 · 法向','steel')
    display=json.loads((folder/'display.json').read_text(encoding='utf8'))
    html=Path(display['preview']);scene=Path(display['scene'])
    manifest=json.loads((scene/'result.material.json').read_text(encoding='utf8'))
    assert html.exists() and (scene/'scene.json').exists() and manifest['end']==result['t']
    assert manifest['physics']['metric']=='portal-symmetric-new' and manifest['material']['kind']==1 and manifest['packets']
    return dict(n=n,end=result['t'],html_bytes=html.stat().st_size,packet_count=len(manifest['packets']))


def fragment_contact():
    c=config('normal_face',8);c['body']['center_x']=0.
    s=ImplicitSteel(c,coast=False);a=s.arr;x=a['q'][:,0]
    centre=x[a['tets']].mean(axis=1)
    failed=(centre>0)&(centre<s.dx)
    s.gp[failed,:,10]=1.;s.evaluate(a['q'],commit=True)
    s.diag,s.trial_diag=s.trial_diag,s.diag
    a['v'].fill(0);a['v'][:,0]=cp.where(x<=0,1.,-1.)
    energy=s.energy(a['v'],s.diag);left=x<=0;peak=0.;error=0.
    # Sample accepted substeps: the impact lasts less than one nominal interval.
    step=s._step
    def observe(dt,initial):
        nonlocal peak
        err=step(dt,initial);peak=max(peak,float(a['contact_energy'].sum()))
        return err
    s._step=observe
    for _ in range(50):error=max(error,s.step_checked(1/24000,energy))
    vl=float(cp.average(a['v'][left,0],weights=a['mass'][left]))
    vr=float(cp.average(a['v'][~left,0],weights=a['mass'][~left]))
    assert peak>0 and vl<vr and error<c['solver']['energy_error_stop'],(peak,vl,vr,error)
    return dict(failed_tetrahedra=int(failed.sum()),peak_contact_J=peak,final_vx_m_s=[vl,vr],max_relative_energy_error=error)


def benchmark():
    from backend import Solver
    rows={}
    for mode in ('exterior_radial','interior_radial','normal_face'):
        c=config(mode,64);dt=production_plan(c,'steel')['dt_seconds']
        s=ImplicitSteel(c);s.coast(s.coast_end);initial=s.initial_energy
        start=time.perf_counter()
        intervals=round(.003/dt)
        for _ in range(intervals):s.step_checked(dt,initial)
        implicit=time.perf_counter()-start;stats=s.stats()
        del s;cp.get_default_memory_pool().free_all_blocks()
        data=mesh(c,c['materials']['steel']);data['q']+=data['v']*(c['body']['front_clearance']/c['body']['speed'])
        explicit=Solver(c,'steel',data);h=plan(c,'steel')['dt_seconds'];energy=explicit.stats()['total_J']
        checked_step(explicit,h,energy);start=time.perf_counter()
        for _ in range(48):checked_step(explicit,h,energy)
        baseline=(time.perf_counter()-start)/48
        rows[mode]=dict(implicit_window_s=intervals*dt,implicit_nominal_step_s=dt,implicit_wall_s=implicit,explicit_step_s=h,explicit_wall_per_step_s=baseline,
            throughput_ratio=(baseline/h)/(implicit/(intervals*dt)),peak_final_plastic_strain=stats['plastic_strain_max'])
        del explicit,data;cp.get_default_memory_pool().free_all_blocks()
        print(mode,rows[mode],flush=True)
    return rows


def refinement():
    rows={}
    for mode in ('exterior_radial','interior_radial','normal_face'):
        c=config(mode,8);c['body']['front_clearance']=.0001;outputs=[]
        for factor in (1,2):
            s=ImplicitSteel(c);dt=s.nominal_dt/factor
            for _ in range(round(.006/dt)):s.step_checked(dt,s.initial_energy)
            outputs.append((s.arr['q'].get(),s.stats()))
        (q,r),(fine,reference)=outputs
        dq=float(np.linalg.norm(q-fine,axis=1).max())
        sigma=[x['max_kirchhoff_vm_Pa']/1e6 for x in (r,reference)]
        assert dq<.002*s.dx and abs(sigma[0]-sigma[1])<.02*sigma[1],(mode,dq,sigma)
        rows[mode]=dict(time_s=r['t'],max_position_difference_m=dq,max_von_mises_MPa=sigma,
            max_plastic_strain=[x['plastic_strain_max'] for x in (r,reference)])
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--full-grid',action='store_true',help='64^3 bounded timings and 64^3 output/restart/export')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        jobs=[('metric',metric),('curved_work',curved_work),('material',material),('restart',lambda:restart(Path(temp))),
              ('fragment_contact',fragment_contact),('refinement',refinement),
              ('export',lambda:export(Path(temp),64 if args.full_grid else 16))]
        if args.full_grid:jobs.append(('benchmark',benchmark))
        report=dict(device=cp.cuda.runtime.getDeviceProperties(0)['name'].decode())
        for name,fn in jobs:
            report[name]=fn();print(name,report[name],flush=True)
        if args.report:args.report.write_text(json.dumps(report,indent=2),encoding='utf8')
        print(json.dumps(report,indent=2))

