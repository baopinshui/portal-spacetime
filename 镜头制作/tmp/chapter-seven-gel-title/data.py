from pathlib import Path
import json,numpy as np,gzip,struct
w=Path(__file__).resolve().parent
source=Path('E:/传送门计算结果/凝胶三方向-20261117-190405/v3.3光线追踪场景/法向入射')
manifest=json.loads((source/'result.material.json').read_text('utf8'))
def unpack(i):
    b=gzip.decompress((source/manifest['packets'][i]['file']).read_bytes());n=struct.unpack_from('<I',b,8)[0];h=json.loads(b[12:12+n]);return h,{k:np.frombuffer(b,dtype=v['dtype'],offset=12+n+v['offset'],count=v['bytes']//4).reshape(v['shape']) for k,v in h['arrays'].items()}
def unit(a):return a/np.linalg.norm(a)
if __name__=='__main__':
 for i in [0,6,12,18,24,28,32,38,44]:
    h,a=unpack(i);ref=a['material'][:,:3,:3];p=a['position'][:,:3,:3].mean(1);face=~(np.max(np.abs(np.abs(ref)-.44),axis=1)<.00001).any(1); m=(a['charts']==1)&(a['fields'][:,0,2]<.5)&face
    if m.any():print(i,round(h['start'],3),m.sum(),np.round(np.quantile(p[m],[.05,.5,.95],axis=0),2).tolist(),np.round(np.quantile(ref.mean(1)[m],[.05,.5,.95],axis=0),2).tolist(),flush=True)
