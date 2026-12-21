"""Cold incident branches meeting in the middle of an equal untwisted throat.

The local chart uses the proper flat-face coordinates (tau,x,y,xi), all
in metres. The only time argument of the field routines is t=tau-tau_*.
It is never a laboratory time offset. The two affine lab images of one
event generally have different T. The images below are for verifying the
transition, not for driving the evolution with either exterior clock.

Construction and domain
-----------------------
Let the original centres be (sigma*b/2,0,sigma*(d/2-v*T)), b=R. A rim
with sign sigma enters the opposite mouth. In that mouth's rest chart

    T=G*(tau+sigma*v*xi),  Z=-sigma*d/2+G*(xi+sigma*v*tau),
    X=x-sigma*b/2,        Y=y.

The incident signed axial rest coordinate is then

    G*(Z-sigma*(d/2-v*T))
       =G_rel*(xi-sigma*(D/2-V*tau)),
    V=2v/(1+v²),  G_rel=(1+v²)/(1-v²),  D=2d/(G*(1+v²)).

Consequently the unmodified single-branch metric, coframe and source
can be evaluated using effective centres x=+/-b. The host throat is flat
in this patch. Within its interior hypot(x,y)<R, |xi|<a, the two faces
that approach each other both belong to theta=-pi/2 on the host banks.
Their cut continues at identical (tau,x,y,xi), without a reflection.

Each incident branch has projected excess p_sigma=hypot(x-sigma*b,y)-R.
Its rest half-height is at most a, attained on the material edge only at
p_sigma=0. Both edges touch first at x=y=xi=0, since the two circles of
radius R separated by 2R are externally tangent. Equating the half-gap
to a/G_rel gives tau_*=(D/2-a/G_rel)/V. Measured from the first exterior
rim contact on the incident clock, the delay is a/V. For the default
pair this is 0.375 m, less than a full axial light crossing 2a.

This local construction assumes the undisturbed incoming state. For the
default geometry the earlier external contact occurs at Y=+/-sqrt(3).
In fact the two interacting exterior annuli satisfy |X|<=0.3225 m and
|Y|>=sqrt(3) m. The transverse Y coordinate is unchanged across mouths.
On a cold branch |dY|<=d tau_rest, and the smooth common clock
G*(tau_rest-v*q) of logs/common/geometric_notes.md has |grad q|<=1.
Even the latest clock reading at the central event allowed by |q|<=a
leaves at most (a/V)/(1-v)=0.75 m of transverse signal travel from
the original contact. The two local interaction regions are thus
separate at central onset. This bound is not a postimpact continuation
proof. Other offsets, twists, desynchronized clocks, incoming waves or
deformations require a separate data transfer and causal check.
"""
from dataclasses import asdict, dataclass
import math
import numpy as np

if __package__:
    from .common_space import Pair
    from . import impact_geometry as geometry
else:
    from common_space import Pair
    import impact_geometry as geometry

_DEFAULT=Pair()


@dataclass(frozen=True)
class Throat(Pair):
    """Effective incident data, with b the distance between the two images."""
    b:float=2.*_DEFAULT.b
    d:float=2.*_DEFAULT.d/(_DEFAULT.gamma*(1.+_DEFAULT.v**2))
    v:float=2.*_DEFAULT.v/(1.+_DEFAULT.v**2)

    def __post_init__(self):
        if not all(map(math.isfinite,(self.R,self.a,self.b,self.d,self.v))):
            raise ValueError('nonfinite incident throat data')
        if not (self.R>self.a>0. and self.b==2.*self.R and 0.<self.v<1.):
            raise ValueError('tangent throat images require b=2R, R>a>0 and 0<v<1')
        if self.d<=2.*self.a/self.gamma:
            raise ValueError('throat images intersect at the initial clock origin')

    @classmethod
    def from_pair(cls,pair):
        """Express a standard b=R exterior pair in its common flat throat."""
        if pair.b!=pair.R:
            raise ValueError('central tangency requires exterior offset b=R')
        scale=1.+pair.v*pair.v
        return cls(R=pair.R,a=pair.a,b=2.*pair.b,
                   d=2.*pair.d/(pair.gamma*scale),v=2.*pair.v/scale)

    def to_dict(self):
        """Use Throat(**data), not the exterior Pair validator, on load."""
        return asdict(self)

    def rim_events(self,T):
        """One tangent point per incoming branch in the local clock."""
        return np.array([[[0.,0.,s*self.gap(T)/2.]] for s in (-1.,1.)])


def from_pair(pair):
    return Throat.from_pair(pair)


def to_dict(throat):
    return throat.to_dict()


def lab_image(pair,t,xyz,side):
    """Map an incident branch to its affine exterior image for validation.

    side is the incident rim sign. The rest frame belongs to -side.
    A point beyond the bank represents an analytic extension only.
    """
    throat=from_pair(pair)
    if side not in (-1,1):
        raise ValueError('side must be +/-1')
    x,y,xi=np.moveaxis(np.asarray(xyz,dtype=np.float64),-1,0)
    return pair.event(-side,(throat.contact+np.asarray(t))/pair.h,
                      x/pair.h,y/pair.h,xi/pair.h)


def _check_host(throat,xyz):
    if not isinstance(throat,Throat):
        raise TypeError('use Throat.from_pair to construct local incident data')
    x,y,z=np.moveaxis(np.asarray(xyz,dtype=np.float64),-1,0)
    if np.any(np.hypot(x,y)>=throat.R) or np.any(abs(z)>=throat.a):
        raise ValueError('patch leaves the interior of the host flat throat')


def cold(throat,t,xyz,side):
    """One incoming metric, its first jet and total covariant source."""
    _check_host(throat,xyz)
    return geometry.cold(throat,t,xyz,side)


def frame(throat,t,xyz,side):
    """Material labels, orthonormal coframe and support mask."""
    _check_host(throat,xyz)
    return geometry.frame(throat,t,xyz,side)


def reference(throat,t,xyz,side):
    """Return one (g, d_tau g, G_ab, velocity_xi) in the throat frame."""
    _check_host(throat,xyz)
    return geometry.reference(throat,t,xyz,side)


def incident(throat,xyz,t=0.):
    """Both incident branches, lower first. Only t<=0 is cold initial data.

    Add the metric departures once, g=g_low+(g_high-eta). After onset
    the same two branches are references for a single evolved geometry.
    """
    _check_host(throat,xyz)
    if np.any(np.asarray(t)>0.):
        raise ValueError('postcontact requires evolved data')
    return tuple(geometry.reference(throat,t,xyz,s) for s in (-1,1))
