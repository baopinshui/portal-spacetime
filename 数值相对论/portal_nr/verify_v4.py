"""Preflight for the causal law. Short, independent 3-D runs without large frame output."""
from pathlib import Path
from time import perf_counter
import argparse,json
import numpy as np
from solver import Solver,Config,cp
from adaptive import Policy,build,remap,guard_peak

HERE=Path(__file__).resolve().parent
PROBES=(0,64,128,160,184,192,200,208,216,224,232,240,248,256)


def run(r,*,nz=None,static=False,sub=1,wide=False,last=256,angles=12):
    # The coarsest vacuum grid needs extra room for finite-difference tails.
    c=Config(sx=16*r,sy=16*r,nz=nz or 12*r,amp=0. if static else .008,
             radius=1.17,cx=.18,cy=-.09,dt=.0224/(r*sub),
             pad=3.24 if wide else {1:2.6,2:1.75,4:1.3}[r])
    if angles<=0 or c.nz%angles:raise ValueError("comparison points must be common to both rings")
    p=Policy(epoch=32*r*sub)
    state=old=None
    samples={}
    data=dict(n=c.sx,nz=c.nz,dt=c.dt,static=static,wide=wide,stats={},grids=[])
    start=perf_counter()
    step=0
    peak=0.
    while step<last*r*sub:
        q=build(c,p,step,old,None if state is None else state['metric'])
        s=Solver(c,remap(state,old,q),step,mesh=q,cut=True,causal=True)
        data['grids'].append([step,*q.shape,*q.info['splits']])
        state=None
        end=min(last*r*sub,q.info['epoch_stop'])
        print('grid',q.shape,'steps',step,end,flush=True)
        for j in range(step,end+1):
            t=str(j//(r*sub))
            collect=(j%(r*sub)==0 and (int(t) in PROBES or int(t)==last) and t not in samples)
            try:
                if j>step:s.evolve(prepared=True)
                s.stage(check=collect)
                s._check('completed state')
                f=s.U.get()
                edge=guard_peak(f)
                if edge>p.edge_tol:raise FloatingPointError(f'edge: {edge}')
                peak=max(peak,edge)
                if collect:
                    d=s.diagnostics(f,stride=r,prepared=True)
                    m=s.M.get()
                    d.update(tau=j*c.dt,guard=edge,
                       split_x=float(abs(m[0,0,[0,-1]]-m[0,1,[0,-1]]).max()),
                       split_y=float(abs(m[1,0,:,[0,-1]]-m[1,1,:,[0,-1]]).max()))
                    data['stats'][t]=d
                    if not static:
                        body=f[:,q.ox:-q.ox:r,q.oy:-q.oy:r,::c.nz//angles].copy()
                        samples[t]=dict(g=body[:10],dt_g=body[10:],
                          u=m[:3,:,::r,::r,::c.nz//angles].copy(),v=m[3:,:,::r,::r,::c.nz//angles].copy())
                    else:samples[t]={}
                    print('probe',t,*[f'{d[k]:.5g}' for k in ('max_delta_g','strain_frob','max_sound',
                        'material_courant','face_impedance_min','edge_margin_min','constraint_rms')],
                        f'{perf_counter()-start:.1f}s',flush=True)
            except FloatingPointError as err:
                data.update(stop=s.event or str(err),last=j-1,tau=(j-1)*c.dt,guard_max=peak)
                print('stop',data['stop'],flush=True)
                return data,samples
        step=end
        old=q.info
        state=s.snapshot(f)
        del s
        cp.get_default_memory_pool().free_all_blocks()
    data.update(stop=None,last=step,tau=step*c.dt,guard_max=peak)
    return data,samples


def difference(a,b):
    diff=a-b
    return dict(rms=float(np.sqrt(np.mean(diff*diff))),peak=float(abs(diff).max()))


def compare(a,b,c=None):
    report={}
    for t in a:
        if t not in b or (c is not None and t not in c):continue
        fields=report[t]={}
        for k in a[t]:
            pair=difference(a[t][k],b[t][k])
            if c is None:
                fields[k]=pair
            else:
                fine=difference(b[t][k],c[t][k])
                order=np.log2(pair['rms']/fine['rms']) if min(pair['rms'],fine['rms']) else None
                fields[k]=dict(coarse=pair,fine=fine,order=order)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite',choices=('resolution','controls','ring'),default='resolution')
    suite=parser.parse_args().suite
    path=HERE/f'v4_{suite}.json'
    out={}
    def save():path.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    def experiment(label,r,**opts):
        out[label],fields=run(r,**opts)
        save()
        cp.get_default_memory_pool().free_all_blocks()
        return fields
    if suite=='resolution':
        series=[experiment(str(16*r),r) for r in (1,2,4)]
        out['aligned']=compare(*series)
        save()
        assert all('200' in x for x in series)
        assert all(v['order']>0 for v in out['aligned']['200'].values())
    elif suite=='ring':
        # Use the production azimuthal resolution, and probe the first surface
        # event just past the nominal horizon. No trajectory archive is written.
        baseline=experiment('24',2,nz=24,angles=8,last=268)
        fine=experiment('128',2,nz=128,angles=8,last=268)
        out['aligned']=compare(baseline,fine)
        save()
        assert '256' in out['aligned']
    else:
        experiment('balanced',1,static=True)
        assert max(d['max_delta_g'] for d in out['balanced']['stats'].values())<1.e-10
        normal=experiment('base',1)
        out['moved_difference']=compare(normal,experiment('moved',1,wide=True))
        out['time_difference']=compare(normal,experiment('half',1,sub=2),experiment('quarter',1,sub=4))
        out['angular_difference']=compare(normal,experiment('angular',1,nz=48))
        save()
        assert out['moved_difference']['200']['g']['peak']<1e-8


if __name__=='__main__':main()
