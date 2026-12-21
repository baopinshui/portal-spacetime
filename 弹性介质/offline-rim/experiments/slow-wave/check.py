import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parents[1]))
from model import load_config,validate,plan
from backend import Solver
from run import checked_step
from native import material,initial

c=load_config(HERE/'config.json');base=load_config();p=c['materials']['gel'];factor=c['experiment']['material_scale_factor']
assert abs(plan(c,'gel')['longitudinal_wave_speed_m_s']-.75)<1e-12
for stretch in [1.02,1.15,1.5,2.]:
    F=np.diag([stretch,stretch**-.49,stretch**-.49]);C=F.T@F
    a,sa=material(C,initial(),base['materials']['gel'],ell=.007,dt=.01,update=True)
    b,sb=material(C,initial(),p,ell=.007,dt=.01,update=True)
    assert abs(sa[10]-sb[10])<1e-12
    np.testing.assert_allclose(sb[:13],sa[:13],atol=1e-12)
    np.testing.assert_allclose(sb[13:],sa[13:]*factor,rtol=1e-10,atol=1e-14)
c['solver']['n']=32;validate(c);s=Solver(c,'gel');energy=s.stats()['total_J'];dt=plan(c,'gel')['dt_seconds']
for _ in range(5):checked_step(s,dt,energy)
assert s.stats()['elastic_J']<1e-9 and s.stats()['damage_max']==0
report=json.loads((HERE.parents[1]/'verification.json').read_text(encoding='utf8'));assert report['status']=='passed'
print(json.dumps(dict(status='passed',checks=['0.75 m/s waves','unchanged damage-strain law under uniform scaling','stress-free slow-wave drift']),ensure_ascii=False))
