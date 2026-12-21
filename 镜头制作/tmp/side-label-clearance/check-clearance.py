import sys
sys.path.insert(0,'tmp/side-label-clearance')
from front import *
# Measure foreground on the actual shifted letter shapes during the diagonal entrance.
for r in [s for s in fg if s['a'] in (28353,30111,30918,31461,33056,40248)]:
 t0,t1=(29686,29760) if r['a']==28353 else (41243,41571) if r['a']==40248 else (r['a'],r['b'])
 stride=1 if r['a']==28353 else 12
 raw=sp.check_output([ff,'-v','error','-ss',str((t0-r['a'])/60),'-i',r['path'],'-frames:v',str((t1-t0-1)//stride+1),'-vf',f'select=not(mod(n\\,{stride})),scale=480:270','-fps_mode','passthrough','-pix_fmt','rgba','-f','rawvideo','-'])
 ims=np.frombuffer(raw,np.uint8).reshape(-1,270,480,4)
 counts=[]
 for n,im in zip(range(t0,t1,stride),ims):
  ink=(im[:,:,:3].max(axis=2)*(im[:,:,3].astype(float)/255)>25)
  counts.append((int((ink&panel(n)).sum()),n))
 print(r['a'],max(counts),flush=True)
