"""Read-only intersection audit on refined native bilinear material faces.

Refining the material interpolation (not a coarse triangle chord) tests
whether an apparent overlap persists on the underlying trilinear solid.
Independently test the common mouths using bounding balls and a
line/triangle linear system. Each result gives (count above 1e-10 m,
maximum depth in m) for each approach direction.
"""
import argparse
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_stationary_envelope as env
    from . import impact_stationary_solid as solid
else:
    import impact_stationary_envelope as env
    import impact_stationary_solid as solid


def depths(X,level,angular,dx):
    if level<1:raise ValueError('expected a positive refinement factor')
    n,_,nz,_=X.shape
    ids=env._mesh(n,nz)[0]
    # Interpolate displacement in the unwrapped lift, then add the
    # continuous reference coordinate on the refined periodic grid.
    d=X.reshape(-1,3)[ids].reshape(4*(n-1),nz,3)
    d[:,:,2]-=dx*np.arange(nz)[None,:]
    period=dx*nz
    for axis in (0,1):
        s=np.arange(level)/level
        a=np.take(d,np.arange(d.shape[axis]*level)//level,axis=axis)
        shape=[1,1,1]
        shape[axis]=a.shape[axis]
        d=a+np.tile(s,d.shape[axis]).reshape(shape)*(np.roll(a,-level,axis=axis)-a)
    d[:,:,2]+=dx*np.arange(nz*level)[None,:]/level
    x=d.reshape(-1,3)
    images={}
    for k in (0,1):
        z=(x[:,2]+.5*k*period)%period-.5*period
        y=np.column_stack((angular*z,x[:,1],-x[:,0]))
        images[f'collar{k}']=(y,None,np.ones(len(y),bool))
    # Neither triangulation uses the production corner exclusions.
    peaks=[]
    for rev in (False,True):
        _,tri,edges=env._mesh((n-1)*level+1,nz*level,rev)
        peak=max(env.trace._cross_depth(y,faces,lines,0,0)
                 for _,y,_,_,faces,lines in env._active(images,tri,edges,np.sign(x[:,0])))
        peaks.append(float(peak))
    return peaks


def candidates(y,f,l):
    from scipy.spatial import cKDTree
    # Intersect bounding balls and then solve for three line parameters.
    if not len(f) or not len(l):return 0,0.
    def balls(a):
        x=y[a]
        c=x.mean(axis=1)
        return cKDTree(c),np.linalg.norm(x-c[:,None],axis=-1).max()
    a,r=balls(f);b,t=balls(l)
    pairs=a.sparse_distance_matrix(b,r+t+1.e-11,output_type='coo_matrix')
    A,B,C=y[f[pairs.row]].transpose(1,0,2)
    X,Y=y[l[pairs.col]].transpose(1,0,2)
    M=np.stack((B-A,C-A,X-Y),axis=-1)
    ok=abs(np.linalg.det(M))>0.
    u,v,w=np.linalg.solve(M[ok],(X-A)[ok,:,None])[:,:,0].T
    # Convert dimensionless barycentric slack to the shortest displacement
    # of the edge relative to the triangle. Near-parallel edges amplify
    # raw parameter errors by many orders of magnitude.
    positive=(u>0.)&(v>0.)&(w>0.)&(u+v<1.)&(w<1.)
    if not positive.any():return 0,0.
    A,B,C=np.linalg.inv(M[ok][positive]).transpose(1,0,2)
    def length(x):return np.linalg.norm(x,axis=-1)
    margin=np.minimum.reduce((u[positive]/length(A),v[positive]/length(B),
              (1.-u-v)[positive]/length(A+B),np.minimum(w,1.-w)[positive]/length(C)))
    return int((margin>1.e-10).sum()),float(margin.max(initial=0.))


def common(X,surface):
    ids,tri,edges=env._mesh(X.shape[0],X.shape[2])
    x=X.reshape(-1,3)[ids]
    side=np.sign(x[:,0])
    result={}
    for name,(y,J,use) in surface.images(x).items():
        if name not in ('central','outer'):continue
        use=np.asarray(use,bool)
        def select(table,s):
            return table[np.all(use[table] & (side[table]==s),axis=1)]
        result[name]=[candidates(y,select(tri,s),select(edges,-s)) for s in (-1,1)]
    return result


def audit(path,levels):
    if __package__:from . import impact_stationary_full as model
    else:import impact_stationary_full as model
    path=Path(path)
    meta=json.loads((path/'manifest.json').read_text(encoding='utf8'))
    cfg=json.loads((path.parent/'anchor/manifest.json').read_text(encoding='utf8'))['config']
    if not meta.get('whole') or not cfg.get('corners'):
        raise ValueError('expected a trilinear whole-rim state')
    pair=solid.bg.bridge.Rim().pair
    dx=2.*pair.a/cfg['resolution']
    scale=2.*np.pi*pair.R/(cfg['azimuth']*dx)
    with np.load(path/'fields.npz',allow_pickle=False) as f:points=f['ring_X']
    clock=solid.clock(core=.009,shoulder=.129,inner=.43,outer=1.67,ramp=.32)
    g=model.cs.bg.Collar(model.cs.bg.bridge.Rim(slicing=clock),n=cfg['resolution'],
                         nz=cfg['azimuth'],guard=cfg['guard'],s=0.)
    frame=model.Frame(g,0.)
    frame.axial_ramp=.30
    frame.inertial=cfg['inertial']
    frame.single_bank=cfg['single_bank']
    surface=model.Surface(frame)
    return dict(state=str(path),step=meta['steps'],s=meta['s'],production=meta['all_surface_depth'],
                common=[common(x,surface) for x in points],
                native={str(k):[depths(x,k,scale,dx) for x in points] for k in levels})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('states',type=Path,nargs='+')
    parser.add_argument('--levels',nargs='+',type=int,default=[2,3,4])
    parser.add_argument('--common-only',action='store_true')
    args=parser.parse_args()
    for state in args.states:
        print(json.dumps(audit(state,[] if args.common_only else args.levels),allow_nan=False),flush=True)
