from pathlib import Path
import json,sys,re,gzip,xml.etree.ElementTree as E
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent;root=w.parents[1];prev=w.parent/'chapter-six-intuition';start=79898
src=(prev/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
sys.path.insert(0,str(prev))
from captions import captions
offsets=[-1,0,21,42,80,122,174,242,277,278,353,416,448,480,550,633]
s=(w.parent/'chapter-six-b-reveal/proof.jsx').read_text('utf-8-sig')
(w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]',f'var frames={[start+k for k in offsets]}',s.replace('chapter-six-b-reveal','chapter-six-desk-frames')),'utf-8-sig')
if '--prepare' in sys.argv:sys.exit()
before=w/'before.prproj';after=root/'剪辑/传送门.prproj'
cap=captions(before);assert captions(after)==cap
rows=track_rows(after)
for a,b in [(start,start+278),(start+278,start+634)]:
 rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
 assert any((a,b)==x[:2] for x in cap)
assert rows==track_rows(before)
errs=[]
for k in offsets:
 im=w/'delivery'/f'f{k:04}.jpg' if k>=0 else w.parent/'chapter-six-b-reveal/delivery/f1023.jpg'
 err=float(abs(rgb(w/f'pr-{start+k}.png')-rgb(im)).mean())
 errs.append(err);assert err<5,(k,err)
# A stationary test particle in Fermi coordinates for uniform proper acceleration.
c=18.;alpha=.30; rho=1+alpha*((-2.35+1.02*4.025)-(1.72-.92*4.025))/c**2
for t in [3.,5.,6.05]:
 tau=c/alpha*np.arcsinh(alpha*t/c);h=.001
 x=lambda u:c*c/alpha*(rho/np.cosh(alpha*u/c)-1)
 vel=(x(tau+h)-x(tau-h))/(2*h);acc=(x(tau+h)-2*x(tau)+x(tau-h))/h**2
 eta=alpha*tau/c
 assert np.allclose(vel,-rho*c*np.tanh(eta)/np.cosh(eta)) and np.allclose(acc,-alpha*rho*(1-2*np.tanh(eta)**2)/np.cosh(eta),atol=2e-6)
print(len(errs),'program frames; max RGB error',round(max(errs),3),'captions',len(cap))
