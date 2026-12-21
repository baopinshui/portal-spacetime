"""Metric measurements and triangle-strip realizations of the meridional slice."""
import numpy as np
import json
from diameter import Cut,L,H,D,HERE
from stadium import grid
from ring import dot,norm,unit,nextj
from scipy.integrate import cumulative_trapezoid as integral

STEPS=[0,758,1014,1036,1270,1484]
NC=128
NS=512


def normalize(d,arcs,x):
    # Principal frame of the stadium: signed transverse distance, CCW arc.
    # Compare all four chart transitions in physical dimensions.
    b0=np.where(abs(x)<L,L-np.cos(x),abs(x))
    seam=0
    for k,(a,b) in enumerate(zip(arcs,arcs[1:]+arcs[:1])):
        l=b0 if not k%2 else 1/b0
        seam=max(seam,np.max(abs(a[:,-1]-b[:,0]*np.stack([l*0+1,l,l*l],axis=-1))))
    assert seam<1.e-12
    def safe(a):
        # diag((1-|rho|)g11,(1-|rho|)g22) <= g by a rank-one identity
        return np.sqrt(a[:,:,[0,2]]*(1-abs(a[:,:,1:2]/np.sqrt(a[:,:,[0]]*a[:,:,[2]]))))
    m=np.searchsorted(x,0.)
    if not d.n:
        v=x*0+H
        radius=b0*H
        z=np.sin(np.clip(x,-L,L))*H
        u=np.linspace(-2.,2.,NS+1)
        scale=np.full_like(u,H)
    else:
        margins=[safe(a) for a in arcs]
        v=np.hstack([a[:,:,0] for a in margins]).min(axis=1)*.997
        cap=np.minimum(margins[0][:,:,1].min(axis=1),margins[2][:,:,1].min(axis=1))*.997
        # Both banks use the same projected diameter, with opposite orientation.
        scale=np.minimum(margins[1][:,::-1,1].min(axis=0),margins[3][:,:,1].min(axis=0))*.997
        alpha=np.clip(x,-L,L)
        radius=integral(v*np.sin(alpha),x,initial=0)
        radius+=np.min(cap-radius)
        z=integral(v*np.cos(alpha),x,initial=0)
        z-=z[m]
        u=integral(scale,np.linspace(-D,D,NS+1),initial=0)
        u-=u[NS//2]
    assert np.min(radius)>0
    maxratio=0
    parts=[]
    for k,g in enumerate(arcs):
        a,b,c=g.transpose(2,0,1)
        s=[radius[:,None],scale[None,::-1],radius[:,None],scale[None,:]][k]
        A=a/v[:,None]**2
        B=b/(v[:,None]*s)
        C=c/s**2
        ratio=1/np.sqrt((A+C-np.hypot(A-C,2*B))*.5)
        maxratio=max(maxratio,ratio.max())
        sign=[1,1,-1,-1][k]
        if not k%2:
            t=np.linspace(-L,L,NC+1)
            r0=u[-1] if sign==1 else u[0]
            U=r0+sign*radius[:,None]*np.cos(t)
            V=sign*radius[:,None]*np.sin(t)
        else:
            V=sign*radius[:,None]*np.ones(NS+1)
            U=np.broadcast_to(u[::-sign][None,:],V.shape)
        parts.append(np.stack([U,V,np.broadcast_to(z[:,None],V.shape)],axis=-1))
    assert not d.n or maxratio<1
    gap=max(norm(a[:,-1]-b[:,0]).max() for a,b in zip(parts,parts[1:]+parts[:1]))
    assert gap<1e-12
    return np.concatenate([a[:,:-1] for a in parts],axis=1),float(maxratio),float(seam)


def strips(x,E):
    # Exact planar development of a chain of triangles. Each strip spans
    # one p interval and every transverse interval, no artificial rescaling.
    ds,wall,diag=E
    P=np.zeros((*wall.shape,2,2))
    P[0,:,1,1]=wall[0]
    rot=lambda u:np.stack([u[...,1],-u[...,0]],axis=-1)
    def locate(a,b,la,lb):
        u=b-a
        l=norm(u)
        v=u/l[:,None]
        p=.5*(l+(la-lb)*(la+lb)/l)
        assert np.all(abs(p)<la)
        return a+p[:,None]*v+np.sqrt((la+p)*(la-p))[:,None]*rot(v)
    for i in range(len(x)-1):
        a,b=P[i,:,0],P[i,:,1]
        c=locate(a,b,ds[i],diag[i])
        d=locate(c,b,wall[i+1],np.roll(ds[i],-1))
        P[i+1,:,0]=c
        P[i+1,:,1]=d
    a,b=P[:,:,0],P[:,:,1]
    err=max(float(abs(g/h-1.).max()) for g,h in [
        (norm(np.diff(a,axis=0)),ds),(norm(np.diff(b,axis=0)),nextj(ds)),
        (norm(b-a),wall),(norm(a[1:]-b[:-1]),diag)])
    assert err<1.e-10
    # Rotate each strip to place its mean end-to-end direction along X.
    e=unit((P[-1]-P[0]).mean(axis=1))
    proj=np.stack([dot(P,e[None,:,None]),dot(P,-rot(e)[None,:,None])],axis=-1)
    return proj,err


def run(n):
    d=Cut(n)
    x=d.x[abs(d.x)<=3.55]
    assert abs(x[0]+x[-1])<1e-12
    E,arcs=grid(d,NC,NS,x)
    P,ratio,seam=normalize(d,arcs,x)
    S,err=strips(x,E)
    sl=(x[:-1]>=-L-1e-12)&(x[1:]<=L+1e-12)
    ds=E[0][sl].sum(axis=0)
    m=np.argmin(abs(x))
    pos=[NC//2,NC+NS//2,NC+NS+NC//2,2*NC+NS+NS//2]
    if not n:
        assert abs(ds-.6).max()<1e-12
        assert abs(E[1][m].sum()-(8+2*np.pi*(.30-H)))<1e-11
    color=1-np.sqrt(np.concatenate([a[:,:-1,0] for a in arcs],axis=1))/H
    summary=dict(n=n,run=d.run,t=d.t,N=P.shape[1],nx=len(x),ratio=ratio,seam=seam,edge=err,
                 reference_width=float(P[-1,0,2]-P[0,0,2]),width=ds[pos].tolist(),
                 circ=float(E[1][m].sum()),range=[float(ds.min()),float(ds.max())],
                 min_idx=int(ds.argmin()),max_idx=int(ds.argmax()))
    print(n,summary,'reversed',np.sum((np.diff(S[...,0],axis=0)<=0).any(axis=(0,2))),flush=True)
    np.savez_compressed(HERE/f'meridian_{n}.npz',P=P,S=S,x=x,ds=ds,color=color,
                        xx=E[0],perimeter=E[1],diag=E[2],summary=json.dumps(summary))

if __name__=='__main__':
    import sys
    for n in list(map(int,sys.argv[1:])) or STEPS:
        run(n)
