"""Convergence on aligned grids. Same coordinates, time and non-axisymmetric data.
The optional --out writes a small machine-readable diagnostic, never the raw mesh.
"""
import argparse,json
from pathlib import Path
from time import perf_counter
import numpy as np
from solver import Config,Solver,cp
from run import summary


def rms(a):
    return float(np.sqrt(np.mean(a*a)))


def run_level(r,pad_cells=16,static=False):
    q=Config(sx=16*r,sy=16*r,nz=12*r,amp=0. if static else .008,radius=1.17,
             cx=.18,cy=-.09,pad=pad_cells*np.pi/16-1.e-6,dt=.0224/r)
    s=Solver(q)
    print('level',r,s.mesh.shape,'static',static,flush=True)
    reports=[]
    samples=[]
    start=perf_counter()
    for i in range(161):
        if i in (0,40,80,120,160):
            f=s.U.get()
            m=s.M.get()
            # Use the same set of collocation points for comparing solution fields.
            # Use a subsample of the native grid including collars for constraints.
            d=s.diagnostics(f,stride=r)
            d.update(summary(f,s.mesh))
            d.update(step=i*r,tau=i*r*q.dt,
                face_x=float(abs(m[0,0,[0,-1]]-m[0,1,[0,-1]]).max()),
                face_y=float(abs(m[1,0,:,[0,-1]]-m[1,1,:,[0,-1]]).max()))
            if static:
                assert max(d['max_delta_g'],d['constraint_max'],d['velocity'])<1.e-11
            print(i, [round(d[k],10) for k in ('max_delta_g','strain_frob','gauge_rms','constraint_rms',
                     'outer_peak','face_x','face_y')], f'{perf_counter()-start:.2f}s',flush=True)
            delta=(pad_cells-16)*r
            assert delta>=0
            cut=slice(delta,-delta or None,r)
            v=f[:,cut,cut,::r].copy()
            samples.append(dict(metric=v[:10],dt_metric=v[10:],
                     displacement=m[:3,:,::r,::r,::r].copy(),velocity=m[3:,:,::r,::r,::r].copy()))
            reports.append(d)
            del f,m
        if i<160:
            for j in range(r):s.evolve()
    return reports,samples


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    out={'description':'columns: metric, dt, displacements, velocities restricted to the 16x16x12 material grid or equivalent collar; full component RMS'}
    def update():
        if args.out:args.out.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    out['static']=run_level(1,static=True)[0]
    update()
    sol=[]
    for r in (1,2,4):
        result,data=run_level(r)
        sol.append(data)
        out['level'+str(r)]=result
        update()
        cp.get_default_memory_pool().free_all_blocks()
    out['differences']=[]
    for i,(a,b,c) in enumerate(zip(*sol)):
        row={}
        for key in a:
            coarse,fine=rms(a[key]-b[key]),rms(b[key]-c[key])
            row[key]=dict(coarse=coarse,fine=fine,order=float(np.log2(coarse/fine)) if coarse and fine else None)
        out['differences'].append(row)
        print(i,row,flush=True)
    update()
    for r in (1,2,4):
        d=out['level'+str(r)][-1]
        assert d['face_x']>0 and d['face_y']>0 and min(d['vacuum_xminus'],d['vacuum_xplus'])>0
    for key in ('constraint_rms','gauge_rms'):
        assert out['level4'][-1][key]<out['level2'][-1][key]<out['level1'][-1][key],key
    assert all(a['fine']<a['coarse'] for a in out['differences'][-1].values())


if __name__=='__main__':main()
