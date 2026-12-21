"""Read-only short v6 replays from a synchronized FP64 checkpoint.

Use the production RK stages and vetoes. A separate measurement kernel stops
at the definition of the material clock, before the constitutive division.
The probe neither changes the material RHS nor publishes solver states.
"""
import argparse
from pathlib import Path
import json
import gc
import zlib
import numpy as np
import production as pr
from solver import cp
import geometry, rim_transfer, ale, exterior, constraints


def load(path):
    j,old,arrays=pr.load_checkpoint(path)
    assert old['restart_phase']=='synchronized' and 'ale_axes' in old and 'rim' in old
    print('checkpoint',j,pr.time_at(old,j),old['next_dt'],zlib.crc32(arrays['metric']),flush=True)
    return j,old,arrays


def make(saved):
    j,old,state=saved
    c,p=pr.Config(**old['config']),pr.Policy(**old['policy'])
    q=pr.build(c,p,j,old,state['metric'],adaptive_time=True,smart=True,rim_planes=old['rim']['cap'],
               material=state['material'])
    pr.control.plan(q,old,state,j,j,q.info['epoch_stop'])
    assert all(np.array_equal(a,b) for a,b in zip(old['axes_xy'],(q.x,q.y)))
    assert not any(q.info['rim']['added'])
    s=pr.Solver(c,state,j,mesh=q,cut=True,causal=True,warn_surface=True)
    ext=exterior.Exterior(s,old['atlas'],state['exterior'])
    return pr.subcycle.Subcycle(s,ext)


def clock_kernel(q):
    header=q.header+'#define ALE_LABELS\n#define CUT_DUAL\n'+rim_transfer.header(q)+'#define CAUSAL_LAW\n'
    source=Path(__file__).with_name('elastic.cu').read_text(encoding='utf8')
    before,sep,_=source.partition('if(!(s>0.)){atomicCAS(fail,0,5);return;}')
    if not sep:raise ValueError('clock kernel has changed')
    before=before.replace('WBUF(43+i,n)=f[i];','').replace('WBUF(51+k,n)=cell.edge[k];','')
    before=before.replace('heads+GN+', 'heads+')
    # The probe only measures, also at a rejected RK stage. Do not attempt
    # a Lorentzian inverse or evaluate the material if its lapse is invalid.
    before=before[:before.index('if(!spd(spatial,det)')]+before[before.index('double four[4]'):]
    before=before.replace('logVol+=.5*gi[i][j]*v;','').replace('gdot[i][j]=v;','')
    out='''
    WBUF(0,n)=s; WBUF(1,n)=a2; WBUF(2,n)=sd; WBUF(3,n)=G[0][0];
    F3(i) WBUF(i+4,n)=cov[i+1];
    WBUF(7,n)=det;
    WBUF(8,n)=(a2>0. && spd(spatial,det)) ? s/a2 : 2.;
    }'''
    mod=cp.RawModule(code=header+geometry.cuda+before+out,options=('--std=c++17',))
    return mod.get_function('solids')


def item(m,ind):
    return np.array([float(m[(i,*ind)].get()) for i in range(m.shape[0])])


def position(q,M,ind):
    ph,i,j,k=ind
    x,y=ale.labels(q)
    return np.array([x[i],y[j],q.z[k]])+M[:3]


def sample(s,kernel,where,ok):
    q=s.mesh
    buf=cp.empty((9,2,*q.body))
    heads=cp.zeros(4,cp.int32)
    fail=cp.zeros_like(s.fail)
    s.launch(kernel,2*q.mn,(s.U,s.M,buf,heads,s.next,s.coef,fail,np.float64(q.D)))
    flag=int(fail[0].get())
    if flag:raise ValueError(f'probe {flag}')
    indices=[]
    clock=buf[0].get()
    lapse=buf[1].get()
    for array in (clock,buf[8].get(),lapse):
        ind=tuple(int(v) for v in np.unravel_index(array.argmin(),buf.shape[1:]))
        if ind not in indices:indices.append(ind)
    good=where=='completed' and ok
    if good:
        # Compare the measuring kernel with the actual stage, all nodes.
        err=float(np.max(np.abs(clock-s.buf[42].get())))
    out=dict(where=where,bad=int((clock<=0).sum()),bad_lapse=int((lapse<=0).sum()),nodes=[])
    if good:
        out.update(clock_check=err,min_det=float(s.buf[41].min().get()),
                   max_g00=float(s.U[0].max().get())-1,
                   max_slope=max(float(s.U[10:].max().get()),-float(s.U[10:].min().get())),
                   light_CFL=float(s.buf[48].max().get()),gravity_CFL=float(s.monitor[1].max().get()))
    for ind in indices:
        b=item(buf,ind)
        m=item(s.M,ind)
        xyz=position(q,m,ind)
        node=dict(index=ind,phase=1-2*ind[0],xyz=xyz.tolist(),V=m[3:].tolist(),s=b[0],
                  alpha2=b[1],metric_part=b[2],g00=b[3],det_gamma=b[7],
                  vnormal=np.sqrt(1.-b[8]) if b[8]<=1. else None)
        if good:
            acc=item(s.Macc,ind)[3:]/s.dt
            rate=-2*np.dot(b[4:7],acc)
            v=item(s.buf,ind)
            node.update(acc=acc.tolist(),velocity_part=rate,ds=b[2]+rate,detQ=v[41],strain=np.sqrt(v[40]),
                        courant=v[48],sound=np.sqrt(v[47]))
        out['nodes'].append(node)
    return out


