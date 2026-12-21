"""Second normal neighbors for the collar's shift stencil, in Cartesian patches.

The nonuniform Laplacian of slopes at row 1 needs the point just outside
row 0. Its interval is exactly the repeated end interval in gravity.background.
Use only supported Cartesian stencils. A missing neighbor is a hard failure
when the shift needs it, and irrelevant otherwise.
"""
import numpy as np

if __package__:
    from . import cartesian,far_chart
else:
    import cartesian,far_chart


def size(q):
    return 2*(q.nx+q.ny)*q.c.nz


def points(q):
    """Return halo index, adjacent active site, sheet, physical point and Jacobian."""
    slots,rows,xs,ys=[],[],[],[]
    for axis,(a,b) in enumerate(((q.x,q.y),(q.y,q.x))):
        k=np.arange(1,len(b)-1,dtype=np.int32)
        for side in (0,1):
            outside=2*a[-1]-a[-2] if side else 2*a[0]-a[1]
            inside=len(a)-2 if side else 1
            slots.append((2*q.ny*axis+len(b)*side)+k)
            rows.append(k*q.ny+inside if axis else inside*q.ny+k)
            normal=np.full(len(k),outside)
            xs.append(b[k] if axis else normal)
            ys.append(normal if axis else b[k])
    x,y=np.concatenate(xs),np.concatenate(ys)
    # Per-point form of the certified far_chart.validate rectangle. A few
    # corners may lie beyond the valid chart, even with a usable inner face.
    t=np.maximum(abs(y)-far_chart.L,0.)
    valid=((abs(x)<=far_chart.MAX_X)&
           (t+(np.maximum(abs(x),far_chart.L)-1.)*t/np.hypot(1.,2.*t)<q.D))
    sheet,X,Y,Z,J=cartesian.forward(x[valid,None],y[valid,None],q.z[None,:],q.D)
    def indices(a):
        return (np.concatenate(a)[valid,None]*q.c.nz+np.arange(q.c.nz,dtype=np.int32)).ravel()
    return (indices(slots),indices(rows),sheet.ravel(),np.stack((X,Y,Z),axis=-1).reshape(-1,3),
            J.reshape(-1,3,3))


def _cubes(l,good):
    """Flag starts of complete interpolation cubes. Only in-block starts are queried."""
    for h in (1,l.w,l.w*l.w):
        good[:-3*h]=good[:-3*h]&good[h:-2*h]&good[2*h:-h]&good[3*h:]
    return good


def _propagate(levels,masks,*,check_rhs=False):
    """Restriction, then halo exchange and prolongation, in execution order.

    On return each bit describes a whole 4x4x4 cube beginning at that site.
    With check_rhs, fail on a single unsafe input to an evolving RHS, even
    for the two-cell shift stencil that only a tilted cone needs.
    """
    base=levels[0]
    if len(levels)>1:
        fine=levels[1]
        ix=base.interior[base.covered[base.interior//base.w**3]]
        sheet,r=base.positions(ix)
        live=np.hypot(np.hypot(r[:,0],r[:,1])-base.D,r[:,2])>=base.spec['cut']
        start,_=fine.stencil(sheet[live],r[live],inside=True)
        masks[0][ix[live]]=_cubes(fine,masks[1].copy())[start]
    for i,l in enumerate(levels):
        dst,src,miss,ss,rr=l.halo()
        valid=masks[i]
        valid[dst]=valid[src]
        if i and len(miss):
            start,_=base.stencil(ss,rr)
            valid[miss]=masks[0][start]
        if check_rhs:
            cells=l.interior[l.regions()[3]]
            for off in _rhs_offsets(l.w):
                if not np.all(valid[cells+off]):return None
        _cubes(l,valid)
    return masks


def _rhs_offsets(width):
    """Cartesian GH stencil, including mixed derivatives and the shift."""
    moves=(1,-1,width,-width,width*width,-width*width)
    return {0,*moves,*(a+b for a in moves for b in moves)}


def pair_support(levels,unsynced):
    """Certify actual two-rate reads, not unused auxiliary collar samples.

    Some ghost samples at the inner cut have no coarse-time collar donor.
    They are harmless only when they cannot reach a live stage or outgoing
    transfer, including via coarse-fine and cross-universe halo exchanges.
    Normal shift donors are separately required to use live cells alone.
    """
    if not 1<=len(levels)<=2 or len(levels)!=len(unsynced):
        raise ValueError('expected one collar mask per Cartesian level')
    masks=[]
    for l,idx in zip(levels,unsynced):
        v=np.ones(l.N,bool)
        v[idx]=False
        masks.append(v)
    return _propagate(levels,masks,check_rhs=True)


def supported(levels):
    """Only evolving interiors may seed normal donors, never the inner fringe."""
    masks=[]
    for l in levels:
        v=np.zeros(l.N,bool)
        v[l.interior]=l.regions()[3]
        masks.append(v)
    return _propagate(levels,masks)


def donors(q,levels):
    """Prefer fine blocks, then the base. Each normal site gets at most one donor."""
    slots,rows,sheet,xyz,J=points(q)
    left=np.ones(len(rows),bool)
    radius=np.hypot(np.hypot(xyz[:,0],xyz[:,1])-q.D,xyz[:,2])
    masks=supported(levels)
    for layer in reversed(range(len(levels))):
        l=levels[layer]
        idx=np.flatnonzero(left&(radius>=l.spec['cut'])&(l.lookup(sheet,xyz)>=0))
        if not len(idx):continue
        start,weights=l.stencil(sheet[idx],xyz[idx])
        ok=masks[layer][start]
        idx=idx[ok]
        if not len(idx):continue
        left[idx]=False
        yield layer,slots[idx],rows[idx],(start[ok],weights[ok]),J[idx]
