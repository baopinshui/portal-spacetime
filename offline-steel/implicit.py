"""Constrained generalized-alpha, endpoint equilibrium (Arnold & Bruls).

CPU research reference: bounded Newton-Krylov, fixed dt, no line search or step
retry. Directional finite differences are reference Jacobian products, not the
planned production analytic GPU tangent. All irreversible state is transactional.
"""
import time
import numpy as np
from scipy.optimize import newton_krylov
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu,LinearOperator
from backend import geometry,frames,arr

def parameters(rho):
    if not 0<=rho<=1:raise ValueError('rho_infinity must lie in [0,1]')
    am=(2*rho-1)/(rho+1);af=rho/(rho+1)
    gamma=.5+af-am;beta=.25*(1+af-am)**2
    return am,af,beta,gamma

def tangent_project(x,n):return x-n*np.sum(x*n,axis=1)[:,None]
def local(x,B):return np.einsum('nij,ni->nj',B,x)
def global_vector(x,B):return np.einsum('nij,nj->ni',B,x)

def elastic_preconditioner(body,trial,B,kappa):
    """Frozen SPD material stiffness; NOT an approximation in the residual."""
    h=body.host;nt=body.nt;tets=h['tets']
    strain=np.einsum('tgsik,tikj->tgsij',trial['strain'],B[tets]).reshape(nt,4,6,12)
    mu=body.material['mu'];bulk=body.material['bulk'];C=np.eye(6)*(2*mu)
    C[:3,:3]+=bulk-2*mu/3
    weights=body.weights.reshape(nt,4)*(1-body.state[:,10].reshape(nt,4))
    element=np.einsum('tgsi,sr,tgrj,tg->tij',strain,C,strain,weights)
    dof=(3*tets[:,:,None]+np.arange(3)).reshape(nt,12)
    row=np.broadcast_to(dof[:,:,None],(nt,12,12)).ravel();col=np.broadcast_to(dof[:,None,:],(nt,12,12)).ravel()
    mass=np.repeat(body.mass,3);N=len(mass)
    K=coo_matrix((element.ravel(),(row,col)),shape=(N,N)).tocsc()
    factor=splu(diags(mass,format='csc')+kappa*K)
    return LinearOperator((N,N),matvec=lambda x:factor.solve(mass*x),dtype=float)

class Integrator:
    def __init__(self,body,dt,rho=.8,tolerance=1e-10,max_newton=12,precondition=True):
        if dt<=0:raise ValueError('Positive fixed dt required')
        self.body=body;self.dt=dt;self.coefficients=parameters(rho);self.rho=rho
        self.tolerance=tolerance;self.max_newton=max_newton;self.precondition=precondition
        q,n,geo,_=geometry(body.q,body.config['geometry'],body.v)
        if np.max(np.abs(np.sum(n*body.v,axis=1)))>1e-8:raise ValueError('Initial velocity is not tangent')
        r=body.trial(q,body.state)
        self.physical=tangent_project(r['force']/body.mass[:,None],n)+geo
        self.algorithmic=self.physical.copy();self.time=0.;self.steps=0;self.last=r
        self.initial_total=self.total(body.q,body.v,r);self.numeric_defect=0.

    def total(self,q,v,r):
        return float(.5*np.sum(self.body.mass[:,None]*v*v)+np.sum(r['diag'][:,:3])+r['contact_J'])

    def step(self):
        started=time.perf_counter();b=self.body;dt=self.dt;am,af,beta,gamma=self.coefficients
        old=b.state;q0=b.q;v0=b.v;a0=self.algorithmic
        pred=q0+dt*v0+dt*dt*(.5-beta)*a0
        target=pred+beta*dt*dt*(af*self.physical-am*a0)/(1-am)
        kappa=beta*dt*dt*(1-af)/(1-am)
        base,n,_,_=geometry(target,b.config['geometry'],retract=True);B=frames(n)
        predictor=b.trial(base,old)
        pre=elastic_preconditioner(b,predictor,B,kappa) if self.precondition else None
        evaluations=0;iterations=0
        def decode(u):return geometry(base+global_vector(u.reshape(-1,3),B),b.config['geometry'],retract=True)
        def residual(u):
            nonlocal evaluations
            q,n,_,_=decode(u);r=b.trial(q,old);evaluations+=1
            return local(tangent_project(q-target-kappa*r['force']/b.mass[:,None],n),B).ravel()
        def callback(x,f):
            nonlocal iterations
            iterations+=1
        # Scale coordinate increments to reduce cancellation in finite-difference Jv.
        scale=b.config['body']['side']/b.config['solver']['n']
        def scaled(u):return residual(u*scale)/scale
        solution=newton_krylov(scaled,np.zeros(b.nn*3),method='lgmres',inner_maxiter=100,
            inner_M=pre,rdiff=1e-6,maxiter=self.max_newton,f_tol=self.tolerance/scale,
            line_search=None,callback=callback,x_rtol=1e100)
        q,n,_,constraint=decode(solution*scale);r=b.trial(q,old)
        err=float(np.max(np.abs(residual(solution*scale))))
        if err>self.tolerance or np.max(np.abs(constraint))>1e-10:raise ValueError('Endpoint residual/geometry failed')
        algorithmic=(q-pred)/(beta*dt*dt)
        physical=((1-am)*algorithmic+am*a0-af*self.physical)/(1-af)
        v=v0+dt*((1-gamma)*a0+gamma*algorithmic)
        if not np.all(np.isfinite(v)) or not np.all(np.isfinite(r['state'])):raise ValueError('Nonfinite candidate')
        beta_limit=b.config['solver']['low_velocity_beta_limit']*b.config['units']['c']
        if np.max(np.linalg.norm(v,axis=1))>beta_limit:raise ValueError('Low velocity approximation exceeded')
        normal_speed=float(np.max(np.abs(np.sum(n*v,axis=1))))
        previous=self.total(q0,v0,self.last);total=self.total(q,v,r)
        defect=previous-total
        energy_limit=b.config['solver']['energy_error_stop']*abs(self.initial_total)+1e-12
        if abs(self.numeric_defect+defect)>energy_limit:raise ValueError('Numerical energy budget exceeded; candidate not committed')
        velocity_limit=b.config['solver'].get('normal_velocity_tolerance_m_s',.003)
        if normal_speed>velocity_limit:raise ValueError('Normal velocity error exceeded; candidate not committed')
        # Atomic commit: no material history, time, velocity, or acceleration changes before here.
        b.q=arr(q);b.v=arr(v);b.state=r['state'];self.algorithmic=algorithmic;self.physical=physical
        self.last=r;self.steps+=1;self.time=self.steps*dt;self.numeric_defect+=defect
        return dict(time_s=self.time,dt_s=dt,newton_iterations=iterations,residual_evaluations=evaluations,
            residual_m=err,constraint_m=float(np.max(np.abs(constraint))),normal_velocity_m_s=normal_speed,
            total_J=total,numerical_energy_defect_J=self.numeric_defect,step_energy_defect_J=defect,
            max_plastic_strain=float(np.max(b.state[:,9])),max_damage=float(np.max(b.state[:,10])),
            wall_s=time.perf_counter()-started)
