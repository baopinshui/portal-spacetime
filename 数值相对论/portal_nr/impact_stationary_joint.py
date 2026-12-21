"""Unilateral time stepping for the stationary contact atlas.

The dual variables are integrated compressive normal impulses.  In each
connected contact set solve F = N v >= 0, lambda >= 0, lambda*F = 0.
The exact momentum map is used throughout.  No positional correction,
velocity averaging, penalty stiffness or background repulsion is used.
"""
import numpy as np
import os
from numba import njit
if __package__:
    from . import impact_inelastic as plastic, impact_elastic_trace as trace
else:
    import impact_inelastic as plastic, impact_elastic_trace as trace

jit=plastic.jit
_CACHE=not __package__
_TOL=2.e-13


@njit(cache=_CACHE)
def _mobility(g,D,r,v,h,vol):
    """Inverse differential inertia, including the relativistic rank-one term."""
    a=np.empty_like(D)
    M=np.empty((3,3))
    z=np.empty(3)
    for i in range(len(v)):
        for j in range(3):
            z[j]=g[i,j+1,0]+jit._dot(g[i,j+1,1:],v[i])
            for k in range(3):
                M[j,k]=D[i,j,k]+(r[i]/h[i])*g[i,j+1,k+1]
        jit._inv(M,a[i],True)
        b=a[i]@z
        d=h[i]**3/r[i]+jit._dot(z,b)
        for j in range(3):
            for k in range(3):
                a[i,j,k]=(a[i,j,k]-b[j]*b[k]/d)/vol[i]
    return a


@njit(cache=_CACHE)
def _solve(C,P,G,D,B,R,vol):
    """Nonnegative active-set Newton solve on one connected set.

    A shared node receives one net kick. For simultaneous loads the heat
    at each node is its Legendre remainder divided by its final clock.
    Thus V*dH = V*dP.v_out at every node, and the sum vanishes by
    complementarity. The heat changes inertia inside this solve.
    """
    size,m=C.shape
    old,h0=jit._kinematics(G,P,D,B,R)
    w=old.copy()
    h=h0.copy()
    J=np.zeros(size)
    heat=np.zeros(len(P))
    active=np.zeros(size,np.bool_)
    settle=False
    y=np.empty(3)
    costs=np.zeros(len(P))
    for it in range(220):
        F=C@w.reshape(m)
        outer=-1
        gap=-_TOL
        err=0.
        for i in range(size):
            if active[i]:err=max(err,abs(F[i]))
            elif F[i]<gap:
                outer=i
                gap=F[i]
        budget=0.
        for i in range(len(P)):
            costs[i]=plastic._cost(G[i],D[i],R[i],old[i],h0[i],w[i],h[i],y)
            budget+=vol[i]*abs(heat[i]*h[i]-costs[i])
        if outer<0 and err<=1.5e-13 and budget<=1.5e-13*J.sum():
            return J,w,heat,max(err,budget/J.sum() if J.sum()>0. else 0.)
        # A dependent row can be negative only because the equalities
        # already being solved have not converged. If its multiplier
        # immediately wants to leave at zero, first solve those
        # equalities. Otherwise the same zero step repeats forever.
        if outer>=0 and not (settle and err>1.5e-13):active[outer]=True
        ids=np.flatnonzero(active)
        if not len(ids):raise ArithmeticError('inconsistent contact active set')
        A=C[ids]
        W=_mobility(G,D,R+heat,w,h,vol)
        Y=np.empty_like(A)
        for j in range(len(ids)):
            for k in range(len(P)):
                for d in range(3):
                    Y[j,3*k+d]=jit._dot(W[k,d],A[j,3*k:3*k+3])
        H=Y@A.T
        scale=1./np.sqrt(np.diag(H))
        # Dependent rows are frequent at the corners of triangulated
        # faces. Use the minimum-norm solution in the resolved range.
        delta=scale*np.linalg.lstsq((H*scale)*scale.reshape(-1,1),-F[ids]*scale,rcond=2.e-14)[0]
        fraction=1.
        leaving=-1
        for i in range(len(ids)):
            j=ids[i]
            if delta[i]<0. and J[j]+delta[i]<=0.:
                f=-J[j]/delta[i]
                if f<=fraction:
                    fraction=f
                    leaving=j
        # At high boost inertia and the proper heat can oscillate in
        # opposite directions. Under-relax only the algebraic iterates,
        # preserving exact active-set exits and the convergence targets.
        alpha=.44 if it>24 else 1.
        if leaving<0:fraction=alpha
        J[ids]+=fraction*delta
        settle=leaving==outer and leaving>=0 and fraction==0.
        if leaving>=0:
            J[leaving]=0.
            active[leaving]=False
        heat+=(costs/h-heat)*alpha
        p=P+(C.T@J).reshape(len(P),3)/vol.reshape(-1,1)
        w,h=jit._kinematics(G,p,D,B,R+heat)
    raise ArithmeticError('coupled contact Newton residual unresolved')


