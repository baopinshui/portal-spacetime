from pathlib import Path
import sys,json
import numpy as np
O=Path(__file__).resolve().parent;sys.path.insert(0,str(O/'soft'))
from solid import Solid,C_SI
rows=[]
for roll in [False,True]:
 kwargs=dict(n=6,threads=2,t=-3 if roll else -6,speed=0 if roll else .4,radius=-1 if roll else 3,spin=.25,body_speed=.5 if roll else 0)
 with Solid(**kwargs,c=C_SI) as finite,Solid(**kwargs,c=0) as limit:
  worst=0.;rhs=0.
  for t in np.arange(kwargs['t'],4.001,.2):
   finite.advance(float(t),1/300);limit.advance(float(t),1/300)
   worst=max(worst,float(abs(finite.y-limit.y).max()));rhs=max(rhs,float(abs(finite.derivative()-limit.derivative()).max()))
  rows.append(dict(roll=roll,finite_c_vs_Newtonian_max_full_state_difference=worst,max_rhs_difference=rhs))
  assert worst<2e-10 and rhs<2e-10
(O/'highres/SI-limit-validation.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows))
