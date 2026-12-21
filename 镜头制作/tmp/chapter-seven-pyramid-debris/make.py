from pathlib import Path
import concurrent.futures, gzip, json, os, shutil, struct, sys
import numpy as np
W = Path(__file__).resolve().parent
BASE = W.parent/'chapter-seven-manual-cue'
ROOT = W.parents[1]
sys.path[:0] = [str(ROOT/'material-view'), str(W.parent/'chapter-seven-rim-close'), str(Path(os.environ['TEMP'])/'np-grmhd-h5py')]
import h5py
import export as atlas
from fragments import project
from prepare import manifest, source, centers, bases
from data import unpack
KEYS = ['position','labels','material','fields','charts']
SHOTS = json.loads((BASE/'first.json').read_text('utf8'))
OUT = W/'mesh-title'
STRIDE = 32

def read_arrays(path):
    raw = gzip.decompress(path.read_bytes()); n = struct.unpack_from('<I',raw,8)[0]
    h = json.loads(raw[12:12+n]); return h,{k:np.frombuffer(raw,dtype=v['dtype'],count=v['bytes']//4,offset=12+n+v['offset']).reshape(v['shape']) for k,v in h['arrays'].items()}

def spread(v):
    v=v.astype(np.uint32);v=(v|(v<<16))&0x30000ff;v=(v|(v<<8))&0x300f00f;v=(v|(v<<4))&0x30c30c3;return (v|(v<<2))&0x9249249

def hierarchy(position,charts):
    # Balanced stackless BVHs, one per chart. Morton ordering affects only traversal cost.
    low=np.nextafter(position.min(axis=1),np.float32(-np.inf));high=np.nextafter(position.max(axis=1),np.float32(np.inf))
    trees=[];orders=[];roots=[];nt=0;ni=0
    for ch in range(5):
        ids=np.flatnonzero(charts==ch); n=len(ids)
        if not n:roots.append(-1); continue
        cen=(low[ids,:3]+high[ids,:3])*.5; q=np.rint((cen-cen.min(0))*1023/np.maximum(np.ptp(cen,axis=0),1.e-9)).astype(np.uint32)
        key=spread(q[:,0])|(spread(q[:,1])<<1)|(spread(q[:,2])<<2); ids=ids[np.argsort(key,kind='stable')];orders.append(ids)
        levels=max(0,(int(np.ceil(n/8))-1).bit_length());leaves=1<<levels;tree=np.zeros((2*leaves-1,12),'f4');rows=np.array([0]); offsets=np.arange(leaves+1)*n//leaves
        level_rows=[]
        for level in range(levels+1):
            size=1<<(levels-level);level_rows.append(rows);tree[rows,10]=nt+rows+2*size-1
            if size>1:rows=np.stack((rows+1,rows+size),axis=1).ravel()
        tree[rows,8]=ni+offsets[:-1];tree[rows,9]=np.diff(offsets);tree[rows,:4]=np.minimum.reduceat(low[ids],offsets[:-1],axis=0);tree[rows,4:8]=np.maximum.reduceat(high[ids],offsets[:-1],axis=0)
        for j in range(levels-1,-1,-1):
            par=level_rows[j];kids=level_rows[j+1].reshape(-1,2);tree[par,:4]=tree[kids,:4].min(1);tree[par,4:8]=tree[kids,4:8].max(1)
        roots.append(nt);nt+=len(tree);ni+=n;trees.append(tree)
    return np.concatenate(trees),np.concatenate(orders),roots

PYRAMID_FACES=np.array([[0,2,1],[0,3,2],[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
# A shallow square pyramid with its volume centroid at the solver node.
PYRAMID=np.array([[-1.28,-1.28,-.36],[1.28,-1.28,-.36],[1.28,1.28,-.36],[-1.28,1.28,-.36],[0,0,1.08]])

def shard_vertices(q,shape):
    # Use a tangent frame of the embedded sheet on both sides and in the throat.
    q=project(q,manifest);r=np.hypot(q[:,0],q[:,1]);u=np.maximum(r-manifest['R'],0);d=np.hypot(u,q[:,2]);phi=np.arctan2(q[:,1],q[:,0]);theta=np.arctan2(q[:,2],u)
    radial=np.stack([np.cos(phi),np.sin(phi),np.zeros_like(r)],axis=1);z=np.zeros_like(radial);z[:,2]=1
    ed=np.cos(theta)[:,None]*radial+np.sin(theta)[:,None]*z;et=-np.sin(theta)[:,None]*radial+np.cos(theta)[:,None]*z
    ep=np.stack([-np.sin(phi),np.cos(phi),np.zeros_like(r)],axis=1)
    angle=np.where(d<manifest['a'],np.arctan2(q[:,3],manifest['a']-d),np.copysign(np.pi/2,q[:,3]))
    basis=np.zeros((len(q),3,4));basis[:,0,:3]=ep;basis[:,1,:3]=et;basis[:,2,:3]=np.sin(angle)[:,None]*ed;basis[:,2,3]=np.cos(angle)
    return project(q[:,None]+shape@basis,manifest)

def shard_records(ids,q0,q1,r,t0,t1):
    # Seed rotations once by material ID. Consecutive samples use the same axes.
    rotations=NODE_ROTATIONS[ids];shape=(PYRAMID[None]*r[:,None,None])@rotations
    begin=shard_vertices(q0,shape).reshape(-1,4);end=shard_vertices(q1,shape).reshape(-1,4)
    tris=(PYRAMID_FACES+5*np.arange(len(ids))[:,None,None]).reshape(-1,3)
    field=np.array([[1.,0.,1.,0.]]);row=atlas.atlas_records(begin,end,tris,np.zeros((len(begin),3)),field,field,np.zeros(len(tris),int),manifest,t0,t1,[m['center'] for m in manifest['physics']['mouths']]);row[3][:,:,2]=1
    return row

def init():
    global h5,tr,tets,radii,times,NODE_ROTATIONS
    h5=h5py.File(source.parent.parent/'normal_face/gel/simulation.h5','r');tr=h5['trajectory'];tets=h5['mesh/tets'][:];times=tr['time'][:];mass=h5['mesh/mass'][:];radii=np.cbrt(3*mass/(4*np.pi*manifest['material']['rho']))

    from scipy.spatial.transform import Rotation
    NODE_ROTATIONS=Rotation.random(len(radii),random_state=1337).as_matrix()

def one(i):
    original=manifest['packets'][i];name=original['file'];meta=W/'meta'/f'{i:03}.json'
    if meta.exists() and json.loads(meta.read_text()).get('stride')==STRIDE:return
    h,a=read_arrays(BASE/'mesh-title'/name);p=next(x for x in SHOTS['packets'] if x['file']==name)
    k=int(np.argmin(abs(times-p['start'])));k1=int(np.argmin(abs(times-p['end'])))
    assert abs(times[k]-p['start'])<1e-10 and abs(times[k1]-p['end'])<1e-10
    if not h['freeMassNodes']:p['stride']=STRIDE;meta.write_text(json.dumps(p));return
    live=tr['fields'][k,:,0]<1;connected=np.zeros(len(radii),bool);connected[tets[live]]=True
    ids=np.flatnonzero(~connected);assert len(ids)==h['freeMassNodes']
    # Select by immutable reference ID and keep each selected marker for the rest of its flight.
    key=ids.astype('uint32');key ^= key>>16;key*=np.uint32(0x7feb352d);key ^= key>>15;key*=np.uint32(0x846ca68b);key^=key>>16
    ids=ids[key%STRIDE==0]
    keep=a['fields'][:,0,2]<.5; parts=[[a[key][keep] for key in KEYS]]
    if len(ids):
        rec=shard_records(ids,tr['q'][k][ids],tr['q'][k1][ids],radii[ids],p['start'],p['end'])
        pos,_,_,_,ch=rec
        for sheet in (0,1):
            mask=ch==sheet
            if np.any(mask):
                shift=np.array(manifest['physics']['mouths'][sheet]['center']);pos[mask,:,:3]=(pos[mask,:,:3]-shift)@bases[sheet]+centers[sheet]
        parts.append(rec)
    arr={k:np.concatenate(vals).astype('i4' if k=='charts' else 'f4',copy=False) for k,vals in zip(KEYS,zip(*parts))}
    tree,order,roots=hierarchy(arr['position'],arr['charts']);payload={key:val[order] for key,val in arr.items()};payload['tree']=tree
    desc=atlas.write_packet(OUT/name,payload,dict(start=p['start'],end=p['end'],freeMassNodes=h['freeMassNodes'],faces=h['faces'],displayedNodes=len(ids),prisms=len(order),roots=roots))
    desc['displayedNodes']=len(ids);desc['stride']=STRIDE;meta.write_text(json.dumps(desc)); print(i,len(ids),flush=True)

def setup():
    OUT.mkdir(exist_ok=True);(W/'meta').mkdir(exist_ok=True)
    for p in SHOTS['packets']:
        dest=OUT/p['file']; src=BASE/'mesh-title'/p['file']
        if not dest.exists():os.link(src,dest)
    for name in ['poses.json','ink.png','shot.html']:shutil.copyfile(BASE/name,W/name)
    (W/'render.cjs').write_text((BASE/'render.cjs').read_text().replace('18720','18722'),'utf8')

def index():
    d=json.loads((BASE/'first.json').read_text('utf8'));start=len(d['packets'])-len(manifest['packets'])
    for p in (W/'meta').glob('*.json'):d['packets'][start+int(p.stem)]=json.loads(p.read_text())
    d['particleDisplay']='Reference-ID subsample of freed FEM nodes, square-pyramid markers scaled by nodal mass and density';d['bytes']=sum(x['bytes'] for x in d['packets']);(W/'first.json').write_text(json.dumps(d,ensure_ascii=False),'utf8')
if __name__=='__main__':
    setup();seq=list(map(int,sys.argv[1:])) if len(sys.argv)>1 else range(len(manifest['packets']))
    if len(seq)==1:init();one(seq[0]);
    else:
        with concurrent.futures.ProcessPoolExecutor(2,initializer=init) as pool:list(pool.map(one,seq))
    index()

