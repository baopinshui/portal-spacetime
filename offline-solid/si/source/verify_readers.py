import pathlib,json
import numpy as np,h5py
from hard_reader import state_at,reconstruct,sample as sample_hard
from reader import restore_at,world_events
from coast import prepare,trajectory
HERE=pathlib.Path(__file__).resolve().parent
rows={}
A=np.array([[x,y,z] for x in [-.44,-.2,0,.3,.44] for y in [-.44,0,.44] for z in [-.44,-.1,.44]])
for label in ['near','center','far']:
 p=HERE/'results'/f'hard_{label}_p16_dt240'/'simulation.h5';errors=[]
 with h5py.File(p) as f:
  k=1300;t=f['t'][k];s=state_at(p,t)
  assert np.array_equal(s['elastic'],f['elastic_state'][k]);assert np.array_equal(s['modal_heat'],f['modal_heat'][k])
  assert np.array_equal(s['rigid'],f['rigid_state'][k]+f['rigid_first_order_correction'][k])
 for t in [-5.7,-1.323,.777,10.1,48.,60.]:
  dt=2e-5;qv=sample_hard(p,t,A,True);plus=sample_hard(p,t+dt,A)['q'];minus=sample_hard(p,t-dt,A)['q'];error=float(abs((plus-minus)/(2*dt)-qv['v']).max());errors.append(error)
  assert np.isfinite(qv['stress_Pa']).all() and error<2e-8,(label,t,error)
 rows['hard_'+label]=dict(recovered_saved_state_exact=True,velocity_derivative_error=max(errors),post_end_continuation=True)

for label in ['near','center','far']:
 p=HERE/'results'/f'soft_{label}_n12'/'simulation.h5'
 with h5py.File(p) as f:ts=f['trajectory/tau'][:];tau=float(ts[-2]);q=f['trajectory/q'][-2];v=f['trajectory/v'][-2]
 with restore_at(p,tau,gpu=True) as s:
  error=max(float(abs(s.q-q).max()),float(abs(s.v-v).max()));assert error<2e-12
 rows['soft_'+label]=dict(replay_qv_error=error,continuation=prepare(p))
q=np.array([[.5,0,1.],[-.5,0,-1.]])
X=world_events(2.,q,speed=.4,radius=3,c=299792458.);assert np.isfinite(X).all() and abs(X[:,0]-2).max()<1e-14
(HERE/'reader_verification.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
