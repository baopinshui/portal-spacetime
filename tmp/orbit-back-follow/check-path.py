from pathlib import Path
import json
from qa import load,diff,d
prev=Path('tmp/orbit-live-split/final')
notes=json.loads((d/'final/preview-data.json').read_text('utf8'))
for k in notes:
 if k['h']==0:
  assert (k['eyeOnPaper'][2]<0)==bool(k['side'])
  assert k['rayAudit']['drawn']>0
x=next(k for k in notes if k['n']==579)
y=next(k for k in notes if k['n']==580)
assert x['side']==0 and y['side']==1 and x['eyeOnPaper'][2]>0>y['eyeOnPaper'][2]
for k in (x,y):
 ex,ey,_=k['eyeOnPaper']
 assert abs(ex)<2 and abs(ey)<.6 and k['rayAudit']['hidden']>100
print('aperture positions',x['eyeOnPaper'],y['eyeOnPaper'])
print('left image difference')
for i in [0,120,205,320,510,579,580,621,700,758]:
 f='f%04d.jpg'%i
 delta=diff(load(d/'final'/f),load(prev/f))[0]
 print(i,delta)
 assert delta<.3
