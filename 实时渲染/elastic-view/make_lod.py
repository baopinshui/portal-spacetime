"""Conservative geometric error for collapsing a 4x4 patch to two triangles.
Scalar fields are not coarsened; the renderer samples the original lattice.
"""
import pathlib,json,gzip,struct,time,sys
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1];FOLDER=ROOT/'examples'/'elastic-results'
if '--extended' in sys.argv:FOLDER=ROOT/'examples'/'extended-results'
for file in FOLDER.glob('*.psolid.gz'):
 if '--extended' in sys.argv and file.with_name(file.name.replace('.psolid.gz','.lod.gz')).exists():continue
 start=time.perf_counter();raw=gzip.decompress(file.read_bytes());n=struct.unpack_from('<I',raw,8)[0];m=json.loads(raw[12:12+n])
 def arr(key):
  a=m['arrays'][key];return np.frombuffer(raw,offset=12+n+a['offset'],count=a['bytes']//4,dtype=a['dtype']).reshape(a['shape'])
 q=arr('qstrain');material=arr('material');tri=arr('triangles');grids=[]
 for patch in tri.reshape(-1,32,3):
  ids=np.unique(patch);axis=np.argmin(np.ptp(material[ids],axis=0));u,v=(axis+1)%3,(axis+2)%3;ids=ids[np.lexsort((material[ids,u],material[ids,v]))];grids.append(ids)
 grids=np.array(grids);packed=np.zeros((len(grids),28),np.int32);packed[:,:25]=grids;errors=np.empty((m['frames'],len(grids)),np.float32)
 x,y=np.meshgrid(np.arange(5)/4,np.arange(5)/4);x=x.ravel();y=y.ravel();weights=np.array([1-np.maximum(x,y),np.maximum(0,x-y),np.minimum(x,y),np.maximum(0,y-x)]).T
 for f in range(0,m['frames'],30):
  actual=q[f:f+30,grids,:3].astype(float);corners=actual[:,:,[0,4,24,20]];coarse=np.einsum('vk,fpkd->fpvd',weights,corners);err=np.linalg.norm(actual-coarse,axis=-1).max(-1)
  for j in range(4):
   mid=(j+.5)/4;reference=(1-mid)*corners[:,:,0]+mid*corners[:,:,2]
   for ia,ib in [(j*5+j,(j+1)*5+j+1),(j*5+j+1,(j+1)*5+j)]:err=np.maximum(err,np.linalg.norm((actual[:,:,ia]+actual[:,:,ib])*.5-reference,axis=-1))
  errors[f:f+30]=err+4e-6
 head=json.dumps({'patches':len(grids),'frames':m['frames'],'patchBytes':packed.nbytes,'errorBytes':errors.nbytes}).encode();dest=file.with_name(file.name.replace('.psolid.gz','.lod.gz'))
 with gzip.open(dest.with_suffix('.new'),'wb',compresslevel=3) as f:f.write(b'PLOD0001'+struct.pack('<I',len(head))+head);f.write(packed.tobytes());f.write(errors.tobytes())
 dest.with_suffix('.new').replace(dest)
 print(file.name,'max patch deviation',errors.max(),'seconds',time.perf_counter()-start,flush=True)
