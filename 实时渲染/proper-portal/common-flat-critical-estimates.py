"""Independent planar Hamilton calculation for the new common-motion-flat metric.

Fixed mouth-contact data, pure flip, mass=1, c=1. Does not edit the renderer.
Physical endpoint spins are interpolated with the SAME sign after unfolding.
State = [tau/h, b, sigma, E-1, p_b, p_s], affine variable = lambda/h.
"""
from pathlib import Path
import json
import math
import numpy as np
from scipy.integrate import solve_ivp, quad
from scipy.special import beta as beta_function

H = math.pi / 2


def profile(sigma, destination):
    x = min(1., max(0., (sigma + H) / math.pi))
    # Use the tail polynomial directly to avoid cancellation at the exit.
    y = 1 - x
    tail = y**3 * (10 - 15*y + 6*y*y)
    f = x**3 * (10 - 15*x + 6*x*x) if x <= .5 else 1-tail
    df = 30*x*x*(1-x)**2 / math.pi
    if destination == 'static':
        return tail, -df
    if destination == 'opposite':
        return 1-2*f, -2*df
    return 1., 0.


def rhs(y, h, e, omega, beta, destination):
    t, b, sigma, delta, pb, ps = y
    f, df = profile(sigma, destination)
    w0 = omega + beta*h*t
    om, os, ot = w0*f, w0*df, beta*f
    kt = 1+delta + e*h*sigma*om*pb - e*b*om*ps
    return np.array([
        kt, h*pb-e*h*h*sigma*om*kt, ps+e*b*om*kt,
        -e*h*kt*ot*(h*sigma*pb-b*ps),
        -e*h*om*kt*ps,
        e*kt*(h*(om+sigma*os)*pb-b*os*ps)
    ])


def integrate(h, u, destination, beta=0., b=.5, omega=.6, duration=3.):
    e = -math.copysign(1, u-omega*b)
    gamma = 1/math.sqrt(1-u*u)
    # Both designated critical inputs have E=1 exactly; do not seed float drift.
    delta = 0. if u in (0., 2*omega*b/(1+(omega*b)**2)) else gamma*gamma*u*u/(gamma+1)-gamma*omega*b*u
    y0 = np.array([0., b, -H, delta, 0., -e*gamma*u])

    def entry(t, y): return y[2]+H
    def exit(t, y): return y[2]-H
    def turn(t, y): return rhs(y,h,e,omega,beta,destination)[2]
    entry.terminal = exit.terminal = True
    entry.direction, exit.direction = -1, 1
    turn.direction = -1
    sol = solve_ivp(lambda t,y:rhs(y,h,e,omega,beta,destination),
                    (0, duration/h), y0, method='DOP853',
                    rtol=2e-13, atol=2e-15, events=(entry,exit,turn))
    if not sol.success:
        raise RuntimeError(sol.message)
    t, bo, sigma, delta, pb, ps = sol.y[:,-1]
    target = 0 if len(sol.t_events[0]) else 1 if len(sol.t_events[1]) else None
    tau = h*t
    f, _ = profile(sigma,destination)
    om = (omega+beta*tau)*f
    kt = 1+delta + e*h*sigma*om*pb-e*bo*om*ps
    pn = -e*ps
    phase = (omega*tau+.5*beta*tau*tau)*(1 if target==0 or destination=='same' else 0 if destination=='static' else -1)
    return dict(h=h,target=target,delay=tau,b=bo,sigma=sigma,energyChange=delta,
                pb=pb,pn=pn,gamma=kt,normal=(pn*math.cos(phase)+pb*math.sin(phase))/kt,
                transverse=(pb*math.cos(phase)-pn*math.sin(phase))/kt,
                normError=abs(-kt*kt+pb*pb+ps*ps+1),steps=len(sol.t),
                radiusError=abs(bo*bo+h*h*sigma*sigma-(b*b+h*h*H*H)),
                initialGap=y0[3]*(2+y0[3]),
                turnPb=float(sol.y_events[2][0][4]) if len(sol.t_events[2]) else None)


def coefficients(destination, b=.5, omega=.6):
    stop=H if destination=='static' else 0.
    def integrand(s):
        f,_=profile(s,destination)
        w=b*omega*f
        return 2*abs(w)*(1+w*w)/(b*(1-w*w)**2)
    P=quad(integrand,-H,stop,epsabs=1e-13,epsrel=1e-13)[0]
    k3=10*abs(b*omega)/math.pi**3
    k1=15*abs(b*omega)/(4*math.pi)
    CT=beta_function(1/6,1/3)/6
    CR=beta_function(1/3,.5)/6
    return dict(P=P,k3=k3,k1=k1,CT=CT,CR=CR,
                steadyTimeCoefficient=2*k3**(-1/3)*P**(-2/3)*CR)


