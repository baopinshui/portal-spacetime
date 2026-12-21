"""Bounded-memory continuation of a connected collision chart.

Windows end at completed states on the original physical clock.
Additional cold halo cells enter only on a certified extension. Segments
own both endpoint jets so a ray may change files without extrapolating.
"""
import json
import math
from bisect import bisect_right
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_expand, impact_enclosure, impact_audit,launch_pair
else:
    import impact_expand, impact_enclosure, impact_audit,launch_pair


def _total(c):
    return (c.material.vol[...,None]*c.state[3]).sum(axis=(2,3,4))/c.pair.h**2


def extend(c,until,device=None):
    old=c
    before=_total(old)
    c=impact_expand.grow(old,until,max_device_bytes=device)
    if c is old:return c,dict(expanded=False)
    shift=np.rint((old.origin-c.origin)/c.mesh.dx).astype(int)
    grid=tuple(slice(i,i+n) for i,n in zip(shift,old.xyz.shape))
    for i in (0,1,4,5):
        if not np.array_equal(c.state[i][grid],old.state[i]):
            raise ArithmeticError('field or flux history changed on extension')
    if not np.array_equal(c.xyz[grid],old.xyz):raise ArithmeticError('moved a grid event')
    return c,dict(expanded=True,old_labels=math.prod(old.mesh.shape),
                  new_labels=math.prod(c.mesh.shape),field_shift=shift.tolist(),
                  phase_momentum_change=float(abs(_total(c)-before).max()),
                  prior_edge_velocity=old.report()['matter_guard'])


def handoff(a,b):
    """Compare all common grid points, including both Hermite slopes."""
    if a.t[-1]!=b.t[0] or a.dx!=b.dx:raise ValueError('unmatched spacetime archives')
    offset=(a.xyz0-b.xyz0)/a.dx
    delta=np.rint(offset).astype(int)
    if not np.allclose(delta,offset,atol=1.e-11,rtol=0.):
        raise ValueError('nonmatching ray lattice')
    lo=np.maximum(-delta,0)
    hi=np.minimum(a.g.shape[1:4],np.asarray(b.g.shape[1:4])-delta)
    if (hi-lo<4).any():raise ValueError('missing ray overlap')
    left=tuple(map(slice,lo,hi))
    right=tuple(map(slice,lo+delta,hi+delta))
    errors=[float(abs(x[-1][left]-y[0][right]).max()) for x,y in ((a.g,b.g),(a.gt,b.gt))]
    if any(errors):raise ArithmeticError('discontinuous field jet at segment boundary')
    return dict(metric=errors[0],derivative=errors[1],nodes=int(np.prod(hi-lo)))


class Sequence(impact_audit.Archive):
    """A single ray can cross all files on its own fixed integration grid.

    Reuse the same spatial interpolant and both endpoint jets. Identical
    nodal data alone are insufficient if the spatial stencils differ.
    """
    def __init__(self,folder):
        root=Path(folder)
        self.files=[]
        self.offset=[]
        times=[]
        previous=None
        with (root/'segments.jsonl').open(encoding='utf8') as f:
            for j,line in enumerate(f):
                item=json.loads(line)
                p=root/f'part_{j:05d}'/'ray_volume.npz'
                part=impact_audit.Archive.load(p)
                if part.t[-1]!=item['end'] or item['segment']!=j+1:
                    raise ValueError('mismatched recording index')
                if previous is not None:handoff(previous,part)
                else:
                    if part.t[0]!=item['start']:raise ValueError('wrong first ray clock')
                    self.dx=part.dx
                    self.xyz0=part.xyz0
                    self.shape=part.g.shape[1:4]
                    times.append(part.t[0])
                if part.g.shape[1:4]!=self.shape or not np.array_equal(part.xyz0,self.xyz0):
                    raise ValueError('ray archive changed spatial interpolant')
                self.offset.append(len(times)-1)
                self.files.append(p)
                times.extend(part.t[1:])
                previous=part
        if not self.files:raise ValueError('missing time series')
        self.t=np.asarray(times)
        self._active=len(self.files)-1
        self._file=previous

    def _endpoints(self,j,x):
        if not 0<=j<len(self.t)-1:raise ValueError('interval outside recording')
        k=bisect_right(self.offset,j)-1
        if k!=self._active:
            self._file=impact_audit.Archive.load(self.files[k])
            self._active=k
        return self._file._endpoints(j-self.offset[k],x)


def segments(c,until,folder,*,span,steps=64,cfl=.14,dt_max=None,every=32,device=None):
    """Append independently restartable physical intervals to a fresh directory."""
    if not (c.config.get('compatible') and c.mesh.normal_inertia):
        raise ValueError('need the full surface momenta and conserved flux history')
    if not (until>c.t and math.isfinite(until) and 0.<span<math.inf and steps>=1):
        raise ValueError('invalid recording interval')
    if not impact_enclosure.certificate(c,min(until,c.t+span))['valid']:
        raise ValueError('first chart must cover the first recording interval')
    root=Path(folder)
    root.mkdir(parents=True,exist_ok=False)
    clock=c.t
    impulse=np.zeros(2)
    counts=np.zeros(2,np.int64)
    archive=None
    n=0
    with (root/'segments.jsonl').open('x',encoding='utf8') as log:
        while c.t<until:
            end=min(until,c.t+span)
            if end<=c.t:raise ValueError('clock below resolution')
            c,growth=extend(c,end,device)
            path=root/f'part_{n:05d}'
            report=launch_pair.integrate(c,end,path,cfl=cfl,dt_max=dt_max,
                                         every=every,step_limit=steps)
            stream=impact_audit.Archive.load(path/'ray_volume.npz')
            boundary=handoff(archive,stream) if archive is not None else None
            archive=stream
            checkpoint=path/f'checkpoint_{c.step:08d}.npz'
            impulse+=report['impulse_this_domain']
            counts+=report['peaks'].get('impact_events',[0,0])
            n+=1
            row=dict(segment=n,clock=report['clock'],start=clock,interval_start=report['initial']['t'],
                     end=c.t,step=c.step,
                     resume=checkpoint.relative_to(root).as_posix(),growth=growth,
                     ray_handoff=boundary,impulse_per_domain=impulse.tolist(),
                     events=counts.tolist(),last_interval=report['peaks'])
            log.write(json.dumps(row,allow_nan=False)+'\n')
            log.flush()
    launch_pair.write(root/'continuation.json',row)
    return row
