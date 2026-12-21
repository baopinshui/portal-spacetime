"""Two disjoint Cartesian sheets, with a cut at Z=0 inside the ring.

The coarse grid covers every potentially nonstatic point outside the collar.
Refined blocks overlay complete parents. All arrays are cell centred and the
cut is an exact cell face. No polar coordinate or axial boundary in either end.
"""
import itertools
import math
import numpy as np

if __package__:from . import cartesian
else:import cartesian

P=2  # cubic donors and composed one-axis shift derivatives


def edge(q):
    i,j=np.indices((q.nx,q.ny))
    i,j=np.where((i==0)|(i==q.nx-1)|(j==0)|(j==q.ny-1))
    return i,j


def size(spec):
    return spec['n']**3*(len(spec['base'])+8*len(spec['fine']))


def memory(spec):
    n=spec['n']
    # Padded values, compact RK accumulator and midpoint, donor/guard indices.
    return sum(len(spec[key])*(205*(m+2*P)**3+410*m**3)
               for key,m in (('base',n),('fine',2*n)))


def indicator(v):
    """Second differences in each block; weight d_tau g as in collar policy."""
    shape=v.shape
    peak=np.zeros(shape[1])
    for a in (2,3,4):
        for j in range(0,20,5):
            peak=np.maximum(peak,abs(np.diff(v[j:j+5],n=2,axis=a)).max(axis=(0,2,3,4))*
                            (.125 if j<10 else .03125))
    return peak


def layout(q,old=None,values=None,*,h=2.,n=6,cut=6.25):
    """Allocate a spatial buffer beyond both the numerical and physical fronts."""
    if old:
        n,h,cut=(old[k] for k in ('n','h','cut'))
    if n<4 or h<=0 or cut<=2*h+np.pi/2:
        raise ValueError('insufficient separation of Cartesian and material stencils')
    i,j=edge(q)
    _,X,Y,Z,_=cartesian.forward(q.x[i],q.y[j],0.,q.D)
    radius=np.hypot(np.hypot(X,Y)-q.D,Z)
    if radius.min()<cut+h:
        raise ValueError('collar too small for two-way overlap')
    # The ring encloses the entire material in a tube of radius pi/2.
    # The additional layers retain numerical precursors and measure leakage.
    front=max(float(radius.max()),q.info['exterior_until']+np.pi/2)+3*h
    if q.info.get('adm_transfer'):
        front=max(front,q.info['exterior_until']+np.pi/2+4*h)
    if old:front=max(front,old['front'])
    width=n*h
    reach=front+3*h
    b=math.ceil((q.D+reach)/width)
    z=math.ceil(reach/width)
    blocks=[]
    near=set()
    for i,j in itertools.product(range(-b,b),repeat=2):
        lo=np.hypot(max(abs(i+.5)-.5,0),max(abs(j+.5)-.5,0))*width
        hi=np.hypot(abs(i+.5)+.5,abs(j+.5)+.5)*width
        d=max(0.,lo-q.D,q.D-hi)
        if d>=reach:continue
        kmax=min(z,math.ceil(math.sqrt(reach**2-d**2)/width))
        for k in range(-kmax,kmax):
            for sheet in (0,1):
                blocks.append([sheet,i,j,k])
                if math.hypot(d,(abs(k+.5)-.5)*width)<cut+h:
                    near.add((sheet,i,j,k))
    fine=[]
    if old:
        if values is None or values.shape!=(20,size(old)):raise ValueError('missing exterior state')
        threshold=q.info['policy']['detail']
        peak=indicator(values[:,:len(old['base'])*n**3].reshape(20,-1,n,n,n))
        fine_keys=set(map(tuple,old['fine']))
        fine_peak=indicator(values[:,len(old['base'])*n**3:].reshape(20,-1,2*n,2*n,2*n)) if fine_keys else []
        resolved=dict(zip(map(tuple,old['fine']),fine_peak))
        for k,e in zip(old['base'],peak):
            key=tuple(k)
            if e>threshold or (key in fine_keys and
                (e>.25*threshold or resolved[key]>.0625*threshold)):
                fine.append(k)
    # Resolve the donor fringe immediately, even before the first estimator.
    # Keep a complete coarse buffer beyond the last permitted child.
    selected=near|set(map(tuple,fine))
    supported=set(map(tuple,blocks))
    def interior(k):
        s,x,y,z=k
        return all((s,x+i,y+j,z+l) in supported for i,j,l in itertools.product((-1,0,1),repeat=3))
    fine=[k for k in blocks if tuple(k) in selected and interior(k)]
    return dict(n=n,h=h,cut=cut,front=front,base=blocks,fine=fine)


def polynomial(u):
    """One dimensional cubic Lagrange basis at the four consecutive nodes 0..3."""
    return np.stack((-(u-1)*(u-2)*(u-3)/6,u*(u-2)*(u-3)/2,
                     -u*(u-1)*(u-3)/2,u*(u-1)*(u-2)/6),axis=-1)


