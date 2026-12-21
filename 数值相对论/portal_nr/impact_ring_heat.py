"""Short-wave thermalization of the uncovered, periodic collar material."""
import numpy as np

if __package__:
    from . import impact_material as mat, impact_heat_wave as waves, impact_bridge_grid as bg
else:
    import impact_material as mat, impact_heat_wave as waves, impact_bridge_grid as bg


def _values(m,u,D,clock):
    """Value-only counterpart of Ring.sample_material on the same clock.

    The wave does not need the full inverse deformation or three metric
    derivatives. Retiming still sees the complete reference jet per batch.
    """
    if clock is not None:
        m = clock.reference(m)
    x = m.positions(D)
    Q = m.Q0+m.gradient(D if m.transfer is None else m.transfer.mean(D))
    q = Q.reshape(-1,3,3)
    points = x.reshape(-1,3)
    padded = bg._periodic(u,2)
    G = np.empty(D.shape[:-1]+(4,4))
    moving = D.any()
    if not moving:
        G[:] = m.g0
    values = G.reshape(-1,4,4)
    minimum = np.inf
    for s in waves._chunks(len(points)):
        det = mat._inverse(q[s])[1]
        if not (det>0.).all():
            raise ArithmeticError("inverted collar material")
        minimum = min(minimum,float(det.min()))
        residual = bg.mesh.gather(padded,points[s],m.dx,m.origin,True)[0]
        if moving:
            g,d,_ = m.c.reference(points[s])
            if clock is not None:
                g = clock.current(points[s],g,d[...,1:,:,:])[0]
            values[s] = g
        values[s] += residual
    return m,x,Q,minimum,G


def _sample(grid,graph,disk):
    # Rebuild donors at the committed time. The last Ralston stage is
    # earlier than the committed slice and cannot provide these fields.
    D = grid.state[2]
    clock = None
    if graph is not None:
        if graph.sites[0] is not grid or graph.s != grid.s:
            raise ValueError("thermal update needs the current exterior slice")
        pairs = tuple(t.state[:2] for t in graph.sites)
        # Read exactly the collar rows of graph.exchange. No exterior GH
        # destination uses this thermal sample.
        mask = graph.targets[0]
        u = pairs[0][0].copy()
        halo = np.empty((int(mask.sum()),4,4))
        for op in graph.edges[0]:
            halo[op.dst] = op.read(pairs)[0]
        u[mask] = halo
        u = graph.gather(u,pairs,D)
        clock = graph.clock
    elif disk is not None:
        if disk.grid is not grid or disk.s != grid.s:
            raise ValueError("thermal update needs the current disk slice")
        u = disk.exchange(grid.s,grid.state+disk.state)[0]
    else:
        u = grid._guard(grid.s,*grid.state[:2])[0]
    return _values(grid.ring,u,D,clock)


def _transfer(m,coords,x,g,signs,edges,transfer,flux):
    n,z = m.xyz.shape[1:3]
    x = x.reshape(-1,3)
    count = 0
    for a,stride in enumerate((n*z,z,1)):
        ids = np.flatnonzero(edges[:,a].any(axis=-1))
        for part in waves._chunks(len(ids)):
            i = ids[part]
            j = i+stride
            cross = (i%z == z-1) if a == 2 else np.zeros(len(i),bool)
            j[cross] -= z
            # Keep the first point in the chart and the second on its local
            # lift. A seam edge must not traverse the whole circumference.
            y = coords[j]
            y[:,2] -= coords[i,2]-x[i,2]
            y[cross,2] += m.length
            J = edges[i,a]*signs[i,None]
            if flux is not None:
                gi,_ = mat._inverse(g[i,1:,1:],spatial=True)
                flux(x[i],y,mat._mv(gi,J))
            if transfer is not None:
                transfer(x[i],y,J)
            count += len(i)
    return count


def wave(grid,remaining,dt,rate,*,graph=None,disk=None,transfer=None,flux=None,work=None,
         length=None,operator=None,sampled=None,bias=None,mass=None):
    """Mutate the committed collar momenta and heat, leaving children fixed.

    remaining is the uncovered reference volume per phase. transfer(x,y,J)
    receives the signed integrated canonical impulse on x. flux uses the
    same endpoints with the spatial index raised at x. work(x,dH) receives
    signed integrated Hamiltonian increments. Values do not include 1/h².
    An explicit bias replaces the old velocity reference in lattice
    coordinates. Only the mode selection uses this reference.
    """
    heat = grid.ring.heat
    D,dP = grid.state[2:]
    if heat is None or heat.shape != D.shape[:-1]:
        raise ValueError("thermal wave update needs a collar heat field")
    report = waves._report(rate,dt,heat,length=length)
    V = np.broadcast_to(remaining,heat.shape)
    if not np.all((V>=0.) & (V<=grid.ring.vol)):
        raise ValueError("invalid uncovered reference volume")
    if rate*dt == 0. or not V.any():
        return report
    m,x,Q,_,g = _sample(grid,graph,disk) if sampled is None else sampled
    G = g.reshape(-1,4,4)
    signs = np.broadcast_to(m.sign,heat.shape).ravel()
    P = (m.p0+dP).reshape(-1,3)
    P *= signs[:,None]
    if mass is None:
        material = waves._material(G,Q,m.w,m.coeff,signs,heat.ravel())
    else:
        # Integrated subcell inertias already include heat. The wave solver
        # uses unsigned energies, restoring each phase sign on writeback.
        M=mass.D.reshape(-1,3,3)
        B=mass.b.reshape(-1,3)
        R=mass.r.reshape(-1)
        def material(s):
            return M[s]*signs[s,None,None],B[s]*signs[s,None],R[s]*signs[s]
    # The azimuth grid has artificial coordinate pitch dx regardless of
    # angular resolution. Restore arc lengths before choosing frequencies.
    scale = grid.basis.diagonal()[1:]
    coords = (m.xyz+D).reshape(-1,3)
    want_edges = transfer is not None or flux is not None
    reference = m.bias if bias is None else np.broadcast_to(bias,D.shape)
    if bias is not None and not np.isfinite(reference).all():
        raise ValueError("invalid collar velocity reference")
    result=NotImplemented
    if (len(G)>=32768 and getattr(m,'device',None) is not None and mass is not None and
            bias is not None and length is not None and operator is None):
        if __package__:from .impact_stationary_hot import step
        else:from impact_stationary_hot import step
        result=step(G,P,material(slice(0,len(G))),reference.reshape(-1,3),V.ravel(),
                    coords,heat.shape[-3:],rate*dt,report,scale,m.length,length)
    if result is NotImplemented:
        result = waves._step(G,P,None,None,None,reference.reshape(-1,3),V.ravel(),coords,
                             heat.shape[-3:],rate*dt,want_edges,report,
                             scale=scale,period=m.length,length=length,operator=operator,
                             material=material,absolute_work=bias is not None)
    if result is None:
        return report
    del material,Q,P
    dp,added,energy,edges = result
    if want_edges:
        report['active_edges'] = _transfer(m,coords,x,G,signs,edges,transfer,flux)
    if work is not None:
        change = (energy*signs).reshape(heat.shape)
        active = change != 0.
        if active.any():
            work(x[active],change[active])
    dP += (dp*signs[:,None]).reshape(dP.shape)
    heat += added.reshape(heat.shape)
    report['peak_heat'] = float(heat.max())
    return report
