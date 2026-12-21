"""Grow an impact chart at fixed resolution before advancing it.

All state fields are departures from the moving reference. Growth is an
integer embedding with an exactly zero exterior, never a resampling. It
assumes the newly covered region is still in the cold state. This does not
undo contamination of an earlier step by a computational boundary.
"""
from copy import deepcopy
from dataclasses import replace
import math
import os
import numpy as np

if __package__:
    from . import impact_enclosure as enclosure, impact_solver as solver
else:
    import impact_enclosure as enclosure, impact_solver as solver


def _available():
    """Physical memory still available to this process, without a GPU query."""
    if os.name=='nt':
        import ctypes
        data=(ctypes.c_uint64*8)()
        data[0]=ctypes.sizeof(data)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(data)):
            return int(data[2])
    elif hasattr(os,'sysconf'):
        try:
            return os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
        except (ValueError,OSError):
            pass
    return None


def _memory(mesh,shape,budget,gpu_budget):
    """Estimate RK working sets, including temporaries and a dense contact solve.

    Contact size depends on the future active set. Budget one overlay with
    eight active inequalities per face vertex on one branch, plus both
    Gram matrices and the active Jacobian. This is a planning estimate.
    """
    _,_,M,N,K=mesh.shape
    field=math.prod(map(int,shape))
    volume=4*int(M)*int(N)*int(K)
    face=int(M)*int(N)
    active=8*face
    if mesh.normal_inertia:
        # Swept triangle/edge candidates, two half steps and detailed
        # event records. No global compliance or active Gram is needed.
        # Allow 16 candidates per vertex per sign/side, including
        # temporary queues and up to four events per vertex per drift.
        contact=face*4*(16*160+2*4*1024)
    elif mesh.wall:
        # Sparse incidence, small active factor plus sparse fill budget.
        contact=8*min(768,active)**2+active*2048
    else:contact=8*(2*active**2+active*6*face)
    host=6144*field+4096*volume+8*(int(M)**2+int(N)**2)+contact
    # 3 live input tensors, 6 single references, 3 joint reference,
    # 1 acceleration and a 4-vector monitor per cell in compact GH.
    # The analytic flux kernel reduces its tile size to fit this same peak.
    device=min(field,256*1024)*(13*16+4)*8
    if 16*field>=2**31:
        raise MemoryError('impact expansion exceeds 32-bit GH indexing')
    if host>budget or (gpu_budget is not None and device>gpu_budget):
        raise MemoryError(f'impact expansion needs about {host} host and {device} device bytes '
                          f'for {field} field and {volume} phase cells')
    return dict(field_cells=field,phase_cells=volume,host_bytes=host,device_bytes=device,
                contact_bytes=contact,host_budget_bytes=budget)


def wave_buffer(pair,mesh,t):
    """Additional numerical layers beyond the analytical incident cone.

    The variations of the SBP gradient and its transpose propagate small
    tails ahead of the continuum front. These are empirical guard widths
    from the two wall/depth tests, not a new characteristic speed.
    """
    pad=mesh.thermal_buffer
    if not (mesh.wave_halo or pad):return mesh
    front=max(0.,t)*pair.gamma*(1.+pair.v)
    # In the folded chart a fixed-length heat stencil can reach the
    # wall cut before the deep cut. The outer chart has no fitted wall.
    if mesh.tail_growth:
        # Keep the original physical wave margin when newly appended
        # layers are wider. Independently require at least two complete
        # extra intervals at the (possibly faster) local cone in _geometry.
        if not mesh.wall:
            return replace(mesh,layers=max(mesh.layers,math.ceil(mesh.index(front+pad+7*mesh.tail_seed))),
                           negative=max(mesh.negative,5+math.ceil((t+pad)/mesh.pitch)))
        return replace(mesh,layers=max(mesh.layers,math.ceil(mesh.index(front+11*mesh.tail_seed))),
                       wall=max(mesh.wall,math.ceil(mesh.wall_index(front+pad+7*mesh.wall_pitch))))
    if not mesh.wall:
        return replace(mesh,layers=max(mesh.layers,7+math.ceil(mesh.index(front+pad))),
                       negative=max(mesh.negative,5+math.ceil((t+pad)/mesh.pitch)))
    return replace(mesh,layers=max(mesh.layers,11+math.ceil(mesh.index(front))),
                   wall=max(mesh.wall,7+math.ceil(front/mesh.wall_pitch)+math.ceil(pad/mesh.wall_pitch)))


