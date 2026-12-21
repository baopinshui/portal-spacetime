"""Read-only coordinate stress test of the connected two-mouth atlas.

The same spacetime diffeomorphism F is prescribed in the periodic collar
coordinates (s,x,y,R*phi). In every other chart M the deformation is
M o F o inverse(M). No state, constitutive term or launch option is changed.
All test events are in the collar or one of its actual chart overlaps.
"""
import numpy as np

if __package__:
    from . import impact_atlas as at, impact_bridge_slicing as sl
    from . import impact_bridge_exterior_map as mp, impact_bridge_disk as db
    from . import impact_geometry as inc
else:
    import impact_atlas as at, impact_bridge_slicing as sl
    import impact_bridge_exterior_map as mp, impact_bridge_disk as db
    import impact_geometry as inc


def deform(U,R):
    """Stretch normal to the cut, bend the cross section, then twist.

    The stretch stays positive, x=0 stays on the cut, and w -> w+2piR
    commutes with all three shears. All time-space Hessian terms are kept.
    """
    Z = U.copy()
    n = len(U)
    eye = np.eye(4)
    J = np.tile(eye,(n,1,1))
    H = np.zeros((n,4,4,4))
    a = np.array([1.3,0.,0.,2./R])
    phase = Z@a
    slope = .32*np.cos(phase)
    value = .32*np.sin(phase)
    scale = np.exp(value)
    Z[:,1] *= scale
    J[:,1] = scale[:,None]*eye[1]+(Z[:,1]*slope)[:,None]*a
    H[:,1] = ((scale*slope)[:,None,None]*(np.outer(eye[1],a)+np.outer(a,eye[1]))
              +(Z[:,1]*(slope*slope-value))[:,None,None]*np.outer(a,a))
    for row,amp,k in ((2,.037,[-1.1,6.,0.,3./R]),(3,.38,[1.5,4.6,7.3,0.])):
        phase = Z@k
        L = np.tile(eye,(n,1,1))
        M = np.zeros_like(H)
        L[:,row] += (amp*np.cos(phase))[:,None]*k
        M[:,row] = (-amp*np.sin(phase))[:,None,None]*np.outer(k,k)
        J,H = sl.compose(L,M,J,H)
        Z[:,row] += amp*np.sin(phase)
    return Z,J,H


def undo(Z,R):
    U = Z.copy()
    U[:,3] -= .38*np.sin(U@[1.5,4.6,7.3,0.])
    U[:,2] -= .037*np.sin(U@[-1.1,6.,0.,3./R])
    U[:,1] *= np.exp(-.32*np.sin(U@[1.3,0.,0.,2./R]))
    return U


def field(r,U):
    Z,J,H = deform(U,r.pair.R)
    g,dg = r.reference(Z[:,1:])[:2]
    return at.pullback(g,dg,J,H)


def light(g,direction):
    """A future null tangent with ds/dlambda=1."""
    gamma = g[:,1:,1:]
    beta = np.linalg.solve(gamma,g[:,1:,0,None])[...,0]
    lapse = np.einsum('ij,ij->i',g[:,1:,0],beta)-g[:,0,0]
    a = np.asarray(direction,float)
    v = np.sqrt(lapse/(a@gamma@a))[:,None]*a-beta
    return np.column_stack((np.ones(len(g)),v))


def _compare(out,key,x,y):
    diff = float(np.max(abs(x-y)))
    if not np.isfinite(diff):
        raise ArithmeticError("nonfinite deformed "+key)
    out[key] = max(diff,out.get(key,0.))


def _inverse(r,E,host,cut):
    if not cut:
        return r.inverse(E,host)
    # At the cut a laboratory point alone has two traces. Specify the
    # inward trace through the central disk, without a sign-of-zero test.
    p = r.pair
    A = p.boost(-host)
    rest = (E-np.array([0.,host*p.b/2.,0.,host*p.d/2.]))@A.T
    s,X,I,K = r.inverse(rest,0)
    return s,X,I@A,np.einsum('nijk,ja,kb->niab',K,A,A)


def _ray(out,g,dg,k,a,J,H):
    """Push a ray, recompute acceleration from the independently supplied
    destination metric, then bring the new ray jet back to the collar."""
    y,b = at.curve_jet(k,a,J,H)
    actual = at.geodesic_acceleration(g,dg,y)
    _compare(out,'null',np.einsum('ni,nij,nj->n',y,g,y),0.)
    _compare(out,'acceleration',b,actual)
    v,c = at.curve_jet(y,actual,*at.inverse_jet(J,H))
    _compare(out,'ray',k,v)
    _compare(out,'acceleration',a,c)
    return y


