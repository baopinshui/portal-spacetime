"""3-D free-traction viscoelastic Ritz solution for the SI stiff rolling cube.

Exact rigid leading motion + small-strain elastic correction. Two reflection
parity sectors contain all forced modes; no planar or eight-point reduction.
Modal acoustic oscillations and Maxwell dissipation use matrix exponentials.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json,time,argparse,sys
import numpy as np,h5py
from numpy.polynomial.legendre import leggauss,legvander,legder,legval
from scipy.linalg import eigh
from scipy.integrate import solve_ivp
HERE=pathlib.Path(__file__).resolve().parent
from modal import evolve,MU,MUV,RELAX,RHO
H=.44;L=.3;OMEGA=.25;SPEED=.5;INERTIA=2*H*H/3

def switch(s):
    z=np.clip((np.asarray(s)+L)/(2*L),0,1)
    return z**3*(10+z*(-15+6*z)),30*z*z*(1-z)**2/(2*L)

def segments(C,n=12):
    cuts=np.unique(np.clip([-H,-L-C,L-C,H],-H,H));g,w=leggauss(n)
    x=np.concatenate([.5*(a+b)+.5*(b-a)*g for a,b in zip(cuts[:-1],cuts[1:])])
    W=np.concatenate([.5*(b-a)*w/(2*H) for a,b in zip(cuts[:-1],cuts[1:])])
    return x,W

def averages(C):
    if C>=H+L:return 1.,0.,0.,1.
    if C<=-H-L:return 0.,0.,0.,0.
    z,w=segments(C,7);f,fp=switch(C+z)
    return w@f,w@fp,w@(f*fp),w@(f*f)

def rigid(dt,end=24):
    def rhs(t,y):
        C,theta=y;F,_,_,F2=averages(C)
        # Eliminate V with the exact conserved energy. This prevents the
        # leading rigid integrator's drift obscuring the ~1e-10 speed feedback.
        V=-np.sqrt(SPEED*SPEED+OMEGA**2*INERTIA*max(0.,F2-F*F))
        return [V,OMEGA*F]
    ts=-3+np.arange(round((end+3)/dt)+1)*dt
    sol=solve_ivp(rhs,(-3,end),[L-.3+1.5,-3*OMEGA],method='DOP853',rtol=3e-13,atol=1e-14,dense_output=True,max_step=.025)
    assert sol.success
    Z=sol.sol(ts).T;V=np.array([rhs(t,y)[0] for t,y in zip(ts,Z)]);Y=np.column_stack([Z[:,0],V,Z[:,1]])
    energy=[]
    for C,V,_ in Y[::max(1,round(.1/dt))]:
        F,_,_,F2=averages(C);energy.append(.5*V*V-.5*OMEGA**2*INERTIA*(F2-F*F))
    return ts,Y,float(np.max(abs(np.array(energy)-.125)))

def modes(p):
    cache=HERE/f'hard_modes3d_p{p}.npz'
    if cache.exists():
        f=np.load(cache);return f['lam'],f['U'],f['indices']
    g,w=leggauss(p+2);B=legvander(g,p)*np.sqrt(2*np.arange(p+1)+1)
    D=np.column_stack([legval(g,legder(np.eye(p+1)[i]))*np.sqrt(2*i+1)/H for i in range(p+1)])
    Q=B.T@(w[:,None]*D)/2;G=D.T@(w[:,None]*D)/2
    parities=[[(1,0),(0,1),(0,0)],[(0,1),(1,0),(1,1)]]
    eig=[];vec=[];allids=[];offset=0
    for sector,par in enumerate(parities):
        ids=np.array([(a,i,j,k) for a in range(3) for i in range(p+1) for j in range(p+1) for k in range(p+1) if (i%2,j%2)==par[a]],dtype=int)
        n=len(ids);K=np.zeros((n,n));A=ids[:,0,None];Bb=ids[None,:,0]
        def inner(d,e):
            val=np.ones((n,n))
            for axis in range(3):
                i=ids[:,axis+1,None];j=ids[None,:,axis+1]
                if d==axis and e==axis:val*=G[i,j]
                elif d==axis:val*=Q[j,i]
                elif e==axis:val*=Q[i,j]
                else:val*=i==j
            return val
        for d in range(3):K+=(A==Bb)*inner(d,d)
        for a in range(3):
            for b in range(3):K+=((A==a)&(Bb==b))*inner(b,a)
        lam,U=eigh(K,check_finite=False,driver='evd');keep=lam>1e-7
        assert np.sum(~keep)==1,(sector,lam[:8])
        eig.append(lam[keep]);vec.append(U[:,keep]);allids.append(ids)
        print('MODES',p,sector,n,int(keep.sum()),flush=True)
    U=np.zeros((sum(len(x) for x in allids),sum(len(x) for x in eig)))
    a=b=0
    for V in vec:U[a:a+V.shape[0],b:b+V.shape[1]]=V;a+=V.shape[0];b+=V.shape[1]
    lam=np.concatenate(eig);ids=np.concatenate(allids)
    np.savez_compressed(cache,lam=lam,U=U,indices=ids)
    return lam,U,ids

def force(C,V,p,ids):
    z,W=segments(C,max(8,p+3));f,fp=switch(C+z)
    F=W@f;Fp=W@fp;omega=OMEGA*F;wdot=OMEGA*Fp*V
    Cdd=OMEGA**2*INERTIA*(W@(f*fp)-F*Fp)
    B=legvander(z/H,p)*np.sqrt(2*np.arange(p+1)+1)
    radial=B.T@(W*(OMEGA*f-omega)**2)
    azimuth=B.T@(W*(OMEGA*fp*V-wdot))
    normal=B.T@(W*OMEGA*fp*(OMEGA*f-omega))
    constant=B.T@(W*np.full(len(z),-Cdd))
    a,i,j,k=ids.T;out=np.zeros(len(ids));m=H/np.sqrt(3);m2=2*H*H/(3*np.sqrt(5))
    out+=(a==0)*(i==1)*(j==0)*m*radial[k]
    out+=(a==1)*(i==0)*(j==1)*m*radial[k]
    # Reflection x in the preserved portal gluing reverses J in material axes.
    out+=(a==0)*(i==0)*(j==1)*m*azimuth[k]
    out-=(a==1)*(i==1)*(j==0)*m*azimuth[k]
    out+=(a==2)*(i==0)*(j==0)*(INERTIA*normal[k]+constant[k])
    out+=(a==2)*(((i==2)&(j==0))|((i==0)&(j==2)))*m2*normal[k]
    return out

def fields(A,ids,coef,grad=False):
    p=int(ids[:,1:].max());B=[legvander(A[:,d]/H,p)*np.sqrt(2*np.arange(p+1)+1) for d in range(3)]
    value=B[0][:,ids[:,1]]*B[1][:,ids[:,2]]*B[2][:,ids[:,3]]
    out=np.stack([value[:,ids[:,0]==a]@coef[ids[:,0]==a] for a in range(3)],axis=1)
    if not grad:return out
    D=[np.column_stack([legval(A[:,d]/H,legder(np.eye(p+1)[i]))*np.sqrt(2*i+1)/H for i in range(p+1)]) for d in range(3)]
    gradout=np.empty((len(A),3,3,coef.shape[-1]))
    for d in range(3):
        b=np.ones_like(value)
        for axis in range(3):b*=(D if d==axis else B)[axis][:,ids[:,axis+1]]
        for a in range(3):gradout[:,a,d]=b[:,ids[:,0]==a]@coef[ids[:,0]==a]
    return out,gradout

def run(p,dt,end=24):
    wall=time.perf_counter();lam,U,ids=modes(p);ts,Y,rigerr=rigid(dt,end)
    loads=np.array([force(C,V,p,ids) if abs(C)<L+H+1e-8 else np.zeros(len(ids)) for C,V,_ in Y])
    F=loads@U;state,heat,clip=evolve(F,lam,dt)
    dest=HERE/'results'/f'hard_p{p}_dt{round(1/dt)}';dest.mkdir(parents=True,exist_ok=True)
    # Norms below are exact volume RMS in the orthonormal basis.
    summary=dict(method='three-dimensional small-strain viscoelastic Ritz about exact leading rigid motion',p=p,dt=dt,elastic_modes=len(lam),c_m_s=299792458.,density_kg_m3=RHO,mu_over_rho=MU,muv_over_rho=MUV,relax_seconds=RELAX,cube_half=H,geometry=dict(R=2,a=.3,h=2*.3/np.pi,omega=OMEGA,edge_speed=.5,body_speed=.5,gluing='preserve'),rigid_energy_error=rigerr,peak_elastic_displacement_rms=float(np.linalg.norm(state[:,:,0],axis=1).max()),peak_elastic_velocity_rms=float(np.linalg.norm(state[:,:,1],axis=1).max()),final_elastic_velocity_rms=float(np.linalg.norm(state[-1,:,1])),final_heat_specific=float(heat[-1].sum()),heat_clipping_sum=clip,final_center_speed_leading=float(-Y[-1,1]),final_angle=float(Y[-1,2]),final_omega_leading=0.)
    with h5py.File(dest/'simulation.h5','w') as h:
        h.attrs['schema']='portal-roll-solid-si-modal-1'
        for key,data in dict(t=ts,rigid_state=Y,elastic_state=state,modal_heat=heat,stiffness_eigenvalues=lam,eigenvectors=U,basis_indices=ids,modal_force=F).items():h.create_dataset(key,data=data,compression='lzf',shuffle=True)
        h.attrs['state_definition']='rigid=(Cz,Vz,angle); elastic=(amplitude,velocity,Maxwell amplitude); basis indices=(component,nx,ny,nz), orthonormal Legendre; q=Cz ez+Rz(angle) diag(-1,1,1) (A+u)'
        summary['wall_seconds']=time.perf_counter()-wall;h.attrs['summary_json']=json.dumps(summary)
    (dest/'summary.json').write_text(json.dumps(summary,indent=2));print('COMPLETE',json.dumps(summary),flush=True)
    return dest

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--p',type=int,default=8);ap.add_argument('--dt',type=float,default=1/240);ap.add_argument('--end',type=float,default=24);args=ap.parse_args();run(args.p,args.dt,args.end)
