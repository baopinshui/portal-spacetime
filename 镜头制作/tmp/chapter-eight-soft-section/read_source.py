"""Read the saved FEM experiment. No integration, state writes, or external cache changes."""
import h5py, json, numpy as np, time,tempfile
from pathlib import Path
p=Path(__file__).resolve().parent
src=Path((p.parents[1]/'offline-weyl/latest.txt').read_text('utf-8-sig').strip())/'soft'
if not (p/'scratch.txt').exists() or not Path((p/'scratch.txt').read_text('utf8')).is_dir():
    (p/'scratch.txt').write_text(tempfile.mkdtemp(prefix='way-08-'),'utf8')
folder=Path((p/'scratch.txt').read_text('utf8'))
t0=time.monotonic()
with h5py.File(src/'simulation.h5','r') as f:
    cfg=json.loads(f.attrs['config_json'])
    print(src, cfg['material'],cfg['n'],cfg['end_time'],flush=True)
    assert cfg['material']=='soft' and cfg['n']==48 and f.attrs['frame']==300 and cfg['fps']==60
    (p/'original.json').write_text(json.dumps(cfg,indent=2),'utf8')
    grid=np.indices((49,)*3).reshape(3,-1).T
    nodes=np.where(((grid==0)|(grid==48)).any(axis=1)|(grid[:,0]==24))[0]
    ref=f['reference'][:]
    assert np.allclose(ref,.88*(grid/48-.5))
    idx=np.full(len(grid),-1,'i4')
    idx[nodes]=np.arange(len(nodes))
    np.savez(folder/'saved_mesh.npz',ref=ref[nodes],indices=idx.reshape(49,49,49),nodes=nodes)
    cells=f['tetrahedra'][:]
    sel=idx[cells].ravel()
    mask=sel>=0
    valid=sel[mask]
    tetid=np.flatnonzero(mask)//4
    weights=1./np.bincount(valid)
    # Verify the triangulation of every visible material face against the HDF5.
    from motion import topology
    topo=topology()
    vertex=np.fromfile(p/'verts.bin','<f4').reshape(-1,3)[:,0].astype('i4')
    mesh=nodes[vertex[np.fromfile(p/'indices.bin','<u2')]].reshape(-1,3)
    def keys(a):
        x,y,z=np.sort(a,axis=1).T.astype('i8')
        return (x*len(grid)+y)*len(grid)+z
    sheet=np.sort(keys(mesh))
    near=cells[(idx[cells]>=0).sum(1)>=3]
    surface=np.unique(np.concatenate([keys(np.delete(near,i,axis=1)) for i in range(4)]))
    assert len(np.intersect1d(sheet,surface))==len(sheet)
    print('verified',len(sheet),'actual tetrahedron faces',flush=True)
    tr=f['trajectory']
    g=tr['g'][:]
    assert np.allclose(g[:,5],np.arange(301)/60)
    stats=[]
    with (folder/'saved.bin').open('wb') as stream:
        for k in range(301):
            q=tr['q'][k][nodes,:3]
            stress=tr['fields'][k][:,1]
            # Equal reference-volume L2 lumping of P0 scalar stresses onto P1 vertices.
            vm=np.bincount(valid,weights=stress[tetid])*weights
            assert np.isfinite(q).all() and np.isfinite(vm).all() and vm.min()>=0
            assert np.max(np.abs(q[ref[nodes,0]==0,0]))<2.e-9
            stream.write(np.column_stack((q,vm)).astype('<f4').tobytes())
            stats.append([k,float(stress.max()),float(vm.max()),float(vm[ref[nodes,0]==0].max())])
            if not k%30:print(round(time.monotonic()-t0,1),stats[-1],flush=True)
    np.save(p/'saved.npy',g)
    (p/'source.json').write_text(json.dumps(dict(path=str(src/'simulation.h5'),stats=stats),indent=1,ensure_ascii=False),'utf8')
    print('Saved',len(g),'samples',time.monotonic()-t0)