def _sector(out,grid,disk,U,host,cut=False):
    """Compare direct, exterior and disk routes at the very same events."""
    r = grid.rim
    p = r.pair
    s,X = U[0,0],U[:,1:]
    Z,L,N = deform(U,p.R)
    E,J,H = r.event(s,X,host)
    old,A,B = r.event(s,Z[:,1:],host)
    t,Y,I,K = _inverse(r,E,host,cut)
    _compare(out,'clock',t,s)
    _compare(out,'event',X[:,:2],Y[:,:2])
    _compare(out,'event',np.exp(1j*X[:,2]/p.R),np.exp(1j*Y[:,2]/p.R))
    _compare(out,'jacobian',I@J,np.eye(4))
    _compare(out,'hessian',sl.compose(I,K,J,H)[1],0.)
    # Derive the laboratory field from its own analytic moving source.
    # Pulling the collar field out and then back would be a tautology.
    if np.all(Z[:,2] > 0.):
        # inc.cold is defined only on the inward half of the solid.
        # Reflect the outward bank in the mouth rest frame before use.
        mirror = p.boost(host)@np.diag([1.,1.,1.,-1.])@p.boost(-host)
        center = np.array([0.,host*p.b/2.,0.,host*p.d/2.])
        reflected = (old-center)@mirror.T+center
        jets = inc.cold(p,reflected[:,0]-p.contact,reflected[:,1:],host)
        lab0,dlab0 = at.pullback(*jets[:2],mirror)
    else:
        lab0,dlab0,_ = inc.cold(p,old[:,0]-p.contact,old[:,1:],host)
    transform = sl.compose(*sl.compose(A,B,L,N),I,K)
    lab,dlab = at.pullback(lab0,dlab0,*transform)
    g,dg = field(r,U)
    u,du = at.pullback(lab,dlab,J,H)
    _compare(out,'metric',g,u)
    _compare(out,'derivative',dg,du)
    k = light(g,[-host,.13,-.07])
    a = at.geodesic_acceleration(g,dg,k)
    ky = _ray(out,lab,dlab,k,a,J,H)
    # mp.collar uses physical coordinates but returns derivatives in the
    # collar's numerical basis. Convert these once to the physical basis.
    # A continuation of the native *laboratory* event can be a valid
    # spacetime coordinate but no longer a same-s overlap. Keep these
    # probes and check the spacetime inverse instead of asking for live
    # data at a different event. This is an analytic test only.
    side = np.full(len(X),host)
    P = mp.collar(grid,s,X,side=side,geometry=False)
    nominal = r.slicing.lab_event(s,P)[0]
    off = np.max(abs(nominal-E),axis=1)>1.e-13
    same = ~off
    C,D = np.empty_like(J),np.empty_like(H)
    time = np.full(len(X),s)
    if same.any():
        _,B,T = mp.collar(grid,s,X[same],side=side[same])
        C[same] = B@grid.inv
        D[same] = np.einsum('nijk,ja,kb->niab',T,grid.inv,grid.inv)
    if off.any():
        if disk is not None:raise ValueError('requested disk image is off the common slice')
        # Invert the isolated opposite shoulder. The displacement
        # (delta s,delta w)=(v,-sign*gamma^2*v^2) f leaves u invariant.
        A = E[off]
        t0 = r.atlas.from_external(A[:,0]-p.contact)-r.offset(A[:,2])
        w0 = p.gamma*A[:,3]
        sign = np.where(w0<0.,-1,1)
        u = abs(w0)-mp.W(r,t0,A[:,2])
        lo,hi = mp.lateral(r)
        taper = 1.-mp.bridge._outer_blend(-sign*A[:,1],lo,hi-lo)[0]
        f = mp.profile(r,u)[:,0]*taper
        time[off] = t0+p.v*f
        P[off,2] = w0-sign*(p.gamma*p.v)**2*f
        event,B,T = r.slicing.lab_event(time[off],P[off])
        if np.max(abs(event-A))>2.e-13:raise ValueError('probe outside isolated shoulder inverse')
        C[off],D[off] = sl.compose(*at.inverse_jet(B,T),J[off],H[off])
        out['separate_times'] = out.get('separate_times',0)+int(off.sum())
        out['max_offset'] = max(out.get('max_offset',0.),float(np.max(abs(time-s))))
    event,F,G = r.slicing.lab_event(time,P)
    V,W = sl.compose(F,G,C,D)
    _compare(out,'event',event,E)
    _compare(out,'jacobian',V,J)
    _compare(out,'hessian',W,H)
    ext,dext = at.pullback(lab,dlab,F,G)
    u,du = at.pullback(ext,dext,C,D)
    _compare(out,'metric',g,u)
    _compare(out,'derivative',dg,du)
    _ray(out,ext,dext,k,a,C,D)
    if disk is not None:
        point,M = db._jacobian(r,X,disk.outward)
        other = cut and host == 1
        P2,Q,T = mp.disk(disk,s,point,opposite_trace=np.full(len(X),other))
        _compare(out,'event',P2,P)
        Jd,Hd = sl.compose(*at.inverse_jet(Q,T),C,D)
        _compare(out,'jacobian',Jd,M)
        q,dq = at.pullback(ext,dext,Q,T)
        u,du = at.pullback(q,dq,Jd,Hd)
        _compare(out,'metric',g,u)
        _compare(out,'derivative',dg,du)
        _ray(out,q,dq,k,a,Jd,Hd)
        face,V,W = db._face_event(r,point,disk.outward)
        face[:,0] += s
        boost = p.boost(host)
        face = face@boost.T+[0.,host*p.b/2.,0.,host*p.d/2.]
        _compare(out,'event',E,face)
        V,W = sl.compose(boost@V,np.einsum('ij,njkl->nikl',boost,W),M,Hd)
        _compare(out,'jacobian',V,J)
        _compare(out,'hessian',W,H)
    if cut:
        target,tangent = r.atlas.crossing(E,ky,host)
        dest,J2,H2 = r.event(s,X,-host)
        _compare(out,'event',target,dest)
        _compare(out,'ray',tangent,at.curve_jet(k,a,J2,H2)[0])
        _compare(out,'clock',_inverse(r,target,-host,True)[0],s)
    out['samples'] += len(U)
    out['cuts'] += len(U) if cut else 0


