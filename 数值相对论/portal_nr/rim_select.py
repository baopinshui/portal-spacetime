"""Nested one-level midpoints in the collar's uniform transverse mesh.

Only coordinates are mirrored. Maxima run over both independent phases, the
other transverse direction and the whole ring. No field symmetry is assumed.
The budget counts extra planes on *both* axes including earlier insertions.
"""
import operator
import numpy as np
if __package__:
    from .rim_transfer import lattice
else:
    from rim_transfer import lattice


def _strip(a, ref, h):
    """Find consecutive original nodes, leaving two guard intervals untouched."""
    _, _, bins, _ = lattice(a, ref, h)
    base = bins[2:-2]
    return a[base], np.diff(base) == 2


def _mark(score, grid, positions, values):
    # Deposit indicators at their deformed coordinates, never at label indices.
    # A point outside this strip must not tag an unrelated boundary interval.
    active = (values >= 1.) & (positions >= grid[0]) & (positions <= grid[-1])
    idx = np.searchsorted(grid[1:], positions[active], side='left')
    np.maximum.at(score, idx, values[active])


def _material(score, grid, n, h, labels, material):
    """Compare coordinate edge lengths to actual ALE label spacings.

    The jump is a strain-gradient indicator, not a constitutive stress. The
    three components of each edge prevent mistaking rotation for compression.
    """
    width = np.diff(labels)[:, None, None]
    if np.any(width <= 0.):
        raise ValueError('unordered material labels')
    min_stretch, max_jump, max_motion = np.inf, 0., 0.
    for phase in range(2):
        u = np.moveaxis(material[:3, phase], n+1, 1)
        pos = labels[:, None, None]+u[n]
        length2 = np.diff(pos, axis=0)**2
        for j in range(3):
            if j != n:
                length2 += np.diff(u[j], axis=0)**2
        stretch = np.sqrt(length2)/width
        if not np.isfinite(stretch).all() or np.min(stretch) <= 0.:
            raise ValueError('degenerate material edge')
        jump = 2.*abs(np.diff(stretch, axis=0))/(stretch[:-1]+stretch[1:])
        motion = abs(u[n, [0, -1]])/h
        # Unit score at 20% contraction, 20% adjacent stretch change or
        # half a mesh interval of free-surface motion in this direction.
        _mark(score, grid, .5*(pos[1:]+pos[:-1]), 4.*(1./stretch-1.))
        _mark(score, grid, pos[1:-1], jump/.2)
        _mark(score, grid, pos[[0, -1]], 2.*motion)
        min_stretch = min(min_stretch, float(stretch.min()))
        max_jump = max(max_jump, float(jump.max()))
        max_motion = max(max_motion, float(motion.max()))
    return dict(min_stretch=min_stretch, max_stretch_jump=max_jump, face_cells=max_motion)


def _field(score, grids, n, h, old_axes, frame, threshold):
    """h²|D²f|/8 at old knots. Only scan the inner strip, one component at a time."""
    axis, other = old_axes[n], old_axes[1-n]
    grid, cross = grids[n], grids[1-n]
    a = max(1, np.searchsorted(axis, grid[0])-1)
    b = min(len(axis)-1, np.searchsorted(axis, grid[-1], side='right')+1)
    c = np.searchsorted(other, cross[0])
    d = np.searchsorted(other, cross[-1], side='right')
    x = axis[a-1:b+1]
    gaps = np.diff(x)/h
    peak = np.zeros(b-a)
    for k, field in enumerate(frame):
        block = np.moveaxis(field, n, 0)[a-1:b+1, c:d]
        slope = np.diff(block, axis=0)
        slope /= gaps[:, None, None]
        diff = np.diff(slope, axis=0)
        np.abs(diff, out=diff)
        maximum = diff.max(axis=(1, 2))/(4.*(gaps[1:]+gaps[:-1]))
        peak = np.maximum(peak, maximum if k < 10 else .25*maximum)
    if not np.isfinite(peak).all():
        raise ValueError('nonfinite rim curvature indicator')
    # A large second difference at an old node affects both adjoining cells.
    left, mid, right = x[:-2], x[1:-1], x[2:]
    # Rank curvature monotonically with unit score at the trigger. Bound
    # only its priority within the plane budget. A high-amplitude wave on
    # one axis must not crowd out sub-half-cell compression on the other.
    priority = 4.*peak/(peak+3.*threshold)
    _mark(score, grid, .5*(left+mid), priority)
    _mark(score, grid, .5*(mid+right), priority)
    return float(peak.max())


