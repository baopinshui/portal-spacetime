import cv2
import numpy as np
from scipy.integrate import quad
from solve import dust_model
m=dust_model()
rng=np.random.default_rng(412)
samples=np.column_stack((rng.uniform(-.5,.5,5000),rng.uniform(0.,1,5000)))
worst_momentum=0.;worst_time=0.
for t in (0.,.21,.35,.55,.82,1.1,1.35):
 Y=m.center_y(t)
 hits=[z for z in (-m.R,0,m.L-m.R,m.L) if m.y0<z<Y]
 time=quad(lambda q:1/m.velocity(q),m.y0,Y,points=hits,epsabs=1e-10)[0]
 worst_time=max(worst_time,abs(time-t))
 def py_b(b):
  s=np.sqrt(m.R*m.R-b*b)
  if Y<=-s:return 0.
  v_int=quad(m.velocity,-s,min(Y,m.L-s),points=[q for q in (0.,m.L-m.R) if -s<q<min(Y,m.L-s)],epsabs=1e-9)[0]
  return m.rho*(1+m.e)*(s/m.R)**2*v_int
 cut=[np.sqrt(m.R*m.R-d*d) for d in (-Y,m.L-Y) if 0<d<m.R]
 p=2*quad(py_b,0,m.R,points=cut,epsabs=1e-6)[0]+m.mass*m.velocity(Y)
 worst_momentum=max(worst_momentum,abs(p-m.mass*m.v0))
 ps=[p.astype(np.float32) for p in m.contours(t)]
 moved=m.tracers(samples,t)
 for xy in moved[::5]:
  assert max(cv2.pointPolygonTest(p,tuple(xy),True) for p in ps)>-.00018,(t,xy)
  assert np.linalg.norm(xy-[m.x,Y])>=m.R-.00001,(t,xy)
 assert np.allclose(m.tracers(samples,t)[abs(samples[:,0]-m.x)>m.R],samples[abs(samples[:,0]-m.x)>m.R],atol=0,rtol=0)
print('independent errors: momentum',worst_momentum,'kg m/s; time',worst_time,'s')
assert worst_time<2e-8 and worst_momentum<2e-5
