"""A priori enclosure of the *incident* causal front on the actual grid.

Units are metres, including t=T-T_contact. No evolution, GPU or file I/O.
Assumes the outer front meets the undisturbed incident solution continuously.
It does not bound a nonzero incoming signal or a numerical stencil tail.
See logs/common/impact_mesh_checks.md for the basic geometric construction.
"""
import math
import numpy as np


def _partition(a,umin,pmax,n=128,du_norm=None):
    """Analytic bounds over whole (w/a,l=p/w) rectangles.

    Use a fixed partition and intersect it with the requested domain. The
    bounds then describe nested boxes as the requested time increases.
    In the rest chart write l=p/w, c=u/w, t=1/s_w, x=s_p/s_w,
    q=p/B(s), k=q B'(s), m²=1-q², N=m²+k². The two identities
      |grad u|²=((t-kx)²+m² x²)/c², grad u . grad p=(kt-Nx)/c
    retain the cancellation between k and x. No sampled speeds are used.
    """
    if umin>=a or pmax<=0.:
        return 1.,0.,0.
    z=umin/a
    if z<=0.:
        raise ValueError('inward chart does not cover u<=0')
    edges=np.arange(n+1,dtype=float)/n
    active=edges[1:]>z
    wl=np.maximum(z,edges[:-1][active,None])
    wh=edges[1:][active,None]
    dh,dl=1.-wl,1.-wh
    ang=.5*np.pi
    fl=wl/(1.-np.cos(ang*wl)/ang)
    fh=wh/(1.-np.cos(ang*wh)/ang)
    rl,rh=fl*np.sin(ang*wl),fh*np.sin(ang*wh)
    lmax=np.minimum(np.sqrt((wh-z)*(wh+z))/wh,(pmax/a)/wl)
    edges=edges[:1+max(1,math.ceil(float(lmax.max())*n))]
    ll=np.minimum(lmax,edges[None,:-1])
    lh=np.minimum(lmax,edges[None,1:])
    el=dl**2/(dl**2+(wh*lh)**2)
    eh=dh**2/(dh**2+(wl*ll)**2)
    # r=w B'/B, e=d²/(d²+p²), x/l=1-(1-r)e²/s_w.
    # s_w=1+(w² B''/B + 1-r²) l² e/2 + (1-r)d/w (1-e)².
    swlo=1.+(ang*wl*fl*np.cos(ang*wh)+1.-rh**2)*ll**2*el*.5+(1.-rh)*dl/wh*(1.-eh)**2
    swhi=1.+(ang*wh*fh*np.cos(ang*wl)+1.-rl**2)*lh**2*eh*.5+(1.-rl)*dh/wl*(1.-el)**2
    xl=1.-(1.-rl)*eh**2/swlo
    xh=1.-(1.-rh)*el**2/swhi
    # Integrate the monotone B' over [s,w] to bound f=w/B(s), rather
    # than dropping the coordinate correction when p/w is close to 1.
    dl_s=.5*(1.-rh)*ll**2*el
    dh_s=.5*(1.-rl)*lh**2*eh
    mu=np.sin(ang*wl*(1.-dh_s))
    mu_hi=np.sin(ang*wh*(1.-dl_s))
    fmin=1./(1./fl-mu*dl_s)
    fmax=np.minimum(1.,1./(1./fh-np.sin(ang*wh)*dh_s))
    kl,kh=fmin*mu,fmax*mu_hi            # bounds on k/l
    deficit=(lh*fmax)**2*(1.-mu**2)     # 1-N=q²(1-B'²)
    nl,nh=1.-deficit,1.-(ll*fmin)**2*(1.-mu_hi**2)
    c2=np.maximum((z/wh)**2,(1.-lh)*(1.+lh))
    peak=1.
    # With y=x/l the exact squared norm is
    # t² + (l/c)²[(t-(k/l)y)²+(1-f²)y²] + l² f²(1-B'²)y².
    # This positive form avoids loss of sharpness at small c. The
    # majorant is convex in t and y separately, so use rectangle corners.
    for t in (1./swhi,1./swlo):
        for y in (xl,xh):
            diff=np.maximum(t-kl*y,kh*y-t)
            bound=t*t+lh**2/c2*(diff**2+(1.-fmin**2)*y*y)+deficit*y*y
            peak=max(peak,float(np.max(bound)))
    cross=float(np.max(lh/np.sqrt(c2)*np.maximum(kh/swlo-nl*xl,nh*xh-kl/swhi)))
    if du_norm is None:
        return math.sqrt(peak),cross,None
    # Bound the two-dimensional meridional metric directly. The only
    # affected lab covectors are du (norm du_norm) and dp (unit), orthogonal
    # in the Euclidean norm used for the eigenvalue perturbation bound.
    # With S=s_p, g_uu=c² s_w² N/m², g_up=c s_w (N S-k)/m²,
    # g_pp-1=((S-k)²+(q²-k²)(1-S²))/m².
    sl,sh=swlo*xl,swhi*xh                    # bounds on S/l
    uu=np.maximum(swhi**2-1.,
                  lh**2*(1.-kl**2*c2/(1.-(fmin*lh)**2)))
    up=lh/np.sqrt(c2)*swhi*np.maximum(nh*sh-kl,kh-nl*sl)
    pp=(lh**2*np.maximum(sh-kl,kh-sl)**2+
        deficit*np.maximum(1.,(lh*sh)**2-1.))/c2
    uu*=du_norm**2
    up*=du_norm
    delta=.5*(uu+pp+np.hypot(uu-pp,2.*up))
    return math.sqrt(peak),cross,float(delta.max())


