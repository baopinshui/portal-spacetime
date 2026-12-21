"""Extend a synchronized live contact chart without resetting the parent.

The common clock, resolution and all old metric samples must stay fixed.
New labels receive the uncovered parent state in their own reference
triad. Only the old integration cut changes its reference quadrature.
"""
import numpy as np
if __package__:
    from . import impact_bridge_coupled as cs,impact_bridge_feedback as feedback
    from . import impact_expand,impact_bridge_volume as vol
else:
    import impact_bridge_coupled as cs,impact_bridge_feedback as feedback
    import impact_expand,impact_bridge_volume as vol


def _ledger(c):
    """Densitized local action row and independently deposited Hamiltonian."""
    a,face,_,g,xx,x,H=cs._material(c,c.state[3])
    m=c.material
    row=c.density(x,xx,a.dg)[...,0,:].copy()
    H0=cs.mat._dot(m.p0,m.v0)-m.ref.L
    amount=m.vol*(H-H0)/(c.mesh.dx**3*c.pair.h**2)
    out=np.zeros_like(c.state[0])
    weights=np.zeros((amount.size,4,4))
    weights[:,0,0]=amount.ravel()
    c.scatter(out,x.reshape(-1,3),c.mesh.dx,c.origin,weights)
    return row,out[...,0,0].copy()


def _heat_content(c):
    """Proper heat per phase and branch. Opposite signs never cancel."""
    return impact_expand.heat_columns(c).sum(axis=(-2,-1))


def _parent_heat_momentum(bundle):
    """Reference Pi from the heat carried by a stationary collar label."""
    grid=bundle.grid
    m=grid.ring
    heat=m.heat
    if (heat is None or heat.shape!=grid.state[2].shape[:-1] or
            not np.isfinite(heat).all() or np.any(heat<0.)):
        raise ValueError('invalid parent thermal history')
    if not heat.any():return np.zeros_like(m.p0)
    clock=bundle.exterior.graph(grid.s).clock
    g=m.g0 if clock is None else clock.reference(m).g0
    dp=(m.sign*heat/cs.mat._timelike(-g[...,0,0]))[...,None]*g[...,1:,0]
    return cs.mat._mv(m.Q0.swapaxes(-2,-1),dp)


def _child_heat_momentum(m,e):
    """Linear in e. Works for either a heat density or its cell integral."""
    _,u,_,root=cs.mat._motion(m.g0,m.v0)
    return (m.sgn*e/root)[...,None]*u


def _inherit_heat(mo,old,new,inherited):
    """Replace uncovered parent volume by its material-label heat.

    Two exterior images share one child. The two donor samples have
    equal measure. Their average conserves the sum over both images.
    The scalar proper heat requires no boost or reflection of components.
    """
    if not old.config.get('thermal'):return {}
    donor=mo.grid.ring.heat
    copies=len(mo.regions)
    expected=np.zeros((2,2))
    if donor.any():
        if np.any(inherited<0.):raise ValueError('invalid inherited label volume')
        added=np.zeros(new.mesh.shape)
        for region in mo.regions.values():
            extra=inherited*region.sample(donor).reshape(new.mesh.shape)
            expected+=(extra*new.material.vol).sum(axis=(-3,-2,-1))
            added+=extra/copies
        new.state[8][:]+=added
        new.state[9][:]+=added[...,0]
        # Restore the reference momentum in the receiving chart. The two
        # streams inherit the same density, so their relative pi is fixed.
        new.state[3][:]+=_child_heat_momentum(new.material,added)
    change=copies*(_heat_content(new)-_heat_content(old))
    return dict(inherited_heat=expected.sum(axis=1).tolist(),
                heat_content_error=vol._peak(change-expected))


def _heat_error(before,after,parent_reference):
    """Independent per-parent-cell balance including all reflected images."""
    # Parent volume is fixed. Subtract the small covered measures
    # directly instead of differencing nearly full parent cells.
    change=before.covered-after.covered
    error=change*before.grid.ring.heat
    reference=change[...,None]*parent_reference
    for mo,sign in ((before,-1.),(after,1.)):
        for region in mo.regions.values():
            energy=impact_expand.heat_cells(region.origin)
            if not energy.any():continue
            region.deposit(error,sign*energy.reshape(-1))
            dp=_child_heat_momentum(region.origin.material,energy)
            pi=region.canonical(dp)
            region.deposit(reference,sign*pi)
    return reference,dict(cell_heat_error=vol._peak(error),
                total_heat_error=vol._peak(error.sum(axis=(1,2,3))),
                cell_reference_momentum_change=vol._peak(reference),
                phase_reference_momentum_change=vol._peak(reference.sum(axis=(1,2,3))))


