"""Extrude the saved central sheet using its exact Y-translation symmetry.
No dust trajectories are re-solved. Saved times and analytic outgoing coasts
are used; derivatives come from the original 129x129 label lattice.
"""
from export_extended import *

def export(c,name,case):
    n=32;grid,ids,material,tris,patches=ex.grid(n)
    take=np.flatnonzero(np.all(grid%2==0,axis=1));ids=np.r_[ids,take[~np.isin(take,ids)]]
    material=grid[ids]*.88/n-.44;lookup=np.full(len(grid),-1);lookup[ids]=np.arange(len(ids));volume=lookup[take]
    src=ROOT/f'offline-dust/results/{case}/simulation.h5'
    with h5py.File(src,'r') as f:
        cfg=json.loads(f.attrs['config_json']);ts=f['trajectory/tau'][:];coast=f['coast/state'][:];epoch=float(f['coast'].attrs['tau']);source_n=cfg['n'];side=source_n+1;scale=source_n//n
        sheetids=grid[ids,0]*scale+side*grid[ids,2]*scale
        t=np.arange(-180,1441)/30;movie=np.empty((len(t),len(ids),4),np.float32)
        for i,tau in enumerate(t):
            if tau<=ts[-1]+1e-10:
                k=int(np.argmin(abs(ts-tau)));assert abs(ts[k]-tau)<1e-9;st=f['trajectory/state'][k]
            else:
                st=coast.copy();st[:,:2]+=(tau-epoch)*st[:,2:4]/np.sqrt(1+np.sum(st[:,2:4]**2,axis=1)/c**2)[:,None]
            q=st[:,:2].reshape(side,side,2);dz,dx=np.gradient(q,.88/source_n,axis=(0,1),edge_order=2)
            F=np.zeros((len(ids),3,3));F[:,1,1]=1;F[:,[0,2],0]=dx.reshape(-1,2)[sheetids];F[:,[0,2],2]=dz.reshape(-1,2)[sheetids]
            p=np.zeros((len(ids),3));p[:,[0,2]]=st[sheetids,2:4];fp=np.einsum('nji,nj->ni',F,p)/c
            C=F.swapaxes(1,2)@F+fp[:,:,None]*fp[:,None,:]
            strain=np.max(abs(np.sqrt(np.maximum(0,np.linalg.eigvalsh(C)))-1),axis=1)
            movie[i,:,0]=st[sheetids,0];movie[i,:,1]=material[:,1];movie[i,:,2]=st[sheetids,1];movie[i,:,3]=strain
        assert movie[0,:,3].max()<2e-8,float(movie[0,:,3].max())
        inside=np.abs(movie[:,:,2])<ex.L
        radius=np.hypot(movie[:,:,0],movie[:,:,1]);assert radius[inside].max()<2
        meta=dict(source=str(src.relative_to(ROOT)),sourceConfig=cfg,c=c,geometry=geometry(),kind='尘埃立方体 · 翻转 · 薄片恢复',matter='dust',surfaceN=n,offset=0,stressUnit='',stressDefinition='none: noninteracting particles',strainDefinition='max abs principal rest-frame engineering strain of particle-label map; gradients on original 129x129 sheet; Y restored by translation symmetry',displayHz=30,volumeRestoration='q(X,Y,Z,t)=(sheet_x(X,Z,t),Y,sheet_s(X,Z,t)); p_y=0; metric independent of Y inside validated face domain',initialStrainMax=float(movie[0,:,3].max()),maxThroatRadius=float(radius[inside].max()))
        pack(name,movie,np.zeros(movie.shape[:2],np.float32),t,material,tris,patches,meta,volume,16)

if __name__=='__main__':
    for c,name,case in [(1,'dust_rel_flip','relativistic_center'),(299792458,'dust_si_flip','si_center')]:
        if not (OUT/(name+'.metadata.json')).exists():export(c,name,case)