def _overlap_bound(pair,t,pmax):
    """Sum of the two one-branch Euclidean operator-norm bounds."""
    umin=pair.a-2.*pair.gamma*pair.v*t
    norm=pair.gamma*math.hypot(1.,pair.v)
    return 2.*_partition(pair.a,umin,pmax,du_norm=norm)[2]


def _speeds(pair,umin,pmax):
    K,cross,_=_partition(pair.a,umin,pmax)
    v=pair.v
    if K*v>=1.:
        # Refine the same analytic enclosures on a nested partition.
        # At the deep throat edge a small patch of large |grad u|
        # determines the signature of a whole Cartesian box.
        K,cross,_=_partition(pair.a,umin,pmax,n=512)
    D=(1.-v*K)*(1.+v*K)
    if D<=0.:
        return None
    def speed(norm2,mixed):
        # |dF| <= V dT for every future causal tangent if
        # |grad F +/- V Gamma v grad u| <= V Gamma.
        a=v*mixed
        return (a+math.sqrt(a*a+norm2*D))/(pair.gamma*D)
    transverse=speed(1.,cross)
    axial=(K-v)/(1.-v*K)
    j=math.sqrt(max(0.,(pair.a-umin)*(pair.a+umin)))/umin
    if 0.<=pmax<pair.a:
        j=min(j,pmax/math.sqrt((pair.a-pmax)*(pair.a+pmax)))
    depth=speed(K*K+2.*j*cross+j*j,K*K+j*cross)
    return dict(transverse=transverse,axial=axial,depth=depth,
                grad_u=K,minus_gTT_lower=pair.gamma**2*D)


def _front_speeds(pair,umin,pmax,t,speed):
    # The entire field must first pass the spacelike check. The leading
    # front itself can use a narrower slab. If its speed over |Z|<=C*t is
    # bounded by C then it cannot be first to exit that slab, since each
    # source starts at |Z|<=v*s, 0<=s<=t. This avoids positive feedback
    # from unused outer layers near the coordinate limit.
    C=1.+pair.v
    if speed['axial']>C:
        u=pair.a-pair.gamma*(pair.v+C)*t
        if u>umin:
            s=_speeds(pair,u,pmax)
            if s is not None and s['axial']<=C:
                speed=s
    for _ in range(3):
        u=pair.a-pair.gamma*(pair.v+speed['axial'])*t
        if u<=umin:break
        s=_speeds(pair,u,pmax)
        if s is None or s['axial']>speed['axial']:break
        speed=s
    return speed


def _result(info,reasons):
    info['reasons']=reasons
    info['geometry_valid']=not reasons
    info['valid']=not reasons and info['within_solver_limit']
    if not info['within_solver_limit']:
        reasons.append('requested t_end exceeds solver.limit')
    return info


