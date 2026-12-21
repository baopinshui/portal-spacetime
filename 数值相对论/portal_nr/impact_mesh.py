"""Three-dimensional Lagrangian volume and common Eulerian field transfer.

One chart around the +Y crossing. Reflection in Y gives the other crossing
for the specified untwisted equal pair, until the causal domains meet.
Distances and T=ct are in metres; t=T-T_contact. Sign labels the elastic
phase; side=-1,+1 labels the approaching material branches, in that order.
"""
from dataclasses import dataclass,replace
from functools import cached_property
import math
import numpy as np
from numba import njit,prange
if __package__:
    from . import impact_geometry as geom, impact_material as mat, impact_contact as contact
    from .common_space import Pair
else:
    import impact_geometry as geom, impact_material as mat, impact_contact as contact
    from common_space import Pair


def _extension(n,rise,limit):
    """Cumulative width in seed units, linear within each cell.

    Cell k starts at 1 + k*rise for integer k >= 1, saturating at
    limit. Include the fractional last cell for the label quadrature.
    """
    i=np.floor(n)
    j=np.minimum(i,np.floor((limit-1.)/rise))
    return j*(1.+.5*rise*(j+1.))+(i-j)*limit+(n-i)*np.minimum(1.+(i+1.)*rise,limit)


def _inverse_extension(x,rise,limit):
    """Inverse of the actual piecewise linear map, including its uniform end."""
    j=np.floor((limit-1.)/rise)
    stop=j*(1.+.5*rise*(j+1.))
    b=1.+.5*rise
    i=np.floor(2.*x/(b+np.sqrt(b*b+2.*rise*x)))
    return np.where(x>=stop,j+(x-stop)/limit,i+(x-i*(1.+.5*rise*(i+1.)))/(1.+rise*(i+1.)))


