"""Whole-bank observables, independent of contact feature numbering.

Axes: phase, bank, component. Incoming axial canonical momentum sets
the positive reference weights. These are Lagrangian averages over a
fixed patch, not observables at infinity or the mass of the whole gate.
"""
import argparse
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_spatial_review as spatial
else:
    import impact_spatial_review as spatial


def motion(m,D,dP):
    w=m.vol*np.abs(m.p0[...,2])
    norm=w.sum(axis=(2,3,4))
    if not (norm>0.).all():raise ValueError("empty incoming bank")
    p=(m.vol[...,None]*dP).sum(axis=(2,3,4))/m.pair.h**2
    center=(w[...,None]*D).sum(axis=(2,3,4))/norm[...,None]
    return dict(momentum_change=p.tolist(),incoming_weight=(norm/m.pair.h**2).tolist(),
                mean_displacement_m=center.tolist())


def moments(events):
    w=abs(events[:,4])
    total=float(w.sum())
    if not total>0.:raise ValueError('empty contact signal')
    q=events[:,:4]
    mean=w@q/total
    rms=np.sqrt(w@np.square(q-mean)/total)
    return dict(absolute_J=total,net_J=float(events[:,4].sum()),
                mean_ct_xyz_m=mean.tolist(),width_ct_xyz_m=rms.tolist())


class Observer:
    """Online moments in each local chart, one record per sync interval."""
    def __init__(self):
        self.n=np.zeros(2,dtype=np.int64)
        self.total=np.zeros(2)
        self.net=np.zeros(2)
        self.center=np.zeros((2,4))
        self.scatter=np.zeros_like(self.center)

    def add(self,j,e):
        self.n[j]+=len(e)
        w=abs(e[:,4])
        b=w.sum()
        if not b:return
        self.net[j]+=e[:,4].sum()
        a=self.total[j]
        q=e[:,:4]
        mean=w@q/b
        d=mean-self.center[j]
        self.scatter[j]+=w@np.square(q-mean)+(a*b/(a+b))*np.square(d)
        self.center[j]+=d*(b/(a+b))
        self.total[j]+=b

    def __call__(self,m,t,dt,left,right):
        batch=spatial.Events()
        batch(m,t,dt,left,right)
        for j,parts in enumerate(batch.parts):
            for array in parts:self.add(j,array)

    def records(self):
        return [dict(events=int(self.n[j]),absolute_J=float(w),net_J=float(self.net[j]),
                     mean_ct_xyz_m=self.center[j].tolist() if w else None,
                     width_ct_xyz_m=np.sqrt(self.scatter[j]/w).tolist() if w else None)
                for j,w in enumerate(self.total)]


def _load(path,sector):
    path=Path(path)
    if path.is_dir():
        arrays=[[],[]]
        samples=[]
        with (path/'steps.jsonl').open() as f:
            for line in f:
                row=json.loads(line)
                if 'events' not in row:
                    raise ValueError('local impulse comparison needs a full event history')
                part=row['children'][sector]
                for dest,src in zip(arrays,row['events'][sector]):
                    dest.append(np.array(src).reshape(-1,5))
                samples.append(dict(t=part['t'],stored_heat=part['stored_heat'],
                                    n=[sum(map(len,bank)) for bank in arrays],
                                    motion=part.get('motion')))
        return dict(samples=samples,events=[np.concatenate(q) for q in arrays],
                    chart=('outer','central')[sector],source='coupled')
    a=spatial.read(path)
    if 'failure' in a:raise ValueError(f'incomplete sample {path}')
    a['source']='local'
    return a


def signed_history(a,b,t,ref):
    """Exact L1 in time for the cumulative *net* axial impulse.

    Use the union of all event times. Duration-zero differences between
    simultaneous opposite impulses therefore have no effect.
    """
    events=[]
    for k,data in enumerate((a,b)):
        for table in data['events']:
            e=np.asarray(table).reshape(-1,5)
            e=e[(e[:,0]<=t)&(e[:,4]!=0.)]
            events.append(np.column_stack((e[:,0],(1-k)*e[:,4],k*e[:,4])))
    e=np.concatenate(events)
    e=e[np.argsort(e[:,0],kind='stable')]
    dt=np.diff(e[:,0],append=t)
    signal=np.cumsum(e[:,1:],axis=0)
    delta=abs(signal[:,0]-signal[:,1])@dt
    norm=abs(signal[:,1])@dt
    return dict(cumulative_signed_relative=float(delta/norm) if norm else None,
                cumulative_signed_per_unsigned=float(delta/(t*ref)))


def compare(a,b,*,all_times=False):
    """Keep the original signed and unsigned denominators visible.

    Heat is proper internal energy. Only the signed canonical impulse
    can be combined across the two phases in the common coordinates.
    """
    if a['chart']!=b['chart']:raise ValueError('different contact clocks')
    sa,sb=({s['t']:s for s in run['samples']} for run in (a,b))
    times=sorted(sa.keys() & sb.keys())
    if not times or times[-1]!=max(sa) or times[-1]!=max(sb):
        raise ValueError('supply a common final time')
    rows=[]
    for t in times if all_times else times[-1:]:
        phases=[]
        left,right=dict(events=[]),dict(events=[])
        for j in range(2):
            x,y=spatial.through_sample(a,sa[t],j),spatial.through_sample(b,sb[t],j)
            left['events'].append(x)
            right['events'].append(y)
            x,y=[z[(z[:,0]<=t)&(z[:,4]!=0.)] for z in (x,y)]
            if not len(x) or not len(y):raise ValueError('missing nonzero contact events')
            A,B=moments(x),moments(y)
            H=[r[t]['stored_heat'][j] for r in (sa,sb)]
            if min(H)<=0.:raise ValueError('missing stored heat')
            part=spatial.compare(x,y,t)
            part.update(moments=[A,B],heat=H,heat_relative=abs(H[0]/H[1]-1.),
                        center_shift_m=(np.array(A['mean_ct_xyz_m'])-B['mean_ct_xyz_m']).tolist(),
                        width_change_m=(np.array(A['width_ct_xyz_m'])-B['width_ct_xyz_m']).tolist())
            phases.append(part)
        net=np.sum([p['impulses'] for p in phases],axis=0)
        ref=sum(p['moments'][1]['absolute_J'] for p in phases)
        row=dict(t=t,phases=phases,signed_sum=net.tolist(),signed_difference_per_unsigned=abs(net[0]-net[1])/ref,
                 signed_relative=abs(net[0]/net[1]-1.) if net[1] else None)
        row.update(signed_history(left,right,t,ref))
        if sa[t].get('motion') and sb[t].get('motion'):
            row['motion']=[sa[t]['motion'],sb[t]['motion']]
        rows.append(row)
    return rows


def review(first,second,*,sector=1,all_times=False):
    a,b=(_load(p,sector) for p in (first,second))
    return dict(files=[str(first),str(second)],chart=a['chart'],sources=[a['source'],b['source']],
                comparisons=compare(a,b,all_times=all_times))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path)
    p.add_argument('second',type=Path)
    p.add_argument('--outer',action='store_true')
    p.add_argument('--all-times',action='store_true')
    a=p.parse_args()
    print(json.dumps(review(a.first,a.second,sector=0 if a.outer else 1,all_times=a.all_times),
                     allow_nan=False,indent=2))
