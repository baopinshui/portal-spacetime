"""Conservative damping of short material waves at fixed geometry.

All local algebra uses phase-normalized p,H. The physical sign is restored
on the increments and on the impulses supplied to the metric solver.
There is no coupling between branches or phases through this operator.
"""
import math
from copy import copy

import numpy as np
from numba import njit

if __package__:
    from . import impact_material as mat, impact_material_jit as jit
else:
    import impact_material as mat, impact_material_jit as jit

_CACHE = not __package__
_EPS = np.finfo(float).eps
_BLOCK = 2048


@njit(cache=_CACHE, nogil=True)
def _bounds(g, D, R, vol, scale):
    """Bound ||H_pp||/V by dropping the positive boost rank-one term."""
    alpha, mobility = np.empty(len(R)), np.empty(len(R))
    inv, B, beta = np.empty((3, 3)), np.empty((3, 3)), np.empty(3)
    for i in range(len(R)):
        if vol[i] == 0.:
            alpha[i] = mobility[i] = 0.
            continue
        a2, _ = jit._adm(g[i], inv, beta)
        alpha[i] = math.sqrt(a2)
        for j in range(3):
            for k in range(3):
                B[j,k] = D[i,j,k] + R[i]/alpha[i]*g[i,j+1,k+1]
        jit._inv(B, inv, True)
        norm = 0.
        for j in range(3):
            norm = max(norm, scale[j]*(abs(inv[j,0])*scale[0]+abs(inv[j,1])*scale[1]
                                      +abs(inv[j,2])*scale[2]))
        mobility[i] = norm/vol[i]
    return alpha, mobility


@njit(cache=_CACHE, nogil=True)
def _orthonormal(basis):
    """Orthonormalize three spatial rows of the six directional offsets."""
    for k in range(3):
        norm2 = 0.
        for q in range(6):
            norm2 += basis[k,q]**2
        for _ in range(2):
            for l in range(k):
                proj = 0.
                for q in range(6):
                    proj += basis[k,q]*basis[l,q]
                for q in range(6):
                    basis[k,q] -= proj*basis[l,q]
        r2 = 0.
        for q in range(6):
            r2 += basis[k,q]**2
        for q in range(6):
            basis[k,q] = (basis[k,q]/math.sqrt(r2)
                          if r2 > (16.*_EPS)**2*norm2 else 0.)