def _initial(pair,mesh,t):
    # Invert solver.bound directly. Keep the old resolution and never
    # discard existing labels, even for a shorter request on a restart.
    mesh=wave_buffer(pair,mesh,t)
    H=mesh.pitch
    R=math.sqrt(pair.a*pair.gamma*pair.v)
    P=max(mesh.positive,2+math.ceil(mesh.radial_index(2.*R*math.sqrt(t)+t)))
    N=max(mesh.negative,1+math.ceil(t/H))
    if mesh.tangent:
        e=solver.incident_screen(pair,t)+t
        y=math.sqrt(e*(2.*pair.R+e))
        if mesh.wall and mesh.tail_growth:
            # Bound's sufficient condition uses y-t0. Include the
            # rounding of the final circumferential row in t0.
            y0=math.sqrt((e/math.sqrt(2.))*(2.*pair.R+e/math.sqrt(2.)))
            y=y0+t
            while True:
                n=math.ceil(1.+.5*mesh.stagger+y/mesh.tangent)
                z=(n-1.-.5*mesh.stagger)*mesh.tangent
                w=z*z/(pair.R+math.hypot(pair.R,z))
                t0=w*w/(2.*pair.a*pair.gamma*pair.v)
                if z-t0>=y0:break
                if t0>=.5*z:raise ValueError('tangent screen leaves the local disk')
                y=y0+t0+1.e-14
        N=max(mesh.negative,math.ceil(1.+.5*mesh.stagger+y/mesh.tangent))
    K=max(mesh.layers,2+math.ceil(mesh.index(t*pair.gamma*(1.+pair.v))))
    if (mesh.radius(P-2)/(math.sqrt(R*R+mesh.radius(P-2))+R))**2<t:P+=1
    if (N-1)*H<t:N+=1
    if mesh.reach(K-2)/(pair.gamma*(1.+pair.v))<t:K+=1
    return replace(mesh,positive=P,negative=N,layers=K)


def _footprint(pair,m,start,end):
    """Exact projected vertices, axial extrema, and triangle sagitta bound."""
    H=m.pitch
    P=m.radius(np.arange(m.positive+1))[:,None]
    Q=H*(np.arange(m.positive+m.negative+1)-m.negative+m.stagger)[None,:]
    R,b,a=pair.R,pair.b,pair.a
    if m.tangent:
        # Each meridian is monotone on either side of the corner.
        # Deepest wall and largest radius are different material points.
        depth=float(m.reach(m.layers))
        foot=m.slope(pair)*depth if m.wall else 0.
        if m.wall:
            # Monotone even with the deep meridian bend. The largest
            # cap radius and wall depth are at distinct terminal rows.
            cap=P[-1]+foot-m.meridian_offset(pair,m.positive,depth,False)
            P=np.vstack((P,cap))
        def sag_depth(p,d):
            if p>=a or d>=math.sqrt((a-p)*(a+p)):
                raise ValueError('inward throat chart exceeded')
            return p*p/(a+math.sqrt((a-p)*(a+p)))+d
        wall=depth+m.wall_reach(m.wall)-m.meridian_offset(pair,m.wall,depth,True)
        deepest=max(sag_depth(P.max(),depth),sag_depth(foot,wall))
        Y=(np.arange(-m.negative,m.negative+1)[None,:]+.5*m.stagger)*m.tangent
        if np.max(abs(Y))>=R:raise ValueError('throat graph leaves the central disk')
        X=(Y*Y-P*(2.*R+P))/(R+np.sqrt((R+P-Y)*(R+P+Y)))
        face=X[:m.positive+1]
        diag=max(np.max(abs(face[1:,1:]-face[:-1,:-1])),np.max(abs(face[1:,:-1]-face[:-1,1:])))
        sag=float((diag*diag+m.tangent**2)/(3.*R))
        zmax=deepest/pair.gamma
        Z=max(abs(zmax-pair.v*start),abs(pair.v*end))
        ext=np.array([abs(X).max(),abs(Y).max(),Z])
        return -ext,ext,sag
    if Q.min()<=-R or P.max()>=a or m.reach(m.layers)>=math.sqrt((a-P.max())*(a+P.max())):
        raise ValueError('requested labels exceed the inward material chart')
    X=-(P-Q)*(2.*R+P+Q)/(2.*b)
    Y2=(R+P-(X-b*.5))*(R+P+(X-b*.5))
    if np.min(Y2)<=0.:
        raise ValueError('requested radial label intervals leave the positive-Y chart')
    Y=np.sqrt(Y2)
    # Both triangulations use the same low-low to high-high diagonal.
    edge=max(np.max(np.diff(X,axis=i)**2+np.diff(Y,axis=i)**2) for i in (0,1))
    diag=np.max((X[1:,1:]-X[:-1,:-1])**2+(Y[1:,1:]-Y[:-1,:-1])**2)
    sag=float(max(edge,diag)/(3.*R))
    zmax=(P.max()**2/(a+math.sqrt((a-P.max())*(a+P.max())))+m.reach(m.layers))/pair.gamma
    # Include the face at d=0 for all quadrature along material bonds.
    Z=max(abs(zmax-pair.v*start),abs(pair.v*end))
    return np.array([-abs(X).max(),Y.min(),-Z]),np.array([abs(X).max(),Y.max(),Z]),sag