def _live_points(c,rates=None):
    """Actual emission and metric-sampling points, in bounded phase slabs."""
    m=c.material
    for phase,D in enumerate(c.state[2]):
        x=m.x.reshape(-1,3)
        v=m.v0.reshape(-1,3)
        q=D.reshape(-1,3)
        if rates is not None:dv=rates[2][phase].reshape(-1,3)
        for i in range(0,len(x),32768):
            k=slice(i,i+32768)
            yield 'centroid',x[k]+c.t*v[k]+q[k],None if rates is None else v[k]+dv[k]
        if not hasattr(c,'face'):continue
        speed=m.v0[...,0,:]
        A=m.xface+c.t*speed+c.face[phase]
        dynamic=c.mesh.normal_inertia
        vA=vB=None
        if dynamic and rates is not None:
            V=speed+rates[2][phase,...,0,:]
            slip=rates[6][phase]
            vA=(V+slip).reshape(-1,3)
            vB=(V-slip/3.).reshape(-1,3)
        yield 'A',A.reshape(-1,3),vA
        if dynamic:
            # A carries 1/4 of the volume, B the other 3/4. B can be
            # outside the convex hull of the surface and its centroid.
            C=m.x[...,0,:]+c.t*speed+D[...,0,:]
            yield 'B',(C+(C-A)/3.).reshape(-1,3),vB


def live_bounds(c,dt=0.):
    """Include an optional tangent predictor on a synchronized slice.

    It only reserves extra field sites. No positions or times in the
    material solution are changed by this estimate.
    """
    if not (math.isfinite(dt) and dt>=0.):raise ValueError('invalid lookahead')
    rates=c.evaluate()[0] if dt else None
    lo=np.full(3,np.inf)
    hi=-lo
    for _,x,v in _live_points(c,rates):
        lo=np.minimum(lo,x.min(axis=0))
        hi=np.maximum(hi,x.max(axis=0))
        if dt and v is not None:
            end=x+dt*v
            lo=np.minimum(lo,end.min(axis=0))
            hi=np.maximum(hi,end.max(axis=0))
    return lo,hi


def live_clearance(c,dt=0.):
    """Report current donor room and linear travel to the three-cell guard.

    dt and linear_guard_dt are in the child's local clock. Supply the
    next inspection interval as dt. A cached evaluate() adds the measured
    velocities without another RHS call. Tangent extrapolation is only
    an early warning. It never selects a step or certifies future motion.
    """
    if not (math.isfinite(dt) and dt>=0.):raise ValueError('invalid inspection interval')
    h=float(c.mesh.dx)
    lo,hi=c.xyz[0,0,0],c.xyz[-1,-1,-1]
    flow=getattr(c,'flow',None)
    rates=None if flow is None else flow[0]
    streams={}
    for name,x,v in _live_points(c,rates):
        if not np.isfinite(x).all():raise ValueError('nonfinite live material position')
        dist=np.minimum(x.min(axis=0)-lo,hi-x.max(axis=0))/h
        row=streams.setdefault(name,dict(cells=np.full(3,np.inf),max_speed=None,linear_guard_dt=None))
        row['cells']=np.minimum(row['cells'],dist)
        if v is None:continue
        if not np.isfinite(v).all():raise ValueError('nonfinite live material velocity')
        speed=abs(v)
        row['max_speed']=max(row['max_speed'] or 0.,float(speed.max()))
        # Use each point's own tangent and distance to its destination.
        gap=np.where(v<0.,x-lo,hi-x)-3.*h
        with np.errstate(over='ignore'):
            eta=float(np.divide(gap,speed,out=np.full_like(gap,np.inf),where=speed>0.).min())
        if math.isfinite(eta):
            prev=row['linear_guard_dt']
            row['linear_guard_dt']=eta if prev is None else min(prev,eta)
    for row in streams.values():
        row['min_cells']=float(row['cells'].min())
        row['cells']=row['cells'].tolist()
        if row['min_cells']<=3.:row['linear_guard_dt']=0.
    room=min(r['min_cells'] for r in streams.values())
    eta=min((r['linear_guard_dt'] for r in streams.values() if r['linear_guard_dt'] is not None),
            default=None)
    return dict(min_cells=room,reserve_cells=room-3.,linear_guard_dt=eta,dt=float(dt),
                warning=room<=3. or (eta is not None and eta<=float(dt)),
                velocities=all(r['max_speed'] is not None for r in streams.values()),streams=streams)


