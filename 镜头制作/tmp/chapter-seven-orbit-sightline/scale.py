import numpy as np,json,cv2,itertools
from pathlib import Path
w=Path('tmp/chapter-seven-orbit-sightline');s=json.loads((w/'states.json').read_text())[0]
def unit(x):return x/np.linalg.norm(x)
B,A = s['mouths'];a,b=[np.array(m['center']) for m in (A,B)];ma,mb=[np.array(m['basis']) for m in (A,B)]
R=mb.T@np.diag([-1.,1,-1])@ma
e=np.array(s['eye']);f=unit(np.array(s['forward']));right=unit(np.cross(f,[0,1,0]));up=unit(np.cross(right,f));cam=np.array([right,up,f]);focal=960/np.tan(np.deg2rad(38));size=s['params']['R'];tube=s['params']['a']
label=np.array([0,size+tube+.35*size,0]);xyz=np.array([label+np.array(v)*np.array([.19*size,.25*size,.05*size*.24]) for v in itertools.product([-1,1],repeat=3)])@ma+a
t=np.linspace(0,np.pi*2,2048);circle=a+(np.array([np.cos(t),np.sin(t),0*t]).T*size)@ma
outline=np.concatenate([a+np.array([(size+tube*np.cos(be))*np.cos(t),(size+tube*np.cos(be))*np.sin(t),0*t+tube*np.sin(be)]).T@ma for be in np.linspace(-np.pi*.5,np.pi*.5,61)])
for eye,axes in [(e,cam),(b+R@(e-a),cam@R.T)]:
 def project(x):
  v=(x-eye)@axes.T;return np.array([960,540])+np.array([1,-1])*focal*v[...,:2]/v[...,2:3]
 print('distance depth',np.linalg.norm(a-eye),np.dot(a-eye,axes[2]),'project center',project(a))
 for shape in [xyz,circle,outline]:
  q=project(shape);print('xy/size',q.min(0).round(2),q.max(0).round(2),np.ptp(q,axis=0).round(2))
 p0,p1=[unit(q-eye) for q in [a+size*ma[1],a-size*ma[1]]];print('angle vertical diameter',np.degrees(np.arccos(p0@p1)))
print('R singular',np.linalg.svd(R)[1])
