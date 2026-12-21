"""Dyadic meridional gravity grids over an independent, movable label grid.

Only the halo containing material support needs a half-integer lattice.
The geometric outer mesh keeps its original arbitrary spacing.
"""
import numpy as np


def lattice(axis, ref, h):
    """Map coarse bins -> nodes, nodes -> twice the coarse coordinate."""
    p=int(np.argmin(abs(axis-ref[0])))
    if p<3 or not np.allclose(axis,-axis[::-1],rtol=0,atol=1.e-12):
        raise ValueError('rim needs symmetric guard planes')
    if not np.all(np.isfinite(axis)) or np.min(np.diff(axis)) < h*(.5-1.e-10):
        raise ValueError('invalid rim spacing')
    # Find complete original intervals. Outer grading starts with a
    # non-dyadic gap. Never treat a partial interval as a supported bin.
    gap=np.diff(axis)/h
    dyadic=(abs(gap-1)<1.e-10)|(abs(gap-.5)<1.e-10)
    first=int(np.max(np.flatnonzero(~dyadic[:p]),initial=-1))+1
    guard=round((ref[0]-axis[first])/h)
    if guard<3 or 2*first>=len(axis):
        raise ValueError('rim lacks a complete guard')
    valid=axis[first:len(axis)-first]
    u=2*((valid-ref[0])/h+guard)
    code=np.rint(u).astype(np.int32)
    bins=np.flatnonzero(code%2==0)
    if (not np.allclose(u,code,rtol=0,atol=1.e-9) or code[0]!=0 or
        not np.array_equal(code[bins],2*np.arange(len(ref)+2*guard)) or
        not np.allclose(valid[bins[guard:-guard]],ref,rtol=0,atol=1.e-12)):
        raise ValueError('non-dyadic or missing original rim nodes')
    reverse=np.full(len(axis),-1,np.int32)
    reverse[first:len(axis)-first]=code
    return first, guard, bins+first, reverse


def configure(q):
    limits=[]
    offsets=[]
    tables=[]
    for axis,ref,h in ((q.x,q.rx,q.dx),(q.y,q.ry,q.dy)):
        first,guard,bins,codes=lattice(axis,ref,h)
        limits.append(first)
        offsets.append(int(bins[guard]))
        tables.append((guard,bins,codes))
    q.rim_tables=tables
    q.info['rim']['limits']=limits
    q.ox,q.oy=offsets
    return [a-i for a,i in zip(offsets,limits)]


def header(q):
    """Small warp-uniform lookup tables, one per axis, not per 3-D point."""
    lines=['#define RIM_TRANSFER']
    for tag,(guard,bins,codes),axis,h in zip('XY',q.rim_tables,(q.x,q.y),(q.dx,q.dy)):
        # A source in the first admissible bin can reach the last regular
        # node. Its dual cell also spans half the first graded vacuum gap.
        # Mesh.adapt validates that the two outer gaps are mirror images.
        first=int(bins[0])
        outer=float((axis[first]-axis[first-1])/h) if first else 1.
        lines.extend([f'#define RIM_G{tag} {guard}',f'#define RIM_N{tag} {len(bins)}',
                      f'#define RIM_OUT_{tag} ({outer!r})'])
        for key,a in (('bin',bins),('code',codes)):
            lines.append(f'__device__ __constant__ int rim_{key}_{tag}[{len(a)}]={{'+
                         ','.join(str(int(i)) for i in a)+'};')
    if sum(len(b)+len(c) for _,b,c in q.rim_tables)*4>48*1024:
        raise ValueError('rim transfer maps exceed CUDA constant-memory budget')
    return '\n'.join(lines)+'\n'