@dataclass(frozen=True)
class Mesh:
    pitch:float=.006      # transverse label spacing
    layers:int=8
    depth:float=.0015     # reference spacing per normal layer
    positive:int=7
    negative:int=3
    dx:float=.004         # common metric spacing
    grading:float=0.     # increase in layer thickness per layer, in first-layer units
    tangent:float=0.     # y spacing in the central throat chart only
    integrate_weight:bool=False
    normal_scheme:str='endpoint'
    stagger:float=.25
    wall:int=0            # negative q rows on the inner cylindrical wall
    angle:float=math.pi/6   # stationary trace direction, radians
    inclination:float|None=None     # inward grid-line angle, follows trace when unset
    radial_scale:float=1.
    radial_power:float=1.
    wall_spacing:float|None=None
    surface_quadrature:bool=False
    normal_inertia:bool=False
    normal_widths:tuple|None=None
    wave_halo:bool=False
    corner_scheme:str='mixed'
    thermal_buffer:float=0.  # extra label length beyond the moving wave front
    tail_growth:float=0.    # optional additive increase per additional layer
    tail_max_factor:float=3.
    tail_seed:float|None=None   # fixed width scale, independent of later rezoning
    normal_prefix:int=0     # preserve even the original extension arithmetic
    wall_prefix:int=0       # number of unchanged initial wall intervals
    meridian_floor:float|None=None  # minimum section derivative in the deep extension
    meridian_start:float|None=None  # frozen length, survives a normal rezone
    def radius(self,i):
        if self.radial_power==self.radial_scale==1.:return i*self.pitch
        return (self.pitch*self.radial_scale)*np.power(i,self.radial_power)
    def radial_index(self,d):
        return (d/(self.pitch*self.radial_scale))**(1./self.radial_power)
    @property
    def wall_pitch(self):
        return 2.*self.depth if self.wall_spacing is None else self.wall_spacing
    def wall_reach(self,n):
        if not self.tail_growth:return n*self.wall_pitch
        x=np.asarray(n)
        d=_extension(np.maximum(0.,x-self.wall_prefix),self.tail_growth,self.tail_max_factor)
        return self.wall_pitch*(np.minimum(x,self.wall_prefix)+d)
    def wall_index(self,d):
        x=np.asarray(d)/self.wall_pitch
        if not self.tail_growth:return x
        y=_inverse_extension(np.maximum(0.,x-self.wall_prefix),self.tail_growth,self.tail_max_factor)
        return np.minimum(x,self.wall_prefix)+y
    @property
    def wall_widths(self):
        i=np.arange(1,self.wall+1)
        return self.wall_pitch*np.minimum(1.+self.tail_growth*np.maximum(i-self.wall_prefix,0),
                                          self.tail_max_factor)
    def slope(self,pair):
        return math.tan(self.angle if self.inclination is None else self.inclination)/pair.gamma
    def meridian_offset(self,pair,i,u,wall):
        """Shorten x+y at an unsigned row index i, without moving either axis.

        x is the face radius or wall depth and y is slope*u or u. Subtract
        (1-floor)*(X+Y-||(X,Y)||_8) on the excess distances X,Y alone.
        The C² ramp z³/(z+l)² has derivative between zero and one, as do
        both partial derivatives of the norm on this quadrant. Thus the
        resulting section has both slopes in [floor,1], lies between
        max(x,y) and x+y, and keeps the corner and first stencil fixed.
        No extent of the growing box enters the map.
        """
        if self.meridian_floor is None:return 0.
        def ramp(z):
            z=np.maximum(z,0.)
            t=z/(z+self.tail_seed)
            return z*t*t
        X=ramp(np.where(wall,self.wall_reach(i)-self.wall_reach(self.wall_prefix),
                        self.radius(i)-self.radius(1)))
        Y=ramp((u-self.meridian_start)*np.where(wall,1.,self.slope(pair)))
        x4,y4=X*X*X*X,Y*Y*Y*Y
        norm=np.sqrt(np.sqrt(np.sqrt(x4*x4+y4*y4)))
        return np.where((X>0.)&(Y>0.),(1.-self.meridian_floor)*(X+Y-norm),0.)
    def __post_init__(self):
        if (not 0.<=self.tail_growth<=1. or not 1.<=self.tail_max_factor<math.inf
                or type(self.wall_prefix) is not int or not 0<=self.wall_prefix<=self.wall
                or type(self.normal_prefix) is not int or not 0<=self.normal_prefix<=self.layers
                or (not self.tail_growth and (self.normal_prefix or self.wall_prefix or self.tail_seed is not None))
                or (self.tail_growth and (not self.normal_prefix or self.tail_seed is None or
                    not 0.<self.tail_seed<math.inf or bool(self.wall)!=bool(self.wall_prefix)
                    or not math.isfinite((self.tail_max_factor-1.)/self.tail_growth)))):
            raise ValueError('invalid nested extension parameters')
        if self.corner_scheme not in ('mixed','cap') or (self.corner_scheme!='mixed' and not self.wall):
            raise ValueError('invalid wall corner derivative')
        if (not 0.<=self.thermal_buffer<math.inf or
                (self.thermal_buffer and not self.normal_inertia)):
            raise ValueError('thermal padding needs a finite width and a dynamic trace')
        if not isinstance(self.wave_halo,bool) or (self.wave_halo and not (self.normal_inertia and self.wall)):
            raise ValueError('extra wave layers need a dynamic wall')
        if not isinstance(self.surface_quadrature,bool):raise ValueError('invalid surface quadrature')
        if not isinstance(self.normal_inertia,bool) or (self.normal_inertia and not self.surface_quadrature):
            raise ValueError('normal inertia requires surface quadrature')
        if self.normal_widths is not None:
            w=self.normal_widths
            if (not isinstance(w,(tuple,list)) or not 1<=len(w)<=(self.normal_prefix or self.layers)
                    or any(isinstance(x,bool) or not (math.isfinite(x) and x>0.) for x in w)
                    or w[0]!=self.depth):
                raise ValueError('invalid normal layer widths')
            object.__setattr__(self,'normal_widths',tuple(map(float,w)))
            if not np.all(np.diff(self._cuts())>0.):raise ValueError('unresolvable normal widths')
        if self.wall_spacing is not None and not (self.wall and math.isfinite(self.wall_spacing) and self.wall_spacing>0.):
            raise ValueError('wall pitch requires a fitted wall')
        if not (0.<self.radial_scale and math.isfinite(self.radial_scale) and
                .5<=self.radial_power<=1.8 and (self.wall or self.radial_power==self.radial_scale==1.)):
            raise ValueError('radial change of coordinates needs a folded grid')
        if not isinstance(self.wall,int) or (self.wall and (self.wall<2 or not self.tangent)):
            raise ValueError('wall rows require the central chart')
        if self.meridian_floor is not None:
            if not (self.wall and self.tail_growth and 0.<self.meridian_floor<1.):
                raise ValueError('bounded meridian requires a graded wall and a slope in (0,1)')
            if self.meridian_start is None:
                object.__setattr__(self,'meridian_start',float(self.reach(self.normal_prefix)))
            if not 0.<self.meridian_start<math.inf:
                raise ValueError('invalid frozen meridian length')
        elif self.meridian_start is not None:
            raise ValueError('meridian length without an active bounded meridian')
        if self.inclination is not None and not 0.<self.inclination<math.pi/2:raise ValueError('invalid inward angle')
        if not 0.<self.angle<math.pi/2:raise ValueError('invalid contact direction')
        if not 0.<=self.stagger<=.5:raise ValueError('invalid fractional stagger')
        if self.normal_scheme not in ('endpoint','midpoint','sbp','sbp4','biased'):
            raise ValueError('unknown normal quadrature')
        if not (self.pitch>0 and self.dx>0 and self.depth>0 and 0<=self.grading<=1 and
                math.isfinite(self.tangent) and self.tangent>=0 and
                self.positive>=3 and self.negative>=2 and self.layers>=4):
            raise ValueError('invalid mesh')
    @property
    def shape(self):
        columns=2*self.negative+1 if self.tangent else self.positive+self.negative+1
        return (2,2,self.positive+self.wall+1,columns,self.layers)
    @property
    def surface(self):
        return self.shape[:-1]
    def _cuts(self):
        # Match the original analytic prefix bit for bit. Only tabulate
        # the modified part. Extra layers repeat the last requested width.
        w=np.asarray(self.normal_widths)
        i=np.arange(len(w)+1)
        edges=i*self.depth*(1.+.5*self.grading*(i-1.))
        changed=np.nonzero(w!=self.depth*(1.+self.grading*i[:-1]))[0]
        if changed.size:
            j=changed[0]
            edges[j+1:]=edges[j]+np.cumsum(w[j:])
        return edges
    def _base_reach(self,n):
        if self.normal_widths is not None:
            x=self._cuts()
            d=np.interp(n,np.arange(len(x)),x)
            return d+np.maximum(0.,np.asarray(n)-(len(x)-1))*self.normal_widths[-1]
        return n*self.depth*(1.+.5*self.grading*(n-1.))
    def reach(self,n):
        if not self.tail_growth:return self._base_reach(n)
        base=self._base_reach(np.minimum(n,self.normal_prefix))
        extra=np.maximum(0.,np.asarray(n)-self.normal_prefix)
        return base+self._last_width()*_extension(extra,*self._normal_tail())
    def _base_index(self,d):
        if self.normal_widths is not None:
            x=self._cuts()
            return np.interp(d,x,np.arange(len(x)))+np.maximum(0.,np.asarray(d)-x[-1])/self.normal_widths[-1]
        # Positive root, rationalized to include a uniform grid exactly.
        b=1.-.5*self.grading
        q=d/self.depth
        return 2.*q/(b+np.sqrt(b*b+2.*self.grading*q))
    def index(self,d):
        if not self.tail_growth:return self._base_index(d)
        start=self._base_reach(self.normal_prefix)
        extra=np.maximum(0.,np.asarray(d)-start)/self._last_width()
        beyond=self.normal_prefix+_inverse_extension(extra,*self._normal_tail())
        return np.where(d<start,self._base_index(d),beyond)
    @property
    def widths(self):
        n=self.normal_prefix or self.layers
        if self.normal_widths is not None:
            initial=np.pad(np.asarray(self.normal_widths),(0,n-len(self.normal_widths)),mode='edge')
        else:initial=self.depth*(1.+self.grading*np.arange(n))
        if not self.tail_growth:return initial
        rise,limit=self._normal_tail()
        k=np.arange(1,self.layers-n+1)
        return np.r_[initial,initial[-1]*np.minimum(1.+k*rise,limit)]

    def _last_width(self):
        if self.normal_widths is not None:return self.normal_widths[-1]
        return self.depth*(1.+self.grading*(self.normal_prefix-1))

    def _normal_tail(self):
        ratio=self.tail_seed/self._last_width()
        return self.tail_growth*ratio,max(1.,self.tail_max_factor*ratio)


