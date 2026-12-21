"""Offline metric and single-ray reference on the collar and both vacuum ends.

All coordinates are in h, time in h/c. Cartesian sheet 0 or 1 is the
positive-Z bank on the open disk. At each crossing of that disk change
sheet and keep all four covector components. The rotation axis is regular.

    with Spacetime(folder_or_list) as st:
        g, gt, gX, gY, gZ = st.cartesian_at(st.t_max, 0, 0., 0., 1.)
        ray = st.backtrace(st.t_max, (0.,0.,1.), (0.,0.,1.), sheet=0)

Keep the sheet labels when reading ray.xyz and ray.p. -1 denotes the
collar (x,y,z); 0,1 denote (X,Y,Z). A direction is in the selected
tetrad of its sample chart. Archive node tolerances do not bound spatial
derivatives, time interpolation, the overset interface or ray errors.
"""
from collections import OrderedDict
from copy import copy
from dataclasses import dataclass
import math

import numpy as np

if __package__:
    from . import adaptive_io, adm, cartesian, exterior_io, geometry, regrid_replay, spacetime
else:
    import adaptive_io, adm, cartesian, exterior_io, geometry, regrid_replay, spacetime


_I,_J=np.triu_indices(4)
_ETA=np.diag([-1.,1.,1.,1.])
_FLAT=_ETA[_I,_J]
_FLAT_JET=np.zeros((10,4))
_FLAT_JET[:,0]=_FLAT
_CUBIC=np.indices((4,4,4)).reshape(3,-1).T-1
_LINEAR=np.indices((2,2,2)).reshape(3,-1).T


def _radius(q,D):
    return math.hypot(math.hypot(q[0],q[1])-D,q[2])


def _width(info):
    spec=info['atlas']
    return min(spec['h'],info.get('clearance',0.)-spec['cut'])


def _blend(inner,outer,q,D,r,cut,width):
    """Quintic partition, including the derivative of each weight."""
    u=(r-cut)/width
    rho=math.hypot(*q[:2])
    normal=np.array([q[0]*(rho-D)/rho,q[1]*(rho-D)/rho,q[2]])/r
    dw=30.*u*u*(1.-u)**2/width
    delta=outer-inner
    value=inner+(u**3*(10.-15.*u+6.*u*u))*delta
    value[:,:,1:]+=delta[:,:,:1]*(dw*normal)
    return value


def _bank(sheet,start,end,D):
    """Continue one Cartesian chart along a straight stage displacement."""
    a,b=start[2],end[2]
    if (a<0.)!=(b<0.):
        xy=start[:2]+(a/(a-b))*(end[:2]-start[:2])
        if xy@xy<D*D:return sheet^1
    return sheet


def _fields(field,dtime):
    out=np.empty((5,4,4))
    out[:,_I,_J]=out[:,_J,_I]=np.stack((field[:,0],dtime,*field[:,1:].T))
    out[0]+=_ETA
    return out


def _hessian(x,y,z,D):
    """H[a,i,j]=d_i d_j X^a of the time-independent overlap map."""
    L=geometry.L
    if abs(y)>L:
        s=np.sign(y)
        c=np.cos(x) if abs(x)<=L else 0.
        b,bx=(L-c,np.sin(x)) if abs(x)<=L else (abs(x),np.sign(x))
        _,_,_,a,m,d,B,u,v,w,l,n=geometry._flat(x,abs(y)-L,b,bx,c)
        rho,rx,ry=D-B,-u,-s*v
        rr=((-w,-s*l),(-s*l,-n))
        zz=((s*a,m),(m,s*d))
    else:
        c,s=np.cos(y),np.sin(y)
        rho,rx,ry=D+abs(x)*c,np.sign(x)*c,-abs(x)*s
        rr=((0.,-np.sign(x)*s),(-np.sign(x)*s,-abs(x)*c))
        zz=((0.,c),(c,-x*s))
    e=np.array([np.cos(z/D),np.sin(z/D)])
    H=np.zeros((3,3,3))
    H[:2,:2,:2]=e[:,None,None]*rr
    H[:2,:2,2]=H[:2,2,:2]=np.outer([-e[1],e[0]],[rx,ry])/D
    H[:2,2,2]=-rho*e/(D*D)
    H[2,:2,:2]=zz
    return H


