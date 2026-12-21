import json
import numpy as np,h5py
from scipy.integrate import solve_ivp
from solve import *

def rhs(t,Y,c):
    x,y,s,px,py,ps,proper=Y;z=np.clip((s+L)/(2*L),0,1)
    f=float(smooth(s));df=30*z*z*(1-z)*(1-z)/(2*L) if -L<s<L else 0.
    e=np.sqrt(1+(px*px+py*py+ps*ps)/(c*c))
    # H=c² sqrt(1+p²/c²) + Omega*f*Lz.
    return [px/e-OMEGA*f*y,py/e+OMEGA*f*x,ps/e,-OMEGA*f*py,OMEGA*f*px,-OMEGA*df*(x*py-y*px),1/e]

reports=[]
for c,label in [(1.,'relativistic'),(299792458.,'si')]:
    refs=labels(2);worst=0
    for ref in refs:
        initial=state(ref,START,c)
        sol=solve_ivp(lambda t,y:rhs(t,y,c),(START,3),initial,method='DOP853',rtol=2e-12,atol=2e-13,max_step=.02,dense_output=True)
        assert sol.success
        ts=np.linspace(START,3,137);exact=np.array([state(ref,t,c) for t in ts])
        worst=max(worst,float(abs(exact-sol.sol(ts).T).max()))
    assert worst<2e-10
    path=HERE/'results'/label/'simulation.h5';cfg,ref,final=restore(path)
    with h5py.File(path) as f:assert hashlib.sha256(final.tobytes()).hexdigest()==f['final'].attrs['full_reconstructed_state_sha256']
    # Final map det in proper rest labels is +1/gamma: gluing preserves chirality.
    gamma=cfg['entry_gamma'];target=1/gamma;det_error=0
    for v in refs[::3]:
        J=np.column_stack([(state(v+np.eye(3)[j]*1e-5,3,c)[:3]-state(v-np.eye(3)[j]*1e-5,3,c)[:3])/(2e-5) for j in range(3)])
        # chart orientation is reversed by X reflection; exterior Z reflection restores it.
        det_error=max(det_error,abs(np.linalg.det(J)+target))
    assert det_error<1e-9
    pos,side=world(ref,3,c);assert np.all(side==0)
    pos2,_=world(ref,4,c);coast_error=float(abs(pos2-pos-[0,0,.5]).max());assert coast_error<2e-14
    reports.append(dict(label=label,DOP853_27_particles_137_times_max_error=worst,
                        final_jacobian_abs_error=det_error,world_coast_error=coast_error,
                        final_state_restore_bitwise=True))
result=dict(actual_v3_reference=json.loads((HERE/'v3-reference.json').read_text())['result'],runs=reports)
(HERE/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