def _span(low,high,origin,h,margin):
    # Strict guard inequality even when an endpoint is itself a grid point.
    eps=32.*np.finfo(float).eps*(1.+np.maximum(abs(low),abs(high))+abs(origin))/h
    start=np.ceil((low-origin)/h-margin-eps)-1.
    stop=np.floor((high-origin)/h+margin+eps)+1.
    if not np.isfinite([start,stop]).all() or np.max(np.abs([start,stop]))>=2**31:
        raise MemoryError('Cartesian growth exceeds the GH index range')
    return start.astype(np.int64),stop.astype(np.int64)


def _geometry(pair,m,lo,hi,sag,end):
    """Use the same interval bounds and nested front slabs as certificate."""
    G,V,R,a=pair.gamma,pair.v,pair.R,pair.a
    umin=a-G*(max(abs(lo[2]),abs(hi[2]))+V*end)
    if (lo[1]<=0. and not m.tangent) or umin<=0.:
        raise ValueError('expanded field exceeds the inward chart')
    if m.tangent and (math.hypot(*np.maximum(abs(lo[:2]),abs(hi[:2])))>=R
                      or max(abs(lo[2]),abs(hi[2]))>=a):
        raise ValueError('expanded field leaves the flat throat interior')
    pmax=math.hypot(max(abs(lo[0]),abs(hi[0]))+.5*pair.b,hi[1])-R
    speed=enclosure._speeds(pair,umin,pmax)
    if speed is None:
        raise ValueError('cannot certify a spacelike expanded field')
    if end<0.:
        return m,None
    speed=enclosure._front_speeds(pair,umin,pmax,end,speed)
    f=speed['transverse']
    s=min(end,a*G*V/f**2)
    pos=solver.incident_screen(pair,s)+f*(end-s)
    neg=sag+f*end
    depth=max(speed['depth'],2.*G*V)*end
    # Account for the exact last quadrature position and the stagger on
    # the negative edge. A midpoint is half a cell inside the boundary.
    cut=math.ceil if m.tail_growth else math.floor
    bigger=replace(m,positive=max(m.positive,2+math.floor(m.radial_index(pos))),
        negative=max(m.negative,2+math.floor(m.stagger+neg/m.pitch)),
        layers=max(m.layers,2+cut(m.index(depth))))
    shift={'endpoint':0.,'midpoint':.5,'sbp':.5,'sbp4':.5,'biased':.25}[m.normal_scheme]
    while bigger.reach(bigger.layers)-(1.+shift)*bigger.widths[-1]<=depth:
        bigger=replace(bigger,layers=bigger.layers+1)
    screen=solver.incident_screen(pair,end)
    if m.tangent:
        Y=solver.tangent_screen(pair,end) if m.wall and m.tail_growth else math.sqrt(screen*(2.*R+screen))
        bigger=replace(bigger,negative=max(m.negative,2+math.floor(.5*m.stagger+(Y+f*end)/m.tangent)))
        if m.wall:bigger=replace(bigger,wall=max(m.wall,2+cut(m.wall_index(depth))))
    if bigger!=m:return bigger,None
    X=(screen+sag)*(2.*R+screen-sag)/(2.*pair.b)
    y2=(R-sag)**2-.25*pair.b**2-X*X
    if (y2<=0. and not m.tangent) or sag>=R or 2.*G*V*end>=a:
        raise ValueError('causal envelope leaves the local contact chart')
    if enclosure._overlap_bound(pair,end,pmax)>=1.:
        raise ValueError('overlap of the two reference branches is too large to certify')
    ymin=-Y if m.tangent else math.sqrt(y2)
    ymax=Y if m.tangent else math.sqrt((R+screen)**2-.25*pair.b**2)
    Z=speed['axial']*end
    return m,(np.array([-X-f*end,ymin-f*end,-Z]),np.array([X+f*end,ymax+f*end,Z]))


