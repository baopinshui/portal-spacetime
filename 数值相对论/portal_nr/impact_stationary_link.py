"""One material state for a contact network spanning multiple spatial charts.

Each geometric feature stays in its own chart.  Different images of the
same material vertex share momentum, thermal inertia and a single clock.
The chart differential pushes velocities forward and its transpose pulls
the impulses back.  A new impulse changes the remaining flight only.
"""
import numpy as np

if __package__:
    from . import impact_stationary_joint as joint, impact_material as mat
else:
    import impact_stationary_joint as joint, impact_material as mat


class Link:
    def __init__(self,blocks,X,V,dt,P,G,mass,vol,sign,surface):
        self.surface=surface
        self.blocks=blocks
        self.src=np.concatenate([a.rows for a in blocks])
        self.A=np.concatenate([a.A for a in blocks])
        self.inv=np.concatenate([a.B for a in blocks])
        self.physical=np.concatenate([a.pairs for a in blocks])
        self.which=np.repeat(np.arange(len(blocks)),[len(a.pairs) for a in blocks])
        self.shared=np.bincount(self.src,minlength=len(X))>1
        self.index=np.full((len(blocks),len(X)),-1,dtype=np.int64)
        self.index[np.repeat(np.arange(len(blocks)),[len(a.rows) for a in blocks]),self.src]=np.arange(len(self.src))
        self.touch=np.zeros(len(X),bool)
        self.frames=[]
        self.forward=[]
        self.locations=[]
        self.net=np.zeros_like(P)
        self.gain=np.zeros(len(P))
        self.P=sign*P
        self.G=G
        self.D=sign*mass.D
        self.b=sign*mass.b
        self.R=sign*mass.r
        self.vol=vol
        self.velocity=V.copy()
        self.goal=X+dt*V
        self.changed=np.zeros(len(X),bool)

    def spans(self,rows):
        k=self.which[rows]
        return k.min()!=k.max()

    def island(self,rows,items,arms,normals):
        # One velocity column per material vertex, even for distinct
        # images. N_chart A is the constraint on material velocities.
        legs=items[rows,:4]
        ids=np.unique(legs)
        labels,first,local=np.unique(self.src[ids],return_index=True,return_inverse=True)
        local=local.ravel()
        index=local[np.searchsorted(ids,legs)]
        C=np.zeros((len(rows),len(labels),3))
        C[np.arange(len(rows))[:,None],index]=arms[rows,:,None]*np.einsum(
                    'rijb,rj->rib',self.A[legs],normals[rows])
        q=labels
        kicks,w,heat,err=joint._solve(C.reshape(len(rows),-1),self.P[q]+self.net[q]/self.vol[q,None],
                self.G[q],self.D[q],self.b[q],self.R[q]+self.gain[q],self.vol[q])
        add=np.zeros(len(ids))
        add[first]=heat
        return ids,kicks,mat._mv(self.A[ids],w[local]),add,err

    def commit(self,remain,rows,kicks,items,arms,normals,add,ids):
        active=kicks!=0.
        selected=rows[active]
        self.store(items[selected,:4],arms[selected],normals[selected],kicks[active],add,ids,remain)

    def store(self,legs,weights,normals,kicks,add,ids,remain):
        if not len(legs):return
        self.frames.extend(self.inv[legs])
        self.forward.extend(self.A[legs])
        q=self.src[legs]
        # The instantaneous inverse is not the inverse of earlier flights.
        # Record the actual piecewise material position before this kick.
        self.locations.extend(self.goal[q]-remain*self.velocity[q])
        np.add.at(self.gain,self.src[ids],add)
        raw=weights[...,None]*(normals*kicks[:,None])[:,None,:]
        np.add.at(self.net,q.ravel(),mat._mv(self.A[legs].swapaxes(-1,-2),raw).reshape(-1,3))
        self.touch[q[weights!=0.]]=True

    def sync(self,x,v,remain,P,G,D,b,R):
        # Impulses in disjoint groups can be committed in one batch.
        ids=np.flatnonzero(self.touch & self.shared)
        self.changed|=self.touch
        self.touch.fill(False)
        if not len(ids):return
        moment=self.P[ids]+self.net[ids]/self.vol[ids,None]
        new,_=joint.jit._kinematics(self.G[ids],moment,self.D[ids],self.b[ids],self.R[ids]+self.gain[ids])
        self.goal[ids]+=remain*(new-self.velocity[ids])
        self.velocity[ids]=new
        # On curved charts use the same end-of-flight chord convention
        # as the single-chart sweep. Update the secant after each kick,
        # keeping the arrival point fixed and the free endpoint common.
        images=None
        for a,idx in zip(self.blocks,self.index[:,ids]):
            i=idx[idx>=0]
            if not len(i):continue
            q=self.src[i]
            rel=np.searchsorted(ids,q)
            u=self.velocity[q]
            if remain>0. and not a.native:
                if images is None:images=self.surface.images(self.goal[ids])
                target=images[a.name][0][rel]
                delta=remain*u
                err=target-x[i]-mat._mv(self.A[i],delta)
                length=mat._dot(delta,delta)
                live=(length>0.)&(abs(err).max(1)>8.*np.finfo(float).eps)
                self.A[i[live]]+=mat._outer(err[live],delta[live]/length[live,None])
                self.inv[i]=np.linalg.inv(self.A[i])
            B=self.inv[i]
            Bt=B.swapaxes(-2,-1)
            L=np.zeros((len(i),4,4))
            L[:,0,0]=1.
            L[:,1:,1:]=B
            G[i]=L.swapaxes(-2,-1)@self.G[q]@L
            P[i]=mat._mv(Bt,moment[rel])
            D[i]=Bt@self.D[q]@B
            b[i]=mat._mv(Bt,self.b[q])
            R[i]=self.R[q]+self.gain[q]
            v[i]=mat._mv(self.A[i],u)


