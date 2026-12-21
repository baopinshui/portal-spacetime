"""Direction-aware v9 rim planning. No predicted field is evolved or written.

The available refinement is one bisection per original interval. Budget a
contiguous neighbourhood *before* its interface reaches a rapidly changing
wave. Once present, extend it only when a peak gets within stencil reach.
"""
import numpy as np
if __package__:
    from . import geometry,rim_select
else:
    import geometry,rim_select


def _lengths(q,axes,frame,peak,lead):
    """Predict proper normal spacing using the exact instantaneous log rate.

    At fixed coordinates ell_i=h_i/sqrt(gamma^ii), so its log rate is
    1/2 (gamma^-1 dgamma gamma^-1)^ii / gamma^ii. A positive extrapolation
    for the *ranking only* handles contraction and expansion reciprocally.
    """
    ix,iy=[np.argmin(abs(a-x)) for a,x in zip(axes,peak['center'])]
    u=frame[:,ix,iy,peak['z']]
    g=geometry.metric(axes[0][ix],axes[1][iy],q.D)[0].reshape(4,4)[1:,1:].copy()
    a,b=np.triu_indices(3)
    g[a,b]=g[b,a]=g[a,b]+u[4:10]
    dg=np.empty((3,3))
    dg[a,b]=dg[b,a]=u[14:20]
    inv=np.linalg.inv(g)
    diag=np.diag(inv)[:2]
    change=.5*lead*np.diag(inv@dg@inv)[:2]/diag
    length=np.array((q.dx,q.dy))/np.sqrt(diag)
    future=length*(1.+np.maximum(change,0.))/(1.+np.maximum(-change,0.))
    if not np.all(np.isfinite(future)&(future>0.)):
        raise FloatingPointError('invalid predicted spatial spacing')
    return length,future


def _footprint(q,labels,material,peak):
    """Largest projected material cell at the marked coordinate, in base cells.

    Reproduce the moving dual endpoints of elastic.cu, including the cut
    faces and the periodic cubic's four potential azimuthal contributors.
    This is a sampling indicator, not the physical volume determinant.
    """
    if material is None:return np.zeros(2)
    z=np.arange(q.body[-1])-peak['z']+material[2]/q.dz
    keep=abs(z-q.body[-1]*np.rint(z/q.body[-1]))<=2.
    spans=[]
    for n,h in enumerate((q.dx,q.dy)):
        x=labels[n][:,None,None,None]+np.moveaxis(material[n],n+1,0)
        mid=.5*(x[1:]+x[:-1])
        lo=np.concatenate((x[:1],mid))
        hi=np.concatenate((mid,x[-1:]))
        spans.append(np.moveaxis(abs(hi-lo),0,n+1)/h)
        p=peak['center'][n]
        keep&=np.moveaxis((np.minimum(lo,hi)<=p+h)&(np.maximum(lo,hi)>=p-h),0,n+1)
    widths=np.array([w[keep].max(initial=0.) for w in spans])
    if not np.isfinite(widths).all():raise FloatingPointError('invalid donor footprint')
    return widths


def _core(q,labels,axes,frame,material,limits,lead):
    current=rim_select._core_peak(q,axes,frame,limits,directional=True)
    future=rim_select._core_peak(q,axes,frame,limits,lead=lead,directional=True)
    def marker(peak,predict):
        n=peak['axis']
        length,forecast=_lengths(q,axes,frame,peak,lead)
        width=_footprint(q,labels,material,peak)
        # Allocate lead time to a physically coarsening direction. Allow
        # already present directional error to win independently. If the
        # projected material sampling is coarser, discount the gain using
        # the squared spacing ratio of a second-order reconstruction.
        risk=peak['score']*(forecast[n]/forecast[1-n] if predict else 1.)
        rank=float(risk/max(1.,width[n])**2)
        return dict(peak,predicted=predict,
            proper_spacing=length.tolist(),predicted_spacing=forecast.tolist(),
            donor_width=width.tolist(),rank=rank)
    result=[]
    for a,b in zip(current,future):
        # A strong present feature and the extrapolated maximum can live
        # at different locations, with different donor populations.
        best=max(marker(a,False),marker(b,True),key=lambda p:p['rank'])
        result.append(dict(best,current=a['score'],forecast=b['score']))
    return result