def localcheck(s,state,xyz):
    q=s.mesh
    f=state['metric']
    T=s.T.get()
    ix=int(np.argmin(abs(q.x-xyz[0])))
    iy=int(np.argmin(abs(q.y-xyz[1])))
    iz=int(round(xyz[2]/q.dz))%q.c.nz
    x,y=q.x,q.y
    base,grad=geometry.metric(x[:,None],y[None,:],q.D)
    result=dict(nearest=[ix,iy,iz])
    for radius in (0,1,3,5):
        u=np.arange(-radius,radius+1)
        i,j,k=np.meshgrid(ix+u,iy+u,(iz+u)%q.c.nz,indexing='ij')
        residual,source=constraints._points(f,T,q.dx,q.dy,q.dz,x,y,q.D,base,grad,
                                           i.ravel(),j.ravel(),k.ravel(),True,with_source=True)
        def rms(a):return np.sqrt(np.mean(np.sum(a*a,axis=0)))
        a=residual[4:]
        result[str(radius)]=dict(G_T=rms(a),src=rms(source),gauge=rms(residual[:4]),
                  max_abs_G_T=float(abs(a).max()),max_abs_src=float(abs(source).max()))
    return result


def keep_patch(s,row,destination,label):
    # Keep a compact local box around the original failing site for
    # independent interpolation and lapse diagnostics, never a restart.
    ind=(1,33,0,84)
    q=s.mesh
    if q.body!=(65,65,128):raise ValueError('expected the v6 production mesh')
    m=s.M.get()
    xyz=position(q,m[(slice(None),*ind)],ind)
    ix,iy=[int(np.argmin(abs(a-v))) for a,v in zip((q.x,q.y),xyz)]
    z=ind[3]
    X,Y,Z=slice(ix-7,ix+8),slice(iy-7,iy+8),slice(z-4,z+5)
    U=s.U[:10].get()[:,X,Y,Z].copy()
    x,y=ale.labels(q)
    row['patch']=label+'.npz'
    np.savez(destination/row['patch'],U=U,x=q.x[X],y=q.y[Y],z=q.z[Z],D=q.D,
             M=m[:,ind[0],32:35,:2,z],X=x[32:35],Y=y[:2],xyz=xyz)


def trial(saved,divisor,report,intervals=1,patches=None,third=False):
    local=make(saved)
    s=local.s
    q=s.mesh
    dt=s.dt/divisor
    kernel=clock_kernel(q)
    result=dict(divisor=divisor,dt=dt,step=s.step,history=[])
    if third and divisor%3:raise ValueError('exact third requires divisible step count')
    steps=divisor//3 if third else intervals*divisor
    for count in range(steps+1):
        fraction=float(count/divisor)
        try:
            local.stage(check=True)
            s._check('completed')
            local.change_dt(dt)
            row=sample(s,kernel,'completed',True)
            row.update(fraction=fraction)
            if patches:keep_patch(s,row,patches,f'd{divisor}_k{count}')
            if report and not count:
                row['local']=localcheck(s,saved[2],row['nodes'][0]['xyz'])
                d=s.diagnostics(saved[2]['metric'],stride=3,prepared=True)
                row['diagnostics']={k:d[k] for k in ('constraint_rms','constraint_over_source',
                     'gauge_rms','gauge_all','min_det_map','min_clock_sq','max_sound','strain_frob')}
            result['history'].append(row)
            print('ok',divisor,count,row['nodes'][0],flush=True)
            if count==steps:break
            q.info['times'].append(q.info['times'][-1]+s.dt)
            local.evolve(prepared=True,pair=False)
        except FloatingPointError as exc:
            result['fail']=s.event or dict(reason=str(exc))
            print('event',result['fail'],flush=True)
            if result['fail'].get('code') in (4,5):
                row=sample(s,kernel,result['fail']['where'],False)
                frac=0 if row['where']=='completed' else float(row['where'].split()[-1])
                row.update(fraction=fraction+frac/divisor)
                if patches:keep_patch(s,row,patches,f'd{divisor}_bad')
                result['history'].append(row)
                print('bad',divisor,count,row,flush=True)
            break
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('--divisors',type=int,nargs='+',default=[1,2,4,8])
    p.add_argument('--intervals',type=int,default=1)
    p.add_argument('--patches',type=Path)
    p.add_argument('--third',action='store_true',help='end at the original failed RK abscissa')
    args=p.parse_args()
    saved=load(args.path)
    if args.patches:args.patches.mkdir(exist_ok=True)
    result=dict(file=str(args.path),trials=[])
    for i,d in enumerate(args.divisors):
        result['trials'].append(trial(saved,d,i==0 and not args.third,args.intervals,args.patches,args.third))
        args.report.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
        gc.collect()
        cp.get_default_memory_pool().free_all_blocks()


if __name__=='__main__':main()
