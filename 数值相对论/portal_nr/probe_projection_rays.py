"""Measure the effect of one half projection in the v6 step-950 experiment.

In-memory FP64 fields, production collar interpolation, atlas RK4. A free
branch is a sensitivity control, not a known exact solution.
"""
import argparse
import gc
import json
from pathlib import Path
import numpy as np
import adaptive_io
import atlas_replay
from compare_projection import branch, pr


def snapshots(checkpoint):
    frames={}
    def capture(pj,local,frame,dt,*,amount):
        assert local.s.step==952 and not local.pending
        frames['before']=local.s.U.get()
        event=pj.project(local,frame,dt,amount=amount)
        assert event['status']=='applied'
        frames['after']=local.s.U.get()
        return event

    def run(last,amount):
        start,old,state=pr.load_checkpoint(checkpoint)
        assert start==950 and old['restart_phase']=='synchronized'
        report,field,_=branch(start,old,state,last,4,amount,None,sample_all=True,correct=capture)
        assert all(not r['midpoint'] for r in report['rows'])
        return old,report,field

    def release():
        gc.collect()
        pr.cp.get_default_memory_pool().free_all_blocks()

    old,half,frames['half']=run(953,.5)
    release()
    _,free,frames['free']=run(953,0.)
    release()
    _,common,frames['left']=run(951,0.)
    release()
    clock=lambda run:[row['t'] for row in run['rows']]
    assert clock(half)==clock(free) and clock(common)==clock(free)[:2]
    np.testing.assert_allclose(half['rows'][1]['constraints']['norm'],
                               common['rows'][1]['constraints']['norm'],rtol=1.e-13)
    np.testing.assert_allclose(half['corrections'][0]['before']['norm'],
                               free['rows'][2]['constraints']['norm'],rtol=1.e-13)
    tau=np.array(clock(half)[1:])/old['h_m']
    return old,frames,tau,half['corrections'][0]


class MemoryGrid(adaptive_io._GridReader):
    def __init__(self,info,frames):
        self.info,self.frames=info,frames
        self.ds,self.origin=info['spacing'],info['origin']
        self.shape=frames[0].shape
        self.axes=adaptive_io._axes(info,self.shape)

    def _values(self,step,idx,anchor):
        i,j,k=idx
        return np.take(self.frames[step][:,i-1:i+3,j-1:j+3],np.arange(k-1,k+3),axis=-1,mode='wrap')


class MemoryReader(adaptive_io.ArchiveReader):
    def __init__(self,info,frames,tau):
        self.first,self.last,self.knots=0,2,tau
        self.grid=MemoryGrid(info,frames)

    def _select(self,i):
        return self.grid


class Collar(atlas_replay.Spacetime):
    def __init__(self,info,frames,tau):
        self.reader=MemoryReader(info,frames,tau)
        self.t_min,self.t_max=tau[0],tau[-1]
        self.D,self._cut=info['D'],info['atlas']['cut']


def anchors(info,frames,tau,event):
    x,y=map(np.asarray,info['axes_xy'])
    z0,dz=info['origin'][3],info['spacing'][3]
    dt=tau[1]-tau[0]
    peak=np.zeros((3,*frames['before'].shape[1:]))
    for j in range(10):
        dg=frames['after'][j]-frames['before'][j]
        dv=frames['after'][j+10]-frames['before'][j+10]
        for a,b in zip(peak,(dg,dv,1.5*dg/dt-.25*dv)):
            np.maximum(a,np.abs(b),out=a)
    labels=['max_delta_g','max_delta_v','hermite_midpoint_delta_v']
    centers={}
    for label,field in zip(labels,peak):
        i,j,k=np.unravel_index(field.argmax(),field.shape)
        assert np.isclose(field[i,j,k],event[label],rtol=1.e-10,atol=1.e-12)
        p=(float(x[i]),float(y[j]),float(z0+dz*k))
        centers[p]=centers.get(p,[])+[label]
    # Include the immediate surroundings of the worst time-slope change.
    i,j,k=np.unravel_index(peak[2].argmax(),peak[2].shape)
    for a,b in [(-1,0),(1,0),(0,-1),(0,1)]:
        centers.setdefault((float(x[i+a]),float(y[j+b]),float(z0+dz*k)),['neighbor'])
    for p in [(0.,0.,0.),(.7,.4,3*dz),(-1.,-.8,12*dz),(1.43,1.42,57*dz)]:
        centers.setdefault(p,['control'])
    return centers


def compare(a,b):
    angle=np.arctan2(np.linalg.norm(np.cross(a.direction[-1],b.direction[-1])),
                     a.direction[-1]@b.direction[-1])
    return dict(angle_rad=float(angle),
                relative_frequency=float(abs(a.frequency[-1]/b.frequency[-1]-1.)),
                chart_position=float(np.linalg.norm(a.xyz[-1]-b.xyz[-1])))


def probe(info,frames,tau,event):
    projected=Collar(info,[frames['left'],frames['after'],frames['half']],tau)
    free=Collar(info,[frames['left'],frames['before'],frames['free']],tau)
    points=anchors(info,frames,tau,event)
    directions=np.vstack([np.eye(3),-np.eye(3),2*np.indices((2,2,2)).reshape(3,-1).T-1])
    rows=[]
    continuity=np.zeros(5)
    for p,labels in points.items():
        at=projected.at(tau[1],*p)
        for side in tau[::2]:
            near=projected.at(np.nextafter(tau[1],side),*p)
            continuity=np.maximum(continuity,np.abs(near-at).max(axis=(1,2)))
        for d in directions:
            def trace(st,n):
                ray=st.backtrace(tau[-1],p,d,until=tau[0],substeps=n,observer='normal')
                assert (ray.sheet==-1).all() and ray.tau[n]==tau[1]
                return ray
            a,b=trace(projected,8),trace(free,8)
            c,e=trace(projected,4),trace(free,4)
            rows.append(dict(xyz=p,selection=labels,direction=d.tolist(),
                         difference=compare(a,b),half_4_vs_8=compare(c,a),
                         free_4_vs_8=compare(e,b),
                         max_null_8=float(max(np.abs(r.null/r.frequency**2).max() for r in [a,b]))))
        print('tested',labels,p,flush=True)
    summary={}
    for key in ('difference','half_4_vs_8','free_4_vs_8'):
        summary[key]={}
        for name in rows[0][key]:
            data=np.array([row[key][name] for row in rows])
            summary[key][name]=dict(median=float(np.median(data)),max=float(data.max()))
    summary['max_null_8']=max(row['max_null_8'] for row in rows)
    summary['knot_delta_g_dt_dx_dy_dz']=continuity.tolist()
    summary['rays']=len(rows)
    return dict(summary=summary,step=952,t=(tau*info['h_m']).tolist(),event=event,rows=rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('checkpoint',type=Path)
    ap.add_argument('--json',type=Path,required=True)
    args=ap.parse_args()
    if args.json.exists():raise FileExistsError(args.json)
    data=probe(*snapshots(args.checkpoint))
    with args.json.open('x',encoding='utf8') as f:
        json.dump(data,f,indent=2,allow_nan=False)
    print(json.dumps(data['summary']))
