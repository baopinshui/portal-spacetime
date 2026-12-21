from pathlib import Path
import gzip,struct,json,numpy as np
stage=Path(__file__).resolve().parent
doc=json.loads(Path('examples/上下双门_四秒迎面碰撞/四秒_上下双门.json').read_text('utf8'));coords=json.loads((stage/'coords.json').read_text('utf8'))[:957]
asset=Path('examples/上下双门_四秒迎面碰撞')/doc['scene']['elasticResult']['asset']
with gzip.open(asset,'rb') as f:
    assert f.read(8)==b'PSOLID01';m=json.loads(f.read(struct.unpack('<I',f.read(4))[0]));offset=f.tell()
    assert m['physics']['mouths']==doc['scene']['mouths']
    n=m['vertices'];dt=m['dt'];num=int(np.ceil((max(r['B']['time'] for r in coords)-m['start'])/dt))+3
    q=np.frombuffer(f.read(num*n*16),'<f4').reshape(-1,n,4)
    spec=m['arrays']['triangles'];f.seek(offset+spec['offset']);tri=np.frombuffer(f.read(spec['bytes']),'<i4').reshape(-1,3)
bounds=(q[:,:,:3].min(1),q[:,:,:3].max(1));possible=[]
for i,r in enumerate(coords):
    for ch in ('A','B'):
        u=(r[ch]['time']-m['start'])/dt;k=int(np.floor(u))
        if not 0<=k<num-1: continue
        x,y,z=r[ch]['q']; p=np.array([x if ch=='A' else -x,y,-z if ch=='A' else z])
        low=bounds[0][k:k+2].min(0);hi=bounds[1][k:k+2].max(0)
        if np.any(p<low-1e-7) or np.any(p>hi+1e-7):continue
        xyz=q[k:k+2,tri,:3].transpose(1,0,2,3).reshape(-1,6,3).astype('d')
        xyz=xyz[((xyz[:,:,:2].min(1)<=p[:2])&(xyz[:,:,:2].max(1)>=p[:2])).all(1)]
        depths=[]
        for corners in ([0,1,2,5],[0,1,4,5],[0,3,4,5]):
            v=xyz[:,corners];P=v.copy();P[:,:,2]=(np.array(corners)>=3).astype(float)
            M=(P[:,1:]-P[:,:1]).transpose(0,2,1);ok=np.abs(np.linalg.det(M))>1e-16
            w=np.linalg.solve(M[ok],(np.r_[p[:2],u-k]-P[ok,0])[:,:,None])[:,:,0]
            w=np.column_stack([1-w.sum(1),w]);inside=w.min(1)>=-1e-8
            depths.extend((v[ok][inside,:,2]*w[inside]).sum(1))
        if depths and min(depths)-1e-7<=p[2]<=max(depths)+1e-7:possible.append((i,ch,p[2],min(depths)))
assert len(possible)==1 and possible[0][:2]==(956,'A'),possible
print('First surface contact at video frame 239:',possible)