def _pull(jets,K,H):
    """Transform both packed perturbations and their spatial derivatives.

    K = d(collar)/d(Cartesian). dK = -K dJ K. Background transforms
    analytically to eta, so only the perturbation enters this operation.
    """
    R=np.eye(4)
    R[1:,1:]=K
    dR=np.zeros((3,4,4))
    dR[:,1:,1:]=-K @ np.einsum('abj,ji->iab',H,K) @ K
    M=np.empty((2,4,4,4))
    M[:,:,_I,_J]=M[:,:,_J,_I]=jets.swapaxes(1,2)
    A=M[:,0] @ R
    extra=dR.swapaxes(1,2) @ A[:,None]
    T=np.empty_like(M)
    T[:,0]=R.T @ A
    T[:,1:]=R.T @ np.einsum('sjab,ji->siab',M[:,1:],K) @ R + extra+extra.swapaxes(2,3)
    return T[:,:,_I,_J].swapaxes(1,2)


def _collar(grid,step,anchor,sheet,q,D):
    x,y,z,K=cartesian.inverse(sheet,*q,D)
    j=grid.jets(step,(x,y,z),anchor)
    return _pull(j,K,_hessian(float(x),float(y),float(z),D))


def _weights(t,h,cubic):
    if cubic:
        basis=[adaptive_io.io.weights(a,h) for a in t]
    else:
        basis=[([1.-a,a],[-1./h,1./h]) for a in t]
    return np.stack([np.einsum('i,j,k->ijk',*(b[int(i==j)] for i,b in enumerate(basis,1))).ravel()
                     for j in range(4)],axis=1)


