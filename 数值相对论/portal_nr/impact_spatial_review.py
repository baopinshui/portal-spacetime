"""Independent weak comparison of actual spacetime impact measures.

No smoothing in the evolution. Compare cumulative impulse at every event
and tensor products of fixed physical hat functions at the contact point.
The two signed phases, and internal and cross-bank hits, are kept apart.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_elastic_trial as trial
else:
    import impact_elastic_trial as trial


class Events:
    def __init__(self):
        self.parts=[[],[]]

    def __call__(self,m,t,dt,left,right):
        for k,half in enumerate((left,right)):
            for j,r in enumerate(half):
                e=r['events']
                if not len(e):continue
                w=(2*j-1)*e[:,11]*e[:,10]/m.pair.h**2
                w[r['same_side']]=0.
                if abs(w.sum()-r['impulse'])>1.e-12*np.abs(w).sum():
                    raise ArithmeticError('event sum disagrees with the delivered impulse')
                x=.5*np.einsum('ij,ijk->ik',abs(e[:,4:8]),e[:,13:].reshape(-1,4,3))
                self.parts[j].append(np.column_stack((t+.5*k*dt+e[:,12],x,w)))

    def arrays(self):
        return [np.concatenate(p) if p else np.empty((0,5)) for p in self.parts]


class WorkEvents(Events):
    """Physical deposition diagnostic for a material-only control.

    Accumulate the work at the actual drift centroids and at each
    common event independently of the conservative gravitational row.
    The two phases are stored separately so that cancellation is visible.
    """
    def __init__(self,origin,shape,h):
        super().__init__()
        self.h=h
        self.origin=np.asarray(origin,float)
        self.power=np.zeros((2,*shape,4,4))
        self.samples=[]

    def __call__(self,m,t,dt,left,right):
        if __package__:from . import impact_projection as projection
        else:import impact_projection as projection
        super().__call__(m,t,dt,left,right)
        for half in (left,right):
            for j,r in enumerate(half):
                e=r['events']
                if not len(e):continue
                x=.5*np.einsum('ij,ijk->ik',abs(e[:,4:8]),e[:,13:].reshape(-1,4,3))
                w=r['event_work']
                for y,v in ((r['event_centers'],-w),(x,w.sum(axis=1))):
                    weights=np.zeros((v.size,4,4))
                    weights[:,0,0]=v.ravel()/self.h**3
                    projection.scatter(self.power[j],np.ascontiguousarray(y).reshape(-1,3),
                                       self.h,self.origin,weights)
        a=self.power[...,0,0]
        z=a.sum(0)
        k=np.unravel_index(abs(z).argmax(),z.shape)
        self.samples.append(dict(t=t+dt,peak=float(abs(z[k])),phase=abs(a).max(axis=(1,2,3)).tolist(),
                                 point=(self.origin+self.h*np.asarray(k)).tolist(),
                                 integral=float(z.sum()*self.h**3)))


def _hats(a,scale):
    q=a[:,:4]/np.asarray(scale)
    ids=np.floor(q).astype(np.int64)
    u=q-ids
    # Encode the lower corner once. The occupied cells are usually
    # orders of magnitude fewer than the repeated contact events.
    if not len(ids):return {}
    lo=ids.min(axis=0)
    shape=tuple(ids.max(axis=0)-lo+2)
    from math import prod
    if prod(map(int,shape))>np.iinfo(np.intp).max:
        corners,index=np.unique(ids,axis=0,return_inverse=True)
    else:
        flat=np.ravel_multi_index(tuple((ids-lo).T),shape)
        cells,index=np.unique(flat,return_inverse=True)
        corners=np.array(np.unravel_index(cells,shape)).T+lo
    out={}
    for d in np.ndindex((2,)*4):
        w=a[:,4]*np.prod(np.where(d,u,1.-u),axis=1)
        for key,val in zip(map(tuple,corners+d),np.bincount(index.ravel(),weights=w)):
            out[key]=out.get(key,0.)+val
    return out


def _projected(l,r,norm):
    """Sum the signed measure before taking the norm on each projection."""
    labels='txyz'
    out={}
    for name in ('t','x','y','z','xyz','tx','ty','tz'):
        axes=tuple(labels.index(v) for v in name)
        z={}
        for table,sign in ((l,1.),(r,-1.)):
            for key,value in table.items():
                q=tuple(key[k] for k in axes)
                z[q]=z.get(q,0.)+sign*value
        out[name]=float(sum(abs(w) for w in z.values())/norm)
    return out


def compare(a,b,t,scale=(6.e-5,.003,.025,.0003),*,projections=False):
    """Dimensionless L1 distances. b is the finer reference."""
    a,b=[p[(p[:,0]<=t)&(p[:,4]!=0.)] for p in (a,b)]
    norm=np.abs(b[:,4]).sum()
    if not norm or t<=0.:raise ValueError('need nonzero reference impacts before the sample')
    z=np.vstack((a[:,[0,4]],b[:,[0,4]]*[1.,-1.]))
    z=z[z[:,0].argsort()]
    dt=np.diff(z[:,0],append=t)
    integ=dt@np.abs(np.cumsum(z[:,1]))
    l,r=(_hats(p,scale) for p in (a,b))
    weak=sum(abs(l.get(k,0.)-r.get(k,0.)) for k in l.keys()|r.keys())
    result=dict(impulses=[float(p[:,4].sum()) for p in (a,b)],
                total=float(abs(z[:,1].sum())/norm),cumulative=float(integ/(t*norm)),
                spacetime=float(weak/norm),events=[len(a),len(b)])
    if projections:result['projections']=_projected(l,r,norm)
    return result


def layout(n,mode='depth',angle=60.,scale=1.3,power=.85,scheme='cap'):
    # Preserve the end labels, including the turn of the inner wall.
    a=trial.folded(.0012/n)
    f=n/4 if mode=='all' else 1.
    return replace(a,corner_scheme=scheme,inclination=np.deg2rad(angle),
                   radial_scale=scale/f**power,radial_power=power,positive=round(8*f),
                   wall=round(4*f),wall_spacing=.0003/f,tangent=.010/f,negative=round(28*f))


def run(mesh,times,cfl,out,pair=None,*,observer=None,thermal=False,heat_rate=.25,heat_length=None,compact=False):
    evt=Events() if observer is None else observer
    data=trial.run(mesh,target=times,cfl=cfl,observer=evt,pair=pair,thermal=thermal,heat_rate=heat_rate,heat_length=heat_length)
    data.pop('events')
    data.pop('event_columns')
    data.update(columns=['ct','x','y','z','Jz'])
    if compact:
        target=Path(out).with_suffix('.npz')
        if target==Path(out) or Path(out).exists():raise ValueError('need an unused summary path')
        with target.open('xb') as f:np.savez_compressed(f,*evt.arrays())
        data['event_file']=target.name
    else:data['events']=[x.tolist() for x in evt.arrays()]
    if isinstance(evt,WorkEvents):data['relocated_work']=evt.samples
    with Path(out).open('x') as fp:json.dump(data,fp,allow_nan=False)
    return data


def read(path):
    path=Path(path)
    case=json.loads(path.read_text())
    if 'events' not in case and 'failure' not in case:
        with np.load(path.with_suffix('.npz'),allow_pickle=False) as f:
            events=[f['arr_0'],f['arr_1']]
        if any(x.ndim!=2 or x.shape[1]!=5 or not np.isfinite(x).all() for x in events):
            raise ValueError('invalid phase event table')
        if list(map(len,events))!=case['samples'][-1]['n']:
            raise ValueError('event count disagrees with the thermal record')
        case['events']=events
    return case


def through_sample(data,sample,j):
    """Exclude impulses at the start of the *next* drift on the same clock."""
    e=np.asarray(data['events'][j],float).reshape(-1,5)
    t=sample['t']
    if 'n' not in sample:return e[e[:,0]<=t]
    n=sample['n'][j]
    if not 0<=n<=len(e):raise ValueError('invalid event record boundary')
    e=e[:n]
    if len(e) and e[-1,0]>t:
        if e[-1,0]-t>4.*np.spacing(t):raise ValueError('contact event after sample')
        # A rounded half-step endpoint belongs to the completed drift.
        e=e.copy()
        e[e[:,0]>t,0]=t
    return e


def review(paths,*,projections=False):
    data=[read(f) for f in paths]
    if any('failure' in v or not v['samples'] for v in data):
        raise ValueError('incomplete trial')
    def chart(v):
        # Earlier samples already encode this in the transverse label axis.
        return v.get('chart','central' if v['mesh']['tangent'] else 'outer')
    for a,b in zip(data,data[1:]):
        if any(a.get(k)!=b.get(k) for k in ('heat_rate','heat_length','heat_stencil')) or a.get('thermal',False)!=b.get('thermal',False):
            raise ValueError('different material laws are not a mesh refinement')
        if chart(a)!=chart(b):raise ValueError('incompatible chart clocks')
        if len(a['samples'])!=len(b['samples']):raise ValueError('supply common sample times')
        for r,s in zip(a['samples'],b['samples']):
            if r['t']!=s['t']:raise ValueError('supply common sample times')
            yield dict(t=r['t'],depth=[x['mesh']['depth'] for x in (a,b)],
                       errors=[compare(through_sample(a,r,j),through_sample(b,s,j),
                                       s['t'],projections=projections) for j in range(2)])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',type=Path,nargs='+')
    p.add_argument('--layers',type=int,nargs='+')
    p.add_argument('--times',type=float,nargs='+',default=[.00006,.00012,.00018])
    p.add_argument('--mode',choices=('depth','all'),default='depth')
    p.add_argument('--angle',type=float,default=60.)
    p.add_argument('--scale',type=float,default=1.3)
    p.add_argument('--power',type=float,default=.85)
    p.add_argument('--cfl',type=float,default=.2)
    p.add_argument('--projections',action='store_true')
    a=p.parse_args()
    if a.layers:
        if len(a.files)!=len(a.layers) or any(f.exists() for f in a.files):
            p.error('use one new file per layout')
        for n,f in zip(a.layers,a.files):run(layout(n,a.mode,a.angle,a.scale,a.power),a.times,a.cfl,f)
    for row in review(a.files,projections=a.projections):print(json.dumps(row,allow_nan=False))