def grade_tail(mesh,growth=.10,max_factor=3.):
    """Freeze the supplied normal and wall labels, then grade future layers.

    Apply once before planning the first window. Subsequent integer
    expansions retain the same profile, including on restart.
    """
    if mesh.tail_growth:
        if mesh.tail_growth==growth and mesh.tail_max_factor==max_factor:return mesh
        raise ValueError('cannot reinterpret an existing material grid')
    if (isinstance(growth,bool) or isinstance(max_factor,bool)
            or not 0.<=growth<=1. or not 1.<=max_factor<math.inf):
        raise ValueError('invalid tail grading')
    if not growth or max_factor==1.:return mesh
    widths=mesh.widths
    return replace(mesh,normal_prefix=mesh.layers,tail_seed=float(widths[-1]),
                   wall_prefix=mesh.wall,wall_spacing=mesh.wall_pitch if mesh.wall else None,
                   tail_growth=float(growth),tail_max_factor=float(max_factor))


def normal_grid(mesh):
    """Normal quadrature and dimensionless derivative. Trace coefficient -1.

    On a uniform grid, the first row is exact on constants and linears
    with the massless trace at zero. The SBP interior is central plus
    a positive biharmonic bias; the variational force always uses the
    exact transpose, including the cut at the far end.
    """
    n=mesh.layers
    b=dict(endpoint=.5,midpoint=0.,sbp=0.,sbp4=0.,biased=.25)[mesh.normal_scheme]
    D=np.zeros((n,n))
    i=np.arange(n-1)
    D[i,i],D[i,i+1]=2.*b,.5-b
    D[0,0]=.5+b
    D[i[1:],i[1:]-1]=-.5-b
    D[-1,-2:]=[-1.,1.]
    if mesh.normal_scheme in ('sbp','sbp4'):
        L=np.diff(np.eye(n),n=2,axis=0)
        if mesh.normal_scheme=='sbp4':
            # Every second difference is shared by two rows, with equal
            # and opposite weights. This preserves affine reproduction
            # and the column sums, including the trace. In the interior
            # Im D = sin(k) (4-cos(k))/3. The real part supplies stiffness
            # through D.T @ D, not a velocity-dependent damping force.
            D[:-2]-=L/12.
            D[2:]+=L/12.
            D+=(L.T@L)/6.
        else:D+=.0625*(L.T@L)
    return mesh.reach(np.arange(n)+1.)-(.5-b)*mesh.widths,D