def _layout(pair,mesh,end,start,old,max_bytes,max_device_bytes,lookahead=0.):
    start,end=float(start),float(end)
    if not (math.isfinite(start) and math.isfinite(end) and start<=end):
        raise ValueError('finite forward time interval required')
    if not all(math.isfinite(x) and x>0. for x in (mesh.dx,mesh.pitch,mesh.depth)):
        raise ValueError('finite positive spacings required')
    if bool(mesh.tangent)!=(pair.b==2.*pair.R):
        raise ValueError('inconsistent throat chart and transverse coordinate')
    if pair.gamma*(1.+pair.v)*end>=pair.a:
        raise ValueError('target crosses the inward chart boundary and requires a second spacetime chart')
    available=_available()
    budget=(int(max_bytes) if max_bytes is not None else
            int(.75*available) if available is not None else 4*1024**3)
    m=_initial(pair,mesh,max(0.,end))
    h=m.dx
    anchor=np.array([0.,math.sqrt((pair.R-.5*pair.b)*(pair.R+.5*pair.b)),0.])
    offset=np.zeros(3,dtype=np.int64)
    if old is not None:
        anchor=np.asarray(old.config.get('grid_anchor',old.origin),float)
        offset=np.asarray(old.config.get('grid_offset',offset),dtype=np.int64)
        live_lo,live_hi=enclosure.live_bounds(old,lookahead)
    while True:
        # Reject an oversized material grid before constructing even a 2-D
        # vertex table. Then estimate the full RK and GH allocation.
        _memory(m,(0,0,0),budget,max_device_bytes)
        low,high,sag=_footprint(pair,m,start,end)
        if old is not None:
            low=np.minimum(low,live_lo)
            high=np.maximum(high,live_hi)
        left,right=_span(low,high,anchor,h,3.)
        if old is not None:
            left=np.minimum(left,-offset)
            right=np.maximum(right,np.array(old.xyz.shape[:3])-1-offset)
        while True:
            shape=tuple(map(int,right-left+1))
            memory=_memory(m,shape,budget,max_device_bytes)
            lo,hi=anchor+h*left,anchor+h*right
            bigger,front=_geometry(pair,m,lo,hi,sag,end)
            if bigger!=m:
                m=bigger
                break
            if front is not None:
                x,y=_span(*front,anchor,h,4.)
                if np.any(x<left) or np.any(y>right):
                    left,right=np.minimum(left,x),np.maximum(right,y)
                    continue
            return m,dict(**memory,shape=list(shape),origin=lo.tolist(),grid_anchor=anchor.tolist(),
                          grid_offset=(-left).tolist(),shift=(-left-offset).tolist(),
                          positive=m.positive,negative=m.negative,layers=m.layers,wall=m.wall,
                          solver_limit=solver.bound(pair,m),t_start=start,t_end=end)


def estimate(pair,mesh,t_end,*,t_start=None,max_bytes=None,max_device_bytes=None):
    """Size and working memory plan without a 3-D allocation. JSON ready."""
    start=min(0.,t_end) if t_start is None else t_start
    return _layout(pair,mesh,t_end,start,None,max_bytes,max_device_bytes)[1]


def plan(pair,mesh,t_end,*,t_start=None,max_bytes=None,max_device_bytes=None):
    """Smallest nonshrinking Mesh for the time bound and enclosure guards."""
    start=min(0.,t_end) if t_start is None else t_start
    return _layout(pair,mesh,t_end,start,None,max_bytes,max_device_bytes)[0]


