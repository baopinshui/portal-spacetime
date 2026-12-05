"""Volume-equivalent display fragments on the solver's static embedded surface."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull


def fragments(tets,active,mass,sample_stride):
    n=len(mass)
    live=tets[active]
    graph=coo_matrix((np.ones(3*len(live),np.uint8),
                      (np.repeat(live[:,0],3),live[:,1:].ravel())),shape=(n,n))
    _,labels=connected_components(graph,directed=False)
    size=np.bincount(labels)
    small=size[labels]<=8
    free=size[labels]==1
    use=small & (~free | (np.arange(n)%sample_stride==0))
    ids=np.flatnonzero(use)
    _,group,counts=np.unique(labels[ids],return_inverse=True,return_counts=True)
    weights=mass[ids]/np.bincount(group,weights=mass[ids])[group]
    return small,ids,group,counts,weights,int(free.sum())


def centers(q,ids,group,weights):
    return np.column_stack([np.bincount(group,weights=weights*q[ids,j]) for j in range(4)])


def project(q,g):
    q=q.copy()
    r=np.hypot(q[...,0],q[...,1]);u=np.maximum(r-g['R'],0);d=np.hypot(u,q[...,2])
    inner=d<g['a'];w=q[...,3].copy()
    q[...,3]=np.copysign(g['h'],w)
    c=np.hypot(d[inner]-g['a'],w[inner])
    dn=g['a']+g['h']*(d[inner]-g['a'])/c
    factor=np.divide(dn,d[inner],out=np.ones_like(dn),where=d[inner]>0)
    radial=np.divide(g['R']+u[inner]*factor,r[inner],out=np.ones_like(dn),where=u[inner]>0)
    q[...,0][inner]*=radial;q[...,1][inner]*=radial;q[...,2][inner]*=factor
    q[...,3][inner]=g['h']*w[inner]/c
    return q


def sphere_template():
    phi=(1+np.sqrt(5))/2
    vertices=np.array([np.roll([0,i,j*phi],axis) for axis in range(3) for i in (-1,1) for j in (-1,1)])
    vertices/=np.linalg.norm(vertices,axis=1)[:,None]
    faces=ConvexHull(vertices).simplices
    edges=np.unique(np.sort(faces[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
    mid=vertices[edges].sum(axis=1);mid/=np.linalg.norm(mid,axis=1)[:,None]
    vertices=np.vstack((vertices,mid))
    return vertices,ConvexHull(vertices).simplices


DIRECTIONS,FACES=sphere_template()


def skin(q,radius,g):
    # Use circumferential, meridional and throat tangents on both sheets.
    r=np.hypot(q[:,0],q[:,1]);u=np.maximum(r-g['R'],0);d=np.hypot(u,q[:,2])
    phi=np.arctan2(q[:,1],q[:,0]);theta=np.arctan2(q[:,2],u)
    radial=np.stack([np.cos(phi),np.sin(phi),np.zeros_like(r)],axis=1)
    z=np.zeros_like(radial);z[:,2]=1
    ed=np.cos(theta)[:,None]*radial+np.sin(theta)[:,None]*z
    et=-np.sin(theta)[:,None]*radial+np.cos(theta)[:,None]*z
    ep=np.stack([-np.sin(phi),np.cos(phi),np.zeros_like(r)],axis=1)
    angle=np.where(d<g['a'],np.arctan2(q[:,3],g['a']-d),np.copysign(np.pi/2,q[:,3]))
    dx,dy,dz=DIRECTIONS.T
    spatial=dx[:,None]*ep[:,None]+dy[:,None]*et[:,None]+dz[:,None]*(np.sin(angle)[:,None]*ed)[:,None]
    dw=dz[None,:]*np.cos(angle)[:,None]
    return project(q[:,None]+radius[:,None,None]*np.concatenate([spatial,dw[...,None]],axis=2),g)


def sphere_records(q0,q1,r,g,t0,t1,mouths,atlas_records):
    # One bounded primitive in a flat exterior. Distance to the aperture
    # disk is 1-Lipschitz, so the whole linearly swept ball stays on this sheet.
    c0=project(q0,g);c1=project(q1,g)
    def disk(q):return np.hypot(np.maximum(np.hypot(q[:,0],q[:,1])-g['R'],0),q[:,2])
    flat=(c0[:,3]*c1[:,3]>0)&(np.maximum(disk(c0),disk(c1))-np.linalg.norm(c1[:,:3]-c0[:,:3],axis=1)>g['a']+r)
    chunks=[]
    for chart in (0,1):
        sel=flat&((c0[:,3]>0)==bool(chart));rr=r[sel]
        if not len(rr):continue
        p=np.empty((len(rr),6,4),'f4')
        for s,(q,time) in enumerate(((c0,t0),(c1,t1))):
            x=q[sel,:3]*np.array([-1 if chart else 1,1,1])+mouths[chart]
            p[:,3*s:3*s+3,:3]=np.stack([x-rr[:,None],x+rr[:,None],x],axis=1)
            p[:,3*s:3*s+3,3]=time
        label=np.zeros_like(p);label[:,0,3]=rr
        fields=np.zeros_like(p);fields[:,:,2]=1
        chunks.append([p,label,np.zeros_like(p),fields,np.full(len(rr),chart,np.int32)])
    ids=np.flatnonzero(~flat)
    for batch in np.array_split(ids,max(1,(len(ids)+127)//128)):
        if not len(batch):continue
        tri=(FACES+len(DIRECTIONS)*np.arange(len(batch))[:,None,None]).reshape(-1,3)
        points=[skin(q[batch],r[batch],g).reshape(-1,4) for q in (c0,c1)]
        f=np.array([[1.,0.,1.,0.]])
        rec=atlas_records(*points,tri,np.zeros((len(points[0]),3)),f,f,np.zeros(len(tri),int),g,t0,t1,mouths)
        rec[3][:,:,2]=1
        chunks.append(rec)
    return chunks
