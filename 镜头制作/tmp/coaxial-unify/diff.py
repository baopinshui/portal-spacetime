import numpy as np,sys
from pathlib import Path
d=Path(__file__).parent
for p in sorted(d.glob('old_*_k.bin')):
 key=p.name[4:-6]
 def get(s):
  return np.fromfile(d/(s+'_'+key+'_energy.bin'),dtype='f').reshape(-1,4),np.fromfile(d/(s+'_'+key+'_k.bin'),dtype='f').reshape(-1,4),np.fromfile(d/(s+'_'+key+'_rgb.bin'),dtype='f').reshape(-1,4)
 a,k,r=get('old')
 b,l,u=get(sys.argv[1])
 ok=(a[:,1]==0)&(b[:,1]==0)
 de=np.abs(a[:,0]-b[:,0])
 dk=np.max(np.abs(k-l),axis=1)/np.maximum(1e-9,np.max(abs(k),axis=1))
 rgb=np.max(abs(r-u),axis=1)
 print(key, 'ok',sum(ok),'bad',sum(a[:,1]!=0),sum(b[:,1]!=0),'dE>1e-3',sum(ok&(de>.001)),'dK>1e-3',sum(ok&(dk>.001)), 'rgb',round(np.mean(rgb),5),sum(rgb>.1),'err',np.percentile(de[ok],[50,95,99]).round(6))
