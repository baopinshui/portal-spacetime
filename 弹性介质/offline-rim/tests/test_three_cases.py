import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
from run_three import scenario_configs
from backend import Solver
from model import plan,validate
from run import checked_step,NumericalStop
from settling import Settling

@pytest.mark.parametrize('index',[0,1,2])
def test_three_stress_free_initial_states_and_free_drift(index):
    mode,_,c=scenario_configs()[index]
    c['solver']['n']=32;validate(c)
    s=Solver(c,'gel');row=s.stats();q=s.arr['q'].get()
    assert row['elastic_J']<1e-12 and row['damage_max']==0
    assert row['kinetic_J']==pytest.approx(.5*1030*.88**3*3**2,rel=1e-12)
    np.testing.assert_allclose(np.linalg.norm(s.arr['v'].get(),axis=1),3,atol=1e-12)
    if mode=='interior_radial':
        assert q[:,3].min()<0<q[:,3].max()
        assert np.hypot(q[:,0],q[:,1]).max()==pytest.approx(1.8,abs=1e-12)
    elif mode=='exterior_radial':assert q[:,0].min()==pytest.approx(2.29)
    else:assert q[:,2].min()==pytest.approx(.29)
    dt=plan(c,'gel')['dt_seconds']
    for _ in range(5):checked_step(s,dt,row['total_J'])
    assert s.stats()['elastic_J']<1e-10
    assert s.stats()['damage_max']==0
    assert s.settling_observables()['max_log_length_rate_s']<1e-9

def test_last_valid_step_is_restored_once_without_retry():
    class Fake:
        time=1.;steps=10;value=7;restores=0
        def save_valid_state(self):self.saved=(self.time,self.steps,self.value)
        def step(self,dt):self.time+=dt;self.steps+=1;self.value=99
        def audit_step(self,e):raise RuntimeError('injected failed audit')
        def restore_valid_state(self):self.time,self.steps,self.value=self.saved;self.restores+=1
    s=Fake()
    with pytest.raises(NumericalStop) as info:checked_step(s,.1,100)
    assert (s.time,s.steps,s.value,s.restores)==(1.,10,7,1)
    assert info.value.detail['attempted_time']==pytest.approx(1.1)

def test_settling_requires_rim_encounter_and_sustained_quiet():
    settings=scenario_configs()[0][2]['settling'];s=Settling(settings,100)
    base=dict(nodes_in_curved_rim=0,max_log_length_rate_s=0,rms_log_length_rate_s=0,
        volume_average_damage=0,failed_elements=0,elastic_J=0,contact_J=0,heat_J=0,fracture_J=0)
    for t in range(4):assert not s.observe(base|dict(t=t))
    assert not s.observe(base|dict(t=4,nodes_in_curved_rim=1))
    assert not s.observe(base|dict(t=5,max_log_length_rate_s=1))
    assert not s.observe(base|dict(t=6))
    assert not s.observe(base|dict(t=7))
    assert s.observe(base|dict(t=8))