class _Frame:
    """Two-level interpolant with compact corrections on the fine lattice.

    Add the cardinal interpolant of (fine - reconstructed coarse) on fine
    cells, with zero correction outside refined parents. This reproduces
    fine samples and terminates continuously across a coarse/fine face.
    Near the excision fall back to the eight valid coarse corners if a
    cubic stencil would read invalid cells. One-sided gradients may jump
    there; no estimate of the interface error is silently subtracted.
    """
    def __init__(self,grid,step,D,index,windows=None):
        self.grid,self.step,self.D=grid,step,D
        self.adm=bool(grid.info.get('adm_transfer'))
        self.spec=s=grid.info['atlas']
        self.n,self.h=s['n'],s['h']
        self.minimum=s['cut']-math.sqrt(3.)*self.h
        self.maps=[]
        offset=0
        for level,name in enumerate(('base','fine')):
            m=self.n<<level
            table={tuple(key):offset+i*m**3 for i,key in enumerate(s[name])}
            if len(table)!=len(s[name]) or (level and not table.keys()<=self.maps[0].keys()):
                raise ValueError('invalid refinement map')
            self.maps.append(table)
            offset+=len(table)*m**3
        self.values=index.read(step)
        if self.values.shape!=(20,offset):raise ValueError('exterior frame and block count disagree')
        self.corrections={}
        self.block_weights={}
        if windows:
            weights=regrid_replay.block_weights(windows,adaptive_io.time_at(grid.info,step))
            m=(2*self.n)**3
            self.block_weights={self.maps[1][key]:value for key,value in weights.items()}
            self.fine_offset=len(s['base'])*self.n**3
            self.fine_volume=m
        self._component=None

    def component_view(self):
        """Legacy spatial representation of exactly the same decoded cells."""
        if self._component is None:
            legacy=copy(self)
            legacy.adm=False
            legacy.corrections={}
            self._component=legacy
        return self._component

    def _stencil(self,sheet,q,level,cubic):
        m,h=self.n<<level,self.h/(1<<level)
        u=q/h-.5
        i=np.floor(u).astype(np.int64)
        idx=i+(_CUBIC if cubic else _LINEAR)
        xyz=(idx+.5)*h
        rho=np.hypot(xyz[:,0],xyz[:,1])
        dist=np.hypot(rho-self.D,xyz[:,2])
        cross=(q[2]<0.)!=(xyz[:,2]<0.)
        banks=np.full(len(idx),sheet,dtype=np.int8)
        if cross.any():
            f=q[2]/(q[2]-xyz[cross,2])
            xy=q[:2]+f[:,None]*(xyz[cross,:2]-q[:2])
            banks[cross]^=np.sum(xy*xy,axis=1)<self.D**2
        block,local=np.divmod(idx,m)
        keys=np.column_stack((banks,block))
        table=self.maps[level]
        a=np.fromiter((table.get(tuple(key),-1) for key in keys),np.int64,count=len(keys))
        if not level and np.any((a<0)&(dist<self.spec['front'])):
            raise ValueError('missing block inside recorded front')
        ids=np.where(a>=0,a+(local[:,0]*m+local[:,1])*m+local[:,2],-1)
        ids[dist<self.minimum]=-2
        return ids,banks,xyz,u-i

    def _donors(self,ids):
        # Never transform invalid excision cells, even if their stored
        # values are finite. Only physical donors define ADM variables.
        raw=self.values[:,ids]
        return adm.encode(raw,_FLAT[:,None]) if self.adm else raw

    def _coarse(self,sheet,q,anchor):
        for cubic in (True,False):
            ids,_,_,t=self._stencil(sheet,q,0,cubic)
            if np.any(ids==-2):continue
            a=np.zeros((20,len(ids)))
            mask=ids>=0
            a[:,mask]=self._donors(ids[mask])
            return a @ _weights(t,self.h,cubic)
        # Only fine ghost-cell residuals may reach this part of the overlap.
        if _radius(q,self.D)>=self.spec['cut']:
            raise ValueError('insufficient valid Cartesian donor layers')
        value=_collar(self.grid,self.step,anchor,sheet,q,self.D)
        if self.adm:value=adm.encode_jets(value,_FLAT_JET)
        return value.reshape(20,4)

    def jets(self,sheet,q,anchor):
        a=self._coarse(sheet,q,anchor)
        if self.maps[1]:
            ids,banks,xyz,t=self._stencil(sheet,q,1,True)
            use=ids>=0
            if use.any():
                if len(self.corrections)>2048:self.corrections.clear()
                corr=[]
                for index,s,x in zip(ids[use],banks[use],xyz[use]):
                    if index not in self.corrections:
                        base=self._coarse(s,x,anchor)[:,0]
                        delta=self._donors([index])[:,0]-base
                        if self.block_weights:
                            start=index-(index-self.fine_offset)%self.fine_volume
                            if start in self.block_weights:
                                w,dw=self.block_weights[start]
                                delta[10:]=w*delta[10:]+dw*delta[:10]
                                delta[:10]*=w
                        self.corrections[index]=delta
                    corr.append(self.corrections[index])
                a+=np.stack(corr).T @ _weights(t,.5*self.h,True)[use]
        return a.reshape(2,10,4)


@dataclass
class Ray(spacetime.Ray):
    sheet: np.ndarray


class _Stage:
    """Use the existing covariant Hamiltonian for every RK stage."""
    def __init__(self,st,sheet,q):
        self.st,self.sheet,self.q=st,sheet,q

    def at(self,t,*xyz):
        if self.sheet==-1:return self.st.at(t,*xyz)
        s=_bank(self.sheet,self.q,np.asarray(xyz),self.st.D)
        return self.st.cartesian_at(t,s,*xyz)

    _rhs=spacetime.Spacetime._rhs