@njit(inline="always")
def _near(i,ids,dims,stride,period,mobility):
    ids[6] = i
    for a in range(3):
        pos = (i//stride[a])%dims[a]
        ids[2*a] = i-stride[a] if pos else i
        ids[2*a+1] = i+stride[a] if pos+1 < dims[a] else i
    if period and dims[2] > 1:
        az = i%dims[2]
        if az == 0:
            ids[4] = i+dims[2]-1
        if az+1 == dims[2]:
            ids[5] = i-dims[2]+1
    for q in range(6):
        if mobility[ids[q]] == 0.:
            ids[q] = i


@njit(cache=_CACHE, nogil=True)
def _stencil_roles(v,dims,stride,period,mobility):
    """Keep all rows sharing a node with a nonconstant row, including
    rows that can affect only the explicit stability bound."""
    n = len(v)
    ids = np.empty(7,dtype=np.int64)
    roles = np.zeros(n,dtype=np.uint8)
    touched = np.zeros(n,dtype=np.bool_)
    count = 0
    for i in range(n):
        if mobility[i] == 0.:
            continue
        _near(i,ids,dims,stride,period,mobility)
        for q in range(6):
            j = ids[q]
            if v[i,0]!=v[j,0] or v[i,1]!=v[j,1] or v[i,2]!=v[j,2]:
                roles[i] = 2
                count += 1
                for k in range(7):
                    touched[ids[k]] = True
                break
        if 2*count >= n:
            roles[:] = 2
            return roles
    if count:
        for i in range(n):
            if roles[i] or mobility[i] == 0.:
                continue
            _near(i,ids,dims,stride,period,mobility)
            for q in range(7):
                if touched[ids[q]]:
                    roles[i] = 1
                    break
    return roles


@njit(inline="always")
def _row(a,b,basis,multiplier):
    for q in range(7):
        b[q] = 0.
    b[2*a] = b[2*a+1] = multiplier
    for k in range(3):
        proj = multiplier*(basis[k,2*a]+basis[k,2*a+1])
        for q in range(6):
            b[q] -= proj*basis[k,q]


@njit(inline='always')
def _dissipative(change,absolute):
    """Largest fraction of the residual mode paid for by actual work.

    For a stencil row b set a=b.v and r=b.(v-v_ref). The force uses
    f=lambda*r, 0<=lambda<=1. Nonnegative heating needs a.f >= |f|^2
    in the same load bound as the original operator. Use a.f for the
    budget, so that the actual canonical work still cancels row by row.
    """
    power=jit._dot(absolute,change)
    square=jit._dot(change,change)
    if power<=0. or square==0.:
        change[:]=0.
        return 0.
    if power<square:
        ratio=power/square
        change*=ratio
        power*=ratio
    return power


@njit(cache=_CACHE, nogil=True)
def _impulses(x,v,alpha,mobility,dims,rate_dt,want_edges,period,actual=None):
    """Transpose of affine-free centered differences. The first pass
    assembles the load bound. Reconstruct only the single row needed by
    the second pass, in the same summation order as the forward pass.
    """
    n = len(x)
    stride = (dims[1]*dims[2],dims[2],1)
    roles = _stencil_roles(v,dims,stride,period,mobility)
    load = np.zeros(n)
    I = np.zeros_like(x)
    budget = np.zeros(n)
    edges = np.zeros((n if want_edges else 0,3,3))
    ids = np.empty(7,dtype=np.int64)
    b = np.empty(7)
    basis = np.empty((3,6))
    lengths = np.empty(6)
    change = np.empty(3)
    absolute = np.empty(3)
    for stage in range(2):
        for i in range(n):
            if mobility[i] == 0. or (stage and roles[i] != 2):
                continue
            _near(i,ids,dims,stride,period,mobility)
            az = i%dims[2]
            for q in range(6):
                j = ids[q]
                l2 = 0.
                for k in range(3):
                    r = x[j,k]-x[i,k]
                    if k == 2 and i != j:
                        if q == 4 and az == 0:
                            r -= period
                        if q == 5 and az == dims[2]-1:
                            r += period
                    basis[k,q] = r
                    l2 += r*r
                lengths[q] = math.sqrt(l2)
            if roles[i]:
                _orthonormal(basis)
            for a in range(3):
                if ids[2*a] == i or ids[2*a+1] == i:
                    continue
                span = lengths[2*a]+lengths[2*a+1]
                if not span > 0.:
                    raise ArithmeticError("collapsed material fibre")
                if not roles[i]:
                    continue
                _row(a,b,basis,1.)
                norm = 0.
                for q in range(6):
                    b[6] -= b[q]
                    norm += abs(b[q])
                norm += abs(b[6])
                if norm <= 32.*_EPS:
                    continue
                mass_inv = 0.
                for q in range(7):
                    b[q] /= norm
                    mass_inv += abs(b[q])*mobility[ids[q]]
                tau = rate_dt*alpha[i]*(2./span)/mass_inv
                if not stage:
                    for q in range(7):
                        j = ids[q]
                        load[j] += tau*abs(b[q])*mobility[j]
                    continue
                if tau == 0.:
                    continue
                s = 0.
                for q in range(7):
                    if b[q] != 0.:
                        s = max(s,load[ids[q]])
                strength = tau*(-math.expm1(-s)/s)
                for k in range(3):
                    c = error = 0.
                    moment = 0.
                    for q in range(6):
                        w = v[ids[q],k]
                        c += b[q]*(w-v[i,k])
                        error += abs(b[q])*(abs(w)+abs(v[i,k]))
                        if actual is not None:
                            z = actual[ids[q],k]
                            moment += b[q]*(z-actual[i,k])
                            error += abs(b[q])*(abs(z)+abs(actual[i,k]))
                    change[k] = c if abs(c) > 32.*_EPS*error else 0.
                    if actual is not None:absolute[k]=moment
                power = jit._dot(change,change) if actual is None else _dissipative(change,absolute)
                work = strength*power
                for q in range(7):
                    j = ids[q]
                    budget[j] += abs(b[q])*work
                    if q == 6 or b[q] == 0.:
                        continue
                    for k in range(3):
                        impulse = -strength*b[q]*change[k]
                        I[j,k] += impulse
                        I[i,k] -= impulse
                        if want_edges:
                            if q%2 == 0:
                                edges[j,q//2,k] += impulse
                            else:
                                edges[i,q//2,k] -= impulse
    return I,budget,edges


@njit(cache=_CACHE, nogil=True)
def _local_rays(i,x,g,scale,mobility,dims,stride,period,length,ptr,ids,w,keys,arcs):
    """Integrate the six arcs of one star. Each undirected axis can use
    at most its own extent in scratch entries, even on a periodic seam.
    """
    rays = coarse = short = 0
    ptr[0] = 0
    for q in range(6):
        a = q//2
        step = stride[a] if q%2 else -stride[a]
        pos = (i//stride[a])%dims[a]
        cyclic = period and a == 2
        limit = dims[a]//2 if cyclic else (dims[a]-1-pos if q%2 else pos)
        j = i
        total = 0.
        r = ptr[q]
        for p in range(limit):
            other = j+step
            seam = 0.
            if cyclic:
                if q == 4 and p == pos:
                    other += dims[2]
                    seam = -period
                elif q == 5 and p+pos+1 == dims[2]:
                    other -= dims[2]
                    seam = period
            if not mobility[other]:
                break
            # Adjacent stars reuse most arcs. A bounded direct-mapped
            # cache stores their proper lengths, never their neighbours.
            key = j if q%2 else other
            slot = key & 2047
            if keys[slot,a] == key:
                h = arcs[slot,a]
            else:
                dx = (x[other,0]-x[j,0])/scale[0]
                dy = (x[other,1]-x[j,1])/scale[1]
                dz = (x[other,2]-x[j,2]+seam)/scale[2]
                delta = (dx,dy,dz)
                s2 = 0.
                for k in range(3):
                    for l in range(3):
                        s2 += .5*(g[j,k+1,l+1]+g[other,k+1,l+1])*delta[k]*delta[l]
                if not s2 > 0.:
                    raise ArithmeticError("collapsed material edge")
                h = math.sqrt(s2)
                keys[slot,a],arcs[slot,a] = key,h
            total += h
            ids[r],w[r] = other,h
            r += 1
            j = other
            if total >= length:
                break
        ptr[q+1] = r
        if r == ptr[q]:
            continue
        first = w[ptr[q]]
        # Integrate only the requested fraction even when the first edge
        # alone is longer than the physical cutoff (partial_edge law).
        span = min(total,length)
        rays += 1
        coarse += int(first > length*(1.+16.*_EPS))
        short += int(total < length*(1.-16.*_EPS))
        # Replace the local edge lengths with the exact piecewise-linear
        # quadrature weights, including the fractional last edge.
        total = 0.
        for k in range(ptr[q],r):
            h = w[k]
            d = min(h,span-total)
            right = .5*(d/h)*(d/span)
            if k > ptr[q]:
                w[k-1] += d/span-right
            w[k] = right
            total += h
    return rays,coarse,short


@njit(cache=_CACHE, nogil=True)
def _scaled_impulses(x,v,g,scale,alpha,mobility,dims,rate_dt,want_edges,period,length,actual=None):
    """Fixed proper-length high pass. On a straight uniform fibre the
    continuous spatial symbol approaches (1-sinc(k length))**2. Limit
    the timestep gain only if the quadratic energy bound requires it.
    """
    n = len(x)
    stride = (dims[1]*dims[2],dims[2],1)
    capacity = dims[0]+dims[1]+dims[2]
    ids = np.empty(capacity,dtype=np.int64)
    w = np.empty(capacity)
    ptr = np.empty(7,dtype=np.int64)
    keys = np.full((min(n,2048),3),-1,dtype=np.int64)
    arcs = np.empty((min(n,2048),3))
    load = np.zeros(n)
    basis = np.empty((3,6))
    weight = np.empty(6)
    b = np.empty(7)
    I = np.zeros_like(x)
    budget = np.zeros(n)
    edges = np.zeros((n if want_edges else 0,3,3))
    change,err = np.empty(3),np.empty(3)
    absolute = np.empty(3)
    active = np.zeros(n,dtype=np.bool_)
    limited = rows = rays = coarse = short = 0
    peak = 0.
    for stage in range(2):
        for i in range(n):
            if mobility[i] == 0. or (stage and not active[i] and peak <= 1.):
                continue
            gain = -math.expm1(-rate_dt*alpha[i]/length)/mobility[i]
            counts = _local_rays(i,x,g,scale,mobility,dims,stride,period,length,ptr,ids,w,keys,arcs)
            if not stage:
                rays += counts[0]
                coarse += counts[1]
                short += counts[2]
            for q in range(6):
                weight[q] = 0.
                for k in range(3):
                    basis[k,q] = 0.
                for r in range(ptr[q],ptr[q+1]):
                    j = ids[r]
                    if not stage and (v[j,0]!=v[i,0] or v[j,1]!=v[i,1] or v[j,2]!=v[i,2]):
                        active[i] = True
                    weight[q] += w[r]
                    for k in range(3):
                        dr = x[j,k]-x[i,k]
                        if k == 2 and period:
                            if q == 4 and j > i:
                                dr -= period
                            if q == 5 and j < i:
                                dr += period
                        basis[k,q] += w[r]*dr
            _orthonormal(basis)
            for a in range(3):
                if weight[2*a] == 0. or weight[2*a+1] == 0.:
                    continue
                _row(a,b,basis,.5)
                norm = 0.
                for q in range(6):
                    b[6] -= b[q]*weight[q]
                    norm += abs(b[q])*weight[q]
                norm += abs(b[6])
                if norm <= 32.*_EPS:
                    continue
                if not stage:
                    rows += 1
                    load[i] += gain*norm*abs(b[6])*mobility[i]
                    for q in range(6):
                        for r in range(ptr[q],ptr[q+1]):
                            j = ids[r]
                            load[j] += gain*norm*abs(b[q])*w[r]*mobility[j]
                    continue
                s = load[i]
                change[:] = 0.
                err[:] = 0.
                if actual is not None:absolute[:]=0.
                for q in range(6):
                    if b[q] == 0.:
                        continue
                    for r in range(ptr[q],ptr[q+1]):
                        j = ids[r]
                        s = max(s,load[j])
                        c = b[q]*w[r]
                        for k in range(3):
                            change[k] += c*(v[j,k]-v[i,k])
                            err[k] += abs(c)*(abs(v[j,k])+abs(v[i,k]))
                            if actual is not None:
                                absolute[k] += c*(actual[j,k]-actual[i,k])
                                err[k] += abs(c)*(abs(actual[j,k])+abs(actual[i,k]))
                for k in range(3):
                    if abs(change[k]) <= 32.*_EPS*err[k]:
                        change[k] = 0.
                strength = gain
                if s > 1.:
                    strength /= s
                    limited += 1
                if change[0] == 0. and change[1] == 0. and change[2] == 0.:
                    continue
                power = jit._dot(change,change) if actual is None else _dissipative(change,absolute)
                work = strength*power/norm
                budget[i] += abs(b[6])*work
                for q in range(6):
                    if b[q] == 0.:
                        continue
                    tail = 0.
                    # Route a long-range impulse through consecutive edges.
                    for r in range(ptr[q+1]-1,ptr[q]-1,-1):
                        j = ids[r]
                        tail += w[r]
                        budget[j] += abs(b[q])*w[r]*work
                        for k in range(3):
                            f = -strength*b[q]*change[k]
                            I[j,k] += f*w[r]
                            I[i,k] -= f*w[r]
                            if want_edges:
                                if q%2 == 0:
                                    edges[j,q//2,k] += f*tail
                                else:
                                    previous = ids[r-1] if r > ptr[q] else i
                                    edges[previous,q//2,k] -= f*tail
        if not stage:
            peak = load.max()
    return I,budget,edges,rays,coarse,short,rows,limited,peak


@njit(cache=_CACHE, nogil=True)
def _heating(g, D, R, v, h, dp, work, h_cold):
    """Solve H(p+dp,R+e) - H(p,R) = v.dp + work pointwise.

    For each node, Cauchy and the load bound give
        H(p+dp,R) - H - v.dp <= ||H_pp|| |dp|^2 / 2 <= work/2.
    Thus e >= 0 on the physical branch. Write z=v+beta, lambda=R/h,
    d=lambda_new-lambda. Then (D+lambda_new*gamma) dz=dp-d gamma z.
    The scalar Hamiltonian equation is convex in d with positive slope
    above the cold solution. Only this local equation is iterated.
    """
    heat, defect = np.zeros_like(R), np.zeros_like(R)
    inv, B = np.empty((3, 3)), np.empty((3, 3))
    beta, z, gz = np.empty(3), np.empty(3), np.empty(3)
    rhs, dz, gdz = np.empty(3), np.empty(3), np.empty(3)
    for i in range(len(R)):
        if work[i] == 0.:
            continue
        gamma = g[i,1:,1:]
        jit._adm(g[i], inv, beta)
        for k in range(3):
            z[k] = v[i,k]+beta[k]
        for k in range(3):
            gz[k] = jit._dot(gamma[k],z)
        old = R[i]/h[i]
        d = old*(h[i]-h_cold[i])/h_cold[i]
        for _ in range(16):
            new = old+d
            for j in range(3):
                rhs[j] = dp[i,j]-d*gz[j]
                for k in range(3):
                    B[j,k] = D[i,j,k]+new*gamma[j,k]
            jit._inv(B, inv, True)
            for j in range(3):
                dz[j] = jit._dot(inv[j],rhs)
            elastic = 0.
            for j in range(3):
                gdz[j] = jit._dot(gamma[j],dz)
                elastic += .5*dz[j]*jit._dot(D[i,j],dz)
                rhs[j] = gz[j]+gdz[j]
            cross = jit._dot(gz,dz)
            stretch = jit._dot(gdz,dz)
            f = h[i]**2*d-new*cross+elastic-work[i]
            slope = h[i]**2-2.*cross-stretch
            for j in range(3):
                slope += new*rhs[j]*jit._dot(inv[j],rhs)
            # Near a large boost both dp - d gamma z and its subsequent
            # dot product may cancel. Bound roundoff before cancellation.
            scale = abs(h[i]**2*d)+elastic+work[i]
            for j in range(3):
                for k in range(3):
                    scale += new*abs(gz[j]*inv[j,k])*(abs(dp[i,k])+abs(d*gz[k]))
            if not (new > 0. and slope > 0.):
                raise ArithmeticError("invalid thermal momentum branch")
            if abs(f) <= 32.*_EPS*scale:
                break
            d -= f/slope
        else:
            raise ArithmeticError("thermal momentum inversion lost accuracy")
        # Difference of squares avoids subtracting two rest energies.
        # e(2R+e) = (lambda_new h_new)^2 - (lambda h)^2.
        square = 2.*new*(work[i]-elastic)-new*new*stretch-(h[i]*d)**2
        if not (square >= 0. and math.isfinite(square)):
            raise ArithmeticError("negative wave heating")
        heat[i] = square/(R[i]+math.sqrt(R[i]*R[i]+square))
        defect[i] = f
    return heat, defect


def _expand(a):
    """Duplicate layer zero, placing face A before interior quadrature B."""
    return np.concatenate((a[:,:,:,:,:1],a), axis=4)


def _phase_sum(a):
    return np.sum(a.reshape((2,-1)+a.shape[1:]), axis=1)


def _report(rate,dt,*fields,length=None):
    if not (np.isfinite(rate*dt) and rate >= 0. and dt >= 0.):
        raise ValueError("invalid wave damping rate or interval")
    if any(not np.all(np.isfinite(e) & (e >= 0.)) for e in fields):
        raise ValueError("invalid internal energy")
    report = dict(rate=float(rate), heat_added=[0.,0.], peak_increment=0.,
                peak_heat=float(max(e.max() for e in fields)), energy_error=0.,
                momentum_error=0., angular_error=0., damped_points=0, active_edges=0)
    if length is not None:
        if not (np.isfinite(length) and length > 0.):
            raise ValueError("invalid wave filter length")
        report.update(length=float(length), rays=0, coarse_rays=0, truncated_rays=0,
                      rows=0, limited_rows=0, max_load=0., min_multiplier=1.)
    return report


def _new_clock(G,P,M,B,R,dp,h):
    """Clock at the new momentum before heating, reusing unchanged nodes.

    Test the actual rounded momentum, so tiny impulses entering a large
    existing momentum give exactly the same result as a full inversion.
    Dense updates avoid the cost of gathering the whole constitutive map.
    """
    Q = P+dp
    active = np.flatnonzero((Q[:,0]!=P[:,0]) | (Q[:,1]!=P[:,1]) | (Q[:,2]!=P[:,2]))
    if len(active) == 0:
        return h
    if 3*len(active) >= 2*len(P):
        return jit.kinematics(G,Q,M,B,R)[1]
    out = h.copy()
    out[active] = jit.kinematics(G[active],Q[active],M[active],B[active],R[active])[1]
    return out


def _chunks(n):
    for start in range(0,n,_BLOCK):
        yield slice(start,min(start+_BLOCK,n))


def _material(G,Q,w,c,signs,heat,expanded=0):
    """Batch the Legendre mass map without holding duplicate A/B tensors.

    The shared quadrature labels w,c repeat across phases. In the trace
    each inner column starts with two samples of its first layer.
    """
    Q = Q.reshape(-1,3,3)
    w = w.reshape(-1)
    c = c.reshape(-1,3)
    def get(s):
        i = np.arange(s.start,s.stop)
        if expanded:
            i -= i//expanded+(i%expanded != 0)
        signs_here = signs[s]
        mass,b,r = mat.mass_terms(G[s],Q[i],w[i%len(w)],c[i%len(c)],signs_here,heat=heat[s])
        mass *= signs_here[:,None,None]
        b *= signs_here[:,None]
        r *= signs_here
        return mass,b,r
    return get


def _step(G,P,M,B,R,bias,vol,X,dims,rate_dt,want_edges,report,*,scale=None,period=0.,
          length=None,operator=None,material=None,absolute_work=False):
    """Common fixed-geometry update, in chart canonical coordinates.

    scale converts chart lengths to the ordinary units of the wave
    stencil. Apply it to velocities and dually to the returned momenta.
    """
    n = len(P)
    units = np.ones(3) if scale is None else scale
    v,h = np.empty_like(P),np.empty(n)
    alpha,mobility = np.empty(n),np.empty(n)
    if material is None:
        def material(s):
            return M[s],B[s],R[s]
    for s in _chunks(n):
        a,b,r = material(s)
        v[s],h[s] = jit.kinematics(G[s],P[s],a,b,r)
        alpha[s],mobility[s] = _bounds(G[s],a,r,vol[s],units)
        if n > _BLOCK:
            del a,b,r
    vf = v-bias
    if scale is not None:
        vf *= scale
        X = X*scale
        period *= scale[2]
    need_edges = want_edges or period > 0.
    if absolute_work and operator is not None:
        raise ValueError("custom wave operator needs a physical work budget")
    actual = (v if scale is None else v*scale) if absolute_work else None
    if length is None:
        if operator is None:
            I,budget,edges = _impulses(X,vf,alpha,mobility,dims,rate_dt,need_edges,period,actual)
        else:
            I,budget,edges = operator(X,vf,alpha,mobility,dims,rate_dt,need_edges,period)
    else:
        if operator is not None:
            raise ValueError("apply the fixed-length and custom operators separately")
        I,budget,edges,rays,coarse,short,rows,limited,load = _scaled_impulses(
            X,vf,G,units,alpha,mobility,dims,rate_dt,need_edges,period,float(length),actual)
        report.update(rays=int(rays),coarse_rays=int(coarse),truncated_rays=int(short),
                      rows=int(rows),limited_rows=int(limited),max_load=float(load),
                      min_multiplier=1./max(1.,float(load)))
    if not budget.any():
        return None
    del alpha,mobility
    for s in _chunks(n):
        vf[s] = np.cross(X[s],I[s])
    torque = _phase_sum(vf)
    del vf
    if period:
        # The forward edge through the cut sees the right point one
        # complete period ahead in the local covering coordinate.
        seam = edges[dims[2]-1::dims[2],2]
        torque -= np.cross([0.,0.,period],_phase_sum(seam))
    if scale is not None:
        I *= scale
        if want_edges:
            edges *= scale
    momentum = _phase_sum(I)
    # After measuring the integral reuse the impulse and budget buffers
    # as momentum density and physical energy increments respectively.
    dp,energy = I,budget
    added,defect = np.zeros(n),np.zeros(n)
    for s in _chunks(n):
        if not budget[s].any() and not I[s].any():
            continue
        if n > _BLOCK:
            a,b,r = material(s)
        inv = np.divide(1.,vol[s],out=np.zeros(s.stop-s.start),where=vol[s]>0.)
        work = budget[s]*inv
        energy[s] += mat._dot(v[s],I[s])
        dp[s] *= inv[:,None]
        h_cold = _new_clock(G[s],P[s],a,b,r,dp[s],h[s])
        added[s],defect[s] = _heating(G[s],a,r,v[s],h[s],dp[s],work,h_cold)
    report.update(
        heat_added=_phase_sum(vol*added).tolist(),
        peak_increment=float(added.max()),
        damped_points=int(np.count_nonzero(added)),
        energy_error=float(np.max(abs(_phase_sum(energy+vol*defect)))),
        momentum_error=float(np.max(abs(momentum))),
        angular_error=float(np.max(abs(torque))))
    return dp,added,energy,edges


def _transfer(x, g, signs, edges, transfer, flux):
    strides = (x.shape[3]*(x.shape[4]+1),x.shape[4]+1,1)
    center = x.reshape(-1,3)
    width = x.shape[4]+1
    def point(i):
        return center[i-i//width-(i%width != 0)]
    edge_count = 0
    for a, stride in enumerate(strides):
        ids = np.flatnonzero(edges[:,a].any(axis=-1))
        if a == 2:
            ids = ids[ids % (x.shape[4]+1) != 0]
        for part in _chunks(len(ids)):
            j = ids[part]
            J = edges[j,a]*signs[j,None]
            if flux is not None:
                gi,_ = mat._inverse(g[j,1:,1:],spatial=True)
                flux(point(j),point(j+stride),mat._mv(gi,J))
            if transfer is not None:
                transfer(point(j),point(j+stride),J)
            edge_count += len(j)
    return edge_count


def _geometry(m,t,D,face,origin,u):
    """Gradient rows couple only within one material side and phase."""
    if __package__:
        from .impact_mesh import Volume
    else:
        from impact_mesh import Volume
    g = m.metric(t,D,u,origin,value_only=True)
    G = _expand(g).reshape(-1,4,4)
    del g
    if D.size <= 3*_BLOCK or getattr(m.gradient,'__func__',None) is not Volume.gradient:
        return G,m.q0+m.gradient(D,face)
    patch = copy(m)
    Q = np.empty(D.shape+(3,))
    for side in range(2):
        patch.hat = m.hat[side:side+1]
        for phase in range(2):
            key = slice(phase,phase+1),slice(side,side+1)
            Q[key] = m.q0[side]+patch.gradient(D[key],face[key])
    return G,Q


def wave(m, t, state, origin, u, dt, rate, *, transfer=None, flux=None, work=None,
         length=None,operator=None):
    """One thermalization step on an elastic trace state.

    rate is the dimensionless rate per local grid light crossing, or
    per crossing of the fixed proper filter radius length (metres). The
    optional transfer(x,y,J) receives integrated signed impulse on x,
    with A/B deposited at the common first-layer volume centroid.
    flux(x,y,J) receives the same J raised with the inverse spatial
    metric at x. work(x,dH) receives each nonzero signed energy change
    integrated over the reference volume, also at the centroid.
    """
    D,dP,slip,pi,heat,face_heat = state
    report = _report(rate,dt,heat,face_heat,length=length)
    if rate*dt == 0.:
        return state, report
    face = D[...,0,:]+slip
    G,Q = _geometry(m,t,D,face,origin,u)
    e = _expand(heat)
    e[...,0] = face_heat
    shape = e.shape
    signs = np.broadcast_to(m.sgn,shape).ravel()
    material = _material(G,Q,m.w,m.c,signs,e.ravel(),shape[-1])
    P = _expand(m.p0+dP)
    P[...,0,:] += 3.*pi
    P[...,1,:] -= pi
    P = P.reshape(-1,3)
    P *= signs[:,None]
    bias = _expand(m.vround).reshape(-1,3)
    vol = _expand(np.broadcast_to(m.vol,m.mesh.shape))
    vol[...,0] *= .25
    vol[...,1] *= .75
    vol = vol.ravel()
    x = m.x+t*m.v0+D
    X = _expand(x)
    X[...,0,:] = m.xface+t*m.v0[...,0,:]+face
    X[...,1,:] += (x[...,0,:]-X[...,0,:])/3.
    X = X.reshape(-1,3)
    need_edges = transfer is not None or flux is not None
    result = _step(G,P,None,None,None,bias,vol,X,shape[-3:],rate*dt,need_edges,report,
                   length=length,operator=operator,material=material)
    if result is None:
        return state, report
    dp,added,energy,edges = result
    del material,Q,bias,P,vol,e,X
    dp *= signs[:,None]
    dp = dp.reshape(shape+(3,))
    dpi = .25*(dp[...,0,:]-dp[...,1,:])
    dp[...,1,:] += dpi
    added = added.reshape(shape)
    hot = heat+added[...,1:]
    hot_face = face_heat+added[...,0]
    report['peak_heat'] = float(max(hot.max(),hot_face.max()))
    if need_edges:
        report['active_edges'] = _transfer(x,G,signs,edges,transfer,flux)
    if work is not None:
        change = (energy*signs).reshape(shape)
        change[...,1] += change[...,0]
        change = change[...,1:]
        active = change != 0.
        if active.any():
            work(x[active],change[active])
    return (D,dP+dp[...,1:,:],slip,pi+dpi,hot,hot_face),report