def _populate(bundle,old,new,parent_reference):
    if new is old:return dict(changed=False)
    grid=bundle.grid
    vol._same(grid.s,vol._clock(grid.rim,new))
    mo=vol.Mosaic(grid).attach(new,mirror=bundle.mirror)
    mo.restrict()
    k=np.rint((old.origin-new.origin)/new.mesh.dx).astype(int)
    box=tuple(slice(int(i),int(i+n)) for i,n in zip(k,old.xyz.shape[:3]))
    added=np.ones(new.xyz.shape[:3],bool)
    added[box]=False
    if added.any():
        # The newly covered interior can be much larger than the halo.
        # Limit Hermite coefficients and transformation jets per transfer.
        take=np.flatnonzero(added)
        xyz=new.xyz.reshape(-1,3)
        U,V=(x.reshape(-1,4,4) for x in new.state[:2])
        for start in range(0,len(take),8192):
            ids=take[start:start+8192]
            u,d,_=feedback.sample(grid,new,xyz[ids],disk=bundle.disk,exterior=bundle.exterior)
            U[ids]=u
            V[ids]=d[:,0]
    # impact_expand.grow already scales each old integrated momentum
    # and relative momentum by Vold/Vnew. Fill the complement with the
    # inherited centroid momentum. No new relative slip or impact.
    dp=new.mesh.wall-old.mesh.wall
    dq=new.mesh.negative-old.mesh.negative
    _,_,p,q,n=old.mesh.shape
    cells=(slice(None),slice(None),slice(dp,dp+p),slice(dq,dq+q),slice(n))
    shape=new.mesh.shape
    inherited=np.ones(shape)
    inherited[cells]=1.-old.material.vol/new.material.vol[cells[1:]]
    if inherited.min()<-1.e-12:raise ArithmeticError('expansion would remove material')
    # The thermal rest mass has chart-dependent momentum even for a
    # perfectly comoving label. Lift only its deviation from that baseline.
    displacement,momentum=mo.parent
    if parent_reference is not None:momentum=momentum-parent_reference
    vectors=[region.lift(displacement,momentum) for region in mo.regions.values()]
    A,P=[np.mean(v,axis=0).reshape(shape+(3,)) for v in zip(*vectors)]
    fresh=inherited==1.
    new.state[2][fresh]=A[fresh]
    new.state[3][:]+=inherited[...,None]*P
    heat=_inherit_heat(mo,old,new,inherited)
    new.face[:]=new.state[2][...,0,:]+new.state[6]
    if not np.array_equal(new.face[cells[:-1]],old.face):
        raise ArithmeticError('expansion changed an old surface position')
    if not np.array_equal(new.state[2][cells],old.state[2]):
        raise ArithmeticError('expansion moved an old material label')
    old_row,old_energy=_ledger(old)
    row,energy=_ledger(new)
    row[box]-=old_row
    energy[box]-=old_energy
    new.state[4][:]+=row
    if new.work_audit is not None:
        new.work_audit.flux+=row[...,0]
        new.work_audit.mechanical+=energy
    new.flow=new.flight_aux=None
    # Old grid points are never interpolated, not even at the old guard.
    if any(not np.array_equal(new.state[i][box],old.state[i]) for i in (0,1,5)):
        raise ArithmeticError('expansion altered field history')
    report=dict(changed=True,new_sites=int(added.sum()),new_labels=int(fresh.sum()),
                inherited_displacement=vol._peak(A[fresh]),inherited_momentum=vol._peak(new.state[3][fresh]),
                inherited_metric=vol._peak(new.state[0][added]),row_transfer=vol._peak(row),
                energy_transfer=float(energy.sum()*new.mesh.dx**3),
                old_cut_momentum_change=vol._peak(new.state[3][cells]-old.state[3]))
    report.update(heat)
    return report


def extend(bundle,until,*,lookahead=0.):
    """Return a replacement Bundle and diagnostics. No evolution, no overwrite."""
    bundle._check()
    if (not bundle.feedback or bundle.exterior is None or bundle.grid.rim.slicing is None
            or not np.isfinite(until) or until<=bundle.grid.s):
        raise ValueError('need a live synchronized pair and a future target')
    before=vol.Mosaic(bundle.grid)
    thermal=bundle.children[0].config.get('thermal',False)
    parent_reference=_parent_heat_momentum(bundle) if thermal else None
    children=[]
    records=[]
    for c in bundle.children:
        if not c.mesh.normal_inertia or c.feedback is not None:
            raise ValueError('need completed steps with a dynamical surface')
        before.attach(c,mirror=bundle.mirror)
        k=1. if c.mesh.tangent else c.pair.gamma
        new=impact_expand.grow(c,k*until,lookahead=k*lookahead)
        records.append(_populate(bundle,c,new,parent_reference))
        children.append(new)
    result=cs.Bundle(bundle.grid,children,mirror=bundle.mirror,disk=bundle.disk,
                     exterior=bundle.exterior,feedback=True,subcycles=bundle.subcycles)
    after=vol.Mosaic(bundle.grid)
    for c in children:after.attach(c,mirror=bundle.mirror)
    a,b=before.restrict(),after.restrict()
    error=(b[1]-a[1])*after.vol[...,None]
    report=dict(sectors=records,change_in_mean_position=vol._peak(b[0]-a[0]))
    if thermal:
        reference,heat=_heat_error(before,after,parent_reference)
        report.update(heat,cell_raw_momentum_change=vol._peak(error),
                      phase_raw_momentum_change=vol._peak(error.sum(axis=(1,2,3))))
        error-=reference
        report['phase_momentum_error']=vol._peak(error.sum(axis=(1,2,3)))
    report.update(cell_momentum_error=vol._peak(error),
                  total_momentum_error=vol._peak(error.sum(axis=(0,1,2,3))))
    return result,report