def audit(grid,inward,outward,s):
    """Exercise the native periodic collar and both Cartesian banks."""
    r = grid.rim
    R = r.pair.R
    out = dict(samples=0,cuts=0)
    angles = 2.*np.pi*R*np.arange(16)/16.
    def points(x,y):
        return np.column_stack((np.full(16,s),np.full(16,x),np.full(16,y),angles))
    for host in (-1,1):
        _sector(out,grid,inward,points(0.,-.67),host,True)
        _sector(out,grid,inward,points(.085*host,-.67),host)
        _sector(out,grid,outward,points(.085*host,.67),host)
        _sector(out,grid,None,points(.215*host,.17),host)
        _sector(out,grid,None,points(.215*host,-.17),host)
    return out


def _corner_rate(out,graph,op,U,host):
    """Independent moving-corner test with an exactly reproducible field.

    f is affine in the mortar's (X,Y,w/W) coordinates and multiplies a
    fixed, non-diagonal covariant tensor. Differentiate its exact value
    at the receiver by sampling nearby times, with no grid advance.
    """
    grid,s = graph.sites[0],graph.s
    r = grid.rim
    k = r.pair.gamma**2*r.pair.v
    T = np.array([[-1.,.13,.07,0.],[.13,1.,0.,.09],
                  [.07,0.,1.,.03],[0.,.09,.03,1.]])
    def scalar(P,t):
        return 1.+.35*P[:,0]-.32*P[:,1]+.46*P[:,2]/mp.W(r,t,P[:,1])+.22*t
    pairs = {}
    for src,_,i,B in op.readers:
        tile = graph.sites[src]
        xyz = tile.xyz.reshape(-1,3)
        X = xyz[i]
        A = np.linalg.inv(B)
        if src == 0:
            P = mp.collar(grid,s,X@grid.basis[1:,1:],geometry=False)
        elif src == 3:
            P = X
        else:
            reverse = (X[:,2] == 0.) & ((A[:,3,0] < 0.) != tile.outward)
            P = mp.disk(tile,s,X,opposite_trace=reverse)[0]
        v = A[:,1:,0]
        gap = mp.W(r,s,P[:,1])
        gap_rate = -k*(1.+r.slicing.profile(P[:,1])[1]*v[:,1])
        df = (.22+.35*v[:,0]-.32*v[:,1]
              +.46*(v[:,2]-(P[:,2]/gap)*gap_rate)/gap)
        base = at.tensor(T,A)
        value,rate = np.zeros((2,len(xyz),4,4))
        value[i] = base*scalar(P,s)[:,None,None]
        rate[i] = base*df[:,None,None]
        pairs[src] = value,rate
    got,rate = op.read(pairs)
    def exact(dt):
        X = U.copy()
        X[:,0] += dt
        Z,L,_ = deform(X,r.pair.R)
        P,V,_ = mp.collar(grid,s+dt,Z[:,1:],side=np.full(len(X),host))
        C = V@grid.inv@L
        if dt == 0.:
            slope = r.slicing.profile(P[:,1])[1]
            _compare(out,'transverse_clock_term',slope*C[:,2,0],0.)
        return at.tensor(T,C)*scalar(P,s+dt)[:,None,None]
    h = 1.e-5
    expected = (exact(-2*h)-8.*exact(-h)+8.*exact(h)-exact(2*h))/(12.*h)
    _compare(out,'corner_metric',got,exact(0.))
    _compare(out,'corner_derivative',rate,expected)


