import pathlib,sys,json
import numpy as np,h5py
kind=sys.argv[1];HERE=pathlib.Path(__file__).resolve().parent
if kind in ['rel','soft']:
    sys.path.insert(0,str(HERE/kind))
    import reader
    path=HERE/kind/'results/pilot_n12/simulation.h5'
    with h5py.File(path) as f:
        t=f['trajectory/tau'][:];index=int(np.argmin(abs(t-.4)));target=float(t[index]);q=f['trajectory/q'][index];v=f['trajectory/v'][index]
    with reader.restore_at(path,target,gpu=True) as s:
        error=float(max(abs(s.q-q).max(),abs(s.v-v).max()))
        assert error<1e-11,error
    with reader.restore(path,gpu=True) as s:
        with h5py.File(path) as f:assert np.array_equal(s.y,f['final/state'][:])
        s.advance(s.t+.01,.001);assert np.isfinite(s.y).all()
    from solid import Solid
    with Solid(n=4,radius=-1,spin=.25,speed=0,body_speed=.5,law='causal',params=dict(mu=.18,lam=0.,muv=.1,relax=.4)) as s:
        world=reader.world_events(-3,s.q)[:,1:];gamma=np.sqrt(1-.25) if kind=='rel' else 1
        expected=s.reference*[1,1,gamma]+[3,0,1.5]
        initial_world_error=float(abs(world-expected).max());assert initial_world_error<1e-14
    result=dict(checkpoint_replay_error=error,initial_world_mapping_error=initial_world_error,final_restart=True)
else:
    import hard_reader as reader
    path=HERE/'results/hard_p16_dt480/simulation.h5';A=np.array([[0,0,0],[.44,.44,.44],[-.44,.44,-.44]])
    state=reader.state_at(path,-3);ans=reader.reconstruct(state,A,True)
    assert np.max(abs(ans['strain_body']))==0
    g=np.array([np.cos(-.75),np.sin(-.75)])
    for t in [-.2,1.,24.,25.]:
        s=reader.state_at(path,t);qv=reader.reconstruct(s,A,True);assert np.isfinite(qv['q']).all()
    with h5py.File(path) as f:
        s=reader.state_at(path,24.);err=float(abs(s['elastic']-f['elastic_state'][-1]).max());assert err<1e-18
    t=.1234567;h=1e-6
    q0=reader.sample(path,t-h,A)['q'];q1=reader.sample(path,t+h,A)['q'];v=reader.sample(path,t,A)['v']
    derivative_error=float(abs((q1-q0)/(2*h)-v).max());assert derivative_error<5e-8,derivative_error
    result=dict(final_state_error=err,initial_zero_strain=True,exterior_continuation=True,interpolated_position_velocity_derivative_error=derivative_error)
(HERE/f'verify_reader_{kind}.json').write_text(json.dumps(result,indent=2));print(kind,result)
