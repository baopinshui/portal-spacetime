"""Short three-grid and boundary displacement experiments, no long-run output."""
from time import perf_counter
from pathlib import Path
import json
import numpy as np
from adaptive import Policy,build,remap,guard_peak
from solver import Config,Solver,cp


def experiment(r,extra=0.,static=False,fixed=False):
    c=Config(sx=16*r,sy=16*r,nz=12*r,amp=0 if static else .008,
             radius=1.17,cx=.18,cy=-.09,dt=.0224/r,pad=1.3+extra)
    p=Policy(epoch=40*r)
    state=old=None
    reports=[]
    start=perf_counter()
    for i in range(4):
        j=40*r*i
        mesh=build(c,p,j,old,None if state is None else state['metric'],through=160*r if fixed else None)
        s=Solver(c,remap(state,old,mesh),j,mesh=mesh,cut=True)
        state=None
        top=0.
        for k in range(40*r):
            s.evolve()
            top=max(top,guard_peak(s.U.get()))
        state=s.snapshot()
        f,m=state['metric'],state['material']
        old=mesh.info
        d=s.diagnostics(f,stride=r)
        d.update(shape=mesh.shape,splits=old['splits'],clearance=old['clearance'],
                 tau=s.step*c.dt,guard_peak=top,elapsed=perf_counter()-start)
        print(r,i,mesh.shape,d['splits'],*[f'{d[k]:.5g}' for k in
            ('max_delta_g','constraint_rms','strain_frob','guard_peak','elapsed')],flush=True)
        reports.append(d)
        del s
        cp.get_default_memory_pool().free_all_blocks()
    x,y=mesh.ox,mesh.oy
    core=f[:,x:-x:r,y:-y:r,::r].copy()
    return reports,dict(g=core[:10],dt_g=core[10:],u=m[:3,:,::r,::r,::r],v=m[3:,:,::r,::r,::r]),f,mesh


def compare(a,b):
    return dict(rms=float(np.sqrt(np.mean((a-b)**2))),peak=float(np.max(abs(a-b))))


def main():
    report={}
    def write():
        Path(__file__).with_name('adaptive_check.json').write_text(json.dumps(report,indent=2)+'\n')
    sol=[]
    for r in (1,2,4):
        d,v,_,_=experiment(r)
        sol.append(v)
        report['level'+str(r)]=d
        write()
    a,b,c=sol
    report['core']={}
    for key in a:
        u,v=compare(a[key],b[key]),compare(b[key],c[key])
        report['core'][key]=dict(coarse=u,fine=v,order=np.log2(u['rms']/v['rms']))
    print(report['core'])
    write()
    report['static']=experiment(1,static=True)[0]
    report['further'],b,_,_=experiment(2,extra=1.4)
    report['fixed'],c,_,_=experiment(2,extra=1.4,fixed=True)
    for name,v in [('moved',b),('wide_fixed',c)]:
        report[name]={key:compare(sol[1][key],v[key]) for key in a}
        print(name,report[name])
    write()
    assert max(d['max_delta_g'] for d in report['static'])<1e-12
    assert all(v['order']>0 for v in report['core'].values())
    for k in ('level1','level2','level4','further','fixed'):
        assert max(d['guard_peak'] for d in report[k])<Policy().edge_tol
    assert report['moved']['g']['peak']<1.e-8


if __name__=='__main__':main()
