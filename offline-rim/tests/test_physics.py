import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
from model import load_config,mesh,plan,young
from native import edge,drift,surface,material,initial

C=load_config();G=C['geometry']

def embed(s,theta,phi):
    b=G['a']-G['h']*np.cos(s/G['h']) if abs(s)<G['a'] else abs(s)
    w=G['h']*np.sin(s/G['h']) if abs(s)<G['a'] else np.sign(s)*G['h']
    r=G['R']+b*np.cos(theta)
    return np.array([r*np.cos(phi),r*np.sin(phi),b*np.sin(theta),w])

def test_pullback_matches_new_metric():
    for s in [-.08,-.031,0,.047,.088]:
        for theta in [-1.4,-.3,.8]:
            phi=.71;x=np.array([s,theta,phi]);step=1e-6;J=[]
            for i in range(3):
                d=np.eye(3)[i]*step;J.append((embed(*(x+d))-embed(*(x-d)))/(2*step))
            b=G['a']-G['h']*np.cos(s/G['h']);r=G['R']+b*np.cos(theta)
            np.testing.assert_allclose(np.array(J)@np.array(J).T,np.diag([1,b*b,r*r]),rtol=3e-8,atol=1e-9)
            assert abs(surface(embed(*x),np.zeros(4),G)[4])<1e-14

def test_flat_face_axis_and_cross_throat_are_exact():
    h=G['h'];a=G['a'];p=np.array([0.,0.,.2,h]);q=np.array([.1,0,.3,-h])
    l,grad=edge(p,q,G)
    assert l==pytest.approx(np.hypot(.1,.5),rel=1e-14)
    assert np.isfinite(grad).all()

def test_geodesic_crosses_face_throat_without_spurious_acceleration():
    start=np.array([.2,0,.2,G['h']]);vel=np.array([0,0,-.5,0.])
    for dt in [.0004,.0002]:
        q,v=drift(start,vel,G,dt,round(1.2/dt))
        np.testing.assert_allclose(q,[.2,0,.4,-G['h']],atol=2e-8)
        np.testing.assert_allclose(v,[0,0,.5,0],atol=2e-8)

def test_rim_geodesic_energy_and_angular_momentum():
    q=embed(.02,.2,.4);eps=1e-6
    dq=(embed(.02+eps,.2,.4)-embed(.02-eps,.2,.4))/(2*eps)
    v=.3*dq+np.array([-q[1],q[0],0,0])*.03
    E=np.dot(v,v);L=q[0]*v[1]-q[1]*v[0]
    q,v=drift(q,v,G,1e-5,6000)
    assert abs(np.dot(v,v)/E-1)<1e-9
    assert abs(q[0]*v[1]-q[1]*v[0]-L)<1e-10
    assert abs(surface(q,v,G)[4])<1e-14

@pytest.mark.parametrize('p,q',[
    (embed(.02,.2,.4),embed(.03,.3,.41)),
    (embed(.085,.2,.4),embed(.10,.3,.41)),
    (embed(-.02,-.2,.4),embed(.02,.3,.41)),
    (embed(.03,1.56,.4),np.array([1.99*np.cos(.401),1.99*np.sin(.401),G['a']-G['h']*np.cos(.031/G['h']),G['h']*np.sin(.031/G['h'])]))])
def test_intrinsic_force_is_energy_gradient(p,q):
    x=np.r_[p,q];l,grad=edge(p,q,G);fd=[]
    for i in range(8):
        d=np.eye(8)[i]*1e-7
        fd.append((edge((x+d)[:4],(x+d)[4:],G)[0]-edge((x-d)[:4],(x-d)[4:],G)[0])/2e-7)
    np.testing.assert_allclose(grad,fd,rtol=3e-5,atol=2e-6)
    assert edge(q,p,G)[0]==pytest.approx(l,rel=2e-13)

@pytest.mark.parametrize('name',['gel','steel'])
def test_constitutive_force_energy_gradient(name):
    rng=np.random.default_rng(12);p=C['materials'][name];st=initial()
    if name=='steel':st[:9]=np.diag([.001,-.0005,-.0005]).ravel()
    for _ in range(8):
        F=np.eye(3)+rng.normal(size=(3,3))*.015;cc=F.T@F
        r,_=material(cc,st,p);S=r[:9].reshape(3,3)
        for i,j in [(0,0),(1,1),(0,2),(1,2)]:
            d=np.zeros((3,3));d[i,j]+=1e-7;d[j,i]+=1e-7
            fd=(material(cc+d,st,p)[0][9]-material(cc-d,st,p)[0][9])/2
            assert fd==pytest.approx(np.sum(S*d),rel=2e-6,abs=1e-5)

def test_gel_relaxation_and_damage_are_irreversible_energy_accounted():
    p=C['materials']['gel'];cc=np.diag(np.exp([.05,-.025,-.025]));st=initial()
    before,_=material(cc,st,p);after,st=material(cc,st,p,dt=.1,update=True)
    assert after[9]<before[9]
    assert after[9]+st[13]+st[14]==pytest.approx(before[9],rel=1e-12)
    for e in np.linspace(.03,2.,100):
        old=st[10];_,st=material(np.diag(np.exp([2*e,-e,-e])),st,p,update=True)
        assert st[10]>=old
    assert st[10]==1
    r,st=material(np.eye(3),st,p,update=True)
    assert r[9]==0 and not np.any(r[:9])

def test_steel_yield_plastic_work_and_fracture():
    p=C['materials']['steel'];st=initial()
    for e in np.linspace(0,.5,250):
        cc=np.diag(np.exp([2*e,-e,-e]));before,_=material(cc,st,p)
        oldheat=st[13]+st[14];after,st=material(cc,st,p,ell=.008,update=True)
        assert after[9]+st[13]+st[14]-oldheat==pytest.approx(before[9],rel=1e-10,abs=1e-7)
        if st[10]<1:assert after[11]/(1-st[10])<=p['yield']+p['hardening']*st[9]+1e-4
    assert st[9]>.12 and st[10]==1 and st[13]>0 and st[14]>0

def test_gel_crack_band_energy_matches_Gf():
    p=C['materials']['gel'];ell=.008;st=initial();mu=p['mu']+p['muv'];K=p['bulk']
    nu=(3*K-2*mu)/(2*(3*K+mu));E=9*K*mu/(3*K+mu)
    end=2*p['Gf']/(E*p['onset']*ell)
    for strain in np.linspace(0,end*1.01,10001):
        _,st=material(np.diag(np.exp([2*strain,-2*nu*strain,-2*nu*strain])),st,p,ell=ell,update=True)
    assert st[10]==1
    assert st[14]*ell==pytest.approx(p['Gf'],rel=.001)

def test_mesh_mass_reference_energy_and_defaults():
    import copy
    c=copy.deepcopy(C);c['solver']['n']=3;c['body']['side']=.03
    p=c['materials']['steel'];m=mesh(c,p)
    assert np.sum(m['mass'])==pytest.approx(p['rho']*.03**3,rel=2e-14)
    assert (m['vol']>0).all()
    assert young(p)==pytest.approx(210e9)
    assert C['geometry']['h']==pytest.approx(.18/np.pi,rel=1e-14)
    assert plan(C,'steel')['total_steps']>1000000