class Spacetime(adaptive_io.Spacetime):
    """at() retains collar coordinates. cartesian_at() uses the supplied end."""
    def __init__(self,output,capacity=8,*,regrid_steps=8):
        super().__init__(output,capacity,regrid_steps=regrid_steps)
        self._frames=OrderedDict()
        self._window_steps=None
        self._exterior={}
        self._knots=self.reader.knots
        if self._knots is None:
            self._knots=np.array([self.reader.time_at(i) for i in range(self.reader.first,self.reader.last+1)])
        self._cut=next((self.reader.info_at(k)['atlas']['cut'] for k in self.reader.starts
                        if self.reader.info_at(k).get('atlas')),5.7)

    def __exit__(self,*args):
        self._frames.clear()
        self._exterior.clear()
        super().__exit__(*args)

    def _jets(self,i,anchor,sheet,q,match):
        """Return a spatial jet in this epoch's native Cartesian representation."""
        g=self.reader._select(i)
        if self.reader._grid(anchor) is not g:anchor=i
        spec=g.info.get('atlas')
        r=_radius(q,self.D)
        def from_collar():
            u=_collar(g,i,anchor,sheet,q,self.D)
            return adm.encode_jets(u,_FLAT_JET) if g.info.get('adm_transfer') else u
        if not spec:
            # Old runs have a certified compact initial perturbation only.
            # Prefer measured tails whenever the collar stencil is present.
            t=self.reader.time_at(i)
            a=math.hypot(*q[:2])-self.D
            d=r-geometry.L if a>=0 else math.hypot(a,max(abs(q[2])-geometry.L,0.))
            until=g.info.get('certified_static_until')
            certified=until is not None and math.isfinite(until) and t<=until and d>t
            if certified:
                if r>cartesian.MAX_X or not math.hypot(*q[:2]):return np.zeros((2,10,4))
                x,y,_,_=cartesian.inverse(sheet,*q,self.D)
                if any(c<b[1] or c>b[-2] for c,b in zip((x,y),g.axes)):
                    return np.zeros((2,10,4))
            return from_collar()
        if r<spec['cut']:return from_collar()
        # blocks.layout adds three coarse guard layers. Preserve measured
        # tails in the guard and continue by the certified static exterior.
        if r>=spec['front']+3.*spec['h']:return np.zeros((2,10,4))
        if self._window_steps!=self.reader.regrid_steps:
            self._frames.clear()
            self._windows=regrid_replay.exterior_windows(self.reader)
            self._window_steps=self.reader.regrid_steps
        if i not in self._frames:
            if len(self._frames)>=2:self._frames.popitem(last=False)
            if g.root not in self._exterior:
                self._exterior[g.root]=exterior_io.SegmentIndex(g.root)
            self._frames[i]=_Frame(g,i,self.D,self._exterior[g.root],self._windows[g])
        self._frames.move_to_end(i)
        frame=self._frames[i]
        outer=frame.jets(sheet,q,anchor)
        # Partition of unity on the measured overlap, for reconstruction
        # only. The product rule applies to g and its stored time derivative.
        # The two estimates remain independently accessible for diagnostics.
        width=_width(g.info)
        mixed=match and r<spec['cut']+width
        if mixed:
            inner=from_collar()
            outer=_blend(inner,outer,q,self.D,r,spec['cut'],width)
        if frame.adm:
            for p in g._restrictions:
                if p.native:continue
                tau=self.reader.time_at(i)
                if tau>=p.end:continue
                # Transition the entire spatial reconstruction, including
                # the overlap partition, before temporal Hermite interpolation.
                legacy=frame.component_view().jets(sheet,q,anchor)
                if mixed:
                    legacy=_blend(adm.decode_jets(inner,_FLAT_JET),legacy,q,self.D,r,spec['cut'],width)
                legacy=adm.encode_jets(legacy,_FLAT_JET)
                w,dw=regrid_replay.weight(tau,p.start,p.end)
                delta=outer-legacy
                outer=legacy+w*delta
                outer[1]+=dw*delta[0]
                break
        return outer

    def _collar_event(self,tau,sheet,q):
        """Interpolate in the collar first, then pull the tensor into Cartesian.

        Cholesky components do not transform linearly between charts. This
        ordering is necessary for identical off-knot fields at ray handoffs.
        Only first derivatives are needed at a completed query event.
        """
        x,y,z,K=cartesian.inverse(sheet,*q,self.D)
        f=self.reader.at(tau,(x,y,z))
        j=np.zeros((2,10,4))
        j[0]=f[[0,2,3,4]][:,_I,_J].T
        j[1,:,0]=f[1,_I,_J]
        return _pull(j,K,_hessian(float(x),float(y),float(z),self.D))

    def cartesian_at(self,tau,sheet,X,Y,Z):
        """g, d_tau g, d_X g, d_Y g, d_Z g on one Cartesian end."""
        return self._cartesian(tau,sheet,X,Y,Z,True)

    def _cartesian(self,tau,sheet,X,Y,Z,match):
        q=np.array([X,Y,Z],float)
        if sheet not in (0,1) or q.shape!=(3,) or not np.isfinite(q).all():
            raise ValueError('expected sheet 0 or 1 and a finite Cartesian position')
        if not self.t_min<=tau<=self.t_max:raise ValueError('outside recorded times')
        k=int(self._knots.searchsorted(tau,'right'))-1
        i=k+self.reader.first
        sheet=int(sheet)
        knot=tau==self._knots[k]
        left=self.reader.info_at(i)
        right=left if knot else self.reader.info_at(i+1)
        transfer=left.get('adm_transfer') or right.get('adm_transfer')
        overlap=False
        if transfer:
            r=_radius(q,self.D)
            specs=[info['atlas'] for info in (left,right) if info.get('atlas')]
            cut=min((spec['cut'] for spec in specs),default=math.inf)
            measured=r<cut
            if measured and len(specs)<2:
                # An early collar-only recording can also serve far points
                # through a certified vacuum extension. Keep that path when
                # no actual collar stencil covers the query.
                measured=r<=cartesian.MAX_X and bool(math.hypot(*q[:2]))
                if measured:
                    x,y,_,_=cartesian.inverse(sheet,*q,self.D)
                    measured=all(axis[1]<=value<=axis[-2]
                                 for j in range(i,i+1+int(not knot))
                                 for axis,value in zip(self.reader._grid(j).axes,(x,y)))
            if measured:
                a,v=self._collar_event(tau,sheet,q)
                return _fields(a,v[:,0])
            if len(specs)==2:
                width=min(_width(left),_width(right))
                overlap=match and not knot and r<cut+width
        def endpoint(j,info):
            z=self._jets(j,i,sheet,q,match)
            if transfer and not info.get('adm_transfer'):
                z=adm.encode_jets(z,_FLAT_JET)
            return z
        jets=endpoint(i,left)
        if not knot:
            dt=self._knots[k+1]-self._knots[k]
            u=(tau-self._knots[k])/dt
            jets=adaptive_io._hermite_jets(jets,endpoint(i+1,right),u,dt)
            if overlap:
                # In a common overlap subtract the time interpolant of
                # Cartesianized collar endpoints and replace it by the
                # Cartesianized collar interpolant. The correction and its
                # time slope vanish at both knots, even if widths change.
                def inner(j):
                    grid=self.reader._select(j)
                    anchor=i if grid is self.reader._grid(i) else j
                    return adm.encode_jets(_collar(grid,j,anchor,sheet,q,self.D),_FLAT_JET)
                approx=adaptive_io._hermite_jets(inner(i),inner(i+1),u,dt)
                true=adm.encode_jets(self._collar_event(tau,sheet,q),_FLAT_JET)
                jets=_blend(jets+(true-approx),jets,q,self.D,r,cut,width)
        if transfer:jets=adm.decode_jets(jets,_FLAT_JET)
        return _fields(jets[0],jets[1,:,0])

    def overlap_difference(self,tau,sheet,X,Y,Z):
        """Signed Cartesian minus collar g and derivatives in Cartesian basis.

        Choose points on or just outside the cut common to both numerical
        grids. This measures disagreement of the reconstructions, not the
        error against the continuum solution.
        """
        i=self.reader.first+int(self._knots.searchsorted(tau,'right'))-1
        spec=self.reader.info_at(i).get('atlas')
        if not spec or _radius((X,Y,Z),self.D)<spec['cut']:
            raise ValueError('choose a point in the evolved Cartesian overlap')
        a,v=self._collar_event(tau,sheet,np.array([X,Y,Z]))
        return self._cartesian(tau,sheet,X,Y,Z,False)-_fields(a,v[:,0])

    def _switch(self,s,y):
        # Use an overlap strictly inside the excision for switches, so each
        # side sees the same interpolated tensor at the event. No projection.
        if s==-1:
            if max(abs(y[0]),abs(y[1]))<geometry.L:return s
            sheet,X,Y,Z,J=cartesian.forward(*y[:3],self.D)
            if _radius((X,Y,Z),self.D)>=self._cut-.5:
                y[:3]=X,Y,Z
                y[4:]=np.linalg.solve(J.T,y[4:])
                return int(sheet)
        elif _radius(y[:3],self.D)<self._cut-1.:
            x,b,z,K=cartesian.inverse(s,*y[:3],self.D)
            y[:3]=x,b,z
            y[4:]=np.linalg.solve(K.T,y[4:])
            return -1
        return s

    def backtrace(self,tau,xyz,direction,until=None,*,sheet=None,substeps=4,frequency=1.,
                  observer='stationary'):
        """Launch a future-directed local ray and integrate toward earlier times.

        One chart per full RK4 step. Switch by exact change of basis on a
        completed state inside the overlap. Times split at every stored knot.
        The default stationary observer requires g00 < 0 at each sample.
        Use observer='normal' for launch and measurements by slice normals.
        """
        times=self._times(tau,self.t_min if until is None else until,substeps)
        if sheet is None:sheet=-1
        if sheet not in (-1,0,1):raise ValueError('invalid ray chart')
        s=int(sheet)
        states=np.empty((len(times),7))
        labels=np.empty(len(times),np.int8)
        angles=np.empty((len(times),3))
        nu=np.empty(len(times))
        error=np.empty(len(times))
        field=_Stage(self,s,np.asarray(xyz,float)).at(tau,*xyz)
        states[0]=spacetime._launch(field[0],xyz,direction,frequency,observer)
        for i,t in enumerate(times):
            y=states[i]
            if i:s=self._switch(s,y)
            labels[i]=s
            stage=_Stage(self,s,y[:3])
            a,g,k=stage._rhs(t,y)
            angles[i],nu[i]=spacetime._measure(g,y[3:],k,observer)
            error[i]=y[3:]@k
            if i+1<len(times):
                # Keep the launch sample in the user's original chart even
                # when the first displacement already needs the other one.
                if not i:
                    trial=y.copy()
                    initial=self._switch(s,trial)
                    if initial!=s:
                        s,y=initial,trial
                        stage=_Stage(self,s,y[:3])
                        a=stage._rhs(t,y)[0]
                dt=times[i+1]-t
                mid=t+.5*dt
                b=stage._rhs(mid,y+(.5*dt)*a)[0]
                c=stage._rhs(mid,y+(.5*dt)*b)[0]
                d=stage._rhs(times[i+1],y+dt*c)[0]
                states[i+1]=y+(dt/6.)*(a+2.*b+2.*c+d)
                if s!=-1:s=_bank(s,y[:3],states[i+1,:3],self.D)
        return Ray(times,states[:,:3],states[:,3:],angles,nu,error,labels)
