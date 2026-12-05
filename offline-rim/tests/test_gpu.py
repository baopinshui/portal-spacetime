import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
from model import load_config,mesh,plan
from backend import Solver,cp
from native import material,initial
from storage import Results,read_frame,fragments

def config(n=3):
    c=load_config();c['solver']['n']=n;c['body'].update(side=.018,center_x=0.,front_clearance=.2)
    return c

@pytest.mark.parametrize('name',['gel','steel'])
def test_cuda_flat_affine_force_and_energy(name):
    c=config();p=c['materials'][name];m=mesh(c,p)
    F=np.array([[1.0002,.0001,0],[0,.9999,0],[0,0,1.0001]])
    center=m['q'][:,:3].mean(0);m['q'][:,:3]=(m['q'][:,:3]-center)@F.T+center
    s=Solver(c,name,m);r,_=material(F.T@F,initial(),p)
    assert s.stats()['elastic_J']==pytest.approx(r[9]*c['body']['side']**3,rel=2e-9)
    forces=s.arr['force'].get();assert np.linalg.norm(forces.sum(0))<1e-8*max(1,np.linalg.norm(forces))
    E0=s.stats()['total_J'];dt=plan(c,name)['dt_seconds']
    for _ in range(40):s.step(dt)
    assert abs(s.stats()['total_J']/E0-1)<.002

def test_cuda_face_transit_has_no_artificial_strain():
    c=config(2);c['body'].update(side=.004,front_clearance=.001,center_x=0.)
    s=Solver(c,'steel');dt=1e-4
    # Force-free exact drift only: no elastic CFL restriction for this geometry test.
    s.arr['force'].fill(0)
    for _ in range(4000):
        s.launch('move',s.nn,s.arr['q'],s.arr['v'],s.arr['force'],s.arr['mass'],np.int32(s.nn),np.float64(dt),s.geo,s.arr['bad'])
    s.forces(0,False);row=s.stats()
    assert row['elastic_J']<1e-12 and row['damage_max']==0
    assert np.max(s.arr['q'].get()[:,3])<0

def test_cuda_rim_energy_gradient_and_mesh_convergence():
    values=[]
    for n in [2,4,8]:
        c=config(n);c['solver']['contact']=False;c['body']['side']=.012
        g=c['geometry'];m=mesh(c,c['materials']['gel']);X=m['reference'];s0=.02;theta0=.35;phi0=.2
        b0=g['a']-g['h']*np.cos(s0/g['h']);r0=g['R']+b0*np.cos(theta0)
        ss=s0+X[:,2];theta=theta0-X[:,0]/b0;phi=phi0+X[:,1]/r0
        b=g['a']-g['h']*np.cos(ss/g['h']);r=g['R']+b*np.cos(theta)
        m['q']=np.stack([r*np.cos(phi),r*np.sin(phi),b*np.sin(theta),g['h']*np.sin(ss/g['h'])],axis=1)
        m['v'][:]=0;s=Solver(c,'gel',m);values.append(s.stats()['elastic_J'])
        if n==4:
            index=len(X)//2;original=s.arr['q'].get();f=s.arr['force'].get()[index]
            for k in [0,2,3]:
                energies=[]
                for sg in [-1,1]:
                    q=original.copy();q[index,k]+=sg*1e-8;s.arr['q'].set(q);s.forces(0,False);energies.append(cp.sum(s.arr['diag'][:,0]).item())
                assert -(energies[1]-energies[0])/2e-8==pytest.approx(f[k],rel=3e-4,abs=1e-6)
    assert abs(values[2]-values[1])<abs(values[1]-values[0])*.65

def test_contact_conservative_and_failed_elements_do_not_lose_mass():
    c=config(2);s=Solver(c,'gel');mass=s.host['mass'].sum()
    state=s.arr['state'].get();state[:,10]=1;s.arr['state'].set(state)
    q=s.arr['q'].get();q[1,:3]=q[0,:3]+[s.diameter*.8,0,0];s.arr['q'].set(q);s.forces(0,False)
    row=s.stats();f=s.arr['force'].get()
    assert row['elastic_J']==0 and row['contact_J']>0
    assert np.linalg.norm(f.sum(0))<1e-9
    h=1e-8;energy=[]
    for sg in [-1,1]:
        qq=q.copy();qq[0,0]+=sg*h;s.arr['q'].set(qq);s.forces(0,False);energy.append(s.stats()['contact_J'])
    assert -(energy[1]-energy[0])/(2*h)==pytest.approx(f[0,0],rel=1e-6)
    assert s.arr['mass'].sum().item()==pytest.approx(mass)

def test_checkpoint_replay_and_fragment_reader(tmp_path):
    c=config(2);s=Solver(c,'gel');dt=plan(c,'gel')['dt_seconds'];path=tmp_path/'tiny.h5'
    out=Results(path,s);frame=out.frame();out.checkpoint(frame)
    for _ in range(6):s.step(dt)
    frame=out.frame();out.checkpoint(frame)
    for _ in range(4):s.step(dt)
    out.frame();expected=s.snapshot();out.close()
    s2=Solver(c,'gel');out=Results(path,s2,True)
    assert len(out.f['trajectory/time'])==2
    for _ in range(4):s2.step(dt)
    for k,v in expected.items():np.testing.assert_allclose(s2.snapshot()[k],v,atol=1e-12,rtol=1e-12)
    out.close();frame=read_frame(path);labels,info=fragments(path)
    assert frame['time']==pytest.approx(6*dt)
    assert info['components']==1 and info['total_mass_kg']==pytest.approx(s.host['mass'].sum())