@njit(cache=_CACHE)
def _island(rows,items,arms,normals,P,G,D,B,R,vol):
    loc=np.full(len(P),-1,np.int64)
    nodes=np.empty(4*len(rows),np.int64)
    n=0
    for j in rows:
        for a in range(4):
            i=items[j,a]
            if loc[i]<0:
                loc[i]=n
                nodes[n]=i
                n+=1
    ids=nodes[:n]
    C=np.zeros((len(rows),3*n))
    for k in range(len(rows)):
        j=rows[k]
        for a in range(4):
            i=loc[items[j,a]]
            for b in range(3):C[k,3*i+b]=arms[j,a]*normals[j,b]
    imp,w,add,err=_solve(C,P[ids],G[ids],D[ids],B[ids],R[ids],vol[ids])
    return ids,imp,w,add,err

@njit(cache=_CACHE)
def _scan(x,v,dt,items,history,arms,normals,live,closing):
    """Find the next distinct arrival and the current unilateral constraints.

    A separated edge supplies its own incident side. At a persistent
    support the last resolved orientation is kept across roundoff.
    """
    first=2.
    hit=-1
    for j in range(len(items)):
        live[j]=False
        row=items[j]
        a,b,c,d,kind=row
        U=x[b]-x[a]
        V=x[d]-x[c] if kind==2 else x[c]-x[a]
        Y=x[c]-x[a] if kind==2 else x[d]-x[a]
        z=np.cross(U,V)
        area=np.sqrt(jit._dot(z,z))
        if area==0.:continue
        normal=z/area
        gap=jit._dot(normal,Y)
        w=arms[j]
        if abs(gap)<=2.e-14:
            p=jit._dot(np.cross(Y,V),normal)/area
            q=jit._dot(np.cross(U,Y),normal)/area
            valid=False
            if kind==2:
                if min(p,1.-p,-q,1.+q)>=-5.e-12:
                    w[0],w[1],w[2],w[3]=p-1.,-p,1.+q,-q
                    valid=True
            elif min(p,q,1.-p-q)>=-5.e-12:
                s=1.-2.*kind
                w[0],w[1],w[2],w[3]=(1.-p-q)*s,p*s,q*s,-s
                valid=True
            if valid:
                sign=1. if jit._dot(normal,history[j])>=0. else -1.
                normal*=sign
                # Project the entire remaining drift. For a sliding
                # contact the unnormalised normal rate is quadratic.
                rel=w[0]*v[a]+w[1]*v[b]+w[2]*v[c]+w[3]*v[d]
                dU=(v[b]-v[a])*dt
                dV=(v[d]-v[c] if kind==2 else v[c]-v[a])*dt
                linear=sign*jit._dot(rel,np.cross(dU,V)+np.cross(U,dV))
                quad=sign*jit._dot(rel,np.cross(dU,dV))
                f=1.
                if quad>0. and -2.*quad<linear<0.:f=-.5*linear/quad
                if f*(linear+f*quad)<0.:
                    forward=sign*np.cross(U+f*dU,V+f*dV)
                    length=np.sqrt(jit._dot(forward,forward))
                    if length>0. and jit._dot(normal,forward)>0.:
                        normal=forward/length
                normals[j]=normal
                closing[j]=-jit._dot(rel,normal)
                live[j]=True
                continue
        # Reject neither bank of a folded lip. The start-side sign
        # fixes the direction of the compressive impulse at arrival.
        f=trace._when(x,v,dt,row,history[j],w,normals[j],False)
        if f<=1. and f<first:
            first=f
            hit=j
    return first,hit


@njit(cache=_CACHE)
def _groups(items,live,closing,arms,n):
    parent=np.arange(n)
    ids=np.flatnonzero(live)
    roots=np.empty(len(ids),np.int64)
    for k in range(len(ids)):
        j=ids[k]
        root=-1
        for a in range(4):
            if arms[j,a]==0.:continue
            i=items[j,a]
            while i!=parent[i]:
                parent[i]=parent[parent[i]]
                i=parent[i]
            if root<0:root=i
            elif root!=i:parent[i]=root
        roots[k]=root
    need=np.zeros(n,np.bool_)
    for k in range(len(ids)):
        i=roots[k]
        while i!=parent[i]:i=parent[i]
        roots[k]=i
        if closing[ids[k]]>_TOL:need[i]=True
    return ids,roots,np.flatnonzero(need)

