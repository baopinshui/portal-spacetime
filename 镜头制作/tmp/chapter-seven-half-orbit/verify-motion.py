from pathlib import Path
import json, numpy as np
from half import w,poses,A0,cube,original
fr=json.loads((w/'states.json').read_text('utf8'))
eyes=np.array([x['eye'] for x in fr]);heads=np.array([x['forward'] for x in fr])
angles=[]
for s in fr:
 m=s['mouths'][1];q=np.array(m['basis'])@(np.array(s['eye'])-m['center']);angles.append(np.arctan2(q[2],q[0]))
arc=np.rad2deg(np.unwrap(angles))
assert abs(arc[-1]-arc[0]+180)<1e-8
# The tiny incoming drift (well under one pixel at the aperture) must come through the edit.
assert sum(abs(np.diff(arc)))<180.05
for i in range(3):
 q=np.array(poses[1151+i]['q']);fw=np.array(poses[1151+i]['aim'])-q
 assert np.allclose(eyes[i],q,atol=1.e-12) and np.allclose(heads[i],fw/np.linalg.norm(fw),atol=1.e-12)
oldEyes=np.array([p['q'] for p in poses[1149:1154]])
cutSpeed=np.linalg.norm(np.diff(oldEyes,axis=0),axis=1)*60
assert abs(np.linalg.norm(eyes[-1]-cube)-np.linalg.norm(np.array(original[-1]['eye'])-cube))<1e-8
print('local half turn',arc[-1]-arc[0],'total travel',sum(abs(np.diff(arc))),'seam speeds m/s',cutSpeed,'end distance to cube',np.linalg.norm(eyes[-1]-cube))
