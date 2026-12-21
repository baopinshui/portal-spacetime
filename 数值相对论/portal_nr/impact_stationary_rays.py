"""C1 ray history across the handoff to a time-independent spatial atlas.

History takes numerical xyz, including the scaled periodic collar axis.
The old time component in handoff() is native (gamma ds for 'outer').
Only completed synchronized steps are sampled. No geodesic measurement
changes the material or gravitational timesteps.
"""
from copy import copy
from types import SimpleNamespace
import numpy as np

if __package__:
    from . import impact_bridge_rays as old,impact_stationary_map as sm
else:
    import impact_bridge_rays as old,impact_stationary_map as sm

at,fb,audit=old.at,old.fb,old.audit


def _xyz(x):
    x=np.asarray(x,dtype=float)
    if x.shape!=(3,) or not np.isfinite(x).all():raise ValueError('expected one finite xyz')
    return x


def _weights(fraction,h):
    W,D=(np.stack(t,axis=-1) for t in at._basis(fraction))
    D/=h
    x,y,z=W
    i,j,k=D
    return np.stack([np.einsum('i,j,k->ijk',*p).ravel()
                     for p in ((x,y,z),(i,y,z),(x,j,z),(x,y,k))])


def _frequency(g,k):
    return k[0]/np.sqrt(-audit._inverse(g)[0,0])


def _carrier(dt,h):
    # The slope defect vanishes at grid nodes. Carry it over one spatial
    # mesh time, independently of the gravitational timestep. Its metric
    # contribution is bounded by half a cell times the slope defect.
    a=(dt/h)**2
    return dt/(1.+a),(1.-a)/(1.+a)**2


def _cells(mask):
    """Keep exactly the vertices incident to a complete Hermite cell.

    Isolated corners of a diagonal GH halo are useful for a mixed
    derivative but have no one-sided slope along one or more axes.
    They cannot be part of an interpolable 3-D cell. Removing just
    those vertices keeps each shared nodal slope well-defined.
    """
    shape=np.subtract(mask.shape,1)
    boxes=[tuple(slice(int(i),int(i+n)) for i,n in zip(a,shape))
           for a in np.ndindex((2,2,2))]
    full=np.ones(shape,bool)
    for box in boxes:full&=mask[box]
    out=np.zeros_like(mask)
    for box in boxes:out[box]|=full
    return out


class _Coverage:
    """Independent archive of the synchronized interpolation operators.

    Read only the selected receiver tile, never a zero-filled ghost. A
    whole-rim history prepares its own fixed extension of all collar
    cells. A ray therefore cannot trigger an update of the solver graph.
    """
    def __init__(self,run,index):
        graph=copy(run.graph)
        self.ring=index==0
        live=graph.active[index]|graph.targets[index]
        self.ops=[(graph.targets[index],graph.edges[index])]
        if self.ring:
            g=graph.sites[0]
            graph.deep=graph.deep.copy()
            graph.support(g.xyz[1:-1,1:-1].reshape(-1,3))
            self.ops.append((graph.deep,graph.inset))
            live|=graph.deep
            if not live.all():raise ValueError('incomplete fixed collar support')
        else:live=_cells(live)
        self.active=live
        self.index=index
        # Transport the full initial rate with precisely the same weights
        # as each future increment, including on a resumed trajectory.
        refs=[(f.V,f.V) for f in run.fields]
        self.rate=self.fill(refs)[0]

    def fill(self,pairs):
        U,W=(a.copy() for a in pairs[self.index])
        for mask,edges in self.ops:
            if not edges:continue
            a,b=(np.empty((int(mask.sum()),4,4)) for _ in range(2))
            for op in edges:
                if len(op.dst):a[op.dst],b[op.dst]=op.read(pairs)
            U[mask],W[mask]=a,b
        return U,W


