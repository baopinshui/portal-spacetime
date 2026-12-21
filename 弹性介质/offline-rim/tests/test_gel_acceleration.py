import copy
import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend import Solver
from model import load_config, plan
from run import run_one
from storage import Results


def tiny():
    c=load_config()
    c['solver'].update(n=4,duration=1/60)
    c['body'].update(side=.04,speed=3.,initial_mode='exterior_radial')
    return c


def test_verlet_list_matches_exhaustive_hash_on_reuse_and_rebuild():
    c=tiny()
    cached=Solver(c,'gel')
    direct=Solver(c,'gel',cache_contact=False)
    # Disable element forces to isolate the broad phase. More than 32 neighbours
    # fit in the dense group. One remote node crosses into the group afterwards.
    q=cached.host['q'].copy()
    q[:,:3]=q[0,:3]+.001*np.random.default_rng(123).normal(size=(len(q),3))
    q[-1,0]+=.05
    for solver in (cached,direct):solver.arr['state'][:,10]=1.
    for offset in (0.,.0001,.05):
        trial=q.copy();trial[-1,0]-=offset
        for solver in (cached,direct):
            solver.arr['q'].set(trial)
            solver.forces(0.,False)
            solver.check()
        for key in ('force','contact_energy'):
            np.testing.assert_allclose(cached.arr[key].get(),direct.arr[key].get(),rtol=1e-12,atol=1e-9)


def test_resume_old_step_count_and_duration(tmp_path):
    old=tiny()
    old['solver']['duration']=30.
    solver=Solver(old,'gel',cache_contact=False)
    folder=tmp_path/'gel';folder.mkdir()
    h5=folder/'simulation.h5'
    out=Results(h5,solver)
    dt=plan(old,'gel','reference')['dt_seconds']
    for _ in range(7):solver.step(dt)
    out.checkpoint(out.frame());out.close()
    target=copy.deepcopy(old);target['solver']['duration']=1/60
    outcome=run_one(target,'gel',tmp_path,True)
    assert outcome['t']==pytest.approx(1/60)
    with h5py.File(h5,'r') as f:
        assert f['trajectory/time'][:].tolist()==pytest.approx([7*dt,1/60])
        np.testing.assert_allclose(f['final/q'][:],solver.host['q']+solver.host['v']/60,atol=1e-9)
