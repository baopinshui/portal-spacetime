import numpy as np
from pathlib import Path
p=Path('tmp/bound-audit')
for f in [704,876,1109]:
 def raw(b,d=5,step=.1):return np.fromfile(p/f'{f}_{b}_{step}_{d}.bin',dtype=np.uint8).reshape(135,120,4)
 for b in [512,2048,8192,32768]:
  st=raw(b)[:,:,0];col=raw(b,0); ref=raw(32768,0);low=raw(512)[:,:,0];dif=np.abs(col[:,:,:3].astype(int)-ref[:,:,:3].astype(int)).max(axis=2)
  print(f,b,np.unique(st,return_counts=True), 'RGB10+', (dif>10).sum(),'ok->ok',((dif>10)&(st==0)&(raw(32768)[:,:,0]==0)).sum())
 a=raw(32768,0);b=raw(32768,0,.05);print('step sensitivity', (np.abs(a[:,:,:3].astype(int)-b[:,:,:3].astype(int)).max(axis=2)>12).sum())
