"""Stage-synchronous two-way GH transfer on two Cartesian block hierarchies."""
from pathlib import Path
import numpy as np
if __package__:
    from . import blocks,cartesian,gravity,normal_donor
    from .solver import cp
else:
    import blocks,cartesian,gravity,normal_donor
    from solver import cp

I=np.int32
F=np.float64
kernels=cp.RawModule(code=Path(__file__).with_name('patches.cu').read_text(encoding='utf8'))
vacuum=cp.RawKernel(gravity.source((),cartesian=True),'gravity')
vacuum_cone=cp.RawKernel(gravity.source((),cartesian=True,cone_only=True),'gravity')


def launch(fn,n,*args):
    if n:fn(((n+127)//128,),(128,),args)


def indices(x):
    return cp.asarray(x,dtype=cp.int32,order='C')


class Transfer:
    def __init__(self,dst,where,src,stencil,strides,J=None,*,metric=None,adjacent=None):
        start,weights=stencil
        self.n=len(where)
        self.args=(dst,I(dst[0].size),indices(where),src,I(src[0].size),indices(start),I(self.n),
                   *map(I,strides),cp.asarray(weights,order='C'),
                   cp.asarray(J,order='C') if J is not None else np.uint64(0),I(J is not None),
                   metric if metric is not None else np.uint64(0),
                   indices(adjacent) if adjacent is not None else np.uint64(0))

    def __call__(self):
        launch(kernels.get_function('transfer'),self.n,*self.args)


class Patch:
    def __init__(self,level,s,old,values,base=None):
        self.l=l=level
        q=s.mesh
        self.u=u=cp.zeros((20,l.N))
        self.interior=indices(l.interior)
        sheet,r,dist,evolve,donor=l.regions()
        self.site=indices(l.interior[evolve])
        self.count=self.site.size
        self.guard=np.flatnonzero(dist>=l.spec['front'])
        self.compact=indices(np.arange(l.volume,dtype=np.int32))
        self.acc=cp.zeros((20,self.count))
        self.mid=cp.empty_like(self.acc)
        self.gauge=cp.zeros(self.count)
        self.rate=cp.zeros(self.count)
        self.strides=(l.w*l.w,l.w,0)
        self.pair_safe=True
        self.unsynced=np.empty(0,dtype=np.int32)
        dst,src,miss,ss,rr=l.halo()
        self.halos=(u,I(l.N),indices(dst),u,I(l.N),indices(src),I(len(dst)))
        self.coarse=None
        if base and len(miss):
            self.coarse=Transfer(u,miss,base.u,base.l.stencil(ss,rr),base.strides)
        def import_collar(mask,require):
            idx=np.flatnonzero(mask)
            keep,start,w,J=blocks.from_collar(q,sheet[idx],r[idx])
            if require and not keep.all():raise ValueError('missing inner vacuum donor')
            if require:
                if __package__:from .subcycle import distance
                else:from subcycle import distance
                d=distance(q)
                if d is not None:
                    rows=start//q.c.nz
                    safe=np.ones(len(rows),bool)
                    for i in range(4):
                        for j in range(4):
                            safe&=d.ravel()[rows+i*q.ny+j]>=1
                    self.unsynced=l.interior[idx[~safe]]
                    self.pair_safe=not len(self.unsynced)
            return Transfer(u,l.interior[idx[keep]],s.U,(start,w),(q.ny*q.c.nz,q.c.nz,q.c.nz),J)
        self.inner=import_collar(donor,True)
        if old is not None:
            m=l.n**3
            key='fine' if base else 'base'
            prev={tuple(k):j for j,k in enumerate(old[key])}
            offset=0 if not base else len(old['base'])*old['n']**3
            ids=np.asarray([prev.get(tuple(k),-1) for k in l.keys])
            existing=ids>=0
            dest=indices(l.interior.reshape(-1,m)[existing].ravel())
            source=offset+(ids[existing,None]*m+np.arange(m)).ravel()
            if len(source):
                prev_data=cp.asarray(values[:,source],order='C')
                launch(kernels.get_function('exchange'),20*len(source),u,I(l.N),dest,
                       prev_data,I(len(source)),self.compact,I(len(source)))
                del prev_data
            if base and (~existing).any():
                new=np.repeat(~existing,m)
                Transfer(u,l.interior[new],base.u,base.l.stencil(sheet[new],r[new]),base.strides)()
            if not base and np.any(dist[np.repeat(~existing,m)]<old['front']):
                raise ValueError('new blocks intersect nonstatic support')
        else:
            # Handoff while all uncovered points are in the old static guard.
            i,j=blocks.edge(q)
            _,X,Y,Z,_=cartesian.forward(q.x[i],q.y[j],0.,q.D)
            outer=np.hypot(np.hypot(X,Y)-q.D,Z).max()
            import_collar(evolve&(dist<=outer),False)()

    def sync(self):
        launch(kernels.get_function('exchange'),20*int(self.halos[-1]),*self.halos)
        if self.coarse:self.coarse()

    def rhs(self,s,H,a):
        launch(vacuum,self.count,self.site,self.u,self.acc,F(H),F(a),F(s.c.damping),self.gauge,
               s.fail,I(self.l.N),I(self.count),I(self.l.w),F(1/self.l.h))

    def measure(self,s):
        # Per unit tau, independent of the as-yet unknown coarse interval.
        # Reuse the exact metric inversion and cone of the Cartesian RHS.
        launch(vacuum_cone,self.count,self.site,self.u,self.acc,F(1.),F(0.),F(0.),self.rate,
               s.fail,I(self.l.N),I(self.count),I(self.l.w),F(1/self.l.h))

    def advance(self,s,H,b,op):
        launch(kernels.get_function('update'),20*self.count,self.u,I(self.l.N),self.site,
               I(self.count),self.acc,self.mid,F(H),F(b),I(op),s.fail)

    def export(self,out):
        l=self.l
        packed=cp.empty((20,l.volume))
        launch(kernels.get_function('exchange'),20*l.volume,packed,I(l.volume),self.compact,
               self.u,I(l.N),self.interior,I(l.volume))
        if out.flags.c_contiguous:packed.get(out=out)
        else:out[:]=packed.get()


class Exterior:
    """external(s, delta) is called at 0, H/3, 3H/4 and H by Subcycle."""
    def __init__(self,s,old=None,values=None):
        q=s.mesh
        spec=q.info['atlas']
        if old is None and q.info['clock']['tau']>=q.info['clearance']:
            raise ValueError('cannot initialize Cartesian space beyond old causal coverage')
        if old is not None and (values is None or values.shape!=(20,blocks.size(old)) or
                                values.dtype!=np.float64 or not np.isfinite(values).all()):
            raise ValueError('invalid exterior checkpoint')
        base=Patch(blocks.Level(spec,q.D),s,old,values)
        base.inner()
        base.sync()
        self.layers=[base]
        self.restrict=None
        if spec['fine']:
            fine=Patch(blocks.Level(spec,q.D,True),s,old,values,base)
            self.layers.append(fine)
            take=np.repeat(base.l.covered,base.l.n**3)
            target=base.l.interior[take]
            sheet,r=base.l.positions(target)
            # Never overwrite the collar donor fringe with a restriction
            # stencil that extends into the excised part of a child.
            live=np.hypot(np.hypot(r[:,0],r[:,1])-q.D,r[:,2])>=spec['cut']
            self.restrict=Transfer(base.u,target[live],fine.u,
                                   fine.l.stencil(sheet[live],r[live],inside=True),fine.strides)
        # Prescribe the edge, and supply a further Cartesian sample only
        # when the adjacent normal stencil needs the second neighbor.
        i,j=blocks.edge(q)
        k=np.arange(q.c.nz)
        ii,jj,kk=[a.ravel() for a in np.broadcast_arrays(i[:,None],j[:,None],k)]
        sheet,X,Y,Z,J=cartesian.forward(q.x[ii],q.y[jj],q.z[kk],q.D)
        xyz=np.stack((X,Y,Z),axis=-1)
        self.edge=indices((ii*q.ny+jj)*q.c.nz+kk)
        self.history=cp.zeros((3,10,len(ii)))
        self.outgoing=[]
        left=np.ones(len(ii),bool)
        levels=[p.l for p in self.layers]
        self.pair_safe=all(p.pair_safe for p in self.layers)
        masks=None
        if not self.pair_safe and q.info.get('continuous',{}).get('version',1)>=2:
            masks=normal_donor.pair_support(levels,[p.unsynced for p in self.layers])
            self.pair_safe=masks is not None
        for i,patch in reversed(list(enumerate(self.layers))):
            l=patch.l
            use=(l.lookup(sheet,xyz)>=0)&left
            to=(ii[use]*q.ny+jj[use])*q.c.nz+kk[use]
            if len(to):
                stencil=l.stencil(sheet[use],xyz[use])
                if masks is not None and not masks[i][stencil[0]].all():
                    self.pair_safe=False
                self.outgoing.append(Transfer(s.U,to,patch.u,stencil,patch.strides,J[use]))
            left[use]=False
        if left.any():raise ValueError('incomplete Cartesian support')
        if s.normal_halo is not None:
            s.normal_halo.fill(0.)
            s.normal_updates=[
                Transfer(s.normal_halo,slots,self.layers[i].u,stencil,self.layers[i].strides,J,
                         metric=s.U,adjacent=rows)
                for i,slots,rows,stencil,J in normal_donor.donors(q,levels)]
            q.info['normal_donors']=sum(t.n for t in s.normal_updates)
        self.phase=0
        self.H=0.
        if q.info.get('continuous',{}).get('version',1)>=2:
            q.info['pair_geometry']=dict(safe=self.pair_safe,
                unsynced=[len(p.unsynced) for p in self.layers])
        self.exchange(False)

    def exchange(self,project=True):
        for patch in self.layers:patch.inner()
        if self.restrict:self.restrict()
        for patch in self.layers:patch.sync()
        if project:
            for give in self.outgoing:give()

    def projection_edge(self,s,phase):
        launch(kernels.get_function('edge_delta'),10*self.edge.size,s.U,I(s.mesh.gn),
               self.edge,I(self.edge.size),self.history,I(phase))

    def courant_rate(self,s):
        for p in self.layers:p.measure(s)
        return max((float(p.rate.max().get()) for p in self.layers if p.count),default=0.)

    def __call__(self,s,delta):
        # RK3 shares the same temporal abscissae as the outer collar. The
        # span is determined only after the light speed at stage zero is known.
        if delta==0.:
            self.phase=0
            self.exchange(False)
            return
        if self.phase==0:
            self.H=H=3*delta
            for patch in self.layers:
                patch.rhs(s,H,0.)
                patch.advance(s,H,1/3,0)
        elif self.phase==1:
            H=self.H
            for patch in self.layers:
                patch.rhs(s,H,-5/9)
                patch.advance(s,H,15/16,1)
        elif self.phase==2:
            H=self.H
            for patch in self.layers:
                patch.rhs(s,H,-153/128)
                patch.advance(s,H,8/15,1)
        else:raise RuntimeError('unexpected exterior RK stage')
        if abs(delta-H*(1/3,.75,1.)[self.phase])>1.e-13*H:
            raise RuntimeError('asynchronous exterior RK stage')
        a,b=((0.,1/3),(-5/9,15/16),(-153/128,8/15))[self.phase]
        args=(s.U,I(s.mesh.gn),self.edge,I(self.edge.size),self.history,F(H),F(a),F(b))
        kernel=kernels.get_function('edge_step')
        launch(kernel,10*self.edge.size,*args,I(0))
        self.exchange()
        launch(kernel,10*self.edge.size,*args,I(1))
        self.phase+=1
        if self.phase==3:
            for patch in self.layers:
                patch.rhs(s,H,0.)
                patch.advance(s,H,0.,2)

    def snapshot(self,s,midpoint):
        # The live buffer holds the end of the coarse interval. Its midpoint
        # is a cubic Hermite extension with the endpoint GH right hand sides.
        if midpoint:
            for p in self.layers:p.advance(s,self.H,0.,3)
        self.exchange(False)
        arr=np.empty((20,sum(p.l.volume for p in self.layers)))
        j=0
        guard=gauge=0.
        for p in self.layers:
            z=j+p.l.volume
            p.export(arr[:,j:z])
            if p.guard.size:
                for k in range(0,20,4):
                    guard=max(guard,float(abs(arr[k:k+4,j+p.guard]).max()))
            j=z
            if p.count:gauge=max(gauge,float(p.gauge.get().max()))
        if midpoint:
            for p in self.layers:p.advance(s,self.H,0.,3)
        if not np.isfinite(arr).all() or not np.isfinite(gauge):
            raise FloatingPointError('nonfinite exterior state')
        if guard>s.mesh.info['policy']['edge_tol']:
            raise FloatingPointError(f'exterior guard too large: {guard:.6g}')
        result=dict(guard_peak=guard,exterior_peak=float(abs(arr).max()))
        if self.H and not midpoint:
            result.update(exterior_gauge=gauge,edge_metric_defect=float(self.history[2].get().max()))
        return arr,result