def _face_samples(n, labels, h, dz, material):
    """Current positions and contraction at every face point and azimuth.

    The labels can be nonuniform after ALE. Include both incident tangent
    edges and the one-sided inward edge. Lengths include all components so
    a rigid rotation cannot by itself trigger the contraction indicator.
    """
    t = 1-n
    ring = dz*np.arange(material.shape[-1])
    for phase in range(2):
        u = np.moveaxis(material[:3,phase], n+1, 1)
        for side,inner in ((0,1),(-1,-2)):
            pos = u[:,side].copy()
            pos[n] += labels[n][side]
            pos[t] += labels[t][:,None]
            pos[2] += ring
            dn = (u[:,inner]-u[:,side])/(labels[n][inner]-labels[n][side])
            dn[n] += 1.
            dt = np.diff(u[:,side],axis=1)/np.diff(labels[t])[None,:,None]
            dt[t] += 1.
            length = np.linalg.norm(dn,axis=0)
            tangent = np.linalg.norm(dt,axis=0)
            length[1:] = np.minimum(length[1:],tangent)
            length[:-1] = np.minimum(length[:-1],tangent)
            if not np.all(np.isfinite(pos)) or not np.all(np.isfinite(length) & (length>0.)):
                raise ValueError('invalid material edge on a free face')
            # The same 20% trigger as v6, also marking the transverse
            # coordinate where a normally compressed edge meets the face.
            yield pos, 4.*(1./length-1.), 2.*abs(u[n,side])/h


def _edge_loss(frame,base,axes,dz,pos,n):
    """Fraction of mean lapse² lost by component interpolation at mid-edge.

    At a moving face, inspect the current gravity edge at the nearest
    transverse knot and azimuth. This diagnostic uses actual node metrics.
    It does not feed an averaged metric into the field or material equations.
    """
    a,b = axes[n],axes[1-n]
    i = np.searchsorted(a,pos[n],side='right')-1
    j = np.searchsorted(.5*(b[:-1]+b[1:]),pos[1-n])
    k = np.rint(pos[2]/dz).astype(np.int64)%frame.shape[-1]
    if np.any(i<0) or np.any(i+1>=len(a)):
        raise ValueError('material face outside gravity mesh')
    def metric(offset):
        x,y = (i+offset,j) if n==0 else (j,i+offset)
        return frame[:10,x,y,k]+base[:,x,y]
    def lapse2(g):
        spatial=g[[4,5,6,5,7,8,6,8,9]].reshape(3,3,-1).transpose(2,0,1)
        shift=g[1:4].reshape(3,-1).T
        beta=np.linalg.solve(spatial,shift[...,None])[...,0]
        return np.einsum('ij,ij->i',shift,beta).reshape(i.shape)-g[0]
    l,r=metric(0),metric(1)
    al,ar=lapse2(l),lapse2(r)
    if not np.all((al>0.) & (ar>0.)):
        raise ValueError('non-Lorentzian field at free-face gravity edge')
    loss=1.-2.*lapse2(.5*(l+r))/(al+ar)
    if not np.isfinite(loss).all():
        raise ValueError('nonfinite free-face interpolation indicator')
    return .5*(a[i]+a[i+1]),loss


