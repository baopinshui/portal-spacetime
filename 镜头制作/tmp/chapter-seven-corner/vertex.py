from pathlib import Path
import gzip,json,struct,numpy as np
w=Path(__file__).resolve().parent
with gzip.open(w.parents[1]/'examples/extended-results/rel_flip_edge_far.psolid.gz','rb') as f:
 n=struct.unpack_from('<I',f.read(12),8)[0];m=json.loads(f.read(n));a=m['arrays']['qstrain'];k,v,s=a['shape'];f.seek(12+n+a['offset']);out=[]
 for i in range(k):
  q=np.frombuffer(f.read(v*s*4),np.float32).reshape(v,s)
  out.append(q[2400,:3].copy())
 np.save(w/'upper-corner.npy',out)