class History:
    """Record the handoff, then capture each completed Evolution step.

    Keep the initial interpolation and a bounded number of recent steps.
    Interpolate *increments from the actual initial grid*. Interpolating
    two absolute metrics from different coordinate systems would divide
    their spatial reconstruction discrepancy by a small first timestep.
    """
    def __init__(self,run,chart,*,max_frames=3):
        if type(max_frames) is not int or max_frames<2:
            raise ValueError('need two or more time frames')
        resumed=run.steps!=0 or run.s!=run.frame.s0
        if resumed and not getattr(run,'whole',False):
            raise ValueError('record the incoming fine patch handoff before advancing')
        self.chart,self.max_frames=chart,max_frames
        self.frame=run.frame
        ids=[i for i,f in enumerate(run.fields) if f.chart==chart]
        if len(ids)!=1:raise ValueError('expected a unique ray chart')
        self.index=i=ids[0]
        field=self.field=run.fields[i]
        self.ring=chart==0
        self.dx=field.h
        self.origin=np.asarray(field.site.origin).copy()
        self.coverage=_Coverage(run,i) if getattr(run,'whole',False) else None
        active=field.active if self.coverage is None else self.coverage.active
        # The whole solid starts exactly on the analytic anchor. Unlike
        # a live patch handoff, it has no incoming residual to interpolate.
        self._old=(old._Frame(field.site,active,np.zeros(3,int)) if self.coverage is None
                   else SimpleNamespace(active=active))
        self._retimed=None if self.coverage is not None else False
        self.t=np.empty(0)
        self._frames=[]
        self.capture(run)
        if resumed:
            # The unperturbed full-rim anchor is deterministic. A checkpoint
            # already carries coordinates and rates in this chart. Do not
            # apply the old-to-new jet a second time at restart.
            first=SimpleNamespace(state=(np.zeros_like(field.V),self.coverage.rate))
            self._initial=old._Frame(first,active,np.zeros(3,int))
        else:self._initial=self._frames[0]

    def capture(self,run):
        if run.frame is not self.frame or run.fields[self.index] is not self.field:
            raise ValueError('changed ray lattice or handoff')
        if self._frames and (run.steps!=self._step+1 or not run.s>self.t[-1]):
            raise ValueError('need consecutive completed stationary steps')
        self._append(run.states,run.steps,run.s)

    def _append(self,states,steps,s):
        if self.coverage is None:
            U,W=states[self.index]
            rate=self.field.V
        else:
            U,W=self.coverage.fill(states)
            rate=self.coverage.rate
        # U is relative to G0. W alone is not the metric time derivative.
        tile=SimpleNamespace(state=(U,rate+W))
        rec=old._Frame(tile,self._old.active,np.zeros(3,int))
        self._frames.append(rec)
        if len(self._frames)>self.max_frames:del self._frames[0]
        self.t=np.append(self.t,float(s))[-self.max_frames:]
        self._step=steps

    def _cell(self,x):
        q=(x-self.origin)/self.dx
        shape=self._old.active.shape
        if self.ring:q[2]%=shape[2]
        # At the outer endpoint the last cell owns the point at t=1.
        # Do not extrapolate beyond the recorded lattice.
        lower=np.floor(q)
        for j in range(2 if self.ring else 3):
            if q[j]==shape[j]-1:lower[j]-=1.
        vertices,_=fb._corners(lower[None],shape,self.ring)
        return vertices[0],q-lower

    def _spatial(self,rec,cell,fraction):
        return rec.spatial(int(cell[0]),cell,_weights(fraction,self.dx),self.ring)

    def _incoming(self,x,cell,frac,gradient):
        """Old g,dg + exact pulled-back g,dg. Differentiate only g_s's slope.

        The extra spatial derivative of the incoming slope is a second
        derivative of the metric, needed inside a time interval only.
        Evaluate it in the same spatial Hermite cell, never borrowing
        vertices from an excision across a cell boundary.
        """
        if gradient:
            h=self.dx*2.e-5
            offsets=np.vstack((np.zeros(3),h*np.eye(3),-h*np.eye(3)))
        else:offsets=np.zeros((1,3))
        y=x+offsets
        g,dg=self.frame.reference(self.chart,y,retimed=self._retimed)
        if self.coverage is None:
            u=np.stack([self._spatial(self._old,cell,frac+a/self.dx) for a in offsets])
            g+=u[:,0,0]
            dg[:,0]+=u[:,0,1]
            dg[:,1:]+=u[:,1:,0]
        elif not self._old.active.ravel()[cell].all():
            raise ValueError('inactive ray cell at a time endpoint; choose an overlapping chart')
        J,H=self.frame.jet(self.chart,y,retimed=self._retimed)
        G,D=sm.transform(g,dg,J,H)
        grad=(D[1:4,0]-D[4:,0])/(2*h) if gradient else None
        return (g[0],dg[0]),(G[0],D[0]),grad

    def incoming(self,x):
        """Metric and first jet in the original native chart on the slice."""
        x=_xyz(x)
        return self._incoming(x,*self._cell(x),False)[0]

    def handoff(self,x,k,*,covector=False):
        """Transform a native affine tangent, observer or photon momentum."""
        x=_xyz(x)
        k=np.asarray(k,dtype=float)
        if k.shape!=(4,) or not np.isfinite(k).all():raise ValueError('expected a four-vector')
        J,_=self.frame.jet(self.chart,x,retimed=self._retimed)
        return J.T@k if covector else np.linalg.solve(J,k)

    def bridge_state(self,state):
        """Convert impact_bridge_rays / impact_audit state (xyz,p,lambda).

        That archive uses physical azimuth for chart 0 and common s for
        the outer fine chart. Convert both to native components first.
        """
        a=np.array(state,dtype=float,copy=True)
        if a.shape!=(8,) or not np.isfinite(a).all():raise ValueError('invalid archived ray state')
        if self.ring:
            g=self.frame.grid
            a[:3]=a[:3]@g.inv[1:,1:]
            a[3:7]=g.basis.T@a[3:7]
        if self.chart=='outer':a[3]/=self.frame.rim.pair.gamma
        a[3:7]=self.handoff(a[:3],a[3:7],covector=True)
        return a

    def _data(self,j,x,gradient):
        cell,frac=self._cell(x)
        _,(G,D),grad=self._incoming(x,cell,frac,gradient)
        base=self._spatial(self._initial,cell,frac)
        delta=np.zeros_like(base[:,1])
        delta[0]=D[0]-base[0,1]
        if gradient:delta[1:]=grad-base[1:,1]
        start=D.copy()
        start[0]=G
        data=[]
        for f in self._frames[j:j+2]:
            u=base if f is self._initial else self._spatial(f,cell,frac)
            data.extend((u[:,0]-base[:,0],u[:,1]))
        return start,delta,np.stack(data)

    def _endpoints(self,j,x):
        """Actual endpoint values and rates for the archived increment audit."""
        start,delta,data=self._data(j,x,True)
        for i in range(2):
            a,b=_carrier(self.t[j+i]-self.frame.s0,self.dx)
            data[2*i]+=start+a*delta
            data[2*i+1]+=b*delta
        return data

    def sample(self,s,xyz,interval=None):
        """Metric and derivative-first dg on a completed time interval."""
        x=_xyz(xyz)
        if not len(self.t) or s<self.t[0] or s>self.t[-1]:
            raise ValueError('outside recorded time span')
        if interval is not None and not (0<=interval<len(self.t)-1 and
                                         self.t[interval]<=s<=self.t[interval+1]):
            raise ValueError('outside requested ray interval')
        if s==self.frame.s0:
            G,D=self._incoming(x,*self._cell(x),False)[1]
        else:
            j=0 if len(self.t)==1 else (audit._index(s,self.t) if interval is None else interval)
            start,delta,data=self._data(j,x,True)
            F,R=_carrier(s-self.frame.s0,self.dx)
            if s==self.t[j]:value,rate=data[0],data[1,0]
            elif s==self.t[j+1]:value,rate=data[2],data[3,0]
            else:
                a,b,c,d=data
                t0,t1=self.t[j:j+2]
                length=t1-t0
                w,v=audit._hermite((s-t0)/length)
                value=a+w[2]*(c-a)+length*(w[1]*b+w[3]*d)
                rate=(v[2]/length)*(c[0]-a[0])+v[1]*b[0]+v[3]*d[0]
            D=start+value+F*delta
            G=D[0].copy()
            D[0]=rate+R*delta[0]
        audit._inverse(G)
        if not np.isfinite(D).all():raise ValueError('nonfinite metric derivative')
        return G,D

    def trace(self,x,k,steps=8,*,affine=0.):
        """Continue a given native affine tangent through the saved steps."""
        if self.t[0]!=self.frame.s0 or len(self.t)<2:
            raise ValueError('need a completed interval starting at the handoff')
        x=_xyz(x)
        oldg=self.incoming(x)[0]
        p=self.handoff(x,oldg@k,covector=True)
        return Ray(self,np.r_[x,p,affine],steps)

    def audit(self,x,steps=8):
        """Check the incoming null ray, time knots and integrated motion."""
        x=_xyz(x)
        g,dg=self.incoming(x)
        inv=audit._inverse(g)
        normal=-inv[:,0]/np.sqrt(-inv[0,0])
        k=normal+np.eye(4)[3]/np.sqrt(g[3,3])
        K=self.handoff(x,k)
        G,D=self.sample(self.frame.s0,x)
        J,H=self.frame.jet(self.chart,x,retimed=self._retimed)
        a,b=sm.transform(G,D,*at.inverse_jet(J,H))
        tangent,acc=at.curve_jet(K,at.geodesic_acceleration(G,D,K),J,H)
        ray=self.trace(x,k,steps)
        out=audit._seams(self,ray)
        _,delta,_=self._data(0,x,False)
        peak=lambda z:float(np.max(abs(z)))
        out.update(chart=self.chart,span=self.t[[0,-1]].tolist(),steps=steps,
                   metric_handoff=peak(a-g),derivative_handoff=peak(b-dg),
                   tangent_handoff=peak(tangent-k),
                   acceleration_handoff=peak(acc-at.geodesic_acceleration(g,dg,k)),
                   frequency_handoff=abs(float(_frequency(g,k)-ray.omega[0])),
                   initial_rate_interpolation=peak(delta[0]),
                   null_max=peak(ray.null),affine_advance=float(ray.y[-1,7]-ray.y[0,7]))
        return out