def _face_select(q,axes,grids,refined,report,labels,old_axes,frame,material):
    """Rank unbisected cells touching a moving free face or its two-cell halo."""
    if material is None:
        raise ValueError('free-face refinement needs the synchronized material state')
    if any(not np.all(np.diff(a)>0.) for a in labels):
        raise ValueError('unordered material labels')
    if frame is not None:
        if __package__:from . import geometry
        else:import geometry
        base=geometry.metric(old_axes[0][:,None],old_axes[1][None,:],q.D)[0][np.triu_indices(4)]
    scores=[np.zeros(len(g)-1) for g in grids]
    mixing=[np.zeros_like(s) for s in scores]
    losses=np.zeros(2)
    for normal,h in enumerate((q.dx,q.dy)):
        for pos,compress,motion in _face_samples(normal,labels,h,q.dz,material):
            for n,grid in enumerate(grids):
                # Tangential compression / normal motion and edge mixing
                # are evaluated independently for both phases and both banks.
                value=np.maximum(compress,motion) if normal==n else compress
                _mark(scores[n],grid,pos[n],value)
                if frame is not None:
                    centers,loss=_edge_loss(frame,base,old_axes,q.dz,pos,n)
                    losses[n]=max(losses[n],float(loss.max()))
                    # Mark the actual edge, even at a face exactly on a
                    # grid knot. Unit score at a quarter of lapse² lost.
                    _mark(mixing[n],grid,centers,4.*loss)
    packets=[]
    for n,score in enumerate(scores):
        risk=np.maximum(mixing[n],mixing[n][::-1])
        score=np.maximum(score,risk)
        score=np.maximum(score,score[::-1])
        for _ in range(2):
            score=np.maximum(score,.5*np.maximum(np.r_[0.,score[:-1]],np.r_[score[1:],0.]))
        want=(score>=1.) & ~refined[n]
        report['candidates'][n]=int(want.sum())
        report['axes'].append(dict(peak=float(score.max()),peak_lapse_loss=float(losses[n])))
        # Reserve a pair on each axis. Give priority to a sign loss over
        # contraction alone, even on a very compressed material edge.
        ranked=sorted((bool(risk[i]<4.),-float(score[i]),i)
                      for i in range((len(score)+1)//2) if want[i])
        for rank,(safe,negative,i) in enumerate(ranked):
            packets.append((rank>0,safe,negative,n,i,len(score)-1-i))
    remaining=min(report['face_batch'],report['cap']-sum(report['previous']))
    extra=[[],[]]
    for _,_,_,n,i,j in sorted(packets):
        ids=(i,) if i==j else (i,j)
        if len(ids)>remaining:continue
        grid=grids[n]
        extra[n].extend(.5*(grid[k]+grid[k+1]) for k in ids)
        remaining-=len(ids)
    report['added']=list(map(len,extra))
    report['total']=[a+b for a,b in zip(report['previous'],report['added'])]
    report['reason']='refined' if any(extra) else 'budget' if packets else 'below threshold'
    report['inserted']=[sorted(map(float,e)) for e in extra]
    return tuple(np.sort(np.r_[a,e]) if e else a for a,e in zip(axes,extra)),report


def _volume_edge(q,frame,axes,grids):
    """Largest log proper-volume jump across a still bisectable edge.

    Compare with the static volume at the same chart point. Include old
    half planes as transverse witnesses. Only use the interior dyadic
    lattice on which gather/deposit, midpoint insertion and replay agree.
    """
    if __package__:from . import geometry
    else:import geometry
    strips=[slice(np.searchsorted(a,r[0]),np.searchsorted(a,r[-1],side='right'))
            for a,r in zip(axes,grids)]
    x,y=xy=[a[i] for a,i in zip(axes,strips)]
    ref=geometry.metric(x[:,None],y[None,:],q.D)[0][1:,1:]
    refdet=np.linalg.det(ref.transpose(2,3,0,1))
    A,B,C,D,E,F=frame[4:10,strips[0],strips[1]]+ref[np.triu_indices(3)][...,None]
    # Cholesky pivots give log(det gamma) without forming a near-cancelling
    # cubic. An invalid input is a hard fault, never a refinement trigger.
    with np.errstate(invalid='raise',divide='raise',over='raise'):
        H=D-B*B/A
        K=F-C*C/A-(E-B*C/A)**2/H
        v=.5*(np.log(A)+np.log(H)+np.log(K)-np.log(refdet)[...,None])
    if not np.isfinite(v).all():raise FloatingPointError('nonfinite spatial volume')
    peak=None
    for n,h in enumerate((q.dx,q.dy)):
        diff=np.abs(np.diff(v,axis=n))
        np.moveaxis(diff,n,0)[np.diff(xy[n])<.75*h]=0.
        i,j,k=np.unravel_index(np.argmax(diff),diff.shape)
        value=float(diff[i,j,k])
        if peak is None or value>peak['jump']:
            center=[float(x[i]),float(y[j])]
            center[n]=float(.5*(xy[n][(i,j)[n]]+xy[n][(i,j)[n]+1]))
            peak=dict(jump=value,axis=n,center=center,z=int(k))
    return peak


def _resolve_volume(q,axes,grids,refined,report,witness):
    """Cover the worst edge and the two-cell derivative stencil around it."""
    packets=[]
    for n,(grid,h) in enumerate(zip(grids,(q.dx,q.dy))):
        mid=.5*(grid[1:]+grid[:-1])
        cost=abs(abs(mid)-abs(witness['center'][n]))/h
        want=(cost<=2.+1.e-9)&~refined[n]
        report['candidates'][n]=int(want.sum())
        for i in range((len(want)+1)//2):
            j=len(want)-1-i
            if want[i] or want[j]:
                packets.append((round(float(cost[i]),8),n!=witness['axis'],n,i,j))
    left=min(report['face_batch'],report['cap']-sum(report['previous']))
    extra=[[],[]]
    for _,_,n,i,j in sorted(packets):
        ids=[a for a in sorted({i,j}) if not refined[n][a]]
        if len(ids)>left:continue
        extra[n].extend(.5*(grids[n][a]+grids[n][a+1]) for a in ids)
        left-=len(ids)
    report.update(witness=witness,selection='log-volume jump',added=list(map(len,extra)),
                  inserted=[sorted(map(float,e)) for e in extra],
                  reason='refined' if any(extra) else 'budget')
    report['total']=[a+b for a,b in zip(report['previous'],report['added'])]
    return tuple(np.sort(np.r_[a,e]) if e else a for a,e in zip(axes,extra)),report


def _core_peak(q,axes,frame,limits,*,lead=0.,directional=False):
    """Directional differences of the spatial perturbation in the static triad.

    The inner reference metric is diagonal. Include all azimuths and
    inherited half-planes, using actual distances for the divided differences.
    A static chart or a spatially constant perturbation in the triad gives
    zero. These are mesh indicators, not coordinate-independent curvatures.
    """
    if __package__:from . import geometry
    else:import geometry
    sl=[]
    for a,b,ref in zip(axes,limits,(q.rx,q.ry)):
        lo=max(np.searchsorted(a,-b)-1,np.searchsorted(a,ref[0]))
        hi=min(np.searchsorted(a,b,side='right')+1,np.searchsorted(a,ref[-1],side='right'))
        sl.append(slice(lo,hi))
    x,y=(a[s] for a,s in zip(axes,sl))
    geom=geometry.metric(x[:,None],y[None,:],q.D)[0]
    scale=np.sqrt(geom[[1,2,3],[1,2,3]])
    results=[]
    for n,(coord,h) in enumerate(((x,q.dx),(y,q.dy))):
        peak=None
        gap=(np.diff(coord)/h)[:,None,None]
        gradient=curvature=0.
        for k,(i,j) in enumerate(zip(*np.triu_indices(3)),4):
            field=frame[k,sl[0],sl[1]]
            if lead:field=field+lead*frame[k+10,sl[0],sl[1]]
            field=field/(scale[i]*scale[j])[...,None]
            slope=np.diff(np.moveaxis(field,n,0)[:,1:-1],axis=0)/gap
            second=2.*np.diff(slope,axis=0)/(gap[:-1]+gap[1:])
            weight=1 if i==j else 2
            gradient+=weight*slope**2
            curvature+=weight*second**2
        # On the base lattice, half the metric gradient measures a strain
        # change. The second difference also catches alternating samples
        # with little net volume change. Give it an earlier trigger.
        for kind,data,factor in (('gradient',gradient,.5),('second',curvature,8.)):
            a,b,k=np.unravel_index(np.argmax(data),data.shape)
            norm=float(np.sqrt(data[a,b,k]))
            score=factor*norm
            if not np.isfinite(score):raise FloatingPointError('nonfinite core indicator')
            if peak is None or score>peak['score']:
                u=.5*(coord[a]+coord[a+1]) if kind=='gradient' else coord[a+1]
                v=(y,x)[n][b+1]
                peak=dict(kind=kind,axis=n,score=score,norm=norm,z=int(k),
                          center=[float(z) for z in ((u,v) if n==0 else (v,u))])
        results.append(peak)
    return results if directional else max(results,key=lambda p:p['score'])


def _balanced(q,axes,grids,refined,report,labels,old_axes,frame,material):
    """Grow a connected, mirrored patch around the dominant interior feature.

    A plane costs one unit regardless of how many phases or azimuths need
    it. Account for previous selections by *origin* so a tangential free
    face mark through the center cannot consume the interior reservation.
    """
    limits=(.75*q.rx[-1],.75*q.ry[-1])
    threshold=report['volume_jump']
    used=sum(report['previous'])
    batch=min(report['face_batch'],report['cap']-used)
    core=report['core_total']
    quota=report['core_reserve']
    face_room=max(0,report['cap']-quota-(used-sum(core)))
    remaining=[a.copy() for a in refined]
    extra=[[],[]]
    peak=volume=None
    inner=False
    if frame is not None:
        volume=_volume_edge(q,frame,old_axes,grids)
        report['witness']=volume
        inner=all(abs(x)<=b for x,b in zip(volume['center'],limits))
        peak=_core_peak(q,old_axes,frame,limits)
        if inner and volume['jump']>peak['score']:
            peak=dict(volume,score=volume['jump'],kind='log-volume')
        report['core_peak']=peak
    packets=[]
    allowance=0
    if peak and peak['score']>=threshold:
        # Unlock the reserved planes gradually. The first marginal trigger
        # may use a quarter. At four times threshold allow the entire patch.
        strength=min(4.,peak['score']/threshold)
        allowance=min(quota,max(4,2*int(strength*quota/8)))-sum(core)
        x,y=peak['center']
        # ds² = dx² + b(x)² dy² in the reference meridian. Sorting by
        # distance, not by independent maxima, avoids isolated half-planes.
        for n,(grid,scale) in enumerate(zip(grids,(1.,np.pi/2-np.cos(x)))):
            mid=.5*(grid[1:]+grid[:-1])
            dist=scale*abs(abs(mid)-abs((x,y)[n]))
            want=(abs(mid)<=limits[n]) & ~remaining[n]
            # With only one pair left, extend an existing stencil in the
            # steepest direction. A distant peak cannot get a new 2-D
            # neighborhood from a single isolated pair.
            last_pair=0<allowance<4 and sum(core)>0
            if last_pair:
                known=remaining[n]
                want&=np.r_[False,known[:-1]]|np.r_[known[1:],False]
            ids=np.flatnonzero(want[:(len(mid)+1)//2])
            for r,i in enumerate(sorted(ids,key=lambda i:round(float(dist[i]),12))):
                later=n!=peak['axis'] if last_pair else r>0
                packets.append((later,round(float(dist[i]),12),n,int(i),len(mid)-1-int(i)))
        packets.sort()

    def interior(room):
        nonlocal allowance,batch
        for _,_,n,i,j in packets:
            ids=[k for k in sorted({i,j}) if not remaining[n][k]]
            if not ids or len(ids)>min(room,allowance,batch):continue
            remaining[n][ids]=True
            extra[n].extend(.5*(grids[n][k]+grids[n][k+1]) for k in ids)
            core[n]+=len(ids)
            room-=len(ids)
            allowance-=len(ids)
            batch-=len(ids)

    # Reserve at least one face pair while both regions are active. Give
    # a well-developed interior feature up to three quarters of this
    # regrid so its local stencil can fill before the maximum moves away.
    share=3 if peak and peak['score']>=4*threshold else 2
    interior(max(2,2*(share*batch//8)) if face_room else batch)
    if face_room and batch:
        r=dict(previous=report['previous'],cap=used+face_room,face_batch=batch,
               axes=[],candidates=[0,0])
        if volume and not inner and volume['jump']>=threshold:
            _resolve_volume(q,axes,grids,remaining,r,volume)
            report['outer_trigger']='log-volume'
        else:
            _face_select(q,axes,grids,remaining,r,labels,old_axes,frame,material)
            report['outer_trigger']='free faces'
        for n,coords in enumerate(r['inserted']):
            remaining[n][np.searchsorted(grids[n],coords)-1]=True
            extra[n].extend(coords)
            batch-=len(coords)
        report.update(axes=r['axes'],candidates=r['candidates'])
    interior(batch)
    report['core_candidates']=[sum(1+(i!=j) for _,_,a,i,j in packets if n==a) for n in range(2)]
    report['added']=list(map(len,extra))
    report['total']=[a+b for a,b in zip(report['previous'],report['added'])]
    report['inserted']=[sorted(map(float,e)) for e in extra]
    report['reason']='refined' if any(extra) else ('reserved' if packets or not face_room else 'below threshold')
    return tuple(np.sort(np.r_[a,e]) if e else a for a,e in zip(axes,extra)),report


def select(q, axes, old, frame, material, cap, *, face_batch=None,volume_jump=None,v8=False,
           forecast=None):
    """Return (x,y), report at a synchronized regrid. Keep old coordinates exactly."""
    cap = operator.index(cap)
    if cap < 0:
        raise ValueError('negative rim plane budget')
    axes = tuple(np.asarray(a, dtype=float) for a in axes)
    refs, spacing = (q.rx, q.ry), (q.dx, q.dy)
    grids, refined = zip(*(_strip(a, r, h) for a, r, h in zip(axes, refs, spacing)))
    previous = [int(r.sum()) for r in refined]
    used = sum(previous)
    report = dict(cap=cap, previous=previous, added=[0, 0], total=previous.copy(),
                  candidates=[0, 0], axes=[])
    if face_batch is not None:
        face_batch=operator.index(face_batch)
        if face_batch<1:raise ValueError('positive free-face batch size required')
        report.update(face_batch=face_batch,selection='moving-free-faces')
    if volume_jump is not None:
        if face_batch is None or not 0.<volume_jump<np.inf:
            raise ValueError('volume refinement needs v7 and a positive finite log-volume jump')
        report.update(volume_jump=volume_jump)
    if v8:
        if volume_jump is None:raise ValueError('v8 requires a volume threshold')
        core=list((old or {}).get('rim',{}).get('core_total',[0,0]))
        if len(core)!=2 or any(c<0 or c>p for c,p in zip(core,previous)):
            raise ValueError('core plane count does not match inherited mesh')
        report.update(core_total=core,core_reserve=2*(cap//4),selection='interior and free faces')
    if forecast is not None:
        if not v8 or not 0.<forecast<np.inf:raise ValueError('invalid rim forecast')
        report.update(selection='directional forecast',forecast_tau=float(forecast))
    if used >= cap or (frame is None and material is None):
        report['reason'] = 'budget' if used >= cap else 'no state'
        return axes, report

    info = old or {}
    labels = tuple(np.asarray(a) for a in info.get('ale_axes', refs))
    old_axes = tuple(np.asarray(a) for a in info.get('axes_xy', axes))
    if material is not None and material.shape != (6, 2, *q.body):
        raise ValueError('unexpected rim material shape')
    if frame is not None and frame.shape != (20, *map(len, old_axes), q.body[-1]):
        raise ValueError('unexpected rim metric shape')
    if forecast is not None:
        if __package__:from . import rim_predict
        else:import rim_predict
        return rim_predict.select(q,axes,grids,refined,report,labels,old_axes,frame,material)
    if v8:
        return _balanced(q,axes,grids,refined,report,labels,old_axes,frame,material)
    if face_batch is not None:
        if volume_jump is not None and frame is not None:
            witness=_volume_edge(q,frame,old_axes,grids)
            report['witness']=witness
            if witness['jump']>=volume_jump:
                return _resolve_volume(q,axes,grids,refined,report,witness)
        return _face_select(q,axes,grids,refined,report,labels,old_axes,frame,material)
    # Use a separate inner trigger so that minor smooth early waves do not
    # spend the permanent plane budget before the material starts compressing.
    threshold = float(np.sqrt(info.get('policy', {}).get('detail', 1.e-6)))
    if not np.isfinite(threshold) or threshold <= 0.:
        raise ValueError('invalid rim indicator tolerance')
    packets = []
    for n, (grid, h) in enumerate(zip(grids, spacing)):
        score = np.zeros(len(grid)-1)
        diag = {}
        if material is not None:
            diag.update(_material(score, grid, n, h, labels[n], material))
        if frame is not None:
            diag['field'] = _field(score, grids, n, h, old_axes, frame, threshold)
        # One-cell fringe for a moving feature, with a lower priority.
        score = np.maximum(score, score[::-1])
        score = np.maximum(score, .5*np.maximum(np.r_[0., score[:-1]], np.r_[score[1:], 0.]))
        want = (score >= 1.) & ~refined[n]
        report['candidates'][n] = int(want.sum())
        report['axes'].append(dict(diag, peak=float(score.max())))
        for i in range((len(score)+1)//2):
            j = len(score)-1-i
            if want[i]:
                packets.append((-float(score[i]), n, i, j))

    extra = [[], []]
    for negative, n, i, j in sorted(packets):
        cost = 1 if i == j else 2
        # A threshold-level feature may use one quarter of the budget.
        # Reserve remaining slots for stronger marks in later epochs.
        if used+cost > cap or used+cost > max(cost, -negative*cap/4.):
            continue
        grid = grids[n]
        for k in ((i,) if i == j else (i, j)):
            extra[n].append(.5*(grid[k]+grid[k+1]))
        used += cost
    report['added'] = list(map(len, extra))
    report['total'] = [a+b for a, b in zip(previous, report['added'])]
    report['reason'] = ('refined' if any(extra) else 'reserved' if packets else 'below threshold')
    return tuple(np.sort(np.r_[a, e]) if e else a for a, e in zip(axes, extra)), report
