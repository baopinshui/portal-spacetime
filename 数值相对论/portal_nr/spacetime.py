"""Offline reference for a single ray through a completed portal archive.

Example (dimensionless chart coordinates, z=D*phi):
    with Spacetime(folder) as st:
        g, gt, gx, gy, gz = st.at(st.t_max, 0., 0., 0.)
        ray = st.backtrace(st.t_max, (0.,0.,0.), (1.,0.,0.),
                           until=st.t_max - 2*st.dt)
        print(ray.xyz[-1], ray.frequency[-1], ray.null[-1])

Directions refer to future photon propagation in the selected orthonormal
frame. Negate a camera line of sight before passing it. The default observer
is coordinate-stationary. Use observer='normal' for the future unit normal
to each time slice, including regions where the coordinate time line is null
or spacelike.
Coordinates are not extrapolated outside the grid. Azimuth z stays unwrapped.
"""
from dataclasses import dataclass
import math

import numpy as np

if __package__:
    from . import geometry
    from .io_nr import ArchiveReader
else:
    import geometry
    from io_nr import ArchiveReader


@dataclass
class Ray:
    """Samples in descending time. p is covariant, null is the signed p_mu k^mu."""
    tau: np.ndarray
    xyz: np.ndarray
    p: np.ndarray
    direction: np.ndarray
    frequency: np.ndarray
    null: np.ndarray


def _stationary_axes(g):
    # For u = (1/sqrt(-g00),0,0,0) the observer's spatial quotient
    # metric S=L L^T maps coordinate components to local ones by L^T.
    if not g[0,0] < 0.:
        raise ValueError("coordinate-stationary observer is not timelike (g00 >= 0). "
                         "Use observer='normal' for slice-normal measurements.")
    s = g[1:,1:] - np.outer(g[0,1:],g[0,1:])/g[0,0]
    return np.linalg.cholesky(s).T


def _normal_frame(g):
    # gamma = L L^T, w = L^T beta. Neither the lapse nor the spatial
    # coframe L^T (dx + beta dt) requires division by g00.
    try:
        L = np.linalg.cholesky(g[1:,1:])
    except np.linalg.LinAlgError as exc:
        raise ValueError('time slice is not spacelike') from exc
    w = np.linalg.solve(L,g[0,1:])
    a2 = w@w - g[0,0]
    if not 0.<a2<math.inf:
        raise ValueError('invalid Lorentz signature')
    return L,w,math.sqrt(a2)


def _launch(g, xyz, direction, frequency, observer='stationary'):
    n = np.asarray(direction, float)
    norm = np.linalg.norm(n)
    if n.shape != (3,) or not (0.<norm<math.inf and 0.<frequency<math.inf):
        raise ValueError('nonzero local direction and positive frequency required')
    local = (frequency/norm)*n
    if observer == 'normal':
        L,w,alpha = _normal_frame(g)
        return np.concatenate((xyz,[w@local-alpha*frequency],L@local))
    if observer != 'stationary':
        raise ValueError("observer must be 'stationary' or 'normal'")
    v = np.linalg.solve(_stationary_axes(g),local)
    kt = frequency/math.sqrt(-g[0,0]) - g[0,1:]@v/g[0,0]
    return np.concatenate((xyz, g @ np.r_[kt,v]))


def _measure(g,p,k,observer):
    if observer == 'normal':
        L,_,alpha = _normal_frame(g)
        # Use the covector directly to avoid cancellation of the shift
        # between the coordinate velocity and the local normal velocity.
        local = np.linalg.solve(L,p[1:])
        nu = alpha*k[0]
    else:
        local = _stationary_axes(g)@k[1:]
        nu = -p[0]/math.sqrt(-g[0,0])
    return local/np.linalg.norm(local),nu


class Spacetime:
    """One fixed collar chart. at() includes background and all first derivatives."""
    def __init__(self, output, capacity=8):
        self.reader = ArchiveReader(output, capacity)
        self.info = self.reader.info
        self.D = float(self.info['D'])
        self.dt = self.reader.ds[0]
        self.epoch = self.reader.origin[0]
        self.t_min = self.epoch + self.reader.first*self.dt
        self.t_max = self.epoch + self.reader.last*self.dt

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.reader.close()

    def at(self, tau, x, y, z):
        """Return shape (5,4,4), ordered g, partial_tau g, partial_x,y,z g."""
        dg = self.reader.at(tau,(x,y,z))
        bg, partial = geometry.metric(x,y,self.D)
        dg[0] += bg
        dg[2:4] += partial
        return dg

    def _rhs(self, tau, state):
        fields = self.at(tau,*state[:3])
        g = fields[0]
        # A spacelike slice and Lorentz signature imply g^00 < 0. The
        # coordinate time vector need not be timelike for propagation.
        if (not g[1,1]>0. or not g[1,1]*g[2,2]>g[1,2]**2
                or not np.linalg.det(g[1:,1:])>0. or not np.linalg.det(g)<0.):
            raise ValueError('invalid Lorentz signature or non-spacelike time slice')
        k = np.linalg.solve(g,state[3:])
        if not k[0]>0.:
            raise ValueError('ray not future-directed in this time chart')
        rhs = np.empty(7)
        rhs[:3] = k[1:]/k[0]
        rhs[3:] = (fields[1:] @ k @ k) / (2.*k[0])
        return rhs,g,k

    def _times(self, start, end, substeps):
        if not self.t_min <= end <= start <= self.t_max:
            raise ValueError('requested ray outside recorded time interval')
        if substeps < 1 or int(substeps) != substeps:
            raise ValueError('positive integer substeps required')
        if start == end:
            return np.array([start],float)
        # Split exactly at metric knots, including off-grid camera and end times.
        left = (end-self.epoch)*substeps/self.dt
        right = (start-self.epoch)*substeps/self.dt
        idx = np.arange(math.ceil(right)-1, math.floor(left), -1)
        internal = self.epoch + (idx/substeps)*self.dt
        return np.r_[start, internal[(internal<start)&(internal>end)], end]

    def backtrace(self, tau, xyz, direction, until=None, *, substeps=4, frequency=1.,
                  observer='stationary'):
        """Future covector, integrated to earlier times by fixed-work RK4.

        observer='stationary' requires g00 < 0 at every observation.
        observer='normal' uses the slice normal at launch and every sample.
        All four p_mu evolve. No null projection or frequency reset is applied.
        """
        times = self._times(tau,self.t_min if until is None else until,substeps)
        states = np.empty((len(times),7))
        states[0] = _launch(self.at(tau,*xyz)[0],xyz,direction,frequency,observer)
        angles = np.empty((len(times),3))
        nu = np.empty(len(times))
        error = np.empty(len(times))
        for i,t in enumerate(times):
            y = states[i]
            a,g,k = self._rhs(t,y)
            angles[i],nu[i] = _measure(g,y[3:],k,observer)
            error[i] = y[3:]@k
            if i+1 < len(times):
                step = times[i+1]-t
                mid = t+.5*step
                b = self._rhs(mid,y+(.5*step)*a)[0]
                c = self._rhs(mid,y+(.5*step)*b)[0]
                d = self._rhs(times[i+1],y+step*c)[0]
                states[i+1] = y+(step/6.)*(a+2.*b+2.*c+d)
        return Ray(times,states[:,:3],states[:,3:],angles,nu,error)