def from_checkpoints(paths,charts=(0,1,2,3),*,max_frames=3):
    """Stream one fixed-atlas archive, without rerunning intervening steps.

    Each yield advances the same bounded histories. Consume the most
    recent interval before requesting the next. Hermite interpolation
    is C1 but the accuracy between knots depends on output cadence.
    """
    from pathlib import Path
    import json
    if __package__:from . import launch_stationary as io
    else:import launch_stationary as io
    paths=iter(map(Path,paths))
    first=next(paths,None)
    if first is None:raise ValueError('missing first endpoint')
    run=io.load(first)
    if not getattr(run,'whole',False):raise ValueError('expected a whole-rim archive')
    history={k:History(run,k,max_frames=max_frames) for k in charts}
    if not history:raise ValueError('need at least one chart')
    previous,t=run.steps,run.s
    for path in paths:
        if path.parent.resolve()!=first.parent.resolve():
            raise ValueError('mixed archives, open the next restart separately')
        meta=json.loads((path/'manifest.json').read_text(encoding='utf8'))
        s,n=meta['s'],meta['steps']
        if not (meta['version']==17 and meta['whole'] and meta['anchor']==run.frame.s0
                and meta['flow']==run.flow and type(n) is int and previous<n and t<s<np.inf):
            raise ValueError('incompatible or unordered time knots')
        states=[]
        with np.load(path/'fields.npz',allow_pickle=False) as data:
            for i,f in enumerate(run.fields):
                pair=tuple(data[key+str(i)] for key in ('u','w'))
                if not all(x.shape==f.G.shape and x.dtype==f.G.dtype and
                           np.isfinite(x).all() for x in pair):
                    raise ValueError('invalid checkpoint field')
                states.append(pair)
        for h in history.values():h._append(states,n,s)
        previous,t=n,s
        yield history


class Ray(audit.Ray):
    """Fixed RK4 nodes and dense output, accepting a continuing ray state."""
    def __init__(self,history,state,steps):
        if type(steps) is not int or steps<1:raise ValueError('need positive ray steps')
        self.t=np.linspace(history.t[0],history.t[-1],steps+1)
        self.y=np.empty((steps+1,8))
        self.dy=np.empty_like(self.y)
        self.omega,self.null=np.empty(steps+1),np.empty(steps+1)
        self.y[0]=state
        for i,t in enumerate(self.t):
            y=self.y[i]
            self.dy[i],self.omega[i],self.null[i]=audit._rhs(history,t,y)
            if i==steps:break
            dt=self.t[i+1]-t
            h=.5*dt
            a=self.dy[i]
            b=audit._rhs(history,t+h,y+h*a)[0]
            c=audit._rhs(history,t+h,y+h*b)[0]
            d=audit._rhs(history,self.t[i+1],y+dt*c)[0]
            self.y[i+1]=y+(dt/6.)*(a+2.*(b+c)+d)
        if not np.all(np.diff(self.y[:,7])>0.):raise ArithmeticError('nonmonotonic affine clock')
