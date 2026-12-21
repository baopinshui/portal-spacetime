"""Check the retained v4 run. Optionally reproduce the first surface stop."""
from pathlib import Path
import argparse,json,tempfile
import numpy as np
from solver import Config,Mesh,Solver,CAUSAL_MODEL,cp
from adaptive_io import load_checkpoint,Spacetime


def check(folder):
    result=[]
    with Spacetime(folder) as st:
        for file in sorted(folder.glob('checkpoint_*.npz')):
            n,info,state=load_checkpoint(file)
            assert info['model']==CAUSAL_MODEL
            c=Config(**info['config'])
            mesh=Mesh(c).adapt(*info['axes_xy'])
            s=Solver(c,state,n,mesh=mesh,cut=True,causal=True)
            d=s.diagnostics(state['metric'],stride=1)
            assert d['face_impedance_min']>0 and d['edge_margin_min']>0
            d.update(step=n,tau=n*mesh.dt)
            result.append(d)
            print(n,*[f'{d[k]:.5g}' for k in ('constraint_rms','source_rms','constraint_over_source',
                    'max_delta_g','gauge_rms','face_impedance_min','face_traction_max')],flush=True)
            del s
            cp.get_default_memory_pool().free_all_blocks()
        assert st.reader.last==n
        e=st.reader.frame(n)-state['metric']
        assert abs(e[:10]).max()<1.e-8 and abs(e[10:]).max()<1.e-6
        def ray(substeps):
            return st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=substeps)
        a,b=ray(4),ray(8)
        assert b.xyz[-1,0]<-np.pi/2
        r=dict(endpoint=b.xyz[-1].tolist(),frequency=float(b.frequency[-1]),
               null4=float(abs(a.null).max()),null8=float(abs(b.null).max()),
               direction_change=float(np.linalg.norm(a.direction[-1]-b.direction[-1])),
               frequency_change=float(abs(a.frequency[-1]/b.frequency[-1]-1)))
        print(r)
    return dict(checkpoints=result,last_errors=[float(abs(x).max()) for x in (e[:10],e[10:])],ray=r)


def check_stop(folder):
    """Run short temporary branches twice and check the last good step exactly."""
    from production import Policy,evolve
    start,info,state=load_checkpoint(folder)
    assert start==360 and info['model']==CAUSAL_MODEL
    c,p=Config(**info['config']),Policy(**info['policy'])
    def branch(path,raw,steps):
        return evolve(c,p,path,steps,restart=(start,info,state),wall=210,raw=raw,window=8,
                      check_every=2,stride=2,checkpoint_every=56,tol=1.e-8,reserve=1024**3)
    with tempfile.TemporaryDirectory(prefix='verify_stop_',dir=folder.parent) as tmp:
        exits=[]
        for raw in (False,True):
            path=Path(tmp)/('lossless' if raw else 'compressed')
            out=branch(path,raw,48)
            n,_,last=load_checkpoint(path)
            assert n==out['last']==365 and out['event']['code']==15
            assert out['event']['step']==366 and out['event']['impedance']<0.
            assert not list(path.rglob('*.part'))
            with Spacetime([folder,path]) as st:
                assert st.reader.last==n
                e=abs(st.reader.frame(n)-last['metric'])
                out.update(last_published=n,g_error=float(e[:10].max()),dt_error=float(e[10:].max()))
                assert (not raw or not e.any()) and out['g_error']<1.e-8 and out['dt_error']<1.e-6
            exits.append((out,last))
        path=Path(tmp)/'direct'
        direct=branch(path,True,n-start)
        assert direct['last']==n and direct['event'] is None
        target=load_checkpoint(path)[2]
        for out,last in exits:
            for field in ('metric','material'):
                np.testing.assert_array_equal(target[field].view('u8'),last[field].view('u8'))
        return dict(exits[0][0],raw_stop=exits[1][0],matches_direct_bitwise=True)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--stop',action='store_true',help='Run temporary continuations from step 360')
    root=Path(__file__).resolve().parent
    name,fn=('v4_stop.json',check_stop) if args.parse_args().stop else ('v4_checkpoint_checks.json',check)
    (root/name).write_text(json.dumps(fn(root/'sample_v4'),indent=2)+'\n')
