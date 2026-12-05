"""Verify removed source-hash gating on a tiny disposable checkpoint, no GPU."""
from pathlib import Path
import json,sys,tempfile
import h5py,numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'offline-rim'))
from storage import Results
from model import fingerprint

class Solver:
    config={'test':1}
    name='gel'
    def restore(self,state,time,steps):self.restored=(state,time,steps)

def fixture(path,sources=True,config=None):
    with h5py.File(path,'w') as f:
        f.attrs.update(config_fingerprint=fingerprint(config or Solver.config),material='gel',complete=False,committed_checkpoint='saved',initial_energy_J=1.)
        if sources:f.attrs['sources']=json.dumps({'workspace/portal_realtime_v3_3.html':'old HTML','model.py':'old source'})
        cp=f.create_group('checkpoints/saved');cp.attrs.update(frame=0,time=.25,steps=7)
        for name in ['q','v','state']:cp[name]=np.zeros((2,4))
        f.create_dataset('trajectory/time',data=[.25,.5],maxshape=(None,))

with tempfile.TemporaryDirectory(prefix='resume-',dir=HERE/'validation') as folder:
    for i,sources in enumerate([True,False]):
        path=Path(folder)/f'{i}.h5';fixture(path,sources);solver=Solver();result=Results(path,solver,resume=True)
        assert solver.restored[1:]==(.25,7) and len(result.f['trajectory/time'])==1
        result.f.close()
    path=Path(folder)/'mismatch.h5';fixture(path,config={'test':2})
    try:Results(path,Solver(),resume=True)
    except ValueError as e:assert 'config/material mismatch' in str(e)
    else:raise AssertionError('Mismatched checkpoint arrays/config were accepted')
report=dict(changedSourcesAllowed=True,missingSourceRecordAllowed=True,configMismatchRejected=True,productionCheckpointsModified=False)
(HERE/'validation/resume-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)
