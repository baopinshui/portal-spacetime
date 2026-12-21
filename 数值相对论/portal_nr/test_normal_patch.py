"""Independent checks of the matched normal inner solution."""
import numpy as np
import pytest
if __package__:
    from . import normal_patch as P, elastic_impact as E, impact_wave
else:
    import normal_patch as P, elastic_impact as E, impact_wave


def test_ordinary_normal_material_interface():
    # A single unbroken material at its plane of reflection symmetry.
    # The two-sided calculation receives no mirror condition and must
    # reproduce this compressed half-slab including its interior waves.
    n=24
    steps=72
    x=np.full(n,np.sqrt(.75))
    y=np.full(n,.5)
    impulse=0.
    for j in range(steps):
        xa,ya=x,y
        for it in range(14):
            V,F,M=impact_wave._discrete_gradient(x,y,xa,ya,3.,3.)
            v=np.r_[V[0],(.25*V[:-1]+.75*V[1:]),0.]
            f=np.r_[0.,(.75*F[:-1]+.25*F[1:]),F[-1]]
            dx=np.diff(v)/48.
            dp=-np.diff(f)/48.
            xa=x+dx
            ya=y+(dp+3.*(y+ya)*dx/(x*xa))/M
        x,y=xa,ya
        impulse+=F[-1]/(48*n)
    w=np.ones(2*n)
    s,q,u=P._column(w,w*3,.5,1./n,steps/(48.*n),steps,17)
    np.testing.assert_allclose(q[:n],x,rtol=0,atol=5.e-14)
    np.testing.assert_allclose(u[:n],y,rtol=0,atol=5.e-14)
    assert abs(s[0]-impulse)<1.e-13
    assert np.max(abs(q-q[::-1]))<3.e-14 and np.max(abs(u+u[::-1]))<3.e-14
    assert s[2]>0. and s[5]<2.e-13
    assert 0.<s[12] and abs(s[12]-s[13])<2.e-14


def test_contact_open_and_nonadhesive():
    assert P._join(1.,1.,5.,7.,2.2)==pytest.approx((1.,1.,0.,.2))
    assert P._join(1.,1.,5.,7.,2.)==(1.,1.,0.,0.)
    for ratio in [1.e-6,1.,1.e6]:
        l,r,p,gap=P._join(.75,.96,ratio,1.,1.28)
        assert l+r==pytest.approx(1.28,abs=2.e-15)
        assert p>0. and gap==0.
        assert p==pytest.approx(ratio*(.75/l-1.),abs=3.e-10)
        assert p==pytest.approx(.96/r-1.,abs=1.e-14)
    with pytest.raises(ArithmeticError):P._join(1.,1.,2.,3.,-.1)


def test_unequal_slabs_energy_transfer_and_reflection():
    n=20
    w=np.r_[np.full(n,.2),np.full(n,.6)]
    A=np.r_[np.full(n,3.),np.full(n,2.91)]
    args=.5,.05,.18,240,18
    s,q,u=P._column(w,A,*args)
    t,a,b=P._column(w[::-1],A[::-1],*args)
    assert s[0]>0. and s[1]<0. and s[2]>0.
    assert np.max(s[6:12])<1.e-12
    np.testing.assert_allclose((s[0],s[1],s[12]),(t[0],-t[1],t[13]),atol=1.e-13)
    np.testing.assert_allclose(q,a[::-1],atol=1.e-13)
    np.testing.assert_allclose(u,-b[::-1],atol=1.e-13)


def test_normal_reduction_from_3d_action():
    pair=P.Pair()
    for p,d in ((.0,.0002),(.02,.001),(.08,.03)):
        w,c=P.coefficients(pair,np.array([p]),np.array([d]))
        z=np.sqrt(pair.a**2-p*p)-d
        s=np.hypot(p,z)
        a,b=p/s,z/s
        rot=np.array([[a,b,0.],[0.,0.,1.],[b,-a,0.]])
        co=np.cos(s/pair.h)
        B=np.pi/2-co
        X,Y=co/B,co*a/(pair.R/pair.h+B*a)
        coeff=.5*np.array([-(X+Y),X*(Y-1.),Y*(X-1.)])
        vol=(B*pair.h/s)*(pair.R+B*pair.h*a)/(pair.R+p)
        for sign in (1,-1):
            weight=w[0,0]/vol
            A=3.+sign*c[0,0]
            C=3.+sign*coeff/weight
            T=(np.sum(C)-(2*A-3))*.5
            for q,u in ((.41,.3),(.9,-.5)):
                node=E.Node(sign,weight,coeff,vol,np.diag([1.,1.,q])@rot)
                v=np.array([0.,0.,u])
                cp,H,_=impact_wave._state(q,u,A,T)
                assert node.momentum(v)[2]==pytest.approx(sign*w[0,0]*cp,rel=2.e-14)
                assert node.energy(v)==pytest.approx(sign*w[0,0]*H,rel=2.e-14)


def test_normal_ray_timing_and_projected_area():
    pair=P.Pair()
    t=1.e-3
    p,q,age,area,Z=P.rays(pair,t,10).T
    assert np.all((age>0.)&(age<t)&(p>0.)&(q>0.)&(area>0.))
    T=pair.contact+t-age
    for s,r in ((-1,p),(1,q)):
        zz=s*(pair.d*.5-pair.v*T-np.sqrt(pair.a**2-r*r)/pair.gamma)
        np.testing.assert_allclose(zz,Z,atol=1.e-15)
    a=P.rays(pair,t,14)[:,3].sum()
    assert area.sum()==pytest.approx(a,rel=1.e-12)


def test_patch_stress_and_causality():
    result=P.patch(order=4,cells=24)
    assert result['linear_planar_delta_gkk_peak']>0.
    assert result['null_mirror_residual']<1.e-17
    for sign in (1,-1):
        x=result[str(sign)]
        assert sign*x['signed_impulse_on_A']<0.
        assert x['min_compression_pressure']>0. and x['max_final_gap']==0.
        assert 0.<x['interface_speed']<1. and x['min_stretch']>0.
        for k in ('iteration_error','max_relative_energy_error','max_impulse_error',
                  'max_relative_work_error','far_velocity_change'):
            assert x[k]<1.e-12


def test_fast_edge_regression():
    # At this negative-phase ray the old massless end stencil reached 1.105c
    # even though the integrated energy error looked excellent.
    p=P.Pair()
    a,b,age,area,z=P.rays(p,.001,8)[32]
    cells=192
    dx=4*p.gamma*age/cells
    x=(np.arange(cells)+.5)*dx
    L=P.coefficients(p,np.array([a]),x[::-1])
    R=P.coefficients(p,np.array([b]),x)
    w,c=[np.hstack((l,r)).ravel() for l,r in zip(L,R)]
    assert w[cells-1]/w[cells]>26.
    out,q,u=P._column(w,3.-c,p.v,dx,age,2661,20)
    assert 0.<out[5]<1. and out[2]>0. and out[4]>0.
    assert max(out[6:12])<1.e-11
