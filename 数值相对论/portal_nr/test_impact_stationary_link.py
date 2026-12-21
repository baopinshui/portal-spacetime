"""Cross-chart contact with two independent faces and one shared node."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_link as link
else:
    import impact_stationary_link as link


def _pinch(gap,basis,reverse,sign):
    # The two impact charts differ by a rotation, scaling and translation.
    face=np.array([[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]])
    x=np.vstack((face,np.zeros(3),face+[0.,0.,gap]))
    v=np.zeros_like(x)
    v[:3,2]=.18
    v[4:,2]=-.18
    vol=np.array([.25,.25,.5,.025,.25,.25,.5])
    g=np.tile(np.diag([-1.,1.,1.,1.]),(len(x),1,1))
    P=v/np.sqrt(1.-(v*v).sum(1))[:,None]
    mass=SimpleNamespace(D=np.zeros((len(x),3,3)),b=np.zeros_like(v),r=sign*np.ones(len(x)))
    a=np.eye(3)
    c=np.array([1.,.6,-.01])
    class Images:
        def images(self,y):
            return {'central':(y,None,None),'outer':(y@basis.T+c,None,None)}
    s=Images()
    blocks=[]
    for key,rows,A,kind in [('central',[0,1,2,3],a,1),('outer',[4,5,6,3],basis,0)]:
        rows=np.array(rows)
        z=s.images(x[rows])[key][0]
        B=np.linalg.inv(A)
        L=np.eye(4)
        L[1:,1:]=B
        axis=np.array([[0.,0.,1.]])@B
        axis/=np.linalg.norm(axis)
        q=np.array([[0,1,2,3,kind]],np.int64)
        pairs=np.array([list(rows)+[kind]],np.int64)
        blocks.append(SimpleNamespace(name=key,rows=rows,z=z,native=False,
              A=np.tile(A,(4,1,1)),B=np.tile(B,(4,1,1)),pairs=pairs,q=q,axes=axis,
              hist=axis.copy(),moving=v[rows]@A.T,keep=np.ones(1,bool),opposed=np.ones(1,bool),
              p=P[rows]@B,metric=L.T@g[rows]@L,D=mass.D[rows],b=mass.b[rows],r=np.ones(4),
              earned=np.zeros(4),events=np.empty((0,53)),err=0.))
    if reverse:blocks.reverse()
    result=link.solve(blocks,x,v,.01,sign*P,g,mass,vol,sign,s,np.zeros(4,np.int64))
    end=P+result.net/vol[:,None]
    energy0=vol@np.sqrt(1.+(P*P).sum(1))
    energy1=vol@np.sqrt((1.+result.gain)**2+(end*end).sum(1))
    assert abs(energy1-energy0)<5.e-14
    assert np.min(result.gain)>=0. and result.gain.sum()>0.
    assert abs(result.net.sum(0)).max()<2.e-14
    assert np.flatnonzero(result.shared).tolist()==[3]
    for b in blocks:
        assert b.err<2.e-13 and len(b.events)>0
        assert np.max(abs(b.events[:,49:].sum(1)))<1.e-14
        assert np.allclose(b.z[3]+b.delta[3],s.images(result.goal[[3]])[b.name][0][0],rtol=0.,atol=1.e-15)
        # Both charts must deposit each shared impulse at the same
        # material trajectory, including after the first free flight.
        np.testing.assert_allclose(s.images(b.locations[:,3])[b.name][0],
                                   b.events[:,22:25],rtol=0.,atol=2.e-15)
    if not gap:
        assert sum(len(b.events) for b in blocks)==2
        assert abs(end).max()<3.e-13
    else:
        times=np.unique(np.concatenate([b.events[:,12] for b in blocks]))
        assert times[0]==0. and 0.<times[1]<gap/.18
    return end,result.gain,result.goal[3]


@pytest.mark.parametrize('gap',[0.,.001])
@pytest.mark.parametrize('sign',[1.,-1.])
def test_common_clock_and_thermal_state(gap,sign):
    ref=_pinch(gap,np.eye(3),False,sign)
    for reverse in [False,True]:
        sol=_pinch(gap,np.array([[0.,0.,1.5],[.8,0.,0.],[0.,1.1,0.]]),reverse,sign)
        for a,b in zip(ref,sol):np.testing.assert_allclose(a,b,rtol=2.e-12,atol=1.e-13)
