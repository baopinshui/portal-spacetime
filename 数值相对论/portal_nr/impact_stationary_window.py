"""Expandable material-only receivers on the stationary spatial atlas.

The GH grid, donor indices and physical fields never move.  Work arrays
grow in rectangular strips. Only reached spline nodes outside the
original collar acquire transfer rows, including the two periodic seams.
"""
from types import SimpleNamespace
import numpy as np
from scipy.ndimage import binary_dilation

if __package__:
    from . import impact_stationary_support as support, impact_stationary_grid as sg
else:
    import impact_stationary_support as support, impact_stationary_grid as sg


def copy_rows(dst,src,xp):
    """Strided strips use a device copy, without a generated CuPy ufunc."""
    if xp is np:
        dst[...]=src
        return
    if dst.shape!=src.shape or dst.dtype!=src.dtype or not (
            src[0].flags.c_contiguous and dst[0].flags.c_contiguous):
        raise ValueError('expected contiguous material planes')
    cuda=xp.cuda
    cuda.runtime.memcpy2DAsync(dst.data.ptr,dst.strides[0],src.data.ptr,src.strides[0],
                               src[0].nbytes,len(src),cuda.runtime.memcpyDeviceToDevice,
                               cuda.get_current_stream().ptr)


def center(array,shape,xp=np):
    """Embed an existing reference or partial quadrature without resampling."""
    if array.shape[:3]==shape:return array
    delta=np.subtract(shape,array.shape[:3])
    if delta[2] or np.any(delta<0) or np.any(delta%2):
        raise ValueError('incompatible material lattices')
    x,y=delta[:2]//2
    out=xp.zeros(shape+array.shape[3:],dtype=array.dtype)
    copy_rows(out[x:x+array.shape[0],y:y+array.shape[1]],array,xp)
    return out


def _dilate(mask):
    near=binary_dilation(mask,np.ones((3,3,1),bool))
    return near|np.roll(near,1,axis=2)|np.roll(near,-1,axis=2)


class Window:
    def __init__(self,cloud,pad=(0,0),saved=None):
        self.cloud=cloud
        self.base=g=cloud.base.sites[0]
        self.dx,self.rim,self.nz=g.dx,g.rim,g.nz
        self.rows=None
        self._resize(np.array(pad,dtype=np.int64))
        self.rows=[]
        if saved is not None:
            external=np.zeros(self.shape,bool)
            ids=np.array(saved,dtype=np.int64)
            if np.any(ids<0) or np.any(ids>=external.size):raise ValueError('bad material receiver index')
            external.flat[ids]=True
            if external[self.core].any():raise ValueError('overlapping material receiver')
            self.add(external)

    def _resize(self,pad):
        if pad.shape!=(2,) or np.any(pad<0):raise ValueError('invalid material padding')
        g=self.base
        self.pad=pad
        self.shape=(*map(int,g.size+2*pad),g.nz)
        self.size=max(self.shape[:2])
        self.core=tuple(slice(int(i),int(i+g.size)) for i in pad)
        self.origin=g.origin.copy()
        self.origin[:2]-=pad*g.dx
        self.ring=SimpleNamespace(origin=self.origin-np.array([0.,0.,2.*g.dx]))
        self.mask=np.zeros(self.shape,bool) if self.rows is None else center(self.mask,self.shape)
        self._deep=None

    def manifest(self):
        return dict(pad=self.pad.tolist(),saved=np.flatnonzero(self.mask).tolist())

    def add(self,mask):
        if __package__:from .impact_stationary_cloud import _integrate
        else:from impact_stationary_cloud import _integrate
        # Sort in lattice order for a deterministic transpose on restart.
        g=self.base
        ijk=np.argwhere(mask)
        x=ijk.astype(float)
        x[:,:2]-=self.pad+.5*(g.size-1)
        x*=g.dx
        ops=support.receivers(self.cloud.base,x)
        rows=[_integrate(op,self.cloud.base,self.cloud.count) for op in ops]
        sg.topology.check_rows(self.cloud.base,mask,rows)
        self.rows=rows
        self.mask=mask
        self._deep=None

    def support(self,x):
        g=self.base
        graph=self.cloud.base
        if self._deep is not graph.deep:
            missing=~self.mask
            missing[self.core]=~(graph.deep|graph.active[0]|graph.targets[0])
            self._unsupported=_dilate(missing)
            self._deep=graph.deep
        if sg.ex._covered(x,self.origin,g.dx,self._unsupported):return False
        bounds=np.array([x[:,:2].min(0),x[:,:2].max(0)])
        c=np.floor((bounds-self.origin[:2])/g.dx+.5).astype(np.int64)
        need=np.maximum(1-c[0],c[1]+2-self.shape[:2])
        grown=bool(np.any(need>0))
        if grown:
            self._resize(self.pad+8*((np.maximum(need,0)+7)//8))
        cells=np.floor((x-self.origin)/g.dx+.5).astype(np.int64)
        cells[:,2]%=g.nz
        seed=np.zeros(self.shape,bool)
        seed[tuple(cells.T)]=True
        wanted=_dilate(seed)
        changed=graph.cover(wanted[self.core])
        wanted[self.core]=False
        if grown or (wanted&~self.mask).any():
            self.add(wanted|self.mask)
            changed=True
        return changed

    def gather(self,base,arrays):
        out=center(base,self.shape)
        values=np.empty((int(self.mask.sum()),4,4))
        for op in self.rows:
            if len(op.dst):values[op.dst]=op.single(arrays)
        out[self.mask]=values
        return out

    def deposit(self,x,amount):
        return sg.bg.mesh.periodic_deposit(self.shape,x.reshape(-1,3),self.dx,
                        self.ring.origin,amount.reshape(-1,4,4))

    def complete(self,occupied):
        # Bonds can span unoccupied spline nodes between distant endpoints.
        occupied[self.core]=False
        if (occupied&~self.mask).any():self.add(occupied|self.mask)

    def distribute(self,stress):
        self.complete(sg.ex._off_mesh(stress,self.mask))
        inside=np.ascontiguousarray(stress[self.core])
        return self.cloud.graph.distribute(inside,extra=(stress[self.mask],self.rows))
