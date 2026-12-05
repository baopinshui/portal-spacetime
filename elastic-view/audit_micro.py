import gzip,json,struct,pathlib,time
import numpy as np
from export_results import world
folder=pathlib.Path(__file__).resolve().parents[1]/'examples'/'elastic-results';out=[];rng=np.random.default_rng(9017)
def read(file):
 b=gzip.decompress(file.read_bytes());n=struct.unpack_from('<I',b,8)[0];m=json.loads(b[12:12+n]);a={k:np.frombuffer(b,dtype=v['dtype'],count=v['bytes']//4,offset=12+n+v['offset']) for k,v in m['arrays'].items()};return m,a
for file in sorted(folder.glob('*.bvh.gz')):
 m,a=read(file);meta,original=read(file.with_name(file.name.replace('.bvh.gz','.psolid.gz')));nt=meta['vertices'];tri=a['triangles'].reshape(-1,3);old=original['triangles'].reshape(-1,3)
 encode=lambda x:x[:,0].astype(np.int64)+nt*x[:,1].astype(np.int64)+nt*nt*x[:,2].astype(np.int64)
 assert np.array_equal(np.sort(encode(tri)),np.sort(encode(old)));template=a['template'].reshape(-1,4);assert len(template)==m['nodes'] and round(template[0,2])==len(template)
 for i,(child,count,skip,_) in enumerate(template):
  assert i<skip<=len(template)
  if child>=0:assert i<child<skip
  else:assert count==8 and 0<=-child-1<len(tri)
 bounds=a['fine'].reshape(3,meta['fineBlocks'],m['patches'],2,4);assert np.isfinite(bounds).all();q=original['qstrain'].reshape(meta['frames'],nt,4)
 for _ in range(30):
  patch=int(rng.integers(m['patches']));block=int(rng.integers(meta['fineBlocks']));ids=np.unique(tri[8*patch:8*patch+8]);first=6*block;last=min(first+7,meta['frames']);ts=meta['start']+np.arange(first,last)*meta['dt'];part=q[first:last,ids,:3].astype(float)
  for ch in range(3):
   xyz,T=(part,np.broadcast_to(ts[:,None],part.shape[:-1])) if ch==2 else world(part,ts,meta['c'],ch);v=np.concatenate([xyz,T[...,None]],-1);lo,hi=bounds[ch,block,patch];assert np.all(v>=lo) and np.all(v<=hi)
 out.append({'asset':file.name,'trianglesUnchanged':True,'nodes':m['nodes'],'conservativeBoxesChecked':90,'bytes':file.stat().st_size});print(out[-1],flush=True)
pathlib.Path(__file__).with_name('micro-verification.json').write_text(json.dumps(out,indent=2))
