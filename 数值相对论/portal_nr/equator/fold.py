"""Re-fold the planar developments about their actual cross edges."""
import json
import numpy as np
from ring import HERE,L,norm,unit,dot,nextj
from realize import NC,NS,STEPS
from numba import njit


def bend(S,x,amount=1.):
    # Coordinates: outwards, along the waist, vertical.
    m=len(x)//2
    P=np.zeros((*S.shape[:3],3))
    a=S[m].mean(axis=1)
    initial=unit(S[m,:,1]-S[m,:,0])
    def map2(w):
        return np.stack([np.zeros(w.shape[:-1]),dot(w,initial[:,None]),
                         dot(w,initial[:,None,::-1]*np.array([1.,-1.]))],axis=-1)
    P[m]=map2(S[m]-a[:,None])
    for direction in [1,-1]:
        T=np.zeros((S.shape[1],3));T[:,2]=1.
        prev=0
        for k in range(m,len(x)-1 if direction==1 else 0,direction):
            j=k+direction
            now=amount*np.clip(.5*(x[k]+x[j]),-L,L)
            delta=now-prev
            e=unit(S[k,:,1]-S[k,:,0])
            u=unit(P[k,:,1]-P[k,:,0])
            v=np.cross(u,T)
            T=np.cos(delta)*T+np.sin(delta)*v
            w=np.cross(T,u)
            c=np.cross(u,w)
            h=S[j]-S[k,:,:][...,0:1,:]
            P[j]=P[k,:,0:1]+dot(h,e[:,None])[...,None]*u[:,None]+dot(h,e[:,None,::-1]*np.array([1.,-1.]))[...,None]*c[:,None]
            T=unit(np.cross(unit(P[j,:,1]-P[j,:,0]),w))
            prev=now
    return P


def anchor(P):
    # Arrange the independent strips along a common guide, without welding
    # edges or stretching the geometry. The guide is not an intrinsic length.
    m=len(P)//2
    Y=P[m]
    tangent=unit(nextj(Y[None])[0]-Y)
    outward=np.column_stack([tangent[:,1],-tangent[:,0],np.zeros(len(tangent))])
    return .5*(Y+np.roll(Y,-1,axis=0)),outward,tangent


@njit
def defects(P):
    # The two triangles of each quad can be separated from every
    # non-neighboring quad by projection onto at least one axis.
    # For neighbors require a plane through their common edge.
    bad=[]
    for j in range(P.shape[1]):
        p=P[:,j]
        passed=True
        for i in range(1,len(p)-1):
            e=p[i,1]-p[i,0];e/=np.linalg.norm(e)
            v=p[i+1].sum(axis=0)-p[i-1].sum(axis=0)
            v-=e*(v@e)
            for q in range(2):
                if (p[i+1,q]-p[i,0])@v<=0 or (p[i-1,q]-p[i,0])@v>=0:
                    passed=False
        # The following additional test uses the projection onto the chord
        # joining two quad centers, and normals perpendicular to each end edge.
        for i in range(len(p)-3):
            for k in range(i+2,len(p)-1):
                good=False
                for ax in range(3):
                    if max(p[i,0,ax],p[i+1,0,ax],p[i,1,ax],p[i+1,1,ax])<min(p[k,0,ax],p[k+1,0,ax],p[k,1,ax],p[k+1,1,ax]) or min(p[i,0,ax],p[i+1,0,ax],p[i,1,ax],p[i+1,1,ax])>max(p[k,0,ax],p[k+1,0,ax],p[k,1,ax],p[k+1,1,ax]):
                        good=True
                        break
                if good:continue
                for l in (i+1,k):
                    u=p[l,1]-p[l,0];u/=np.linalg.norm(u)
                    v=p[k].sum(axis=0)-p[i+1].sum(axis=0)
                    v-=u*(v@u)
                    if max(p[i,0]@v,p[i,1]@v,p[i+1,0]@v,p[i+1,1]@v)<min(p[k,0]@v,p[k,1]@v,p[k+1,0]@v,p[k+1,1]@v):
                        good=True
                        break
                if not good:
                    # Separating axes from pairs of edge directions.
                    for a in range(4):
                        for b in range(a):
                            for c in range(4):
                                for d in range(c):
                                    r=p[i+a//2,a%2]-p[i+b//2,b%2]
                                    s=p[k+c//2,c%2]-p[k+d//2,d%2]
                                    v=np.cross(r,s)
                                    if max(p[i,0]@v,p[i,1]@v,p[i+1,0]@v,p[i+1,1]@v)<min(p[k,0]@v,p[k,1]@v,p[k+1,0]@v,p[k+1,1]@v)-1e-20 or min(p[i,0]@v,p[i,1]@v,p[i+1,0]@v,p[i+1,1]@v)>max(p[k,0]@v,p[k,1]@v,p[k+1,0]@v,p[k+1,1]@v)+1e-20:good=True
                if not good:passed=False
        if not passed:bad.append(j)
    return bad


def run(n):
    f=np.load(HERE/f'meridian_{n}.npz')
    S,x,P=f['S'],f['x'],f['P']
    # Open both lips slightly at the curved ends so highly sheared strips
    # cannot double back through one another. The same hinges are used for
    # every perturbed snapshot, smoothly joined to the straight banks.
    j=np.arange(NC+NS)+.5
    relief=np.where(j<NC,.20,.10*(1+np.cos(np.pi*np.minimum(1.,np.minimum(j-NC,NC+NS-j)/40))))
    angles=1-np.tile(relief,2) if n else np.ones(2*(NC+NS))
    local=bend(S,x,angles[:,None])
    bad=defects(np.ascontiguousarray(local))
    assert not bad,bad
    def checks(Y):
        a,b=Y[:,:,0],Y[:,:,1]
        return max(float(abs(g/h-1.).max()) for g,h in [
            (norm(np.diff(a,axis=0)),f['xx']),(norm(np.diff(b,axis=0)),nextj(f['xx'])),
            (norm(b-a),f['perimeter']),(norm(a[1:]-b[:-1]),f['diag'])])
    origin,normal,tangent=anchor(P)
    Q=origin[None,:,None]+local[...,0:1]*normal[None,:,None]+local[...,1:2]*tangent[None,:,None]+local[...,2:3]*np.array([0.,0.,1.])
    err=checks(Q)
    assert err<1e-10
    gap=norm(Q[:,:,1]-nextj(Q[:,:,0]))
    a,b=local[:,:,0],local[:,:,1]
    normal1=unit(np.cross(a[1:]-a[:-1],b[:-1]-a[:-1]))
    normal2=unit(np.cross(b[1:]-b[:-1],b[1:]-a[1:]))
    assert dot(normal1,normal2).min()>.99999
    print(n,err,gap.max(),len(bad),bad[:8],flush=True)
    summary=json.loads(str(f['summary']))
    summary.update(fold_err=err,max_gap=float(gap.max()))
    np.savez(HERE/f'strips_{n}.npz',local=local,Q=Q,summary=json.dumps(summary))

if __name__=='__main__':
    import sys
    for n in list(map(int,sys.argv[1:])) or STEPS:run(n)
