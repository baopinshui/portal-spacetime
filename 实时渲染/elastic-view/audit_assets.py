import pathlib,json,gzip,struct,hashlib,time
import numpy as np,h5py
from export_results import grid,with_volume
ROOT=pathlib.Path(__file__).resolve().parents[1];FOLDER=ROOT/'examples'/'elastic-results';reports=[]
for file in FOLDER.glob('*.metadata.json'):
 start=time.perf_counter();m=json.loads(file.read_text(encoding='utf8'));name=file.name.replace('.metadata.json','');asset=FOLDER/(name+'.psolid.gz');digest=hashlib.sha256(asset.read_bytes()).hexdigest();assert digest==m['sha256'];raw=gzip.decompress(asset.read_bytes());n=struct.unpack_from('<I',raw,8)[0];meta=json.loads(raw[12:12+n]);assert raw[:8]==b'PSOLID01'
 arrays={key:np.frombuffer(raw,offset=12+n+a['offset'],count=a['bytes']//4,dtype=a['dtype']).reshape(a['shape']) for key,a in meta['arrays'].items()}
 for key,a in arrays.items():assert np.isfinite(a).all(),(name,key)
 assert arrays['triangles'].min()>=0 and arrays['triangles'].max()<m['vertices'];assert len(np.unique(arrays['volumeMap']))==25**3
 xyz=arrays['material'][arrays['volumeMap']];assert np.max(abs(xyz[:,0].reshape(25,25,25)[0,0]-np.linspace(-.44,.44,25)))<3e-8
 report=dict(name=name,bytes=asset.stat().st_size,frames=m['frames'],vertices=m['vertices'],maxStress=m['maxStress'],maxStrain=m['maxStrain'],maxRelaxationError=m.get('maxRelaxationReconstructionError'))
 if m['kind']=='FEM':
  g,ids,_,_,_=grid(48);ids,_,_=with_volume(g,ids,48);err=0
  with h5py.File(ROOT/m['source']) as f:
   # Compare every midpoint in the rapid crossing interval, and every 0.2 s later.
   ts=f['trajectory/tau'][:]
   for k in range(1,len(ts)-1,2):
    if not(-3<ts[k]<8) and k%12!=1:continue
    actual=f['trajectory/q'][k][ids];interp=(arrays['qstrain'][k//2,:,:3].astype(float)+arrays['qstrain'][k//2+1,:,:3])*.5;err=max(err,float(np.max(np.linalg.norm(actual-interp,axis=1))))
  report['maxPositionMidpointErrorMetres']=err
 report['auditSeconds']=time.perf_counter()-start;reports.append(report);print(report,flush=True);del arrays,raw
(ROOT/'elastic-view'/'asset-verification.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