def main():
    omega,b=.6,.5
    uc=2*omega*b/(1+(omega*b)**2)
    report=dict(metric='common-flat',input='fixed mouth-contact data',omega=omega,b=b,
                uc=uc,coefficients={},chasing=[],rest=[],same=[],nearRest=[],kernelSamples=[])
    for destination in ['static','opposite','same']:
        for h in [.003,.02]:
            for sigma in [-1.2,-.3,.7,1.3]:
                for e in [-1,1]:
                    y=[.3/h,.43,sigma,.025,.12,-.23]
                    report['kernelSamples'].append(dict(destination=destination,h=h,e=e,
                        omega=omega,beta=.18,y=y,derivative=rhs(y,h,e,omega,.18,destination).tolist()))
    for destination in ['static','opposite']:
        c=coefficients(destination)
        report['coefficients'][destination]=c
        for beta in [-.18,0.,.18]:
            C=-b*beta/omega*c['P']
            rows=[]
            for h in ([.003,.001,.0003,.0001,.00003,.00001,.000001,.00000001] if beta else [.003,.001,.0003,.0001,.00003,.00001]):
                r=integrate(h,uc,destination,beta)
                assert r['target']==(1 if beta<0 else 0),r
                assert r['normError']<2e-10,r
                r['pbOverH']=r['pb']/h
                r['energyChangeOverH']=r['energyChange']/h
                gap=2*h*C if beta else -h*h*c['P']**2
                if destination=='static':
                    pred=h*c['k3']**(-1/3)*abs(gap)**(-1/3)*(c['CT'] if beta<0 else 2*c['CR'])
                else:
                    pred=h/c['k1']*math.log(1/abs(gap))
                r['timeLeading']=pred
                r['timeRatio']=r['delay']/pred
                if destination=='static' and beta<0:
                    r['speedRatio']=r['normal']/math.sqrt(2*h*C)
                if destination=='static' and beta==0:
                    r['normalLeading']=omega*c['P']*c['steadyTimeCoefficient']*h**(4/3)
                    r['normalRatio']=r['normal']/r['normalLeading']
                rows.append(r)
            assert abs(rows[-1]['pbOverH']/c['P']-1)<1e-5,rows[-1]
            if beta:
                assert abs(rows[-1]['energyChangeOverH']/C-1)<1e-5,rows[-1]
            assert abs(rows[-1]['timeRatio']-1)<.08,rows[-1]
            assert abs(rows[-1]['timeRatio']-1)<abs(rows[0]['timeRatio']-1),rows
            report['chasing'].append(dict(destination=destination,beta=beta,P=c['P'],C=C,rows=rows))
        for beta in [-.18,0.,.18]:
            rows=[]
            for h in [.003,.001,.0003]:
                r=integrate(h,0.,destination,beta,duration=.5)
                assert r['target'] is None,r
                assert r['pb']==r['pn']==r['energyChange']==0,r
                assert r['radiusError']<1e-11,r
                rows.append(r)
            report['rest'].append(dict(destination=destination,beta=beta,rows=rows))
    for u in [0.,uc]:
        for beta in [-.18,0.,.18]:
            rows=[integrate(h,u,'same',beta) for h in [.003,.001,.0003]]
            assert all(r['target']==1 and abs(r['normal']-u)<2e-11 and abs(r['transverse'])<2e-11 for r in rows),rows
            report['same'].append(dict(u=u,beta=beta,rows=rows))
    c=report['coefficients']['static']
    tail=[]
    for h in [.001,.0001,.00001,.000001]:
        r=integrate(h,0.,'static',duration=1.)
        r['asymptoticGap']=math.sqrt(h/(2*c['k3']*r['delay']))
        r['gapRatio']=(H-r['sigma'])/r['asymptoticGap']
        tail.append(r)
    assert abs(tail[-1]['gapRatio']-1)<.002,tail[-1]
    report['staticRestTail']=tail
    for destination in ['static','opposite']:
        coeff=report['coefficients'][destination]
        for sign in [-1,1]:
            rows=[]
            for speed in [1e-4,1e-5,1e-6,1e-7,1e-8]:
                r=integrate(1e-4,sign*speed,destination)
                assert r['target']==(1 if sign<0 else 0),r
                gap=abs(r['initialGap'])
                pred=(r['h']*coeff['k3']**(-1/3)*gap**(-1/3)*(coeff['CT'] if sign<0 else 2*coeff['CR']) if destination=='static' else r['h']/coeff['k1']*math.log(1/gap))
                r['timeRatio']=r['delay']/pred
                if destination=='static':
                    r['incidentPbScale']=(r['pb'] if sign<0 else r['turnPb'])/(r['h']*gap**(2/3))
                rows.append(r)
            assert abs(rows[-1]['timeRatio']-1)<.08,rows[-1]
            assert abs(rows[-1]['timeRatio']-1)<abs(rows[0]['timeRatio']-1),rows
            report['nearRest'].append(dict(destination=destination,sign=sign,rows=rows))
    out=Path(__file__).with_name('common-flat-critical-estimates.json')
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(coefficients=report['coefficients'],
        chasing=[{**{k:v for k,v in r.items() if k!='rows'},'last':r['rows'][-1]} for r in report['chasing']],
        stationaryRestTail=tail[-1],sameCases=len(report['same']),restCases=len(report['rest'])),indent=2))


if __name__=='__main__': main()