class Level:
    def __init__(self,spec,D,fine=False):
        self.spec=spec
        self.D=D
        self.fine=fine
        self.keys=np.array(spec['fine' if fine else 'base'],np.int32).reshape(-1,4)
        self.n=spec['n']*(2 if fine else 1)
        self.h=spec['h']/(2 if fine else 1)
        self.w=self.n+2*P
        self.N=len(self.keys)*self.w**3
        self.volume=len(self.keys)*self.n**3
        if self.N*20>=2**31:raise MemoryError('exterior grid exceeds GPU index range')
        low=self.keys.min(0)-2
        self.low=low
        self.ids=np.full(self.keys.max(0)-low+3,-1,np.int32)
        self.ids[tuple((self.keys-low).T)]=np.arange(len(self.keys))
        q=np.arange(self.w**3,dtype=np.int32)
        x=np.array(np.unravel_index(q,(self.w,)*3)).T-P
        mask=((x>=0)&(x<self.n)).all(axis=1)
        self.interior=(np.arange(len(self.keys),dtype=np.int32)[:,None]*self.w**3+q[mask]).ravel()
        self.ghost=(np.arange(len(self.keys),dtype=np.int32)[:,None]*self.w**3+q[~mask]).ravel()
        self.local=x
        self.covered=np.zeros(len(self.keys),bool)
        if not fine and spec['fine']:
            self.covered[self.index(np.asarray(spec['fine'],np.int32))]=True

    def index(self,keys):
        k=keys-self.low
        inside=((k>=0)&(k<self.ids.shape)).all(axis=1)
        out=np.full(len(k),-1,np.int32)
        out[inside]=self.ids[tuple(k[inside].T)]
        return out

    def positions(self,idx):
        key=self.keys[idx//self.w**3]
        xyz=(key[:,1:]*self.n+self.local[idx%self.w**3]+.5)*self.h
        # Crossing the cut swaps sheets, without rotating Cartesian components.
        flip=((xyz[:,2]<0)!=(key[:,3]<0))&(xyz[:,0]**2+xyz[:,1]**2<self.D**2)
        return key[:,0]^flip.astype(np.int32),xyz

    def lookup(self,sheet,xyz):
        key=np.floor(xyz/(self.n*self.h)).astype(np.int32)
        return self.index(np.column_stack((sheet,key)))

    def halo(self):
        s,r=self.positions(self.ghost)
        b=self.lookup(s,r)
        ok=b>=0
        ix=(np.floor(r[ok]/self.h).astype(np.int32)%self.n)+P
        other=((b[ok]*self.w+ix[:,0])*self.w+ix[:,1])*self.w+ix[:,2]
        return self.ghost[ok],other,self.ghost[~ok],s[~ok],r[~ok]

    def stencil(self,sheet,xyz,inside=False):
        donor=self.lookup(sheet,xyz)
        if (donor<0).any():raise ValueError('Cartesian donor outside allocated coverage')
        u=xyz/self.h-self.keys[donor,1:]*self.n-.5
        a=np.floor(u).astype(np.int32)-1
        if inside:
            # Restriction uses only current fine interiors, before halo exchange.
            a=np.maximum(0,np.minimum(self.n-4,a))
        w=polynomial(u-a)
        a+=P
        idx=((donor*self.w+a[:,0])*self.w+a[:,1])*self.w+a[:,2]
        return idx,w

    def regions(self):
        sheet,r=self.positions(self.interior)
        dist=np.hypot(np.hypot(r[:,0],r[:,1])-self.D,r[:,2])
        cut=self.spec['cut']
        active=~self.covered[self.interior//self.w**3]
        evolve=(dist>=cut)&active
        # Covered coarse values can supply prolongation as well. Use the
        # widest base stencil on both grids, including restored old layouts.
        donor=(dist<cut)&(dist>=cut-2*self.spec['h'])
        return sheet,r,dist,evolve,donor


def from_collar(q,sheet,r):
    x,y,z,J=cartesian.inverse(sheet,*r.T,q.D)
    keep=(abs(x)<=q.x[-1])&(abs(y)<=q.y[-1])
    indexes=[]
    weights=[]
    for a,v in ((q.x,x[keep]),(q.y,y[keep])):
        j=np.clip(np.searchsorted(a,v)-2,0,len(a)-4)
        nodes=a[j[:,None]+np.arange(4)]
        coeff=np.ones_like(nodes)
        for k in range(4):
            for l in range(4):
                if k!=l:coeff[:,k]*=(v-nodes[:,l])/(nodes[:,k]-nodes[:,l])
        indexes.append(j)
        weights.append(coeff)
    u=(z[keep]/q.dz)%q.c.nz
    j=np.floor(u).astype(int)-1
    weights.append(polynomial(u-j))
    start=((indexes[0]*q.ny+indexes[1])*q.c.nz+j%q.c.nz).astype(np.int32)
    return keep,start,np.stack(weights,axis=1),J[keep]
