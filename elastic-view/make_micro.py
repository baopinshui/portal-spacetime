"""Split 4x4 surface patches into four exact 2x2 BVH leaves; no mesh changes."""
import pathlib,gzip,json,struct,time,sys
import numpy as np
from export_results import world
root=pathlib.Path(__file__).resolve().parents[1];folder=root/'examples'/'elastic-results'
extended='--extended' in sys.argv
if extended:
 folder=root/'examples'/'extended-results'
 from export_extended import world as result_world
for file in sorted(folder.glob('*.psolid.gz')):
 if len(sys.argv)>1 and not extended and not file.name.startswith(sys.argv[1]):continue
 if extended and file.with_name(file.name.replace('.psolid.gz','.bvh.gz')).exists():continue
 start=time.perf_counter();raw=gzip.decompress(file.read_bytes());n=struct.unpack_from('<I',raw,8)[0];m=json.loads(raw[12:12+n]);arr={k:np.frombuffer(raw,offset=12+n+v['offset'],count=v['bytes']//4,dtype=v['dtype']).reshape(v['shape']) for k,v in m['arrays'].items()};old=arr['bounds'][0,0].reshape(-1,12);tri=arr['triangles'].reshape(-1,32,3)
 order=[2*(4*x+y)+p for gx in [0,2] for gy in [0,2] for x in range(gx,gx+2) for y in range(gy,gy+2) for p in range(2)];tris=tri[:,order].reshape(-1,3).copy();nodes=[]
 def micro(lo,hi):
  at=len(nodes);nodes.append(None)
  if hi-lo==8:child=-lo-1;count=8
  else:
   child=micro(lo,(lo+hi)//2);micro((lo+hi)//2,hi);count=-lo-1 if hi-lo==32 else 0
  nodes[at]=[child,count,len(nodes),0];return at
 def visit(index):
  if old[index,8]<0:return micro(int(-old[index,8]-1),int(-old[index,8]-1)+32)
  at=len(nodes);nodes.append(None);left=int(old[index,8]);child=visit(left);visit(int(old[left,10]));nodes[at]=[child,0,len(nodes),0];return at
 visit(0);ids=np.array([np.unique(p) for p in tris.reshape(-1,8,3)]);assert ids.shape[1]==9
 fine=np.empty((3,m['fineBlocks'],len(ids),2,4),np.float32);q=arr['qstrain'];ts=m['start']+np.arange(m['frames'])*m['dt']
 for ch in range(3):
  for b in range(m['fineBlocks']):
   a=b*6;z=min(a+7,m['frames']);part=np.asarray(q[a:z,:,:3],float);t=ts[a:z];xyz,T=result_world(part,t,m['c'],ch,m['geometry']) if extended else (part,np.broadcast_to(t[:,None],part.shape[:-1])) if ch==2 else world(part,t,m['c'],ch)
   low=xyz[:,ids].min((0,2));high=xyz[:,ids].max((0,2));pad=8e-6*np.maximum(1,np.maximum(abs(low),abs(high)));fine[ch,b,:,0,:3]=low-pad;fine[ch,b,:,1,:3]=high+pad;fine[ch,b,:,0,3]=T[:,ids].min((0,2))-2e-5;fine[ch,b,:,1,3]=T[:,ids].max((0,2))+2e-5
 arrays={'template':np.asarray(nodes,np.float32),'triangles':tris,'fine':fine};meta={'nodes':len(nodes),'patches':len(ids),'leafTriangles':8,'arrays':{}};offset=0
 for k,a in arrays.items():meta['arrays'][k]={'offset':offset,'bytes':a.nbytes,'dtype':str(a.dtype)};offset+=a.nbytes
 head=json.dumps(meta,separators=(',',':')).encode();out=file.with_name(file.name.replace('.psolid.gz','.bvh.gz'))
 with gzip.open(out,'wb',compresslevel=2) as f:
  f.write(b'PBVH0001'+struct.pack('<I',len(head))+head)
  for a in arrays.values():f.write(a.tobytes())
 print(out.name,out.stat().st_size,time.perf_counter()-start,flush=True);del arr,raw,q
