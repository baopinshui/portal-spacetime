"""Sample the lab-time graphs. Only pre-handoff points use the incident cold solution."""
import os,time,sys,json
from pathlib import Path
import numpy as np
from numba import njit,prange
from spacelike_lab import _meridian,retime,unpack,basis,data

@njit
def polar_delta(p,u):
    r=np.hypot(p,u)
    if r>=.3:return 0.,0.,0.
    a=_meridian(.6/np.pi,.3,p,abs(u),r)
    i,j,k,l=a[4],a[5],a[6],a[7]
    return j*j+l*l-1.,np.sign(u)*(i*j+k*l),i*i+k*k-1.

@njit(parallel=True)
def interpolate(tau,ts,history,M,g0,polar,coords):
    n=len(M)
    G=np.empty((n,6),np.float32)
    gam=2./np.sqrt(3.)
    for i in prange(n):
        a=M[i]
        t=(tau+a[0])/a[1]
        if t>=0.:
            j=min(len(ts)-2,np.searchsorted(ts,t,side='right')-1)
            w=(t-ts[j])/(ts[j+1]-ts[j])
            p=0
            for k in range(3):
                sk=(a[2+k]-t*a[5+k])/a[1]
                for l in range(k,3):
                    sl=(a[2+l]-t*a[5+l])/a[1]
                    u=4+p
                    aa=history[j,i];bb=history[j+1,i]
                    s=aa[u]+sk*aa[l+1]+sl*aa[k+1]+sk*sl*aa[0]
                    e=bb[u]+sk*bb[l+1]+sl*bb[k+1]+sk*sl*bb[0]
                    G[i,p]=s+w*(e-s)
                    p+=1
            continue
        # The lab position and time of the analytic continuation are
        # affine functions of the stationary label time before handoff.
        # Subtract the exact anchor to preserve the solver's exchanged halos.
        pol=polar[i]
        if pol and (abs(a[11]+.5*a[18]*coords[i,2])<1.e-10 and
                    abs(a[12])+abs(a[13])+abs(a[14])<1.e-9):
            for l in range(6):G[i,l]=g0[i,l]
            continue
        dr=np.zeros(3)
        A=B=C=A0=B0=C0=0.
        side=coords[i,2]
        if pol:
            rho=np.hypot(coords[i,0],coords[i,1])
            for l in range(3):dr[l]=(a[22+l]*coords[i,0]+a[25+l]*coords[i,1])/rho
            u0=side*coords[i,3]
            u=u0+t*gam*(side*a[11]+.5*a[18])
            A,B,C=polar_delta(rho-2.,u)
            A0,B0,C0=polar_delta(rho-2.,u0)
        dz=np.empty(3);dt=np.empty(3);z=np.empty(3);d=np.empty(3)
        for k in range(3):
            v=(a[2+k]-t*a[5+k])/a[1]
            b=a[2+k]/a[1]
            dz[k]=a[8+k]+a[11]*v+t*a[12+k]
            dt[k]=a[15+k]+a[18]*v+t*a[19+k]
            z[k]=a[8+k]+a[11]*b
            d[k]=a[15+k]+a[18]*b
        p=0
        for k in range(3):
            for l in range(k,3):
                dg=(dz[k]*dz[l]-dt[k]*dt[l])-(z[k]*z[l]-d[k]*d[l])
                if pol:
                    uk=gam*(side*dz[k]+.5*dt[k]);ul=gam*(side*dz[l]+.5*dt[l])
                    u0k=gam*(side*z[k]+.5*d[k]);u0l=gam*(side*z[l]+.5*d[l])
                    dg+=(A-A0)*dr[k]*dr[l]+C*uk*ul-C0*u0k*u0l
                    dg+=B*(dr[k]*ul+uk*dr[l])-B0*(dr[k]*u0l+u0k*dr[l])
                G[i,p]=g0[i,p]+dg;p+=1
    return G

def compact(D):
    M=np.column_stack([D[k] for k in ('offset','den','dO','dD','z0','zs','dzs','dT','Ts','dTs','x0','y0')])
    coords=np.column_stack((D['local'][:,:2],D['side'],D['local'][:,2]))
    assert M.shape[1]==28
    return M,D['polar'],coords

def box(folder):
    # Far exterior on a T plane. X,Y are inertial. Only the label w
    # needs the Jacobian of Z at fixed T. Outside the finite domain
    # use the same analytic vacuum chart, without a wave extrapolation.
    f=basis()
    x,y,z=np.indices((87,67,45))
    m=(abs(x-43)>42)|(abs(y-33)>32)|(abs(z-22)>15)
    p=.099*np.stack([x[m]-43,y[m]-33,z[m]-22],axis=1)
    parts=[data(f,3,p[i:i+16000]) for i in range(0,len(p),16000)]
    D={key:np.concatenate([part[key] for part in parts]) for key in parts[0]}
    def J(tau):
        s=(tau+D['offset'])/D['den']
        ds=(D['dO']-s[:,None]*D['dD'])/D['den'][:,None]
        return D['z0']+D['zs'][:,None]*ds+s[:,None]*D['dzs']
    z=J(0.)
    vel=D['zs']/D['den']
    np.savez(folder/'outer.npz',mask=m,z=z,dz=J(1.)-z,pos=D['Z']+vel*D['offset'],vel=vel)
    print('outer',np.min(z[:,2]),np.min(J(-.3285)[:,2]),flush=True)

def main(root):
    folder=root/'spacetime'
    dest=root/'lab';dest.mkdir(exist_ok=True)
    D=dict(np.load(folder/'lab.npz'))
    M,polar,coords=compact(D)
    ts=np.array([x[1] for x in json.loads((folder/'times.json').read_text())])
    end=np.min(D['den']*ts[-1]-D['offset'])
    times=np.linspace(-D['offset'].max(),end,181)
    np.save(dest/'times.npy',times)
    if not (dest/'outer.npz').exists():box(dest)
    print('limits',times[[0,-1]],flush=True)
    history=np.empty((len(ts),len(M),10),'f')
    for i in range(len(ts)):history[i]=np.load(folder/f'{i:04d}.npy')
    G0=retime(unpack(history[0]),D['dO']/D['den'][:,None])[:,*np.triu_indices(3)]
    print('loaded',history.shape,flush=True)
    for j in [0,180,90,38,*range(len(times))]:
        path=dest/f'{j:04d}.npy'
        if path.exists():continue
        tau=times[j]
        start=time.monotonic()
        u=interpolate(tau,ts,history,M,G0,polar,coords)
        a,b,c,d,e,f=u.T
        det=(a*d-b*b)*f+2*b*c*e-a*e*e-d*c*c
        bad=~((a>0)&(a*d>b*b)&(det>0)&np.isfinite(det))
        neg=int(bad.sum())
        print(j,round(float(tau),7),neg,round(float(det.min()),6),D['pos'][det.argmin()].round(4),round(time.monotonic()-start,3),flush=True)
        if neg:
            np.savez(dest/f'problem{j}.npz',indices=np.flatnonzero(bad),values=u[bad])
            if j<2 or j>=179:raise ArithmeticError('invalid time surface')
            continue
        with path.with_suffix('.part').open('wb') as out:np.save(out,u)
        path.with_suffix('.part').replace(path)
if __name__=='__main__':main(Path(os.environ['W']))
