"""Analytic checks for the two-vacuum axial calculation. Run with --check for an evolution test."""
from math import atan, pi, sqrt
import argparse
import numpy as np
import sympy as sp
from portal_axial_energy import D, L, run


def surface():
    # Frozen material principal symbol on the s-end of the body.
    s,k,q,lam=sp.symbols('s k q Lambda',real=True)
    eta=sp.diag(-1,1,1,1)
    H=-lam*eta
    covector=sp.Matrix([s,sp.I*k,0,q])
    field=sp.Matrix([s,-sp.I*k,0,q])
    derivative=covector*field.T
    dB=eta*derivative+derivative.T*eta
    traction=dB*H-sp.eye(4)*sp.trace(dB*H)/2
    def onshell(f):
        return sp.expand(f).subs(q**2,s**2+k**2).expand()
    assert onshell((covector.T*eta*covector)[0])==0
    assert all(onshell(f)==0 for f in traction[3,:])
    assert onshell(dB[3,3])==2*(s**2+k**2)
    print('Decaying half-space solution satisfies all four principal tractions.')


def estimates():
    # s in the note is a physical coordinate. Use x=s/h, |x|<L=pi/2 here.
    # p=4-2 h^2 Ric(phi,phi). Bounds hold throughout the closed material rectangle.
    pmin=4-2*(2-L)/((L-1)*D)
    pmax=4+2*L/((L-1)*D)
    # Test at dimensionless growth rate 1, all integrals below per quadrant.
    # Choose A_x=cos(x) on the material, cut linearly to 0 at depth sqrt(3) on faces.
    kinetic=L*(1+L/D)**3*(L*pi/4-2/3)
    face=pi/4*2/sqrt(3)
    inverse_b=2*atan(sqrt((L+1)/(L-1)))/sqrt(L**2-1)
    lower=(L*pi/4)**2/(L*inverse_b/pmin)
    upper=kinetic+face
    assert 0<pmin and lower>upper and sqrt(pmax)<2.05
    tick=(2/D)/299792458*1e12
    print(f'p interval [{pmin:.7f}, {pmax:.7f}]. '
          f'M1/4 >= {lower:.7f} > {upper:.7f} >= P1/4')
    print(f'Growth rate bracket (1, {sqrt(pmax):.7f}), '
          f'e-fold in ({tick/sqrt(pmax):.5f}, {tick:.5f}) ps.')


def numerical():
    for lam in [2.,-2.]:
        data=[run(n,lam,4) for n in (24,48,96)]
        for a in data:
            assert np.max(np.abs(a[:,6:10]))<1e-9
            assert np.max(np.abs(a[:,1]+a[:,2]+np.sign(lam)))<.025
            assert np.all(a[-1,3:5]>0)
        end=np.array([a[-1,2] for a in data])
        if lam>0:
            assert 9<end[-1]<10
            assert np.all(-data[-1][:,1]+data[-1][:,2] <= np.exp(2*2.05*data[-1][:,0])+1e-12)
            assert abs(end[0]-end[1])>3*abs(end[1]-end[2])
        else:
            assert np.all(data[-1][:,1:3]>=0) and np.all(end<1)
        assert abs(end[-2]/end[-1]-1)<.02
        print('Lambda*h^2',lam,'gravitational energy at time 4:',end)
    short=run(48,2.,6,extra=1.)
    large=run(48,2.,6,extra=3.)
    np.testing.assert_allclose(short[:,1:6],large[:,1:6],rtol=1e-12,atol=1e-12)
    print('Outer boundary displacement check passed.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    opt=parser.parse_args()
    surface()
    estimates()
    if opt.check:
        numerical()
