import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model import load_config,plan
from backend import Solver

def test_small_gel_block_enters_rim_with_energy_audit():
    c=load_config();c['solver']['n']=4;c['body'].update(side=.012,front_clearance=.00001)
    s=Solver(c,'gel');E=s.stats()['total_J'];dt=plan(c,'gel')['dt_seconds'];worst=0
    for k in range(400):
        s.step(dt)
        if k%40==39:worst=max(worst,abs(s.stats()['total_J']/E-1))
    assert worst<.01
    assert s.arr['q'].get()[:,3].min()<c['geometry']['h']-1e-6
