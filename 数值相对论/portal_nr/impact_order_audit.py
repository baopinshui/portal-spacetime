"""Replay a saved thermal half drift with alternative candidate orders.

The input snapshot is kept immutable. One permutation is applied to both
the candidate table and its matching orientation history. No clocks are
rounded or offset. Thus shuffling can break equal-clock ties, but cannot
reverse a pair of distinguishable impact times.
"""
import argparse
import json
from pathlib import Path

import numpy as np

if __package__:
    from . import impact_elastic_trace as trace
else:
    import impact_elastic_trace as trace


def read(path):
    """Load the positional arguments of the v14 half-step witnesses."""
    with np.load(path,allow_pickle=False) as data:
        args=[data[f'arr_{i}'] for i in range(12)]
        args[2]=float(args[2])
        args.append(data['arr_12'] if 'arr_12' in data else None)
    return tuple(args)


def replay(args,order):
    """Replay on private arrays. Return integrated J and heat per vertex."""
    a=[v.copy() if isinstance(v,np.ndarray) else v for v in args]
    for j in (3,12):
        if a[j] is not None:a[j]=a[j][order].copy()
    initial=a[11].copy()
    counts=np.zeros(4,np.int64)
    _,I,events,defect,_=trace._flight(*a,counts)
    H=a[10]*(a[11]-initial)
    ids=events[:,:4].astype(np.int64)
    weights=events[:,4:8]
    J=events[:,8:11]*events[:,11,None]
    leg=weights[:,:,None]*J[:,None,:]
    first=np.zeros_like(I)
    np.add.at(first,ids,leg*(events[:,12]/a[2])[:,None,None])
    # Sum each impulse's contribution to one incident side. Same-side
    # events contribute no net cross-side transfer.
    side=ids<len(I)//2
    cross=side.any(axis=1)&(~side).any(axis=1)
    axial=(side[cross]*weights[cross]).sum(axis=1)*J[cross,2]
    return dict(impulse=I,heat=H,first=first,events=events,defect=float(defect),
                counts=counts.tolist(),axial=float(axial.sum()),
                axial_variation=float(abs(axial).sum()))


def overlap(events,interval):
    """Weight event pairs sharing active legs by physical impulse.

    Exclude pressure refinements of the same feature. This is a measure
    of possible interaction, not of sensitivity. It includes contacts
    activated by an earlier impulse at the same time.
    """
    selected=np.zeros(len(events),bool)
    at={}
    for i,row in enumerate(events):
        key=tuple(row[:4].astype(int))
        for node,weight in zip(key,row[4:8]):
            if weight==0.:continue
            at.setdefault(node,[]).append((row[12],i,key))
    for series in at.values():
        # The nearest *different* feature in each time direction
        # suffices. A group of repeats never needs all pairwise tests.
        for seq in (series,reversed(series)):
            prev=other=None
            for item in seq:
                t,i,key=item
                if prev is not None and key!=prev[2]:other=prev
                if other is not None and abs(t-other[0])<=interval:selected[i]=True
                prev=item
    total=events[:,11].sum()
    return float(events[selected,11].sum()/total) if total else 0.


def _relative(delta,normalization):
    if normalization:return float(delta/normalization)
    return 0. if not delta else None


def difference(reference,result):
    """Errors using impulse/energy weights rather than event frequencies.

    Integrate signed legs on fixed material labels before taking norms.
    The first temporal moment uses t/dt and the same impulse denominator.
    """
    def vector_sum(y):return np.linalg.norm(y,axis=1).sum()
    H=reference['heat'].sum()
    norm=vector_sum(reference['impulse'])
    delta=result['heat']-reference['heat']
    return dict(heat_total=_relative(abs(delta.sum()),H),
                heat_local=_relative(abs(delta).sum(),H),
                axial=_relative(abs(result['axial']-reference['axial']),
                                reference['axial_variation']),
                impulse_local=_relative(vector_sum(result['impulse']-reference['impulse']),norm),
                first_local=_relative(vector_sum(result['first']-reference['first']),norm))


def audit(args,permutations=32,seed=875):
    if permutations<0:raise ValueError('negative permutation count')
    order=np.arange(len(args[3]))
    ref=replay(args,order)
    rng=np.random.default_rng(seed)
    counts=[len(ref['events'])]
    errors=[]
    peak=ref['defect']
    for i in range(permutations+1):
        result=replay(args,order[::-1] if i==0 else rng.permutation(order))
        counts.append(len(result['events']))
        errors.append(difference(ref,result))
        peak=max(peak,result['defect'])
    def summarize(reduce):
        out={}
        for k in errors[0]:
            data=[r[k] for r in errors]
            out[k]=None if None in data else float(reduce(data))
        return out
    e=ref['events']
    return dict(candidates=len(order),dt=args[2],seed=seed,random=permutations,
                baseline_counts=ref['counts'],event_range=[min(counts),max(counts)],
                axial=ref['axial'],heat=float(ref['heat'].sum()),
                peak_work_defect=peak,
                tied_impulse_fraction=overlap(e,0.),
                near_impulse_fraction=overlap(e,1.e-8*args[2]),
                reverse=errors[0],median=summarize(np.median),maximum=summarize(max))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',type=Path,nargs='+')
    p.add_argument('--permutations',type=int,default=32)
    p.add_argument('--seed',type=int,default=875)
    a=p.parse_args()
    result={str(path):audit(read(path),a.permutations,a.seed) for path in a.files}
    print(json.dumps(result,indent=2,allow_nan=False))