def restore_axes(collision,config):
    """Rebuild Cartesian coordinates from original integer indices on load."""
    anchor=np.asarray(config['grid_anchor'],dtype=float)
    offset=np.asarray(config['grid_offset'])
    h=collision.mesh.dx
    if (anchor.shape!=(3,) or offset.shape!=(3,) or offset.dtype.kind not in 'iu'
            or not np.isfinite(anchor).all() or not np.array_equal(anchor-h*offset,collision.origin)):
        raise ValueError('inconsistent expanded grid origin')
    for i,n in enumerate(collision.xyz.shape[:3]):
        shape=[1,1,1]
        shape[i]=n
        collision.xyz[...,i]=(anchor[i]+h*(np.arange(n)-int(offset[i]))).reshape(shape)
    collision.config.update(grid_anchor=anchor.tolist(),grid_offset=offset.tolist())
    collision.background=collision.flow=None


def heat_cells(collision):
    """Proper heat integrated per reference cell, phase and branch."""
    heat,face_heat=collision.state[8:10]
    weight=solver.impact_trace._B
    vol=collision.material.vol
    energy=vol*heat
    energy[...,0]=(1.-weight)*energy[...,0]+weight*vol[...,0]*face_heat
    return energy


def heat_columns(collision):
    """Sum down each normal without cancellation across phases or branches."""
    return heat_cells(collision).sum(axis=-1)


def grow(collision,t_end,*,max_bytes=None,max_device_bytes=None,lookahead=0.):
    """Return a new, nested chart, or the input object if already sufficient."""
    old=collision
    if t_end<old.t:raise ValueError('cannot grow backwards in time')
    if lookahead:old.evaluate()
    if ((not lookahead or not enclosure.live_clearance(old,lookahead)['warning'])
            and t_end<=old.limit and old.mesh==wave_buffer(old.pair,old.mesh,t_end)
            and enclosure.certificate(old,t_end)['valid']):
        return old
    m,info=_layout(old.pair,old.mesh,t_end,old.t,old,max_bytes,max_device_bytes,lookahead)
    flags={key:bool(old.config.get(key,False)) for key in ('conservative','compatible','bonds','commuting','mixed','analytic')}
    thermal=old.config.get('thermal',False)
    if thermal:flags.update(thermal=True,heat_rate=old.config['heat_rate'],heat_length=old.config.get('heat_length'))
    new=solver.Collision(old.pair,m,origin=info['origin'],shape=info['shape'],**flags)
    restore_axes(new,info)
    offset=m.negative-old.mesh.negative
    _,_,M,N,K=old.mesh.shape
    field=tuple(slice(i,i+n) for i,n in zip(info['shift'],old.xyz.shape[:3]))
    row=m.wall-old.mesh.wall
    trace=(slice(None),slice(None),slice(row,row+M),slice(offset,offset+N))
    material=trace+(slice(0,K),)
    if not (np.array_equal(new.xyz[field],old.xyz)
            and np.array_equal(new.material.x[material[1:]],old.material.x)
            and np.array_equal(new.material.xface[trace[1:]],old.material.xface)):
        raise ArithmeticError('expansion did not preserve the embedded coordinates')
    if len(new.state)!=len(old.state):raise ValueError('incompatible collision field layout')
    trace_start=4+int(flags['conservative'])+int(flags['compatible'])
    for i,(dst,src) in enumerate(zip(new.state,old.state)):
        if i in (2,3,8):dst[material]=src
        elif flags['mixed'] and i>=trace_start:dst[trace]=src
        else:dst[field]=src
    new.face[trace]=old.face
    if old.mesh.normal_inertia:
        # Displacements belong to labels. Canonical increments are per
        # unit reference measure. Only the old half cells at a growing
        # cut change measure. Preserve each of their integrated impulses
        # and the two independent heat contents. The uncovered fraction
        # arrives cold, even where a cut half-cell becomes a full cell.
        scale=old.material.vol/new.material.vol[material[1:]]
        new.state[3][material][:]*=scale[...,None]
        new.state[7][trace][:]*=scale[...,0,None]
        if thermal:
            new.state[8][material][:]*=scale
            new.state[9][trace][:]*=scale[...,0]
            if hasattr(old.material,'contact_memory'):
                new.material.contact_memory=deepcopy(old.material.contact_memory)
    new.t,new.step=old.t,old.step
    new.trace_monitor=old.trace_monitor
    if old.work_audit is not None:
        if __package__:from .impact_work import Work
        else:from impact_work import Work
        Work(new,history=old.work_audit)
    check=enclosure.certificate(new,t_end)
    if not check['valid']:
        raise ValueError('expanded chart not certified: '+', '.join(check['reasons']))
    return new
