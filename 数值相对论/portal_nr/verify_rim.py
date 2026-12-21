"""Local v5/v6 comparison at a real v5 knot, with a bounded CUDA working set.

One synchronous RK3 step on the full ring. Keep the uniform halo and
check that the moving source and the measurement box are separated from
the cut by more than the three-stage stencil radius. This is not a restart format or a long-time evolution driver.
"""
import argparse
import gc
import json
from pathlib import Path
import zipfile
import numpy as np

if __package__:
    from . import adaptive_io, rim_select, rim_checks, rim_prolong
    from .solver import Config, Mesh, Solver, cp
else:
    import adaptive_io, rim_select, rim_checks, rim_prolong
    from solver import Config, Mesh, Solver, cp


def extract(path):
    with np.load(path,allow_pickle=False) as archive:
        meta=json.loads(archive['__portal_checkpoint__'].tobytes())
        material=archive['material']
    info=meta['info']
    if 'rim' in info or not info.get('smart_time'):
        raise ValueError('use an original v5 synchronized checkpoint')
    if info.get('restart_phase')=='dense midpoint':raise ValueError('use a synchronized checkpoint')
    nx,ny,nz=info['material_shape']
    u,v=info['guard']
    ox,oy,_=info['offset']
    # Check the original ZIP CRC, reading just one component at a time.
    with zipfile.ZipFile(path) as archive,archive.open('metric.npy') as stream:
        version=np.lib.format.read_magic(stream)
        if version not in ((1,0),(2,0)):raise ValueError('unexpected metric format')
        header=np.lib.format.read_array_header_1_0 if version==(1,0) else np.lib.format.read_array_header_2_0
        shape,fort,dtype=header(stream)
        if fort or dtype!=np.float64 or list(shape)!=info['shape']:raise ValueError('unexpected metric layout')
        frame=np.empty((20,nx+2*u,ny+2*v,nz))
        for i in range(20):
            row=stream.read(int(np.prod(shape[1:]))*8)
            frame[i]=np.frombuffer(row,dtype).reshape(shape[1:])[ox-u:ox+nx+u,oy-v:oy+ny+v]
        if stream.read(1):raise ValueError('trailing data')
    return meta,frame,material


def run_case(meta,frame,material,cap,dt,stride=2):
    info=meta['info'].copy()
    axes=tuple(np.asarray(axis)[i-g:len(axis)-i+g] for axis,i,g in
               zip(info['axes_xy'],info['offset'],info['guard']))
    info.update(axes_xy=[a.tolist() for a in axes])
    q=Mesh(Config(**info['config']))
    rim=None
    new=axes
    if cap is not None:
        new,rim=rim_select.select(q,axes,info,frame,material,cap)
        q.info['rim']=rim
    if 'ale_axes' in info:q.info['ale_axes']=info['ale_axes']
    q.info.update(smart_time=True,clock=info['clock'])
    q.dt=dt
    q.adapt(*new)
    padding=min(8,min(info['guard'])-5)
    if padding<2:raise ValueError('inadequate test halo')
    U=frame
    for axis,(old,target) in enumerate(zip(axes,new),1):
        U=adaptive_io._insert(U,old,target,axis)
    s=Solver(q.c,dict(metric=U,material=material),step=meta['step'],mesh=q,
             cut=True,causal=True,warn_surface=True)
    out=dict(cap=cap,rim=rim,shape=list(U.shape),device_bytes=int(s.bytes_device))
    for step in range(2):
        s.stage(check=True)
        s._check('comparison stage')
        for axis,lab in enumerate(q.info.get('ale_axes',(q.rx,q.ry))):
            pos=s.M[axis].get()+np.reshape(lab,(1,-1,1,1) if not axis else (1,1,-1,1))
            x,h=(q.x,q.dx) if not axis else (q.y,q.dy)
            if np.max(abs(pos))+5*h>=x[-1]:raise ValueError('insufficient one-step vacuum margin')
        if step==0 and rim and any(rim['added']):
            T=s.T.get()
            out['hermite']=rim_checks.common(U,T,q.info,stride)
            out['correction']=rim_prolong.correct(U,T,q.info,axes)
            del T
            s.U.set(U)
            s.stage(check=True)
            s._check('corrected stage')
        side='after' if step else 'before'
        if step:U=s.U.get()
        T=s.T.get()
        out[side]=rim_checks.common(U,T,q.info,stride)
        out['weighted_'+side]=rim_checks.weighted(U,T,q.info,padding=padding,zstride=stride)
        del T
        if step==0:s.evolve(prepared=True)
    return out


def compare(meta,frame,material,cap=24,stride=2):
    info=meta['info']
    dt=info['next_dt']*.5
    result=dict(step=meta['step'],t=adaptive_io.time_at(info,meta['step'])*info['h_m'],
                delta_t=dt*info['h_m'],stride=stride,cases=[])
    for k in (None,0,cap):
        gc.collect()
        cp.get_default_memory_pool().free_all_blocks()
        case=run_case(meta,frame,material,k,dt,stride)
        result['cases'].append(case)
        print('cap',k,case['shape'],case['before']['constraint_over_source'],
              case['after']['constraint_over_source'],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkpoint',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cap',type=int,default=24)
    p.add_argument('--stride',type=int,default=2)
    a=p.parse_args()
    if min(a.stride,a.cap)<1:p.error('positive arguments required')
    if a.output.exists():p.error('choose a new output file')
    result=compare(*extract(a.checkpoint),cap=a.cap,stride=a.stride)
    with a.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