def positions(pair,side,p,r,d):
    """Material graph in the lab at t=0, and its label-coordinate Jacobian.

    p,r are excess radii w.r.t. this side and the other one, respectively.
    d measures inward axial distance along the incident rest chart.
    """
    R,b,a,G=pair.R,pair.b,pair.a,pair.gamma
    p,r,d,side=np.broadcast_arrays(p,r,d,side)
    if b==2.*R:
        # Tangent circles have a singular two-radius Jacobian at y=0.
        # Here r is signed Cartesian y. Rationalize R-sqrt((R+p)^2-y^2).
        L=np.sqrt((R+p-r)*(R+p+r))
        X=side*(r*r-p*(2.*R+p))/(R+L)
        height=np.sqrt((a-p)*(a+p))
        Z=side*(p*p/(a+height)+d)/G
        J=np.zeros(X.shape+(3,3))
        J[...,0,0]=-side*(R+p)/L
        J[...,0,1]=side*r/L
        J[...,1,1]=1.
        J[...,2,0]=side*p/(G*height)
        J[...,2,2]=side/G
        if not np.all(np.isfinite(J)):raise ValueError('invalid throat chart')
        return np.stack((X,r,Z),axis=-1),J
    X=-side*(p-r)*(2.*R+p+r)/(2.*b)
    L=X-side*b*.5
    Y=np.sqrt((R+p-L)*(R+p+L))
    height=np.sqrt((a-p)*(a+p))
    Z=side*(p**2/(a+height)+d)/G
    J=np.zeros(X.shape+(3,3))
    J[...,0,0]=-side*(R+p)/b
    J[...,0,1]=side*(R+r)/b
    J[...,1,0]=(R+p-L*J[...,0,0])/Y
    J[...,1,1]=-L*J[...,0,1]/Y
    J[...,2,0]=side*p/(G*height)
    J[...,2,2]=side/G
    if not np.all(np.isfinite(J)):raise ValueError('invalid chart')
    return np.stack((X,Y,Z),axis=-1),J

def axis_D(n,dx):
    # Paired forward/backward bias avoids the centered odd-even nullspace.
    A=np.zeros((n,n))
    k=np.arange(1,n-1)
    A[k,k-1],A[k,k],A[k,k+1]=-.75,.5,.25
    A[0,:2]=A[-1,-2:]=[-1.,1.]
    return A/dx

def along(A,x,axis):
    y=np.moveaxis(x,axis,-1)
    return np.moveaxis(y@A.T,-1,axis)

def constitutive_weight(C,Z):
    q=(np.pi/2)*Z
    R=np.hypot(C,q)
    f=R+8*C*q/R
    return f/(1.+f-C)

def meridian(mesh,pair,q,u):
    """Oriented section of a rim, q>0 on the cap, q<0 on the side.

    u follows the inward direction from either half. The two images meet
    at p = slope*u, d = u. Their interiors are disjoint and the inverse
    is u=min(d,p/slope). Return p,d and |d(p,d)/d(q,u)|. The corner
    has half of each quadrature cell, not twice the corner mass.
    """
    p,d,J=_straight_meridian(mesh,pair,q,u)
    if mesh.meridian_floor is None or np.max(u)<=mesh.meridian_start:return p,d,J
    # Use the same piecewise linear map in the quadrature and at the
    # vertices. For a node the radial measure is one half of each
    # adjacent physical interval (one half of one interval at a cut).
    H=mesh.pitch
    wall=q<0.
    x=np.abs(q)/H
    node=np.rint(x)
    exact=np.abs(node-x)<=4.*np.spacing(x)
    i=np.where(exact,node,np.floor(x))
    a=mesh.meridian_offset(pair,i,u,wall)
    right=mesh.meridian_offset(pair,i+1.,u,wall)-a
    delta=a+np.where(exact,0.,x-i)*right
    width=right
    if np.any(exact):
        left=a-mesh.meridian_offset(pair,np.maximum(i-1.,0.),u,wall)
        cut=(i==np.where(wall,mesh.wall,mesh.positive))
        width=np.where(exact,np.where(cut,left,.5*(left+right)),right)
    J=J-width*np.where(wall,mesh.slope(pair),1.)/H
    if np.any(J<=0.):raise ArithmeticError('nonpositive folded quadrature')
    return p-np.where(wall,0.,delta),d-np.where(wall,delta,0.),J


def _straight_meridian(mesh,pair,q,u):
    if not mesh.wall:return q,u,1.
    alpha=mesh.slope(pair)
    b=mesh.wall_pitch/mesh.pitch
    d=np.maximum(-q,0.)*b
    wall=alpha*b
    if mesh.tail_growth:
        # q is a uniform computational coordinate. Use a linear segment
        # in physical depth between consecutive wall nodes. Its two half
        # intervals carry the volume at a vertex. At the outermost cut
        # Volume.box already takes one half, leaving the inner width here.
        x=np.maximum(-q,0.)/mesh.pitch
        node=np.rint(x)
        exact=np.abs(node-x)<=4.*np.spacing(x)
        i=np.where(exact,node,np.floor(x))
        t=np.where(exact,i,x)
        d=np.where(t<=mesh.wall_prefix,d,mesh.wall_reach(t))
        left=np.minimum(1.+mesh.tail_growth*np.maximum(i-mesh.wall_prefix,0.),mesh.tail_max_factor)
        right=np.minimum(1.+mesh.tail_growth*np.maximum(i+1.-mesh.wall_prefix,0.),mesh.tail_max_factor)
        wall=wall*np.where(exact,np.where(i==mesh.wall,left,.5*(left+right)),right)
    # Integrate the actual piecewise-linear radial map, including the
    # left and right half measures at a vertex. Positive radial rows
    # allocate more cells to the part of the cap with increasing inertia.
    if mesh.radial_power==mesh.radial_scale==1.:
        scale=np.where(q>0.,1.,np.where(q<0.,wall,.5*(1.+alpha*b)))
        return np.maximum(q,0.)+alpha*u,d+u,scale
    x=np.maximum(q,0.)/mesh.pitch
    node=np.rint(x)
    exact=(np.abs(node-x)<=4.*np.spacing(x))
    i=np.where(exact,node,np.floor(x))
    p=mesh.radius(i)
    ds=mesh.radius(i+1.)-p
    r=np.where(exact,p,p+(x-i)*ds)
    left=np.where(i==0.,alpha*b*mesh.pitch,p-mesh.radius(np.maximum(i-1.,0.)))
    jac=np.where(exact,.5*(ds+left),ds)/mesh.pitch
    if mesh.tail_growth:jac=np.where(exact&(i==mesh.positive),left/mesh.pitch,jac)
    return r+alpha*u,d+u,np.where(q<0.,wall,jac)

