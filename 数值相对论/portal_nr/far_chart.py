"""Analytic bounds for the *same* Euclidean vacuum chart as geometry.py.

All distances and times are in h and h/c. The pointwise distance is
to the static matter set, not to the origin of either asymptotic end.
For compact initial deviations supported in that set, a first signal
travels in the unperturbed vacuum ahead of the wavefront. This gives
a continuum bound, not a guarantee that a discrete stencil has no tails.

No folds on |x| <= 27 before the azimuthal radius reaches zero
-----------------------------------------------------------------
Write L=pi/2, t=|y|-L, g=t/sqrt(1+4t^2) on each y-face. With A,B
as in geometry._flat, the metric here is the pullback of
dA^2 + dB^2 + (1-B/D)^2 dz^2. It suffices to consider x>=0.
For x<=L, A_x>=1-(1+L^2/8)/8, B_t>=L-1 and A_t B_x<=0.
For x>L write delta=x-L, u=delta^2/(delta^2+t^2). Then

    A_x >= 7/8,  B_t >= 1,  B_x = g,
    A_t = L t u^2 g^2/2 - H g g',    H >= -L t^2/2.

Using g<=1/2, max_t(t u^2)=9 delta/(16 sqrt(3)) and
max_t(t^2 g')=1/(6 sqrt(3)), the oriented Jacobian satisfies

    A_x B_t - A_t B_x >= 7/8 - 9 L delta/(256 sqrt(3))
                                  - L/(48 sqrt(3)) > 0.04 .

This bound uses delta<=27-L. In particular, it does not need H>=0.
At any fixed B>0, t is unique since B_t>0. On each half with x of
one sign, admissible x for bounded t form an interval because B is
nondecreasing in |x|. A has the sign of x and increases at fixed B
with derivative Jacobian/B_t>0. The two faces are distinct sheets.
At t=0 they meet the rims and the half-annuli at their original seams.
Thus the earlier C1 extension works without a change of coordinates.

Distance to the matter set in the vacuum
----------------------------------------
In the two outer half-annuli the radial distance to the rim is |x|-L.
On a y-face, the matter boundary is the segment B=0, |A|<=L.
The nearest point in that segment is reached by a straight meridian
at fixed azimuth. Exiting instead via B=0, |A|=q>=L already costs
the distance to that exit plus at least q-L to reach the rim. By the
triangle inequality this cannot shorten the path. Equivalently the
piecewise formula below has unit spatial gradient on both flat sides
and continuous traces at their seam. Along azimuth, any motion adds
nonnegative length. These statements apply equally to both universes.

For x=X>=L, A>=X-X g^2/2 and B>=X g (since t>=g). Hence
B^2+max(A-L,0)^2 >= (X-L)^2, with equality attainable at t=0.
For fixed t the minimum is at x=0, where A=0 and b=L-1.
"""
import math
import numpy as np

if __package__:
    from .geometry import L, _flat
else:
    from geometry import L, _flat


MAX_X = 27.


def validate(X, Y, D):
    """Validate the entire symmetric rectangular window, including its corners."""
    if not (L <= X <= MAX_X and L <= Y and math.isfinite(Y) and
            D > 0 and math.isfinite(D)):
        raise ValueError('Outside certified chart or the window excludes part of the material')
    t = Y - L
    g = t / math.hypot(1.,2.*t)
    if not t + (X-1.)*g < D:
        raise ValueError('Vacuum window reaches the azimuthal axis')


def clearances(X, Y, D):
    """Minimum vacuum distances to either x and either y edge, respectively."""
    validate(X, Y, D)
    t = Y-L
    return X-L, t + (L-2.)*(t/math.hypot(1.,2.*t))


def edge_clearances(xmin, xmax, ymin, ymax, D):
    """Minimum distances in x-,x+,y-,y+ order for a non-symmetric window."""
    if not xmin <= -L <= L <= xmax or not ymin <= -L <= L <= ymax:
        raise ValueError('Window must contain the full static rim')
    validate(max(-xmin,xmax),max(-ymin,ymax),D)
    return (-xmin-L,xmax-L,clearances(L,-ymin,D)[1],clearances(L,ymax,D)[1])


def distance(x, y, D):
    """Vacuum distance from the static material, zero inside, broadcasting x,y."""
    x,y = np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float))
    shape = x.shape
    X = abs(x.ravel())
    t = abs(y.ravel())-L
    if not (0.<D<math.inf and np.all(X<=MAX_X) and np.all(np.isfinite(t))):
        raise ValueError('Point outside certified vacuum chart')
    result = np.maximum(X-L,0.)
    side = t>0.
    if np.any(side):
        xx,tt = X[side],t[side]
        inner = xx<=L
        bxx = np.where(inner,np.cos(xx),0.)
        b = np.where(inner,L-bxx,xx)
        bx = np.where(inner,np.sin(xx),1.)
        A,_,_,_,_,_,B,*_ = _flat(xx,tt,b,bx,bxx)
        if not np.all(B<D):
            raise ValueError('Point reaches the azimuthal axis')
        result[side] = np.hypot(B,np.maximum(A-L,0.))
    return result.reshape(shape)[()] if not shape else result.reshape(shape)
