"""Linear axial gravity + rim matter on the actual static cross section, with two vacuum exteriors.
Time = ct/h. Temporal gauge. Incidence differences are adjoints in the quadratic action.
The computational boundary is placed out of causal reach, well before the rotation axis.
"""
import argparse
import numpy as np

L = np.pi/2
D = 2/(.18/np.pi)


def grad(q, dx):
    return np.diff(q,axis=0)/dx, np.diff(q,axis=1)/dx


def curl(x, y, dx):
    return (np.diff(y,axis=0)-np.diff(x,axis=1))/dx


def adj_grad(x, y, dx):
    return (-np.diff(np.pad(x,((1,1),(0,0))),axis=0)
            -np.diff(np.pad(y,((0,0),(1,1))),axis=1))/dx


def average(a, axis):
    pads=[(0,0)]*2
    pads[axis]=(1,1)
    padded=np.pad(a,pads)
    if axis==0:
        return .5*(padded[1:]+padded[:-1])
    return .5*(padded[:,1:]+padded[:,:-1])


def run(n=48, lam=2., duration=6, extra=1., seed="twist", samples=1):
    """lam=None selects the torque-free solid with zero initial angular momentum.
    seed='electric' uses the same pure gravitational initial extrinsic curvature for all sources.
    """
    coupled=lam is not None
    if not coupled and seed!="electric":
        raise ValueError("The torque-free comparison uses the electric seed.")
    # x=s/h. y=theta on the rim, continued by the inward distance/h on either face.
    # x beyond either mouth is the outward normal distance in that Minkowski end.
    dx=np.pi/n
    pad=int(np.ceil((duration+extra)/dx))
    assert pad*dx < D and n%2==0
    stop=pad+n
    N=n+2*pad
    a=(np.arange(N)+.5-N/2)*dx
    x=a[:,None]
    y=a[None,:]
    b=np.where(abs(x)<L,L-np.cos(x),abs(x))
    B=np.where(abs(y)<L,b,1.)
    r=1+np.where(abs(y)<L,b*np.cos(y),L-abs(y))/D
    # Cell weights for F_tx, F_ty, F_xy. All use the same constant normalization.
    wx=r**3*B
    wy=r**3/B
    exw=average(wx,1)
    eyw=average(wy,0)
    region=np.s_[pad:stop,pad:stop]
    X=np.s_[pad:stop,pad:stop+1]
    Y=np.s_[pad:stop+1,pad:stop]
    vertices=np.s_[pad:stop+1,pad:stop+1]
    if coupled:
        c=np.cos(x[pad:stop])
        z=np.cos(y[:,pad:stop])
        ric=c*z*(2*c-L)/(b[pad:stop]*r[region]*D)
        mass=2*(ric-lam)
        assert np.all(mass*lam<0)
        mx=average(wx[region]*mass,1)
        my=average(wy[region]*mass,0)
        mv=average(mx,0)
    # Electric field lives on edges; magnetic field on cells.
    ex=np.zeros_like(exw)
    ey=np.zeros_like(eyw)
    mag=np.zeros_like(wy)
    speed=np.zeros_like(mv) if coupled else None
    vtx=np.linspace(-L,L,n+1)
    xi,eta=vtx[:,None],vtx[None,:]
    psi=np.maximum(0.,1-((xi-.14)**2+((L-1)*eta+.08)**2)/.64**2)**6
    if seed=="electric":
        # Apply the transpose of the discrete curl to cell data, so Gauss holds identically.
        U=x[pad:stop]
        T=y[:,pad:stop]
        stream=np.maximum(0.,1-((U-.14)**2+((L-1)*T+.08)**2)/.64**2)**6
        ex[X]=np.diff(np.pad(stream,((0,0),(1,1))),axis=1)/(dx*exw[X])
        ey[Y]=-np.diff(np.pad(stream,((1,1),(0,0))),axis=0)/(dx*eyw[Y])
        if coupled:
            qx,qy=np.zeros_like(mx),np.zeros_like(my)
    elif seed=="twist":
        # Zero initial velocities and gravitational field. Only the matter is twisted.
        qx,qy=grad(-psi,dx)
    elif seed=="wave":
        # A compact transverse vector potential, with initial nonzero curvature.
        qx,qy=grad(psi,dx)
        qx[:]=.5*(np.gradient(psi,dx,axis=1)[1:]+np.gradient(psi,dx,axis=1)[:-1])
        qy[:]=-.5*(np.gradient(psi,dx,axis=0)[:,1:]+np.gradient(psi,dx,axis=0)[:,:-1])
        mag[region]=curl(qx,qy,dx)
    else:
        raise ValueError(seed)

    # Gauss: d^T(w E)+m v=0.   Compatibility: curl(q)=mag on material cells.
    # Kick velocities half a step initially, full steps thereafter.
    sub=int(np.ceil(1/(.30*dx)))
    if samples<1 or samples>sub:
        raise ValueError("samples must be between 1 and the number of time steps per unit")
    outputs=np.rint(np.arange(duration*samples+1)*sub/samples).astype(int)
    record=np.zeros(duration*sub+1,dtype=bool)
    record[outputs]=True
    dt=1/sub
    table=[]
    for step in range(duration*sub+1):
        output=record[step]
        if output:
            E0,E1=ex.copy(),ey.copy()
            if coupled:
                V=speed.copy()
        H=wy*mag
        kick=dt if step else dt/2
        ex-=kick/dx*np.diff(np.pad(H,((0,0),(1,1))),axis=1)/exw
        ey+=kick/dx*np.diff(np.pad(H,((1,1),(0,0))),axis=0)/eyw
        if coupled:
            sx,sy=mx*qx,my*qy
            ex[X]-=kick*sx/exw[X]
            ey[Y]-=kick*sy/eyw[Y]
            speed+=kick*adj_grad(sx,sy,dx)/mv

        if output:
            if not step and seed!="electric":
                E0,E1,V=-ex,-ey,-speed
            def energies(u,v,d):
                grav=.5*dx**2*(wy*mag**2+.5*wx*(u[:,1:]+u[:,:-1])+.5*wy*(v[1:]+v[:-1]))
                if not coupled:
                    return grav,0.
                mat=.5*dx**2*(np.sum(mx*qx**2)+np.sum(my*qy**2)+np.sum(mv*d))
                return grav,mat
            g_cross,m_cross=energies(ex*E0,ey*E1,speed*V if coupled else None)
            disc=np.sum(g_cross)+m_cross
            grav,mat=energies(((ex+E0)*.5)**2,((ey+E1)*.5)**2,((speed+V)*.5)**2 if coupled else None)
            if not step:
                initial=disc
                scale=abs(mat)+np.sum(grav)
            gauss=adj_grad(exw*ex,eyw*ey,dx)
            mismatch=0.
            if coupled:
                gauss[vertices]+=mv*speed
                mismatch=np.max(np.abs(curl(qx,qy,dx)-mag[region]))
            # Vacuum energy in the separate external patches. The faces between the mouths
            # are counted separately from the two unbounded ends.
            left=grav[:pad,:].sum()
            right=grav[stop:,:].sum()
            far=grav[abs(a)>L+1,:].sum()
            edge=grav[[0,-1],:].sum()+grav[:,[0,-1]].sum()
            row=np.array([step/sub,mat/scale,grav.sum()/scale,left/scale,right/scale,far/scale,
                          (disc-initial)/scale,abs(gauss).max(),mismatch,edge/scale])
            assert np.all(np.isfinite(row))
            table.append(row)
        if step==duration*sub:
            break
        mag+=dt*curl(ex,ey,dx)
        if coupled:
            vx,vy=grad(speed,dx)
            qx+=dt*(ex[X]-vx)
            qy+=dt*(ey[Y]-vy)
    return np.array(table)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument('--n',type=int,nargs='+',default=[24,48])
    ap.add_argument('--duration',type=int,default=6)
    ap.add_argument('--lambda-h2',type=float,nargs='+',default=[2.,-2.])
    ap.add_argument('--seed',choices=['twist','wave','electric'],default='twist')
    ap.add_argument('--extra',type=float,default=1.)
    opt=ap.parse_args()
    for lam in ([None]+opt.lambda_h2 if opt.seed=='electric' else opt.lambda_h2):
        for n in opt.n:
            result=run(n,lam,opt.duration,opt.extra,opt.seed)
            source="torque-free" if lam is None else f'Lambda*h^2={lam}'
            print(f'n={n}, {source}, {opt.seed}. Time, matter, gravity, A, B, far, '
                  'drift, Gauss, curl error, boundary',flush=True)
            for row in result:
                print(' '.join(f'{v:.6g}' for v in row),flush=True)