_LABEL_BLOCK=8192


def radial_weight(pair,mesh,who,p,r,depth):
    """Lump the common mass coefficient using linear radial basis functions.

    w has a narrow boundary layer near the corner where both arguments
    vanish. A vertex sample of w underintegrates the outermost column.
    Transform the radial integral to the label measure with |det(E J)|.
    Coefficients of the two signs stay distinct and are not averaged
    together. The signed reference stress is independent of common w.
    """
    # Every transverse column contains the complete meridian. A tile
    # boundary never bisects a quadrature hat and never changes the
    # accumulation order of an existing label.
    _,_,M,N,K=mesh.shape
    total=np.empty((2,M,N,K))
    p=np.broadcast_to(p,(M,N,K))
    r=np.broadcast_to(r,total.shape)
    depth=np.broadcast_to(depth,p.shape)
    nodes,weights=np.polynomial.legendre.leggauss(8)
    rule=tuple(zip(.5*(nodes+1.),.5*weights))
    block=max(1,_LABEL_BLOCK//(M*K))
    for j in range(0,N,block):
        band=slice(j,j+block)
        total[:,:,band]=_radial_tile(pair,mesh,who,p[:,band],r[:,:,band],depth[:,band],rule)
    return total


def _radial_tile(pair,mesh,who,p,r,depth,rule):
    H=mesh.pitch
    first=0
    if mesh.tail_growth and mesh.wall:
        # The first wall row has its other half-hat on the outward side.
        # Include that interval in w while retaining the half volume at
        # the computational cut. A later expansion then preserves p0.
        u=mesh.reach(mesh.layers)
        slope=mesh.slope(pair)
        outer=u+mesh.wall_reach(mesh.wall+1)-mesh.meridian_offset(pair,mesh.wall+1,u,True)
        if math.hypot(outer,slope*u)<pair.a:
            p=np.concatenate((np.full_like(p[:1],-(mesh.wall+1)*H),p))
            r=np.concatenate((r[:,:1],r),axis=1)
            depth=np.concatenate((depth[:1],depth))
            first=1
    total=np.zeros((2,)+p.shape)
    measure=np.zeros_like(total)
    # Integrate a complete hat even at a computational cut. This keeps
    # the resting canonical momentum of old labels fixed on enlargement.
    last=len(p)
    if mesh.tail_growth and mesh.wall:
        outer=mesh.radius(mesh.positive+1)+slope*u-mesh.meridian_offset(pair,mesh.positive+1,u,False)
        stop=last if math.hypot(outer,u)<pair.a else last-1
    elif last*H<pair.a and mesh.reach(mesh.layers)**2+(last*H)**2<pair.a**2:
        stop=last
    else:
        stop=last-1
    r=np.broadcast_to(r,total.shape)[:,:stop]
    for q,w in rule:
        y,d,scale=meridian(mesh,pair,p[:stop,:1,:1]+q*H,depth[:stop])
        x,J=positions(pair,who,y,r,d)
        for j,side in enumerate((-1,1)):
            labels,E,inside=geom.frame(pair,0.,x[j],side)
            if not inside.all():raise ValueError('radial quadrature outside the material')
            weight=constitutive_weight(np.cos(labels[...,0]/pair.h),np.cos(labels[...,1]))
            jac=w*abs(np.linalg.det(E[...,1:]@J[j]))*scale
            for i,hat,n in ((slice(None,stop),1.-q,stop),(slice(1,None),q,last-1)):
                total[j,i]+=hat*jac[:n]*weight[:n]
                measure[j,i]+=hat*jac[:n]
    return total[:,first:]/measure[:,first:]

@njit
def _weights(u):
    # Quadratic cardinal B-spline, with continuous first derivative.
    return (.5*(.5-u)**2,.75-u*u,.5*(.5+u)**2),(u-.5,-2.*u,u+.5)

@njit(cache=not __package__)
def _spline_nodes(points,h,origin,nx,ny,nz,gathering):
    nodes=np.empty((len(points),3),np.int64)
    frac=np.empty((len(points),3))
    for i in range(len(points)):
        for j in range(3):
            x=(points[i,j]-origin[j])/h
            k=int(math.floor(x+.5))
            if k<1 or k>=(nx,ny,nz)[j]-1:
                if gathering:raise ArithmeticError('material point outside the common metric')
                raise ArithmeticError('exterior donor unavailable')
            nodes[i,j]=k
            frac[i,j]=x-k
    return nodes,frac


@njit(cache=not __package__,parallel=True)
def _interpolate(u,nodes,frac,h,value_only):
    out=np.zeros((len(nodes),4,4))
    du=np.zeros((0 if value_only else len(nodes),3,4,4))
    for i in prange(len(nodes)):
        I,J,K=nodes[i]
        a,A=_weights(frac[i,0])
        b,B=_weights(frac[i,1])
        c,C=_weights(frac[i,2])
        for x in range(3):
            for y in range(3):
                for z in range(3):
                    w=a[x]*b[y]*c[z]
                    if not value_only:
                        fx=A[x]*b[y]*c[z]/h
                        fy=a[x]*B[y]*c[z]/h
                        fz=a[x]*b[y]*C[z]/h
                    for j in range(4):
                        for k in range(4):
                            v=u[I+x-1,J+y-1,K+z-1,j,k]
                            out[i,j,k]+=v*w
                            if not value_only:
                                du[i,0,j,k]+=v*fx
                                du[i,1,j,k]+=v*fy
                                du[i,2,j,k]+=v*fz
    return out,du


@njit(cache=not __package__)
def gather(u,points,h,origin,value_only=False):
    nodes,frac=_spline_nodes(points,h,origin,u.shape[0],u.shape[1],u.shape[2],True)
    return _interpolate(u,nodes,frac,h,value_only)


def gather_pair(u,v,points,h,origin,value_only=False):
    """The metric and its complete rate use identical spline coordinates."""
    nodes,frac=_spline_nodes(points,h,origin,*u.shape[:3],True)
    return _interpolate(u,nodes,frac,h,value_only),_interpolate(v,nodes,frac,h,value_only)


@njit(cache=not __package__)
def _slabs(nodes,nz):
    # Each contiguous output tile owns at least two z planes. A three-
    # point shape then touches at most two tiles. Append sources in
    # label order, preserving every floating-point reduction exactly.
    n=min(16,nz//2)
    offsets=np.zeros(n+1,np.int64)
    for i in range(len(nodes)):
        z=nodes[i,2]
        for slab in range((z-1)*n//nz,(z+1)*n//nz+1):
            offsets[slab+1]+=1
    for k in range(n):offsets[k+1]+=offsets[k]
    cursor=offsets[:-1].copy()
    indices=np.empty(offsets[-1],np.int64)
    for i in range(len(nodes)):
        z=nodes[i,2]
        for slab in range((z-1)*n//nz,(z+1)*n//nz+1):
            indices[cursor[slab]]=i
            cursor[slab]+=1
    return indices,offsets


@njit(cache=not __package__,parallel=True)
def _deposit(dst,nodes,frac,stress,halo):
    nz=dst.shape[2]+halo.shape[2]
    indices,offsets=_slabs(nodes,nz)
    count=len(offsets)-1
    for q in prange(count):
        block=np.int64(q)
        lower=(block*nz+count-1)//count
        upper=((block+1)*nz+count-1)//count
        for p in range(offsets[block],offsets[block+1]):
            i=indices[p]
            I,J,K=nodes[i]
            a,_=_weights(frac[i,0])
            b,_=_weights(frac[i,1])
            c,_=_weights(frac[i,2])
            for z in range(max(0,lower+1-K),min(3,upper+1-K)):
                k=K+z-1
                target=dst
                if halo.shape[2]:
                    # Preserve the two periodic padding planes on each
                    # side separately until all nodal sums are complete.
                    if k<2 or k>=nz-2:
                        target=halo
                        if k>=nz-2:k-=nz-4
                    else:k-=2
                for x in range(3):
                    for y in range(3):
                        w=a[x]*b[y]*c[z]
                        for r in range(4):
                            for s in range(4):
                                target[I+x-1,J+y-1,k,r,s]+=stress[i,r,s]*w


@njit(cache=not __package__)
def scatter(dst,points,h,origin,stress):
    nodes,frac=_spline_nodes(points,h,origin,dst.shape[0],dst.shape[1],dst.shape[2],False)
    _deposit(dst,nodes,frac,stress,dst[:,:,:0])


def periodic_deposit(shape,points,h,origin,stress):
    nx,ny,nz=shape
    nodes,frac=_spline_nodes(points,h,origin,nx,ny,nz+4,False)
    dst=np.zeros((nx,ny,nz,4,4))
    halo=np.zeros((nx,ny,4,4,4))
    _deposit(dst,nodes,frac,stress,halo)
    for slot,k in enumerate((-2,-1,nz,nz+1)):
        dst[:,:,k%nz]+=halo[:,:,slot]
    return dst

class Volume:
    def __init__(self,pair=Pair(),mesh=Mesh()):
        self.pair,self.mesh=pair,mesh
        self.gather=gather
        H,k=mesh.pitch,mesh.depth
        if bool(mesh.tangent)!=(pair.b==2.*pair.R):
            raise ValueError('throat requires a separate tangential spacing')
        Hr=mesh.tangent or H
        _,_,M,N,K=mesh.shape
        self.top=contact.topology(M,N)
        self.Dp,self.Dr=axis_D(M,H),axis_D(N,Hr)
        if mesh.corner_scheme=='cap':
            # The two meridian chart tangents differ at their common
            # boundary. Use the cap tangent at its endpoint. Wall cells
            # still share this endpoint and load it by the same Dp.T.
            k0=mesh.wall
            self.Dp[k0]=0.
            self.Dp[k0,k0:k0+2]=np.array([-1.,1.])/H
        who=np.array([-1.,1.])[:,None,None,None]
        i,j,l=np.indices((M,N,K),sparse=True)
        # A fractional shift along the other radius keeps conjugate
        # triangle edges interlaced. Otherwise coincident diagonals change
        # their crossing normal discontinuously under infinitesimal slip.
        p,r=(i-mesh.wall)*H,(j-mesh.negative+mesh.stagger)*H
        if mesh.tangent:
            # Resolve the central contact on both sides of y=0.
            r=(j-mesh.negative+.5*mesh.stagger*who)*Hr
        pf,df,_=meridian(mesh,pair,p[...,0],0.)
        self.xface=positions(pair,who[...,0],pf,r[...,0],df)[0]
        # The exterior trace has zero concentrated inertia.
        self.widths=mesh.widths
        self.nodes,self.Dn=normal_grid(mesh)
        depth=self.nodes[l]
        pm,dm,jacobian=meridian(mesh,pair,p,depth)
        self.x,J=positions(pair,who,pm,r,dm)
        self._frames()
        x,q=self.x,self.q0
        self.orientation=np.sign(np.linalg.det(q))
        jac0=np.linalg.solve(J,q)
        box=(np.where((i==0)|(i==M-1),.5,1.)*np.where((j==0)|(j==N-1),.5,1.)*H*Hr*self.widths)
        self.vol=(box*jacobian)/abs(np.linalg.det(jac0))
        del J,jac0,box
        if mesh.integrate_weight:
            self.w=radial_weight(pair,mesh,who,p,r,depth)
        # Differentiate the coordinates with the SAME stencil used on
        # displacements. This reproduces affine motion exactly, including
        # the sloping cells adjacent to the massless contact trace.
        disc=np.empty_like(q)
        disc[...,0]=along(self.Dp,x,1)
        disc[...,1]=along(self.Dr,x,2)
        if mesh.normal_scheme=='endpoint':
            disc[...,2]=np.diff(x,axis=3,prepend=self.xface[...,None,:])
        else:disc[...,2]=along(self.Dn,x-self.xface[...,None,:],3)
        disc[...,2]/=self.widths[:,None]
        self.hat=hat=np.linalg.solve(disc,q)
        del disc
        self.sgn=np.array([1.,-1.])[:,None,None,None,None]
        self.v0=np.zeros_like(x)
        self.v0[...,2]=-pair.v*who
        body=self._reference()
        self.face_r=-hat[...,0,2,:]/k
        self.f0=contact.tangent(self.g0[...,0,:,:],q[...,0,:,:],self.v0[...,0,:]+self.vround[...,0,:],
             self.w[...,0],self.c[...,0,:],self.sgn[...,0],self.face_r)[0]
        self.force0=self._force(self.ref,body)[0]

    def _blocks(self):
        for i,side in enumerate((-1,1)):
            points=self.x[i].reshape(-1,3)
            for k in range(0,len(points),_LABEL_BLOCK):
                part=slice(k,k+_LABEL_BLOCK)
                yield i,side,part,points[part]

    def _frames(self):
        """Keep the inverse coframe and elastic coefficients, discarding the full jets."""
        self.q0=np.empty(self.x.shape+(3,))
        self.c=np.empty_like(self.x)
        if not self.mesh.integrate_weight:self.w=np.empty(self.x.shape[:-1])
        for i,side,part,points in self._blocks():
            lab,E,inside=geom.frame(self.pair,0.,points,side)
            if not inside.all():raise ValueError('label grid outside a valid rim sector')
            self.q0[i].reshape(-1,3,3)[part]=np.linalg.inv(E[...,1:])
            C,Z=np.cos(lab[:,0]/self.pair.h),np.cos(lab[:,1])
            b=np.pi/2-C
            a,t=C/b,C*Z/(self.pair.R/self.pair.h+b*Z)
            self.c[i].reshape(-1,3)[part]=.5*np.stack((-(a+t),a*(t-1.),t*(a-1.)),axis=-1)
            if not self.mesh.integrate_weight:
                # Preserve the point-sampled law's original operation order.
                L=np.pi/2
                R=np.hypot(C,L*Z)
                f=R+8*C*L*Z/R
                self.w[i].reshape(-1)[part]=f/(1.+f-C)

    def _reference(self):
        """Form both phase stresses and the reference body force in bounded batches."""
        self.g0=np.empty(self.x.shape[:-1]+(4,4))
        self.ref=mat.State(*(np.empty(self.mesh.shape+tail) for tail in ((),(3,),(3,3),(4,4))))
        self.p0=self.ref.p
        self.vround=np.empty_like(self.p0)
        body=np.empty_like(self.p0)
        sign=self.sgn.reshape(2,1)
        self.source_error=0.
        for i,side,part,points in self._blocks():
            g,dg,G=geom.cold(self.pair,0.,points,side)
            self.g0[i].reshape(-1,4,4)[part]=g
            q=self.q0[i].reshape(-1,3,3)[part]
            v=self.v0[i].reshape(-1,3)[part]
            w=self.w[i].reshape(-1)[part]
            c=self.c[i].reshape(-1,3)[part]
            ref=mat.evaluate(g,q,v,w,c,sign)
            for dst,src in zip(self.ref,ref):
                dst.reshape((2,2,-1)+src.shape[2:])[:,i,part]=src
            self.vround.reshape(2,2,-1,3)[:,i,part]=mat.invert(g,ref.p,*mat.mass_terms(g,q,w,c,sign))-v
            body.reshape(2,2,-1,3)[:,i,part]=np.einsum('...ij,...kij->...k',ref.dg,dg[:,1:])
            stress=2.*ref.dg.sum(axis=0)/(np.abs(np.linalg.det(q))*np.sqrt(-np.linalg.det(g)))[...,None,None]
            error=float(abs(g@stress@g/self.pair.h**2-G).max())
            if not error<=1.e-9:raise ValueError('inconsistent reference stress')
            self.source_error=max(self.source_error,error)
        return body

    @cached_property
    def M0(self):
        """Reference inertia for explicit diagnostics. Evolution only needs vround."""
        return mat.mass_terms(self.g0,self.q0,self.w,self.c,self.sgn)

    @cached_property
    def dg0(self):
        """Reference derivative table, requested only by independent checks."""
        out=np.empty(self.x.shape[:-1]+(3,4,4))
        for i,side,part,points in self._blocks():
            out[i].reshape(-1,3,4,4)[part]=geom.covariant(
                self.pair,0.,points,side,spatial_gradient=True)[1]
        return out

    def gradient(self,D,face):
        nr=np.empty_like(D)
        nr[...,0,:]=D[...,0,:]-face
        nr[...,1:,:]=np.diff(D,axis=4)
        if self.mesh.normal_scheme!='endpoint':
            nr=along(self.Dn,D,4)
            nr[...,0,:]-=face
        return np.stack((along(self.Dp,D,2),along(self.Dr,D,3),nr/self.widths[:,None]),-1)@self.hat

    def volume_force(self,state,dg):
        return self._force(state,np.einsum('...ij,...kij->...k',state.dg,dg))

    def _force(self,state,body):
        # Transpose of the exact same discrete gradient, including the
        # natural lateral surface forces. No interface force is added twice.
        flux=state.dQ@self.hat.swapaxes(-1,-2)
        flux*=self.vol[...,None,None]
        normal=flux[...,2]/self.widths[:,None]
        force=along(self.Dp.T,flux[...,0],2)+along(self.Dr.T,flux[...,1],3)
        if self.mesh.normal_scheme=='endpoint':
            force+=normal
            force[...,:-1,:]-=normal[...,1:,:]
        else:
            force+=along(self.Dn.T,normal,4)
        force+=self.vol[...,None]*body
        force/=self.vol[...,None]
        return force,-normal[...,0,:]

    def metric(self,t,D,u,origin,*,value_only=False,positions=False):
        """Batch both moving branches and the live metric remainder.

        Force stages request the full first jet. Kinematic and thermal
        evaluations use the same value contraction without storing jets.
        With value_only, positions requests (g,xx,xyz) instead of g.
        """
        specialized=self.gather is gather
        if value_only and not specialized:
            if __package__:from . import impact_projection as projection
            else:import impact_projection as projection
            specialized=self.gather is projection.gather
        x=self.x.reshape(2,-1,3)
        speed=self.v0.reshape(2,-1,3)
        disp=D.reshape(-1,2,x.shape[1],3)
        g=np.empty(D.shape[:-1]+(4,4))
        G=g.reshape(disp.shape[:-1]+(4,4))
        keep_positions=positions or not value_only
        if keep_positions:
            xx=self.x+self.v0*t
            xyz=xx+D
            points=xyz.reshape(disp.shape)
        if not value_only:
            dg=np.empty(D.shape[:-1]+(3,4,4))
            dG=dg.reshape(disp.shape[:-1]+(3,4,4))
        batch=2048
        for phase in range(len(disp)):
            for j,s in enumerate((-1,1)):
                for i in range(0,x.shape[1],batch):
                    part=slice(i,i+batch)
                    key=phase,j,part
                    base,v=x[j,part],speed[j,part]
                    p=points[key] if keep_positions else base+v*t+disp[key]
                    if value_only and specialized:
                        du=self.gather(u,p,self.mesh.dx,origin,True)[0]
                    else:
                        du,ddu=self.gather(u,p,self.mesh.dx,origin)
                    y=base+disp[key]
                    other=y+2*t*v
                    if value_only:
                        a=geom.covariant(self.pair,0.,y,s)
                        c=geom.covariant(self.pair,0.,other,-s)
                    else:
                        a,b=geom.covariant(self.pair,0.,y,s,spatial_gradient=True)
                        c,d=geom.covariant(self.pair,0.,other,-s,spatial_gradient=True)
                        b+=d
                        ddu+=b
                        dG[key]=ddu
                        del b,d,ddu
                    c-=geom.ETA
                    a+=c
                    du+=a
                    G[key]=du
                    del a,c,du
        if value_only:return (g,xx,xyz) if positions else g
        return g,dg,xx,xyz

    def surface(self,t,g,Q,P,guess):
        m=self.mesh
        # The algebraic surface is local to each phase. The compliance
        # removes the phase sign once and restores it in the physical flux.
        x=self.xface+t*self.v0[...,0,:]
        q=Q[...,0,:,:]
        new=np.empty_like(guess)
        results=[]
        for j,s in enumerate((1.,-1.)):
            y,d=contact.solve(x.reshape(-1,3),self.orientation[...,0].ravel(),
                g[j,...,0,:,:].reshape(-1,4,4),q[j].reshape(-1,3,3),
                P[j,...,0,:].reshape(-1,3),self.w[...,0].ravel(),self.c[...,0,:].reshape(-1,3),
                np.full(self.w[...,0].size,s),self.vol[...,0].ravel(),
                self.face_r.reshape(-1,3),self.f0[j].reshape(-1,3),self.top,guess[j].reshape(-1,3))
            new[j]=y.reshape(guess[j].shape)
            results.append(d)
        return new,results
