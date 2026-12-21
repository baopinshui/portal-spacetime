"""Contact of the periodic, one-stream-per-node whole rim.

The four sides of the material rectangle form a single closed surface.
Corners have a single label. The supplied surface atlas maps them to
locally connected three-dimensional charts on the fixed handoff slice.
"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from types import SimpleNamespace
import os
import numpy as np
from numba import njit
if __package__:
    from . import impact_elastic_trace as trace,impact_material as mat
else:
    import impact_elastic_trace as trace,impact_material as mat


@lru_cache(maxsize=12)
def _mesh(n,nz,reverse=False):
    """Perimeter with each of the four corners and both seams exactly once."""
    if n<3 or nz<3:raise ValueError('need a closed 3-D boundary')
    j=np.arange(n-1)
    a=np.full(n-1,n-1)
    u=np.concatenate((a,a-j,0*a,j))
    v=np.concatenate((j,a,a-j,0*a))
    ids=((u*n+v)[:,None]*nz+np.arange(nz)).ravel()
    A=np.arange(len(ids)).reshape(-1,nz)
    B=np.roll(A,-1,axis=0)
    C,D=np.roll(A,-1,axis=1),np.roll(B,-1,axis=1)
    def group(*arrays):return np.stack(arrays,axis=-1).reshape(-1,len(arrays))
    # The two semicircles use reflected diagonals. Exchanging mouths
    # reverses the perimeter *and* phi about pi/2, so it leaves this
    # choice invariant. A single diagonal on all cells biases the two
    # sides of the central impact and splits their arrival times.
    flip=np.arange(nz)<nz//2
    if reverse:flip=~flip
    E,F=np.where(flip,B,A),np.where(flip,C,D)
    tri=np.concatenate((group(A,B,F),group(E,C,D)))
    edges=np.concatenate((group(A,B),group(A,C),group(E,F)))
    return ids,tri,edges


@lru_cache(maxsize=12)
def _corner_links(n,nz):
    ids,_,_=_mesh(n,nz)
    i,j,k=np.unravel_index(ids,(n,n,nz))
    a=np.minimum(i,n-1-i)
    b=np.minimum(j,n-1-j)
    near=(a<=1)&(b<=1)
    base=(2*(i>=n-2)+(j>=n-2))*nz+1
    return np.column_stack((base+(k-1)%nz,base+k,a+2*b))*near[:,None]


def _certified(m,X,v=None,dt=0.):
    """Use the same spatial Bernstein and ballistic bound as the elements."""
    if not hasattr(m,'corners'):return None
    if __package__:from .impact_stationary_solid import _cells
    else:from impact_stationary_solid import _cells
    def corners(x):
        strips=(slice(0,2),slice(-2,None))
        return np.stack([x[i,j] for i in strips for j in strips])
    D=corners(X)-corners(m.xyz)
    vel=np.zeros_like(D) if v is None else corners(v)
    lower,_,rate=_cells(D,vel,m.nodes[:2],m.dx)
    if lower>0. and dt*rate<1.:return _corner_links(m.n,m.nz)
    return None


@njit(cache=not __package__,nogil=True)
def _items(x,tri,edges,use,side,margin,links=None,cross_only=False):
    """Swept vertex/face and edge/edge candidates on arbitrary live patches."""
    items=np.empty((len(x),5),np.int64)
    count=0
    for edge in range(2):
        objects=edges if edge else tri
        if not len(objects):continue
        grid,ptr,js=trace.ct._index(x,objects,0,margin)
        x0,y0,sx,sy,nx,ny=grid
        seen=np.full(len(objects),-1,np.int64)
        for i in range(len(edges) if edge else len(x)):
            l,r=(edges[i,0],edges[i,1]) if edge else (i,i)
            if not use[l]:continue
            left=trace.ct._bin(min(x[l,0],x[r,0]),x0,sx,nx)
            right=trace.ct._bin(max(x[l,0],x[r,0]),x0,sx,nx)
            bottom=trace.ct._bin(min(x[l,1],x[r,1]),y0,sy,ny)
            top=trace.ct._bin(max(x[l,1],x[r,1]),y0,sy,ny)
            for iy in range(bottom,top+1):
                for ix in range(left,right+1):
                    cell=ix+iy*nx
                    for z in range(ptr[cell],ptr[cell+1]):
                        j=js[z]
                        if seen[j]==i or (edge and j<=i):continue
                        seen[j]=i
                        a,b=objects[j,0],objects[j,1]
                        if cross_only and side[l]==side[a]:continue
                        c=a if edge else objects[j,2]
                        if l==a or l==b or l==c or r==a or r==b or r==c:continue
                        live=True
                        # The axial extent is small. Reject distant rings
                        # before revisiting the two indexed coordinates.
                        for d in (2,0,1):
                            if (max(x[l,d],x[r,d])+margin<min(x[a,d],x[b,d],x[c,d]) or
                                min(x[l,d],x[r,d])-margin>max(x[a,d],x[b,d],x[c,d])):
                                live=False
                                break
                        if not live:continue
                        if links is not None and trace._adjacent_faces(links,l,r,a,b,c):continue
                        if edge:
                            if not trace._near(x,l,r,a,b,2,margin):continue
                        elif not trace._near(x,a,b,c,l,0,margin):continue
                        if count==len(items):
                            tmp=np.empty((2*count,5),np.int64)
                            tmp[:count]=items
                            items=tmp
                        if edge:
                            if side[l]<=side[a]:
                                items[count,0],items[count,1],items[count,2],items[count,3]=l,r,a,b
                            else:
                                items[count,0],items[count,1],items[count,2],items[count,3]=a,b,l,r
                            items[count,4]=2
                        else:
                            items[count,0],items[count,1],items[count,2],items[count,3]=a,b,c,l
                            items[count,4]=0 if side[l]<=side[a] else 1
                        count+=1
    return items[:count]


def _views(m,surface,x,raw=False):
    """Choose one physical description for each type of contact.

    Between different mouths use the common unfolded chart. On one
    sheet the trilinear brick lives in collar coordinates. Mapping two
    long edges to a curved disk and joining their endpoints by chords
    there can create an apparent crossing even between disjoint convex
    hulls. Two overlapping periodic lifts keep the angular seam regular.
    """
    images=surface.images(x)
    if raw or not hasattr(m,'corners'):return images
    images={k:images[k] for k in ('central','outer') if k in images}
    period=m.length
    scale=m.scale[2]
    # Place the long angular direction in the broad-phase index.
    A=np.broadcast_to(np.array([[0.,0.,scale],[0.,1.,0.],[-1.,0.,0.]]),(len(x),3,3))
    for k,name in enumerate(('collar0','collar1')):
        z=(x[:,2]+.5*k*period)%period-.5*period
        y=np.column_stack((scale*z,x[:,1],-x[:,0]))
        images[name]=(y,A,np.ones(len(x),bool))
    return images


@njit(cache=not __package__,nogil=True)
def _select(a,use,y,side,seam,one_side):
    """Compact valid edges or triangles, retaining the mesh order."""
    out=np.empty_like(a)
    n=0
    for i in range(len(a)):
        j,k=a[i,0],a[i,1]
        l=a[i,2] if a.shape[1]==3 else k
        if not (use[j] and use[k] and use[l]):continue
        if one_side and (side[j]!=side[k] or side[j]!=side[l]):continue
        if seam>=0.:
            u,v,w=y[j,0],y[k,0],y[l,0]
            if max(u,v,w)-min(u,v,w)>seam:continue
        out[n,0],out[n,1]=j,k
        if a.shape[1]==3:out[n,2]=l
        n+=1
    return out[:n]


def _active(images,tri,edges,side,native=None):
    # Prefer the continuous disk chart where an exterior view terminates
    # at a cut. A second image never creates a second physical collision.
    for name in ('central','inner','outward','outer','collar0','collar1'):
        if name not in images:continue
        y,J,use=images[name]
        use=np.asarray(use,bool)
        if not use.any():continue
        # The two traces of one glued disk cannot share a straight edge
        # in laboratory coordinates. A periodic lift must omit its seam.
        one_side=name=='outer' or ('collar0' in images and name=='central')
        seam=-1.
        if name.startswith('collar'):
            other=images['collar1' if name=='collar0' else 'collar0'][0]
            seam=abs(y[0,0]-other[0,0])
        f,l=native if native is not None and name.startswith('collar') else (tri,edges)
        yield (name,y,J,use,_select(f,use,y,side,seam,one_side),
               _select(l,use,y,side,seam,one_side))


def _depth(images,tri,edges,side,neighborhoods=None,links=None,native=None,*,audit=None,nz=None):
    """Look for actual proper edge/face crossings in every valid image."""
    depth=unresolved=0.
    for name,x,_,_,faces,lines in _active(images,tri,edges,side,native):
        if 'collar0' in images and name in ('central','outer'):
            # Same-sheet pairs belong to the native lifts. A displaced
            # mouth has only one trace within each of these two charts.
            for s in (-1,1):
                tri_s=faces[side[faces[:,0]]==s]
                edge_s=lines[side[lines[:,0]]==-s]
                if len(tri_s) and len(edge_s):
                    value=trace._cross_depth(x,tri_s,edge_s,0,0,links)
                    depth=max(depth,value)
                    unresolved=max(unresolved,value)
            continue
        if neighborhoods is not None and name in neighborhoods:
            mask=neighborhoods[name]
            if not mask.any():continue
            faces=faces[mask[faces].any(axis=1)]
            lines=lines[mask[lines].any(axis=1)]
        if len(faces)>=12000 and len(lines)>=16000 and _use_device():
            if __package__:from .impact_stationary_contact_gpu import crossing
            else:from impact_stationary_contact_gpu import crossing
            value=crossing(x,faces,lines,links)
        elif len(faces) and len(lines):
            value=trace._cross_depth(x,faces,lines,0,0,links)
        else:continue
        depth=max(depth,value)
        if (audit is not None and native is not None and name.startswith('collar')
                and value>1.e-10):
            if __package__:from .impact_stationary_native import check
            else:from impact_stationary_native import check
            seam=abs(images['collar0'][0][0,0]-images['collar1'][0][0,0])
            value=check(x,faces,lines,links,nz,seam,value)
        unresolved=max(unresolved,value)
    if audit is not None:audit['unresolved_depth']=unresolved
    return depth


def _native(m):
    # Native periodic lifts interpolate the trilinear material in collar
    # coordinates. Use the complementary symmetric diagonals on these
    # sheets. Common mouth charts keep their original impact triangles.
    if getattr(m,'joint',False):return _mesh(m.n,m.nz,True)[1:]


def crossing_depth(m,X,*,surface=None,raw=False):
    """Independent audit of a full one-phase state after coordinate writeback."""
    if X.shape!=m.xyz.shape:raise ValueError('need one material phase')
    if surface is None:surface=m.surface
    ids,tri,edges=_mesh(m.xyz.shape[0],m.xyz.shape[2])
    x=X.reshape(-1,3)[ids]
    return _depth(_views(m,surface,x,raw),tri,edges,np.sign(x[:,0]),
                  links=None if raw else _certified(m,X),native=_native(m))


def _history(pairs,axes,previous):
    keys=pairs
    normals=axes.copy()
    if previous:
        bank={tuple(r[:5]):r[5:] for r in previous}
        for i,key in enumerate(keys.tolist()):
            if tuple(key) in bank:normals[i]=bank[tuple(key)]
    return normals


def _axes(labels,Q,B,q):
    """Projection directions from the *current* outward material conormals.

    At a ridge both incident faces contribute. This direction resolves
    the sign of the geometric feature normal, never its inclination.
    """
    conormal=(np.linalg.inv(Q)@B)[:,:2]
    unit=conormal/np.linalg.norm(conormal,axis=2)[...,None]
    outward=np.einsum('ni,nij->nj',labels,unit)
    n=outward[q[:,:4]]
    return np.where(q[:,4:]==2,n[:,:2].mean(1)-n[:,2:].mean(1),
                    (1-2*q[:,4:])*(n[:,3]-n[:,:3].mean(1)))


def _corners(q,z,v,p,G,D,b,r,vol,earned,B,Q,cap,counts):
    """A coincident pair of lip vertices has many identical supports.

    The physical contact plane at this ridge is the common cap normal.
    Use the two current material conormals instead of assigning one
    unrelated polygon normal to each incident edge and face.
    """
    seen=set()
    keep=np.ones(len(q),bool)
    impulse=np.zeros_like(v)
    events=[]
    error=0.
    a=q[:,:4]
    for i,j in ((0,2),(1,2),(0,3),(1,3),(2,3)):
        distinct=(q[:,4]==2) if j==2 else ((q[:,4]!=2) if i==2 else True)
        u,w=a[:,i],a[:,j]
        near=(np.max(abs(z[u]-z[w]),axis=1)<=32.*np.finfo(float).eps)
        touch=distinct&near&(cap[u]*cap[w]<0)
        keep[touch]=False
        for k in np.flatnonzero(touch):
            lo,hi=(u[k],w[k]) if cap[u[k]]<0 else (w[k],u[k])
            if (lo,hi) in seen:continue
            seen.add((lo,hi))
            ids=a[k]
            weights=(ids==hi).astype(float)-(ids==lo)
            normal=np.zeros(3)
            for l in (lo,hi):
                n=np.linalg.solve(Q[l].T,np.array([1.,0.,0.]))@B[l]
                normal-=n/np.linalg.norm(n)
            length=np.linalg.norm(normal)
            if length==0.:raise ArithmeticError('undefined ridge normal')
            normal/=length
            if (v[hi]-v[lo])@normal>=-2.e-13:continue
            J,vel,err,work,add=trace.plastic.impulse(p[ids],G[ids],D[ids],b[ids],
                                                    r[ids],vol[ids],weights,normal)
            error=max(error,abs(err))
            events.append(np.concatenate((ids,weights,normal,[J,0.],z[ids].ravel(),
                                          v[ids].ravel(),vel.ravel(),work)))
            I=J*weights[:,None]*normal
            p[ids]+=I/vol[ids,None]
            impulse[ids]+=I
            r[ids]+=add
            earned[ids]+=add
            v[ids]=vel
            counts[0]+=1
    return keep,impulse,np.asarray(events).reshape(-1,53),error


@njit(cache=not __package__)
def _project(x,v,t,h,axis,w,n):
    """A projected feature pair, oriented from the lower branch to the upper."""
    a,b,c,d,kind=h
    U=(x[b]-x[a])+t*(v[b]-v[a])
    if kind==2:
        V=(x[d]-x[c])+t*(v[d]-v[c])
        Y=(x[c]-x[a])+t*(v[c]-v[a])
    else:
        V=(x[c]-x[a])+t*(v[c]-v[a])
        Y=(x[d]-x[a])+t*(v[d]-v[a])
    area=trace._triple(U,V,axis)
    if area==0.:return False,0.
    p=trace._triple(Y,V,axis)/area
    q=trace._triple(U,Y,axis)/area
    if kind==2:
        if min(p,1.-p,-q,1.+q)<-5.e-12:return False,0.
        w[0],w[1],w[2],w[3]=p-1.,-p,1.+q,-q
    else:
        if min(p,q,1.-p-q)<-5.e-12:return False,0.
        s=1.-2.*kind
        w[0],w[1],w[2],w[3]=(1.-p-q)*s,p*s,q*s,-s
    normal=np.cross(U,V)
    norm=np.sqrt(trace.jit._dot(normal,normal))
    n[:]=normal/(norm if area>0. else -norm)
    return True,trace.jit._dot(Y,n)*(-1. if kind==0 else 1.)


@njit(cache=not __package__,nogil=True)
def _sweep(x,v,dt,items,axes,opposed,prior,P,G,D,B,R,vol,earned,history,counts):
    """Pressure sweep on one contact chart.

    The same graph may have multiple triangles meeting at one vertex.
    An already touching pair retains its material orientation. New
    crossings use their incoming side of the feature plane. Among
    simultaneous admissible supports process the most closing one and
    recompute the shared velocities before choosing a further load.
    """
    records=np.empty((64,53))
    total=0
    t=err=0.
    initial=x.copy()
    dx=np.zeros_like(x)
    impulse=np.zeros_like(x)
    # At a fixed instant the pressure problem is a projected velocity
    # solve. Cache the active set (contact arms, admissible normals and
    # closure rates) until a leg receives an impulse. Disjoint supports
    # retain their solution. A new flight invalidates all geometry.
    delay_of=np.full(len(items),2.*dt)
    speed=np.empty(len(items))
    normals=np.empty((len(items),3))
    arms=np.empty((len(items),4))
    dirty=np.ones(len(x),np.bool_)
    endw=np.empty(4)
    endn=np.empty(3)
    used=np.zeros(len(items),np.int64)
    last=np.full(len(items),-1.)
    while len(items):
        k=-1
        delay=2.*dt
        strongest=0.
        remain=dt-t
        for j in range(len(items)):
            row=items[j]
            if not (dirty[row[0]] or dirty[row[1]] or dirty[row[2]] or dirty[row[3]]):
                continue
            delay_of[j]=2.*dt
            w=arms[j]
            n=normals[j]
            axis=axes[j]
            if opposed[j]:
                # Use the geometric projection only at a persistent
                # support. Isolated roots retain the cubic sweep.
                hit,gap=_project(x,v,0.,row,axis,w,n)
                if hit and abs(gap)<=2.e-14:
                    f=0.
                    legal,h=_project(x,v,remain,row,axis,endw,endn)
                    if prior[j] and not legal:continue
                    if legal and h<gap:
                        n[:]=endn
                    elif not legal:
                        # A curved sliding support may leave the triangle
                        # before the end of the drift. Check the interior
                        # minimum of its pressure polynomial as well.
                        u=trace._when(x,v,remain,row,axis.copy(),endw,endn,True,last[j]==t)
                        if u<=1. and trace.jit._dot(endn,axis)>=0.:
                            f=u
                            w[:]=endw
                            n[:]=endn
                else:
                    f=trace._when(x,v,remain,row,axis.copy(),w,n,True)
                    # Adjacent features can intersect the extension of
                    # a previous support from its *back* while releasing.
                    # Such a root would draw the bodies back together.
                    if f>1. or trace.jit._dot(n,axis)<0.:continue
            else:
                f=trace._when(x,v,remain,row,history[j],w,n,True,last[j]==t)
                if f>1.:continue
            approaching=0.
            for l in range(4):
                approaching-=w[l]*trace.jit._dot(v[row[l]],n)
            if approaching<=2.e-13:continue
            delay_of[j]=f*remain
            speed[j]=approaching
        for j in range(len(items)):
            when=delay_of[j]
            if when>remain:continue
            if when<delay or (when==delay and speed[j]>strongest):
                delay=when
                k=j
                strongest=speed[j]
        if k<0:break
        weights=arms[k]
        normal=normals[k]
        dirty[:]=delay>0.
        # A single pair of adjacent features can require many successive
        # compressive impulses, even at several distinct physical times.
        # Convergence is the absence of a closing row over the remaining
        # interval (k < 0 above), not a ratio of impulses to candidate rows.
        # Check for loss of representable progress only at a repeated
        # instant, after the normal and the pressing flag have settled.
        repeat=delay==0. and last[k]==t
        if repeat:
            for b in range(3):
                if normal[b]!=history[k,b]:repeat=False
        if delay>0.:
            dx+=delay*v
            x[:]=initial+dx
            t+=delay
        if used[k]==0:counts[0]+=1
        elif last[k]==t:counts[2]+=1
        else:counts[3]+=1
        last[k]=t
        used[k]+=1
        ids=items[k,:4].copy()
        J,vel,error,work,add=trace.plastic.impulse(P[ids],G[ids],D[ids],B[ids],
                                                 R[ids],vol[ids],weights,normal)
        err=max(err,abs(error))
        if len(records)==total:
            more=np.empty((2*total,53))
            more[:total]=records
            records=more
        rec=records[total]
        rec[:4]=ids
        rec[4:8]=weights
        rec[8:11]=normal
        rec[11],rec[12]=J,t
        rec[13:25]=x[ids].reshape(12)
        rec[25:37]=v[ids].reshape(12)
        rec[37:49]=vel.reshape(12)
        rec[49:53]=work
        history[k]=normal
        changed=False
        for a in range(4):
            i=ids[a]
            dirty[i]=True
            for b in range(3):
                value=J*weights[a]*normal[b]
                old=P[i,b]
                P[i,b]+=value/vol[i]
                if old!=P[i,b] or v[i,b]!=vel[a,b]:changed=True
                impulse[i,b]+=value
                v[i,b]=vel[a,b]
            old=R[i]
            R[i]+=add[a]
            if old!=R[i]:changed=True
            earned[i]+=add[a]
        if repeat and not changed:
            raise ArithmeticError('contact impulse cannot change the representable material state')
        total+=1
    dx+=(dt-t)*v
    return dx,impulse,records[:total],err


def _use_device():
    return (os.getenv('PORTAL_NR_V17_BACKEND')!='reference' and
            os.getenv('PORTAL_NR_V17_CONTACT')!='cpu')


def _phase(m,dt,X,P,heat,G,Q,V,surface,ids,tri,edges,sgn,previous,mass=None,
           links=None,volume_end=None):
    labels=m.xyz.reshape(-1,3)[ids,:2]
    side=np.sign(labels[:,0])
    labels=(abs(labels)==np.max(abs(labels),axis=0))*np.sign(labels)
    images=_views(m,surface,X)
    endpoint=None
    vol=np.ascontiguousarray(np.broadcast_to(m.vol,m.xyz.shape[:-1]).reshape(-1)[ids])
    w=np.broadcast_to(m.w,m.xyz.shape[:-1]).reshape(-1)[ids]
    coeff=np.broadcast_to(m.coeff,m.xyz.shape).reshape(-1,3)[ids]
    if mass is None:mass=mat.mass_terms(G,Q,w,coeff,sgn,heat=heat)
    dx=dt*V
    dp=np.zeros_like(V)
    gain=np.zeros(len(X))
    counts=np.zeros(4,np.int64)
    error=0.
    seen=set()
    changed=np.zeros(len(X),bool)
    neighborhoods={}
    data=[]
    following={}
    blocks=[]
    for name,y,J,use,faces,lines in _active(images,tri,edges,np.sign(X[:,0]),_native(m)):
        native=name.startswith('collar')
        cross='collar0' in images and not native
        # Transform the metric and Legendre coefficients only at the
        # nodes of surviving candidates, not over the entire volume.
        gamma,gi,shift,a2,_=mat._metric(G[use])
        basis=J[use]
        cone=abs(mat._mv(basis,shift))+np.sqrt(a2[:,None]*np.einsum('nij,nij->ni',basis@gi,basis))
        branch=np.sign(X[:,0]) if cross else side
        args=(y,faces,lines,use,branch,2.*dt*float(cone.max())+1.e-14,links,cross)
        pairs=None
        if len(lines)>=12000 and _use_device():
            if __package__:from .impact_stationary_contact_gpu import items
            else:from impact_stationary_contact_gpu import items
            pairs=items(*args)
        if pairs is None:pairs=_items(*args)
        mask=neighborhoods[name]=np.zeros(len(use),bool)
        mask[pairs[:,:4]]=True
        if not len(pairs):continue
        if seen:
            pairs=pairs[[tuple(k) not in seen for k in pairs.tolist()]]
            if not len(pairs):continue
        seen.update(tuple(k) for k in pairs.tolist())
        rows,local=np.unique(pairs[:,:4],return_inverse=True)
        q=pairs.copy()
        q[:,:4]=local.reshape(-1,4)
        A=J[rows]
        # A free trajectory is a straight line in collar coordinates.
        # Use its exact chord in the contact chart. The rank-one secant
        # term corrects only the drift direction. Keeping the same basis
        # for G, D and P makes the Legendre map covariant throughout.
        if endpoint is None:endpoint=_views(m,surface,X+dt*V)
        finish,K,good=endpoint[name]
        u=dt*V[rows]
        squared=np.sum(u*u,axis=1)
        live=good[rows]&(squared>0.)&(not native)
        A[live]=.5*(A[live]+K[rows[live]])
        defect=finish[rows]-y[rows]-mat._mv(A,u)
        # Retain the analytic derivative when the chord correction
        # is smaller than the coordinate subtraction roundoff.
        eps=8.*np.finfo(float).eps
        live&=np.max(abs(defect),axis=1)>eps
        A[live]+=mat._outer(defect[live],u[live]/squared[live,None])
        B=np.linalg.inv(A)
        Bt=B.swapaxes(-1,-2)
        L=np.zeros((len(rows),4,4))
        L[:,0,0]=1.
        L[:,1:,1:]=B
        metric=L.swapaxes(-2,-1)@G[rows]@L
        p=sgn*mat._mv(Bt,P[rows])
        D=sgn*(Bt@mass.D[rows]@B)
        b=sgn*mat._mv(Bt,mass.b[rows])
        r=sgn*mass.r[rows]
        v=mat._mv(A,V[rows])
        earned=np.zeros(len(rows))
        z=y[rows]
        moving=v.copy()
        keep,I,events,err=_corners(q,z,moving,p,metric,D,b,r,vol[rows],earned,B,
                                   Q[rows],labels[rows,0],counts)
        axes=_axes(labels[rows],Q[rows],B,q)
        hist=_history(pairs,axes,previous.get(name))
        sig=branch[pairs[:,:4]]
        opposed=(sig.min(1)<0)&(sig.max(1)>0)&(not native)
        blocks.append(SimpleNamespace(name=name,rows=rows,q=q,pairs=pairs,z=z,moving=moving,
                axes=axes,opposed=opposed,keep=keep,p=p,metric=metric,D=D,b=b,r=r,
                earned=earned,hist=hist,A=A,B=B,v=v,native=native,events=events,I=I,err=err))
    link=None
    sweep=_sweep
    if getattr(m,'joint',False):
        if __package__:from .impact_stationary_joint import sweep
        else:from impact_stationary_joint import sweep
        if len(blocks)>1:
            allrows=np.concatenate([a.rows for a in blocks])
            if np.bincount(allrows).max()>1:
                if __package__:from .impact_stationary_link import solve
                else:from impact_stationary_link import solve
                link=solve(blocks,X,V,dt,P,G,mass,vol,sgn,surface,counts)
                gain=link.gain
                dp=sgn*link.net/vol[:,None]
                shared=link.changed&link.shared
                dx[shared]=link.goal[shared]-X[shared]
    for a in blocks:
        name,rows,pairs,q,z=a.name,a.rows,a.pairs,a.q,a.z
        A,B,v,native,hist=a.A,a.B,a.v,a.native,a.hist
        err,I,earned,events=a.err,a.I,a.earned,a.events
        if link is None:
            delta,I2,records,other=sweep(z.copy(),a.moving,dt,q,a.axes,a.opposed,~a.keep,
                a.p,a.metric,a.D,a.b,a.r,vol[rows],earned,hist,counts)
            I+=I2
            events=np.concatenate((events,records))
            err=max(err,other)
        else:
            q[:,:4]-=a.start
            delta=a.delta
        # A support classified as persistent on the next slice must
        # still know the side from which it arrived.
        following[name]=trace._carry(pairs,hist,q,z+delta,
                        distance=2.e-14 if getattr(m,'joint',False) else 2.e-17)
        if not len(events):continue
        error=max(error,err)
        leg=events[:,:4].astype(np.int64)
        take=np.unique(leg[events[:,4:8]!=0.])
        point=rows[take]
        if link is None and changed[point].any():
            raise ArithmeticError('a coupled contact needs one common chart')
        changed[point]=True
        if link is not None:
            take=take[~link.shared[point]]
            point=rows[take]
        dx[point]+=mat._mv(B[take],delta[take]-dt*v[take])
        if not native and len(point):
            end=surface.inverse(name,X[point]+dx[point],z[take]+delta[take])
            dx[point]=end-X[point]
        if link is None:
            dp[point]=sgn*mat._mv(A[take].swapaxes(-1,-2),I[take])/vol[point,None]
            gain[point]=earned[take]
        frames=B[leg] if link is None else a.frames
        At=(A[leg] if link is None else a.forward).swapaxes(-1,-2)
        ev=events[:,:25].copy()
        ev[:,:4]=ids[rows[leg]]
        front=ev[:,13:].reshape(-1,4,3)
        ring=X[rows[leg]]+mat._mv(frames,front-z[leg])
        if link is not None:
            shared=link.shared[rows[leg]]
            ring[shared]=a.locations[shared]
        raw=sgn*ev[:,4:8,None]*(ev[:,8:11]*ev[:,11,None])[:,None,:]
        raised=mat._mv(mat._inverse(G[rows,1:,1:],True)[0][leg],mat._mv(At,raw))
        data.append((name,ev,events,ring,raw,raised,frames,side[rows[leg]]))
    # A first intersection of two disjoint primitives includes a
    # vertex-face or edge-edge event. Both incident primitives therefore
    # touch the swept candidate set. Include *all* neighboring elements,
    # even when their candidate never received an impulse. Newly valid
    # sheets require a full check. crossing_depth() always audits all.
    if endpoint is None:
        endpoint=_views(m,surface,X+dx)
    elif changed.any():
        partial=_views(m,surface,X[changed]+dx[changed])
        for name,fields in endpoint.items():
            for field,updated in zip(fields,partial[name]):
                if field.flags.writeable:field[changed]=updated
    endside=np.sign(X[:,0]+dx[:,0])
    for name in tuple(neighborhoods):
        mask=neighborhoods[name]
        mask|=(endpoint[name][2]&~images[name][2])
        if name=='outer':mask|=(endside!=np.sign(X[:,0]))
    if links is not None and changed.any():
        volume_end.reshape(-1,3)[ids]=X+dx
        links=_certified(m,volume_end)
    audit={}
    gap=-_depth(endpoint,tri,edges,endside,None if 'collar0' in endpoint else neighborhoods,
                links,_native(m),audit=audit,nz=m.xyz.shape[2])
    def pack(k,*tail):
        if not data:return np.empty((0,)+tail)
        return np.concatenate([row[k] for row in data])
    events=pack(1,25)
    rec=pack(2,53)
    momentum=pack(4,4,3)
    signs=pack(7,4)
    same=(signs.min(1)>=0.)|(signs.max(1)<=0.)
    impulse=(momentum[...,2]*(signs<0)).sum(1)
    impulse[same]=0.
    report=dict(events=events,chart=[q[0] for q in data for _ in q[1]],
        event_in=rec[:,25:37].reshape(-1,4,3),event_out=rec[:,37:49].reshape(-1,4,3),
        event_work=sgn*rec[:,49:]/m.pair.h**2,event_ring=pack(3,4,3),
        event_momentum=momentum,event_forces=pack(5,4,3),inverse=pack(6,4,3,3),
        impulse=float(impulse.sum()/m.pair.h**2),same_side=same,
        contact_counts=counts,heat_gain=gain,gap=gap,error=error,nodes=ids,**audit)
    return dx,dp,gain,report,following


@lru_cache(maxsize=1)
def _phase_worker():
    return ThreadPoolExecutor(max_workers=1,thread_name_prefix='contact')


def drift(m,dt,state,g,Q,velocity,surface,*,memory=None,mass=None):
    """Ballistic drift in the fixed spatial atlas with volumetric endpoints.

    X is absolute, with the third coordinate unwrapped. P and heat are
    per reference volume. The two phases can pass through each other.
    """
    if not 0.<dt<np.inf:raise ValueError('invalid contact interval')
    if memory is None:memory=({}, {})
    X,P,heat=state
    n,_,nz=m.xyz.shape[:3]
    ids,tri,edges=_mesh(n,nz)
    g=np.broadcast_to(g,X.shape[:-1]+(4,4))
    Q=np.broadcast_to(Q,X.shape+(3,))
    x=np.ascontiguousarray(X+dt*velocity)
    p=P.copy(order='C')
    e=heat.copy(order='C')
    def one(j,sgn):
        def take(a):return a[j].reshape((-1,)+a.shape[4:])[ids]
        u=take(X)
        dx,dp,dH,row,mem=_phase(m,dt,u,take(P),take(heat),take(g),take(Q),take(velocity),
                                  surface,ids,tri,edges,sgn,memory[j],
                                  None if mass is None else mat.Mass(*(take(a) for a in mass)),
                                  _certified(m,X[j],velocity[j],dt),x[j])
        x[j].reshape(-1,3)[ids]=u+dx
        p[j].reshape(-1,3)[ids]+=dp
        e[j].reshape(-1)[ids]+=dH
        return row,mem
    # The two phases pass through one another and use a frozen common
    # metric. Their outputs, trial volumes and contact histories are
    # disjoint. Within each phase keep the same chart and impact order.
    if len(ids)>=4096 and os.getenv('PORTAL_NR_V17_BACKEND')!='reference':
        other=_phase_worker().submit(one,1,-1.)
        try:
            left=one(0,1.)
        except BaseException:
            # Join the worker before releasing the snapshot. If both
            # phases fail, preserve the serial solver's first error.
            other.exception()
            raise
        right=other.result()
    else:
        left=one(0,1.)
        right=one(1,-1.)
    return (x,p,e),[left[0],right[0]],[left[1],right[1]]


def packets(check):
    """Event time, numerical collar point and integrated spatial virial.

    Each row belongs to one leg. The receiver performs symmetrization
    and division by h² and by its grid-cell volume.
    """
    ev=check['events']
    front=ev[:,13:].reshape(-1,4,3)
    contact=.5*np.einsum('ij,ijk->ik',abs(ev[:,4:8]),front)
    arm=mat._mv(check['inverse'],front-contact[:,None,:])
    virial=mat._outer(check['event_forces'],arm)
    return np.repeat(ev[:,12],4),check['event_ring'].reshape(-1,3),virial.reshape(-1,3,3)