def solve(blocks,X,V,dt,P,G,mass,vol,sign,surface,counts):
    link=Link(blocks,X,V,dt,P,G,mass,vol,sign,surface)
    def stack(key):return np.concatenate([getattr(a,key) for a in blocks])
    first=0
    for a in blocks:
        a.start=first
        a.q[:,:4]+=first
        first+=len(a.rows)
    items=stack('q')
    x=stack('z')
    v=stack('moving')
    p,g,D,b,r=(stack(key) for key in ('p','metric','D','b','r'))
    hist=stack('hist')
    early=[]
    for a in blocks:
        if not len(a.events):continue
        ev=a.events.copy()
        ev[:,:4]+=a.start
        early.append(ev)
        link.store(ev[:,:4].astype(np.int64),ev[:,4:8],ev[:,8:11],ev[:,11],
                   a.earned,a.start+np.arange(len(a.rows)),dt)
    if early:link.sync(x,v,dt,p,g,D,b,r)
    dx,_,rec,err=joint.sweep(x.copy(),v,dt,items,stack('axes'),stack('opposed'),~stack('keep'),
              p,g,D,b,r,vol[link.src],np.zeros(len(x)),hist,counts,link=link)
    events=np.concatenate(early+[rec])
    frames=np.asarray(link.frames).reshape(-1,4,3,3)
    forward=np.asarray(link.forward).reshape(-1,4,3,3)
    locations=np.asarray(link.locations).reshape(-1,4,3)
    start=0
    for a in blocks:
        a.err=max(a.err,err)
        a.hist=hist[start:start+len(a.q)]
        start+=len(a.q)
        take=(events[:,0]>=a.start)&(events[:,0]<a.start+len(a.rows))
        a.events=events[take]
        a.events[:,:4]-=a.start
        a.frames=frames[take]
        a.forward=forward[take]
        a.locations=locations[take]
        a.delta=dx[a.start:a.start+len(a.rows)]
    return link