def _faces(q,labels,material,threshold):
    """Track genuine normal compression. Rigid translation needs no new plane."""
    if material is None:return []
    result=[]
    for n in range(2):
        u=np.moveaxis(material[:3],n+2,2)
        best=None
        for side,inward in ((0,1),(-1,-2)):
            slope=(u[:,:,inward]-u[:,:,side])/(labels[n][inward]-labels[n][side])
            slope[n]+=1.
            # Actual spatial coordinate length is needed here: using only
            # the projection would tag a rigid rotation at either face.
            stretch=np.linalg.norm(slope,axis=0)
            if not np.all(np.isfinite(stretch)&(stretch>0.)):
                raise FloatingPointError('invalid face edge')
            index=np.unravel_index(np.argmin(stretch),stretch.shape)
            value=float(stretch[index])
            p=float(labels[n][side]+u[n,:,side][index])
            marker=dict(axis=n,position=p,stretch=value,rank=(1.-value)/threshold)
            if best is None or marker['rank']>best['rank']:best=marker
        result.append(best)
    return result


def _patch(grid,done,h,position,radius):
    """Pairs nearest to a witness first. Grow until both sides have a halo."""
    mid=.5*(grid[1:]+grid[:-1])
    dist=abs(abs(mid)-abs(position))/h
    active=dist<radius
    # An existing patch with a three-cell stencil on either side of the
    # witness can wait. Do not keep moving a jump through a resolved field.
    if np.any(dist<3.) and np.all(done[dist<3.]):return []
    packets=[]
    for i in range((len(mid)+1)//2):
        j=len(mid)-1-i
        if not active[i] and not active[j]:continue
        ids=[k for k in sorted({i,j}) if not done[k]]
        if ids:packets.append((round(float(dist[i]),10),ids))
    return [ids for _,ids in sorted(packets)]


def select(q,axes,grids,refined,report,labels,old_axes,frame,material):
    limits=(.75*q.rx[-1],.75*q.ry[-1])
    threshold=report['volume_jump']
    lead=report['forecast_tau']
    core=report['core_total']
    reserved=report['core_reserve']
    used=sum(report['previous'])
    batch=min(report['face_batch'],report['cap']-used)
    outer_room=max(0,report['cap']-reserved-(used-sum(core)))
    tags=[]
    if frame is not None:
        scores=_core(q,labels,old_axes,frame,material,limits,lead)
        report['core_directions']=scores
        peak=report['core_peak']=max(scores,key=lambda p:p['rank'])
        if max(max(p['current'],p['forecast']) for p in scores)>=threshold:
            for p in scores:
                n=p['axis']
                # Also admit the best early direction at half threshold
                # when the other direction supplies the raw trigger.
                if p['rank']>=threshold or p is peak and p['rank']>=.5*threshold:
                    tags.append((p['rank']/threshold,n,p['center'][n],True))
        v=report['witness']=rim_select._volume_edge(q,frame,old_axes,grids)
        if v['jump']>=threshold:
            n=v['axis']
            inside=all(abs(a)<b for a,b in zip(v['center'],limits))
            tags.append((v['jump']/threshold,n,v['center'][n],inside))
    faces=report['axes']=_faces(q,labels,material,threshold)
    for p in faces:
        if p['rank']>=1.:tags.append((p['rank'],p['axis'],p['position'],False))
    remaining=[r.copy() for r in refined]
    extra=[[],[]]
    report['core_candidates']=[0,0]
    for _,n,pos,inner in sorted(tags,key=lambda t:-t[0]):
        grid=grids[n]
        h=(q.dx,q.dy)[n]
        if not grid[0]<=pos<=grid[-1]:continue
        # The core carries both the three-point control halo and room for
        # displacement. A moving face needs only its local transfer halo.
        packets=_patch(grid,remaining[n],h,pos,8 if inner else 3)
        report['core_candidates' if inner else 'candidates'][n]+=sum(map(len,packets))
        room=batch if inner else min(batch,outer_room)
        for ids in packets:
            if len(ids)>room:break
            remaining[n][ids]=True
            extra[n].extend(.5*(grid[i]+grid[i+1]) for i in ids)
            if inner:core[n]+=len(ids)
            else:outer_room-=len(ids)
            room-=len(ids)
            batch-=len(ids)
    candidates=sum(report['core_candidates'])+sum(report['candidates'])
    report.update(added=list(map(len,extra)),inserted=[sorted(map(float,e)) for e in extra],
                  reason='refined' if any(extra) else 'reserved' if candidates else
                         'covered' if tags else 'below threshold')
    report['total']=[a+b for a,b in zip(report['previous'],report['added'])]
    return tuple(np.sort(np.r_[a,e]) if e else a for a,e in zip(axes,extra)),report