def sweep(x,v,dt,items,axes,opposed,prior,P,G,D,B,R,vol,earned,history,counts,*,link=None):
    """Advance free flights to exact arrivals and integrate pressure jointly."""
    n=len(items)
    arms=np.empty((n,4))
    normals=np.empty((n,3))
    live=np.empty(n,bool)
    closing=np.empty(n)
    last=np.full(n,-1.)
    dx=np.zeros_like(x)
    impulse=np.zeros_like(x)
    records=[]
    t=err=0.
    same=0
    x0=x.copy()
    # Carry the incident side across chart roundoff. An inactive skew
    # edge can have its material conormal nearly tangent to the plane.
    # Resolve the sign from the actual open gap before treating a
    # sub-tolerance separation as persistent. Only a genuinely
    # unresolved gap needs the previous orientation.
    a,b,c,d=x[items[:,:4]].transpose(1,0,2)
    edge=items[:,4,None]==2
    z=np.cross(b-a,np.where(edge,d-c,c-a))
    gap=np.einsum('ij,ij->i',z,np.where(edge,c-a,d-a))
    signed=gap*np.where(items[:,4]==0,-1.,1.)
    area=np.linalg.norm(z,axis=1)
    restored=(history!=axes).any(axis=1)
    resolved=abs(gap)>np.where(restored,2.e-14,2.e-15)*area
    history[resolved]=np.copysign(1.,signed[resolved,None])*z[resolved]/area[resolved,None]
    scan=_scan
    physical=items if link is None else link.physical
    if (n>=384 and os.getenv('PORTAL_NR_V17_BACKEND')!='reference'
            and os.getenv('PORTAL_NR_V17_CONTACT')!='cpu'):
        scan=_DeviceScan(items)
    while n:
        remain=dt-t
        first,hit=scan(x,v,remain,items,history,arms,normals,live,closing)
        idx,roots,groups=_groups(physical,live,closing,arms,len(x) if link is None else len(link.P))
        if not len(groups):
            if hit<0:break
            step=first*remain
            if t+step<=t:raise ArithmeticError('unresolved contact arrival')
            history[hit]=normals[hit]
            t+=step
            dx+=step*v
            x[:]=x0+dx
            same=0
            continue
        same+=1
        if same>64:raise ArithmeticError('contact geometry did not converge')
        for group in groups:
            rows=idx[roots==group]
            if len(rows)==1:
                j=rows[0]
                ids=items[j,:4]
                J,w,defect,work,add=plastic.impulse(P[ids],G[ids],D[ids],B[ids],
                                                    R[ids],vol[ids],arms[j],normals[j])
                kicks=np.array([J])
            elif link is not None and link.spans(rows):
                ids,kicks,w,add,defect=link.island(rows,items,arms,normals)
            else:
                ids,kicks,w,add,defect=_island(rows,items,arms,normals,P,G,D,B,R,vol)
            err=max(err,abs(defect))
            old=v[items[rows,:4]].copy()
            v[ids]=w
            R[ids]+=add
            earned[ids]+=add
            for l,j in enumerate(rows):
                J=kicks[l]
                if not J:continue
                leg=items[j,:4]
                d=J*arms[j,:,None]*normals[j]
                if len(rows)>1:work=(d*v[leg]).sum(1)
                records.append(np.concatenate((leg,arms[j],normals[j],[J,t],
                    x[leg].ravel(),old[l].ravel(),v[leg].ravel(),work)))
                impulse[leg]+=d
                P[leg]+=d/vol[leg,None]
                counts[0 if last[j]<0. else (2 if last[j]==t else 3)]+=1
                history[j]=normals[j]
                last[j]=t
            if link is not None:
                link.commit(remain,rows,kicks,items,arms,normals,add,ids)
        if link is not None:
            link.sync(x,v,remain,P,G,D,B,R)
    dx+=(dt-t)*v
    return dx,impulse,np.asarray(records).reshape(-1,53),err



class _DeviceScan:
    """FP64 swept constraints for all rows of one contact chart."""
    def __init__(self,items):
        from pathlib import Path
        if __package__:from . import impact_stationary_contact_gpu as device
        else:import impact_stationary_contact_gpu as device
        cp=device.cp
        if not hasattr(device,'scan'):
            code=Path(__file__).with_suffix('.cu').read_text(encoding='utf8')
            device.scan=cp.RawKernel(device._CODE+code,'scan',options=('--fmad=false',))
        self.scan=device.scan
        self.cp=cp
        self.rows=cp.asarray(items,order='C')
        self.out=cp.empty((len(items),9))

    def __call__(self,x,v,dt,items,history,arms,normals,live,closing):
        n=len(items)
        cp=self.cp
        self.scan(((n+127)//128,),(128,),(cp.asarray(x,order='C'),cp.asarray(v,order='C'),
            self.rows,cp.asarray(history,order='C'),np.float64(dt),np.int32(n),self.out))
        out=self.out.get()
        when=out[:,0]
        live[:]=when<0.
        closing[:]=out[:,1]
        arms[:]=out[:,2:6]
        normals[:]=out[:,6:9]
        when[live]=2.
        i=int(when.argmin())
        return (when[i],i) if when[i]<=1. else (2.,-1)
