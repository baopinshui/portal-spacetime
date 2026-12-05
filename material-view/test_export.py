"""CPU verification of topology, atlas seams, BVH and a complete tiny export."""
import importlib.util, json, gzip, struct, sys
from pathlib import Path
import numpy as np
import h5py
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('material_export',HERE/'export.py');ex=importlib.util.module_from_spec(spec);spec.loader.exec_module(ex)
sys.path.insert(0,str(HERE.parent/'offline-rim'))
from model import mesh

def run():
    # Shared face disappears inside a cohesive body, then becomes a crack.
    tets=np.array([[0,1,2,3],[0,2,1,4]],np.int32);table=ex.adjacency(tets)
    assert len(ex.boundary(table,np.array([True,True]))[0])==6
    one,owners=ex.boundary(table,np.array([True,False]));assert len(one)==4 and np.all(owners==0)
    assert any(set(t)=={0,1,2} for t in one)
    assert len(ex.boundary(table,np.array([False,False]))[0])==0
    g=dict(R=2.,a=.09,h=.18/np.pi);L=np.pi*g['h']/2;rng=np.random.default_rng(402)
    s=rng.uniform(-.3,.3,2000);theta=rng.uniform(-np.pi/2,np.pi/2,2000);phi=rng.uniform(-np.pi,np.pi,2000)
    b=np.where(np.abs(s)<L,g['a']-g['h']*np.cos(s/g['h']),g['a']+np.abs(s)-L)
    w=np.where(np.abs(s)<L,g['h']*np.sin(s/g['h']),np.sign(s)*g['h']);r=g['R']+b*np.cos(theta)
    q=np.stack([r*np.cos(phi),r*np.sin(phi),b*np.sin(theta),w],axis=1)
    ss,tt,pp,dr=ex.intrinsic(q,g)
    error=float(max(np.max(np.abs(ss-s)),np.max(np.abs(tt-theta)),np.max(np.abs(pp-phi))))
    assert error<1e-12,error
    # Same face/rim seam position in both charts, including both W signs.
    for side in [-1,1]:
        for face in [-1,1]:
            for u in [-L,0,L]:
                b=g['a']-g['h']*np.cos(u/g['h']);q=np.array([[g['R'],0,face*b,g['h']*np.sin(u/g['h'])]])
                ss,tt,pp,dr=ex.intrinsic(q,g);assert abs(ss[0]-u)<1e-12 and abs(tt[0]-face*np.pi/2)<1e-12
    # End-to-end tiny H5 containing a real topology change and a final cutoff.
    config=json.loads((HERE.parent/'offline-rim/experiments/slow-wave/config.json').read_text(encoding='utf8'));config['solver']['n']=4
    m=mesh(config,config['materials']['gel']);out=HERE/'validation/synthetic';out.mkdir(parents=True,exist_ok=True)
    source=out/'fixture.h5';q=m['q'];fields=np.zeros((3,len(m['tets']),4),np.float32);fields[:,:,2]=1;fields[1:,0,0]=1
    with h5py.File(source,'w') as f:
        f.attrs.update(config_json=json.dumps(config),material='gel',complete=True,last_frame=2,termination='truncated_numerical')
        for k in ['tets','reference','mass']:f['mesh/'+k]=m[k]
        f['trajectory/time']=[0.,.1,.2];f['trajectory/q']=np.stack([q,q,q]);f['trajectory/fields']=fields
        final=f.create_group('final');final.attrs['time']=.213;final['q']=q;state=np.zeros((len(m['tets']),15));state[0,10]=1;final['state']=state
    report=ex.export(source,out/'display',stride=6)
    assert report['samples']==[0.,.1,.2,.213],report['samples']
    assert report['end']==.213 and report['termination']=='truncated_numerical'
    visits=0
    for packet in report['packets']:
        raw=gzip.decompress((out/'display'/packet['file']).read_bytes());size=struct.unpack('<I',raw[8:12])[0];header=json.loads(raw[12:12+size]);arrays={}
        for k,a in header['arrays'].items():arrays[k]=np.frombuffer(raw,dtype='<i4' if a['dtype']=='int32' else '<f4',offset=12+size+a['offset'],count=a['bytes']//4).reshape(a['shape'])
        tree=arrays['tree'];pos=arrays['position'];seen=[]
        for root in header['roots']:
            if root<0:continue
            node=root;end=int(tree[node,10]);limit=0
            while node<end:
                row=tree[node];count=int(row[9]);limit+=1
                assert limit<=len(tree)
                if count:
                    start=int(row[8]);prisms=pos[start:start+count]
                    assert np.all(prisms>=row[:4]) and np.all(prisms<=row[4:8]);seen.extend(range(start,start+count));node=int(row[10])
                else:node+=1
        assert sorted(seen)==list(range(len(pos)));visits+=len(seen)
    result=dict(boundaryCases=3,atlasRoundTrips=2000,maxCoordinateError=error,packetPrismsVerified=visits,topologyEventTimes=report['samples'],exactTerminalCutoff=True)
    (HERE/'validation/export-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(result)

if __name__=='__main__':run()
