"""Independent CPU measurements on local patches from diagnose_worldline.py."""
import argparse
import json
from pathlib import Path
import numpy as np
import geometry


def linear(x,r):
    k=int(np.searchsorted(x,r))
    assert 0<k<len(x)
    t=(r-x[k-1])/(x[k]-x[k-1])
    w=np.zeros_like(x)
    w[k-1:k+1]=(1-t,t)
    return w


def integrated(x,a,b):
    if a==b:return linear(x,a)
    lo,hi=sorted((a,b))
    knots=np.r_[lo,x[(lo<x)&(x<hi)],hi]
    return sum((r-l)*linear(x,(l+r)/2)/(hi-lo) for l,r in zip(knots,knots[1:]))


def hermite(x,r):
    i=int(np.searchsorted(x,r))-1
    l,h,g=np.diff(x[i-1:i+3])
    t=(r-x[i])/h
    a=np.array([-h/(l*(l+h)),(h-l)/(l*h),l/(h*(l+h)),0.])
    b=np.array([0.,-g/(h*(h+g)),(g-h)/(g*h),h/(g*(h+g))])
    s=t*t*(3-2*t)
    w=np.zeros_like(x)
    w[i-1:i+3]=np.array([0.,1-s,s,0.])+h*t*(1-t)*((1-t)*a-t*b)
    return w


def lapse(g):
    gamma=g[...,1:,1:]
    one=g[...,0,1:]
    beta=np.linalg.solve(gamma,one[...,None])[...,0]
    return np.sum(one*beta,axis=-1)-g[...,0,0],beta


def measure(g,V):
    a,b=lapse(g)
    v=np.r_[1.,V]
    s=-v@g@v
    return dict(s=float(s),alpha2=float(a),beta=b.tolist(),g00=float(g[0,0]),
                det_gamma=float(np.linalg.det(g[1:,1:])),V_normal=float(np.sqrt(1-s/a)) if a>0 else None)


def examine(path,detail=False):
    with np.load(path) as f:
        x,y,z,D,M,U,X,Y,xyz=[f[k] for k in ('x','y','z','D','M','U','X','Y','xyz')]
    V=M[3:,1,0]
    # x has two neighbours, y is exactly the lower free face.
    a=.5*(X[0]+M[0,0,0]+xyz[0])
    b=.5*(X[2]+M[0,2,0]+xyz[0])
    c=xyz[1]
    d=.5*(Y[1]+M[1,1,1]+xyz[1])
    wx=integrated(x,a,b)
    wy=integrated(y,c,d)
    wz=hermite(z,xyz[2])
    W=wx[:,None]*wy[None,:]
    cm=geometry.metric(*xyz[:2],D)[0]
    bg=geometry.metric(x[:,None],y[None,:],D)[0].transpose(2,3,0,1)
    def unpack(u):
        ij=np.triu_indices(4)
        g=np.zeros((*u.shape[1:],4,4))
        g[...,ij[0],ij[1]]=g[...,ij[1],ij[0]]=np.moveaxis(u,0,-1)
        return g
    def avg(w,g):
        return np.einsum('ij,ijab->ab',w,g)
    delta=unpack(U@wz)
    g=cm+avg(W,delta)
    ans=dict(patch=path.stem,dual=measure(g,V))
    for name,fun in [('linear',linear),('hermite',hermite)]:
        w=fun(x,xyz[0])[:,None]*fun(y,xyz[1])[None,:]
        ans[name]=measure(cm+avg(w,delta),V)
    # Compare the actual donor grid, and the Schur complement after averaging.
    # Both the z-cubic and the analytic reference correction are kept exactly.
    # For H_j=Gbar(X)+delta_j,
    # alpha(avg H)^2=sum w alpha_j^2-sum w |beta_j-beta(avg H)|^2_gamma_j.
    use=W>0
    js=cm+delta[use]
    w=W[use]
    actual=bg[use]+delta[use]
    a2,beta=lapse(js)
    A,B=lapse(g)
    variance=np.einsum('n,ni,nij,nj->',w,beta-B,js[:,1:,1:],beta-B)
    assert np.isclose(A,w@a2-variance,rtol=1e-11,atol=1e-13)
    raw=bg[use][:,None]+unpack(U[:,use])[:,wz!=0]
    patch=bg[:,:,None]+unpack(U)
    for name,metrics in [('donors',raw),('local',patch),('z_interp',actual)]:
        alpha2,_=lapse(metrics)
        eigen=np.linalg.eigvalsh(metrics[...,1:,1:])
        ans[name]=dict(min_alpha2=float(alpha2.min()),min_spatial_eigen=float(eigen.min()),
                       max_alpha2=float(alpha2.max()))
    ans.update(avg_a2=w@a2,variance=variance,ref_donor_min_alpha2=float(a2.min()))
    # Cross the x edge next to the affected face. No velocity is involved
    # in this check. Grid values and the analytic background at the midpoint
    # are evaluated separately, with z held exactly on the grid.
    i=int(np.searchsorted(x,xyz[0]))-1
    j=int(np.argmin(abs(y-xyz[1])))
    k=int(np.argmin(abs(z-xyz[2])))
    xmid=(x[i]+x[i+1])/2
    bgmid=geometry.metric(xmid,y[j],D)[0]
    col=unpack(U[:,:,j,k])
    ends=bg[i:i+2,j]+col[i:i+2]
    metrics={'left':ends[0],'right':ends[1],'mean':ends.mean(axis=0),
             'linear':bgmid+col[i:i+2].mean(axis=0),
             'hermite':bgmid+np.einsum('i,iab->ab',hermite(x,xmid),col)}
    edge=dict(x=[x[i],x[i+1]],y=y[j],z=z[k])
    for label,g in metrics.items():
        edge[label]=dict(alpha2=lapse(g)[0],min_eig=np.linalg.eigvalsh(g)[0],
                         spatial_min_eig=np.linalg.eigvalsh(g[1:,1:])[0],det=float(np.linalg.det(g)))
    ans['edge']=edge
    if detail:
        ans['xyz']=xyz.tolist()
        ans['V']=V.tolist()
        ans['dual_edges']=[a,b,c,d]
        ans['donor_details']=[
          dict(x=x[i],y=y[j],weight=W[i,j],**measure(t,V))
          for (i,j),t in zip(np.argwhere(use),actual)]
    return ans


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    reports=[]
    for path in sorted(args.root.glob('*.npz')):
        r=examine(path,True)
        reports.append(r)
        print('%-14s s=% .7f a2=% .7f  point:% .7f  cubic:% .7f grid min a2:%.6f  <a2>:% .6f var:%.6f' %
              (path.stem,r['dual']['s'],r['dual']['alpha2'],r['linear']['s'],r['hermite']['s'],
               r['donors']['min_alpha2'],r['avg_a2'],r['variance']))
    if args.report:
        args.report.write_text(json.dumps(reports,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':main()
