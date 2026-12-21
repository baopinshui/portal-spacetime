"""Extract the production boundary elements in their original sharp-interface chart."""
from pathlib import Path
import os,json,sys,itertools
os.environ['OPENBLAS_NUM_THREADS']='2'
import h5py,numpy as np
w=Path(__file__).resolve().parent
root=Path('E:/传送门计算结果/零厚翻转正式分辨率-20261128')
def faces(n):
    grid=np.indices((n+1,n+1))
    return np.stack([np.stack([np.full_like(grid[0],end) if j==fixed else grid[(j-fixed-1)%3] for j in range(3)],axis=-1) for fixed in range(3) for end in (0,n)])
def extract_soft():
    n=48; g=faces(n); idx=np.ravel_multi_index(np.moveaxis(g,-1,0),(n+1,)*3)
    with h5py.File(root/'soft_center/simulation.h5') as h:
        assert h.attrs['complete']
        ref=h['reference'][:];tet=h['tetrahedra'][:];coords=np.rint((ref/.88+.5)*n).astype(int)
        owners=np.full((6,n,n,2),-1,'i4');diagonal=np.zeros((6,n,n),'u1')
        for f in range(6):
            ax=f//2;axis1=(ax+1)%3;axis2=(ax+2)%3
            on=coords[tet,ax]==n*(f%2);rows=np.flatnonzero(on.sum(1)==3)
            tri=tet[rows][on[rows]].reshape(-1,3);uv=coords[tri][:,:,[axis1,axis2]]
            low=uv.min(1);corner=(uv-low[:,None])@np.array([2,1]);absent=6-corner.sum(1)
            # Diagonal 00--11 has missing 01 or 10. Otherwise it is 01--10.
            diag=np.isin(absent,[0,3]);which=np.isin(absent,[0,1]).astype(int)
            owners[f,low[:,0],low[:,1],which]=rows
            diagonal[f,low[:,0],low[:,1]]=diag
        assert (owners>=0).all()
        t=h['t'][:];selected=np.flatnonzero((t>=-1.6)&(t<=6.25));out=w/'soft_data';out.mkdir(exist_ok=True)
        np.save(out/'times.npy',t[selected]);np.save(out/'diagonal.npy',diagonal);np.save(out/'rest.npy',ref[idx])
        allout=None
        for j,i in enumerate(selected):
            q=h['q_v'][i,:,:3]
            if allout is None and q[:,2].max()<=0:allout=float(t[i])
            raw=h['stress_Pa'][i][owners.ravel()]
            tensor=raw[:,[[0,3,4],[3,1,5],[4,5,2]]];vals=np.linalg.eigvalsh(tensor)
            stress=np.maximum(abs(vals[:,0]),abs(vals[:,-1])).reshape(owners.shape)
            np.savez(out/f'{j:04}.npz',q=q[idx].astype('f4'),stress=stress.astype('f4'))
            if j%90==0:print('soft',j,t[i],flush=True)
        print('soft all out',allout,flush=True)
def extract_hard():
    n=32;g=faces(n);rest=.88*(g/n-.5);xz=rest[...,::2];X=xz.reshape(-1,2)
    scale=np.sqrt(2*np.arange(17)+1)
    # Reuse the sampled tensor-product grid; modal displacement is evaluated at every surface node.
    V=np.polynomial.legendre.legvander(np.linspace(-1,1,33),16)*scale
    B=(V[:,None,:,None]*V[None,:,None,:]).reshape(33*33,289)
    with h5py.File(root/'hard_center/simulation.h5') as h:
        assert h.attrs['complete'];t=h['t'][:];sel=np.flatnonzero((t>=-1.6)&(t<=6.25));out=w/'hard_data';out.mkdir(exist_ok=True)
        np.save(out/'times.npy',t[sel]);np.save(out/'rest.npy',rest)
        hs=np.array(h['rigid_state'])[sel];U=h['eigenvectors'][:]; coeff=h['elastic_state'][sel[0]:sel[-1]+1,:,0]@U.T
        xs=g[...,2]*33+g[...,0];p0=np.column_stack((X[:,0],X[:,1]))
        hsig=h['stress_Pa_xx_zz_xz'];allout=None
        for j,i in enumerate(sel):
            c,s=np.cos(hs[j,4]),np.sin(hs[j,4]);rot=np.array([[c,-s],[-s,-c]])
            disp=B@coeff[j].reshape(2,289).T
            pair=(p0+disp[xs.ravel()])@rot.T+hs[j,:2];q=rest.copy();q[...,::2]=pair.reshape(xz.shape)
            st=hsig[i];sigma=abs((st[:,0]+st[:,1])/2)+np.hypot((st[:,0]-st[:,1])/2,st[:,2])
            if allout is None and q[...,2].max()<=0:allout=float(t[i])
            np.savez(out/f'{j:04}.npz',q=q.astype('f4'),stress=sigma[xs].astype('f4'))
        print('hard all out',allout,flush=True)
if __name__=='__main__':{'hard':extract_hard,'soft':extract_soft}[sys.argv[1]]()
