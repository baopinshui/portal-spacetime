import json,time
import numpy as np
from scipy.integrate import solve_ivp
from dust import *

def check(eps):
    start=time.perf_counter();base,ref,_=initialize(16,eps);e0=diagnostic(base,eps)[:,0]
    # Stationary exterior particles have the same Killing energy at every label.
    gamma=1/np.sqrt(1-eps*.16);expected=.16*gamma*gamma/(gamma+1)
    assert np.max(abs(e0-expected))<1e-12
    exterior=base.copy();advance(exterior,2,.001,eps)
    exact,_,_=initialize(16,eps,-4)
    exterior_error=float(abs(exterior[:,:4]-exact[:,:4]).max())
    assert exterior_error<1e-10
    runs=[]
    for dt in [1/960,1/1920,1/3840]:
        state=base.copy();advance(state,12,dt,eps);assert np.all(state[:,1]<-L)
        runs.append(state)
    errs=[float(abs(runs[i][:,:4]-runs[-1][:,:4]).max()) for i in [0,1]]
    # Different integration method, tight tolerances, including corners and center.
    ids=[0,8,16,136,144,152,272,280,288]
    independent=[]
    for i in ids:
        sol=solve_ivp(lambda t,y:rhs(t,y,eps),(-6,6),base[i],method='DOP853',rtol=3e-12,atol=3e-13,max_step=.015)
        assert sol.success;independent.append(sol.y[:,-1])
    dop_error=float(abs(runs[-1][ids,:4]-np.array(independent)[:,:4]).max())
    h_error=float(abs(diagnostic(runs[-1],eps)[:,0]-e0).max())
    speed_error=float(abs(np.linalg.norm(outgoing_velocity(runs[-1],eps),axis=1)-.4).max())
    print('CHECK',eps,errs,dop_error,h_error,speed_error,flush=True)
    assert errs[1]<1e-7 and dop_error<1e-7 and h_error<1e-8
    return dict(eps=eps,dt_errors_against_1_3840=errs,dop853_max_state_error=dop_error,
                exterior_stationary_error=exterior_error,max_specific_energy_error=h_error,
                max_exit_speed_error=speed_error,seconds=time.perf_counter()-start)

def independent_connection_check():
    # Different formula: finite differences of full 4-metric -> Christoffel acceleration.
    # c=1 test includes the interior, both boundaries' neighbourhoods and both exteriors.
    def metric(q):
        x,s=q;f=1.;b=.3+s-L;bp=1.;c2=0.
        if s<=-L:return np.diag([-1.,1.,1.])
        if s<L:
            z=(s+L)/(2*L);f=z**3*(10-15*z+6*z*z)
            b=.3-.12*np.cos(s/.12);bp=np.sin(s/.12);c2=np.cos(s/.12)**2
        a=-.16/(3*.84)*f;w=-.4/(3*.84)*f;N2=(1+a*x)**2-w*w*x*x*c2
        beta=np.array([w*b,-w*x*bp]);g=np.eye(3);g[0,0]=-N2+beta@beta;g[0,1:]=g[1:,0]=beta
        return g
    worst=0.
    for x in [-.4,.13,.4]:
        for s in [-.4,-.16,-.07,0,.08,.17,.4]:
            y=np.array([x,s,.09,-.4,0.]);d=rhs(0,y,1.);v=d[:2];q=y[:2];p=y[2:4]
            dg=np.zeros((3,3,3))
            for j in range(2):
                delta=np.eye(2)[j]*1e-6;dg[j+1]=(metric(q+delta)-metric(q-delta))/(2e-6)
            k=np.r_[1.,v];lower=np.einsum('b,c,abc->a',k,k,(dg.transpose(1,0,2)+dg.transpose(1,2,0)-dg)*.5)
            gam=np.linalg.solve(metric(q),lower);acc=-gam[1:]+v*gam[0]
            # Derivative of Hamiltonian coordinate velocity along its phase flow.
            acc_h=(rhs(0,y+1e-6*d,1.)[:2]-rhs(0,y-1e-6*d,1.)[:2])/(2e-6)
            worst=max(worst,float(abs(acc_h-acc).max()))
    assert worst<1e-8;return worst

if __name__=='__main__':
    result={'connection_acceleration_error':independent_connection_check(),'runs':[check(1.),check(1/299792458.**2)]}
    # Finite-c SI implementation must tend smoothly to its analytic Newtonian limit.
    a,_,_=initialize(16,1/299792458.**2);b,_,_=initialize(16,0.)
    advance(a,12,1/960,1/299792458.**2);advance(b,12,1/960,0.)
    result['SI_vs_Newtonian_max_state_error']=float(abs(a-b).max());assert abs(a-b).max()<1e-11
    (HERE/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
