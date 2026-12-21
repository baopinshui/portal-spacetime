"""All-time temporal extrema and recovery of all 50 fields at the old interior nodes.
The reference is the every-step Hermite extension. Component max norm.
"""
import json
import numpy as np
from numba import njit
from portal_archive import ROOT,Shard,cut,to_traces

@njit(cache=True)
def extrema(tr,dt):
    G,V=0.,0.
    for j in range(tr.shape[0]):
        for k in range(tr.shape[1]-1):
            y=tr[j,k,0]
            c=tr[j,k,1]*dt
            v=tr[j,k+1,1]*dt
            h=tr[j,k+1,0]-y
            b=3*h-2*c-v
            a=c+v-2*h
            G=max(G,abs(y),abs(tr[j,k+1,0]))
            V=max(V,abs(c),abs(v))
            if a:
                u=-b/(3*a)
                if 0<u<1: V=max(V,abs((3*a*u+2*b)*u+c))
                d=b*b-3*a*c
                if d>=0.:
                    q=-b-np.copysign(np.sqrt(d),b)
                    if q:
                        for s in (q/(3*a),c/q):
                            if 0<s<1: G=max(G,abs(((a*s+b)*s+c)*s+y))
            elif b:
                s=-.5*c/b
                if 0<s<1: G=max(G,abs((b*s+c)*s+y))
    return G,V/dt


def check(A,path):
    with Shard(path) as sh:
        ds=sh.meta['spacing']
        tol=sh.meta['tol']
        diff=np.empty_like(A)
        bound=np.zeros(2)
        for p in sh.index:
            sl=cut(p,sh.side)
            block=sh.read(p)-A[sl]
            diff[sl]=block
            bound=np.maximum(bound,extrema(to_traces(block),ds[0]))
        assert np.all(bound<=tol)
    # Original analytic background cancels. Old interior stencil, periodic z.
    space=np.zeros(3)
    for step in diff:
        x=step[:10]
        interior=x[:,1:-1,1:-1]
        space=np.maximum(space,[abs(d).max()/(2*dx) for d,dx in zip((
            x[:,2:,1:-1]-x[:,:-2,1:-1],
            x[:,1:-1,2:]-x[:,1:-1,:-2],
            np.roll(interior,-1,axis=-1)-np.roll(interior,1,axis=-1)),ds[1:])])
    assert np.all(space<=bound[0]/np.array(ds[1:]))
    return dict(max_g_t_at_knots=abs(diff).reshape(len(A),2,-1).max(axis=(0,2)).tolist(),
                max_g_t_continuous=bound.tolist(),max_dx_dy_dz_at_knots=space.tolist(),
                eps_g_t=tol,upper_dx_dy_dz=(tol[0]/np.array(ds[1:])).tolist())

if __name__=='__main__':
    src=np.load(ROOT/'source.npy',mmap_mode='r')
    report={str(i):check(src,ROOT/f'archive_{i}.g4h') for i in (6,7,8)}
    (ROOT/'fields.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['7'])