def certificate(collision,t_end):
    """JSON-ready startup check, including cold travel before first contact.

    For a restart at t>0 the front is measured from first contact, while
    interpolation checks cover the requested interval and current displacements.
    'geometry_valid' excludes the solver's independent time cap. 'valid'
    requires both. All margins are in cells before removing the guard.
    """
    c=collision
    p,m,v=c.pair,c.mesh,c.material
    start,end,limit=float(c.t),float(t_end),float(c.limit)
    if not all(map(math.isfinite,(start,end,limit))):
        raise ValueError('finite t_start, t_end and time limit required')
    info=dict(t_start=start,t_end=end,solver_limit=limit,within_solver_limit=end<=limit,
              front_active=end>=0.,front_margin_cells=None,min_front_margin_cells=None,
              material_margin_cells=None,min_material_margin_cells=None,
              donor_margin_cells=None,min_donor_margin_cells=None,u_min=None,speeds=None)
    errors=[]
    if end<start:
        return _result(info,['t_end precedes the current state'])
    grid=c.xyz
    if grid.ndim!=4 or grid.shape[-1]!=3 or min(grid.shape[:3])<3 or not np.isfinite(grid).all():
        return _result(info,['invalid Cartesian grid'])
    lo,hi=grid.min(axis=(0,1,2)),grid.max(axis=(0,1,2))
    h=float(m.dx)
    info.update(shape=list(grid.shape[:3]),grid_lo=lo.tolist(),grid_hi=hi.tolist())
    for i in range(3):
        target=c.origin[i]+h*np.arange(grid.shape[i])
        shape=[1,1,1]
        shape[i]=-1
        if not np.allclose(grid[...,i],target.reshape(shape),atol=1.e-14,rtol=1.e-14):
            return _result(info,['grid is inconsistent with the interpolation map'])
    def margin(name,values):
        info[name+'_margin_cells']=values.tolist()
        info['min_'+name+'_margin_cells']=float(values.min())
    # Before contact both reference branches travel freely. Each Cartesian
    # component is affine in time. Its extrema occur at interval endpoints.
    donor=np.full(3,np.inf)
    for t in (start,end):
        points=(v.x+v.v0*t).reshape(-1,3)
        donor=np.minimum(donor,np.minimum(points.min(0)-lo,hi-points.max(0))/h)
    if getattr(c,'state',None) is not None:
        live_lo,live_hi=live_bounds(c)
        donor=np.minimum(donor,np.minimum(live_lo-lo,hi-live_hi)/h)
    if not np.isfinite(donor).all():
        return _result(info,['nonfinite material position'])
    margin('donor',donor)
    if donor.min()<=3.:
        errors.append('reference or current donor has at most three cells to the field boundary')
    # For either side the smallest u over the full interval occurs at end,
    # including an entirely precontact interval (do not replace end by |t|).
    G,R,a,b,V=map(float,(p.gamma,p.R,p.a,p.b,p.v))
    info['clock']='throat c*tau' if m.tangent else 'exterior c*t'
    # A geometric chart can cover a shock with much less than one layer
    # per elapsed light travel distance. Expose it separately from CFL.
    info['max_duration_over_first_layer']=max(0.,end)/m.depth
    info['reference_contact']=p.contact
    info['inward_ray_chart_edge']=a/(G*(1.+V))
    if m.tangent:
        if math.hypot(*np.maximum(abs(lo[:2]),abs(hi[:2])))>=R or max(abs(lo[2]),abs(hi[2]))>=a:
            errors.append('grid leaves the interior of the host throat')
        # Earliest possible influence from the exterior contacts on a
        # previously cold front. Y is unchanged across both bank maps.
        original_v=V/(1.+math.sqrt((1.-V)*(1.+V)))
        ymax=max(abs(lo[1]),abs(hi[1]))
        info['incident_isolation_margin_m']=math.sqrt(.75)*R-ymax-(a/V+max(0.,end))/(1.-original_v)
        if info['incident_isolation_margin_m']<=0.:
            errors.append('central patch cannot assume isolation from earlier exterior impacts')
    umin=a-G*(max(abs(float(lo[2])),abs(float(hi[2])))+V*end)
    info['u_min']=umin
    if lo[1]<=0. and not m.tangent:
        errors.append('positive-Y chart reaches the symmetry plane')
    if umin<=0.:
        return _result(info,errors+['inward chart reaches u=0'])
    pmax=math.hypot(max(abs(lo[0]),abs(hi[0]))+.5*b,max(abs(lo[1]),abs(hi[1])))-R
    global_speed=_speeds(p,umin,pmax)
    if global_speed is None:
        return _result(info,errors+['cannot certify spacelike cold slices on this grid'])
    info['speeds']=global_speed
    if end<0.:
        return _result(info,errors)
    # Wherever both branches are present |Z| <= v*t, so their individual
    # coframes differ little from a spatial rotation. A strict operator
    # norm bound below 1 preserves the signature and the spatial block.
    t=end
    u_overlap=a-2.*G*V*t
    if u_overlap<=0.:
        return _result(info,errors+['cold overlap extends beyond the inward chart'])
    deviation=_overlap_bound(p,t,pmax)
    info['overlap_metric_norm_bound']=deviation
    if deviation>=1.:
        errors.append('cannot bound the two-branch reference metric inside the overlap')
    # Use a nested axial slab for the front itself. Starting with a bound
    # on the entire box, the front never leaves |Z| <= Vz*t. Reapplying
    # the analytic estimate there can only sharpen the prior enclosure.
    speed=_front_speeds(p,umin,pmax,t,global_speed)
    info['front_speeds']=speed
    horizontal,vertical=speed['transverse'],speed['axial']
    # A projected material triangle can dip slightly below radius R. The
    # barycentric squared-radius deficit is <= diameter²/3.
    xy=v.xface[...,:2].reshape(2,-1,2)[:,v.top[0]]
    diameter=np.linalg.norm(xy-np.roll(xy,1,axis=2),axis=-1).max()
    sag=float(diameter*diameter/(3.*R))
    screen=2.*math.sqrt(a*G*V*t)
    # Maximize screen(s) + V_perp*(t-s) for all possible source times.
    s=min(t,a*G*V/horizontal**2)
    reach=2.*math.sqrt(a*G*V*s)+horizontal*(t-s)
    neg=sag+horizontal*t
    deep=max(speed['depth'],2.*G*V)*t
    if m.tangent:
        # On either face f(p)=a-sqrt(a²-p²) is convex and increasing.
        # At a first impact f(p1)+f(p2)<=2*G*V*t and the mean radius
        # is at least hypot(R,Y), also on the linear triangles.
        mid=math.sqrt(G*V*t*(2.*a-G*V*t)) if m.wall and m.tail_growth else screen
        ymax=math.sqrt(mid*(2.*R+mid))
        neg=ymax+horizontal*t
    info.update(sagitta=sag,screen=screen,material_reach=[reach,neg,deep])
    # Use actual branch extents, including the staggered other-radius edge.
    X,Y,Z=np.moveaxis(v.x,-1,0)
    sign=np.array([-1.,1.])[:,None,None,None]
    P=np.hypot(X-sign*b/2,Y)-R
    Q=np.hypot(X+sign*b/2,Y)-R
    if np.max(abs(P))>=a:
        return _result(info,errors+['material chart reaches the rounded equator'])
    depth=G*sign*Z+np.sqrt((a-P)*(a+P))-a
    extent=min(P.max(axis=1).min(),Q.max(axis=2).min())
    material=np.array([(extent-reach)/m.pitch,(-Q.min(axis=2).max()-neg)/m.pitch,
                       (depth.max(axis=3).min()-deep)/m.widths[-1]])
    if m.tangent:
        material[:2]=[(P.max(axis=1).min()-reach)/m.pitch,
                      (min(-Y.min(axis=2).max(),Y.max(axis=2).min())-neg)/m.tangent]
    if m.wall:
        # The cap stops at p=positive*pitch. On the wall the cut is at
        # d=wall_reach(wall). Even for a bounded meridian both partial
        # derivatives are positive. Thus the smallest penetration at
        # either cut is on the trace (u=0), and d>=u at the deep cut.
        material[0]=(m.radius(m.positive)-reach)/(m.radius(m.positive)-m.radius(m.positive-1))
        material[2]=(v.nodes[-1]-deep)/m.widths[-1]
        material=np.append(material,(m.wall_reach(m.wall)-deep)/m.wall_widths[-1])
    margin('material',material)
    if material.min()<=1.:
        errors.append('less than one full material layer beyond the causal envelope')
    # Invert the two excess-radius bounds at the positive-Y intersection.
    x=(screen+sag)*(2.*R+screen-sag)/(2.*b)
    if m.tangent:
        y1=ymax
        y0=-y1
    else:
        yy=(R-sag)**2-.25*b*b-x*x
        if yy<=0. or sag>=R:
            return _result(info,errors+['the two projected contact regions may meet'])
        y0=math.sqrt(yy)
        y1=math.sqrt((R+screen)**2-.25*b*b)
    front_lo=np.array([-x-horizontal*t,y0-horizontal*t,-vertical*t])
    front_hi=np.array([x+horizontal*t,y1+horizontal*t,vertical*t])
    clearance=np.minimum(front_lo-lo,hi-front_hi)/h
    info.update(front_lo=front_lo.tolist(),front_hi=front_hi.tolist())
    margin('front',clearance)
    if clearance.min()<=4.:
        errors.append('field front has at most four cells of clearance')
    if front_lo[1]<=0. and not m.tangent:
        errors.append('mirrored fronts may meet')
    return _result(info,errors)