def audit_graph(graph):
    """Exercise actual live stencils and moving-frame metric transfer.

    Each point supplies its own first-order Taylor field from the deformed
    metric to the eight donor nodes. Trilinear interpolation reproduces an
    affine field exactly. This isolates geometry and advection errors from
    truncation error in interpolating a genuinely curved field.
    """
    grid = graph.sites[0]
    r,s = grid.rim,graph.s
    angles = 2.*np.pi*r.pair.R*(np.arange(48)+.27)/48.
    out = dict(sources=[0,0,0,0],samples=0,moved_sources=[0,0,0,0],corners=0)
    for host in (-1,1):
        for x,y,src in ((.215,.17,0),(.085,-.88,1),(.085,.88,2),(.615,.15,3)):
            X = np.column_stack((np.full(len(angles),x*host),np.full(len(angles),y),angles))
            U = np.column_stack((np.full(len(angles),s),X))
            g,dg = field(r,U)
            P,J,H = mp.collar(grid,s,X,side=np.full(len(X),host))
            J = J@grid.inv
            H = np.einsum('nijk,ja,kb->niab',H,grid.inv,grid.inv)
            ext,dext = at.pullback(g,dg,*at.inverse_jet(J,H))
            # Also move each query through the actual atlas. A query
            # crossing a tile edge must be able to change donor.
            Z,L,N = deform(U,r.pair.R)
            moved,V,W = mp.collar(grid,s,Z[:,1:],side=np.full(len(X),host))
            V,W = sl.compose(V@grid.inv,np.einsum('nijk,ja,kb->niab',W,grid.inv,grid.inv),L,N)
            if src == 3:
                shifted = graph.plan(moved,V,0,dC=W[:,:,:,0])
            else:
                shifted = graph.plan(moved,np.broadcast_to(np.eye(4),J.shape),3)
            counts = np.zeros(len(X),int)
            for op in shifted:
                if not len(op.dst):
                    continue
                np.add.at(counts,op.dst,1)
                _compare(out,'partition',op.w.sum(axis=1),1.)
                if hasattr(op,'src'):
                    out['moved_sources'][op.src] += len(op.dst)
                    readers = [(op.src,op.idx)]
                else:
                    out['corners'] += len(op.dst)
                    readers = [(k,idx) for k,_,idx,_ in op.readers]
                    _compare(out,'partition_derivative',op.dw.sum(axis=1),0.)
                    if src == 3:
                        _corner_rate(out,graph,op,U[op.dst],host)
                for site,idx in readers:
                    if not graph.active[site].ravel()[idx].all():
                        raise ValueError('moved query reads an inactive node')
            if not np.all(counts == 1):
                raise ValueError('missing or multiply owned moved probe')
            tile = graph.sites[src]
            if src == 3:
                routes = graph.plan(P,J,0,dC=H[:,:,:,0])
                target,dt = g,dg[:,0]
                pos,A,B = P,ext,dext
            else:
                routes = graph.plan(P,np.broadcast_to(np.eye(4),J.shape),3)
                target,dt = ext,dext[:,0]
                if src == 0:
                    pos = X@grid.inv[1:,1:]
                    A,B = at.pullback(g,dg,grid.basis)
                else:
                    pos,_ = db._jacobian(r,X,tile.outward)
                    _,M,N = mp.disk(tile,s,pos)
                    A,B = at.pullback(ext,dext,M,N)
            coords = tile.xyz.reshape(-1,3)
            # Independent buffers. Never write into a live grid array.
            value = np.zeros((len(coords),4,4))
            rate = np.zeros((len(coords),4,4))
            pairs = {src:(value,rate)}
            covered = np.zeros(len(X),int)
            for op in routes:
                if getattr(op,'src',None) != src:
                    raise ValueError('this probe no longer has the requested donor')
                if not graph.active[src].ravel()[op.idx].all():
                    raise ValueError('inactive deformation donor')
                np.add.at(covered,op.dst,1)
                for k,j in enumerate(op.dst):
                    ids = op.idx[k]
                    delta = coords[ids]-pos[j]
                    if src == 0:
                        period = grid.ring.length
                        delta[:,2] -= period*np.rint(delta[:,2]/period)
                    _compare(out,'barycenter',op.w[k]@delta,0.)
                    value[ids] = A[j]+np.einsum('ik,kab->iab',delta,B[j,1:])
                    rate[ids] = B[j,0]
                    received,velocity = op.read(pairs)
                    _compare(out,'metric',received[k],target[j])
                    _compare(out,'time_derivative',velocity[k],dt[j])
            if not np.all(covered == 1):
                raise ValueError('missing or multiply owned deformed probe')
            out['sources'][src] += len(X)
            out['samples'] += len(X)
    return out
