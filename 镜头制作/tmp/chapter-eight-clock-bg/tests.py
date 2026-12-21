from sheet import *
import time
for i,opts in enumerate([(25,-28,5,(5.9,2.38,-17.7),(-17.2,-16.7,-25)),(25.8,-28,-11,(5.9,2.6,-17.7),(-18.9,-19.5,35)),(24,-26,20,(4.6,2.12,-14.2),(-15.3,-14.5, -27))],5):
 layout(*opts)
 job('layout'+str(i),[0,201,707,927],w=960)
 start=time.time()
 while not (tmp/('layout'+str(i))/'0927.png').exists():
  time.sleep(.2)
  if time.time()-start>80:raise RuntimeError('wait')
 show('layout'+str(i),[201,707],w=608,name='layout%d.jpg'%i)
