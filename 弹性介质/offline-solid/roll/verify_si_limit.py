import sys,pathlib,json
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'soft'))
from solid import Solid,C_SI
kw=dict(n=4,radius=-1,spin=.25,body_speed=.5,speed=0,law='causal',params=dict(mu=.18,lam=0.,muv=.1,relax=.4))
with Solid(**kw,c=0.) as limit,Solid(**kw,c=C_SI) as finite:
    error=0.
    for target in np.arange(-2.5,4.01,.5):
        limit.advance(float(target),.01);finite.advance(float(target),.01)
        error=max(error,float(abs(limit.y-finite.y).max()))
    assert error<1e-10,error
    out=dict(c=C_SI,max_full_state_difference=error,interval=[-3,4],float64=True)
(HERE/'si-limit-verification.json').write_text(json.dumps(out,indent=2));print(out)
