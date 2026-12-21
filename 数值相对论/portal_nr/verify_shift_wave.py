"""Cartesian and graded-collar GH tests on a flat metric with constant ADM shift.

Inertial coordinates X = x + beta*t yield g00 = |beta|^2-1, g0i = beta_i.
A small transverse traceless wave of integer wave vector 2*q has coordinate
frequency 2*(sign*|q| - beta.q). Use the full vacuum kernel and RK3 on every
component, with zero damping. Only the comparison uses the linearized wave.
"""
import json
import numpy as np

if __package__:
    from . import exterior, gravity
    from .solver import cp
    from .subcycle import RK
else:
    import exterior, gravity
    from solver import cp
    from subcycle import RK


I, F = np.int32, np.float64
TRI = np.triu_indices(4)
AMP = 2.**-24
SIZES = (32, 64, 128)
CHECKER_STEPS = 256


class PeriodicLine:
    """The 3D periodic subspace u(i,j,k)=v(i+q_y*j+q_z*k), q_x=1.

    The central line owns every distinct phase. Copy its values to the
    two-layer halo after each RK stage, including mixed-derivative corners.
    """
    def __init__(self, q, initial):
        n = initial.shape[1]
        w = 5
        x, y, z = np.indices((n+4, w, w)).reshape(3,-1)-2
        phase = (x+q[1]*y+q[2]*z) % n
        live = (x>=0) & (x<n) & (y==0) & (z==0)
        self.width = I(w)
        self.setup(phase,live,initial)

    def setup(self,phase,live,initial):
        n = self.n = initial.shape[1]
        self.centers = np.flatnonzero(live)
        self.sites = exterior.indices(self.centers)
        ghost = np.flatnonzero(~live)
        self.u = cp.asarray(initial[:,phase], order='C')
        self.acc = cp.zeros((20,n))
        self.fail = cp.zeros(1,dtype=cp.int32)
        self.gauge = cp.zeros(n)
        self.gn = I(len(phase))
        self.h = 2*np.pi/n
        self.fill = exterior.kernels.get_function('exchange')
        self.update = exterior.kernels.get_function('update')
        self.mid = cp.empty_like(self.acc)
        self.copy = (self.u,self.gn,exterior.indices(ghost),self.u,self.gn,
                     exterior.indices(self.centers[phase[ghost]]),I(len(ghost)))

    def rhs(self, dt, a=0.):
        exterior.launch(exterior.vacuum,self.n,self.sites,self.u,self.acc,
                        F(dt),F(a),F(0),self.gauge,self.fail,self.gn,I(self.n),
                        self.width,F(1/self.h))

    def step(self, dt):
        for a,b,_ in RK:
            self.rhs(dt,a)
            exterior.launch(self.update,20*self.n,self.u,self.gn,self.sites,I(self.n),
                            self.acc,self.mid,F(dt),F(b),I(1),self.fail)
            exterior.launch(self.fill,20*int(self.copy[-1]),*self.copy)

    def read(self):
        code = int(self.fail.get()[0])
        if code:
            raise FloatingPointError(f'Cartesian gravity failure {code}')
        data = self.u.get()[:,self.centers]
        if not np.isfinite(data).all():
            raise FloatingPointError('nonfinite periodic solution')
        return data


def graded_axis(n,layout):
    # Unwrapped halo knots provide the actual periodic end stencils.
    j = np.arange(-2,n+2)
    if layout=='smooth':
        s = j*(2*np.pi/n)
        return s+np.sin(s)/3
    if layout=='step':
        return (j+np.maximum(j%n-n//2,0)+(j//n)*(n//2))*(4*np.pi/(3*n))
    raise ValueError(layout)


def normal_norm(y,beta,f,v):
    # Conserved semi-discrete energy for a fully switched flat axial wave.
    h = np.diff(y[2:-1])
    m = .5*(h+np.roll(h,1))
    slope = (np.roll(f,-1)-f)/h
    normal = v-beta*.5*(slope+np.roll(slope,1))
    return float(np.sqrt(h@(slope**2)+m@(normal**2)))


def graded_kernel(x,y,nz,h):
    nx,ny = len(x),len(y)
    table = gravity.background(x,y,10.,graded=True)
    # Retain only production grid coefficients. The reference here is flat.
    bg = {k:v for k,v in table.items() if k.startswith(('ap','am','lp','lm','invh','w'))}
    for key,val in [('r00',-1.),('r11',1.),('r22',1.),('r33',1.),('vol',1.)]:
        bg[key] = np.full((nx,ny),val)
    header = ''.join(f'#define {k} ({v})\n' for k,v in dict(
        NX=nx,NY=ny,Z=nz,GN=nx*ny*nz,DX=h,DY=h,DZ=h).items())
    return cp.asarray(np.stack(list(bg.values())),order='C'),cp.RawKernel(
        header+gravity.source(bg,indexed=True),'gravity')


class GradedLine(PeriodicLine):
    """Use the indexed graded kernel, selecting only complete periodic y rows."""
    def __init__(self,y,initial):
        n = initial.shape[1]
        nx,ny,nz = 5,n+4,5
        x,j,z = np.indices((nx,ny,nz)).reshape(3,-1)-2
        self.setup(j%n,(j>=0)&(j<n)&(x==0)&(z==0),initial)
        self.bg,self.kernel = graded_kernel((np.arange(nx)-2)*self.h,y,nz,self.h)
        self.rows = exterior.indices(self.centers//nz)
        self.count = I(n*nz)
        self.full_acc = cp.zeros_like(self.u)
        self.matter = cp.zeros((10,self.gn))
        self.rest = cp.zeros((10,nx*ny))
        self.gauge = cp.zeros(self.gn)
        self.compact = exterior.indices(np.arange(n))

    def rhs(self,dt,a=0.):
        exterior.launch(self.kernel,self.count,self.bg,self.u,self.full_acc,self.matter,
                        self.rest,F(dt),F(a),F(0),self.gauge,self.fail,I(0),
                        self.rows,self.count,I(0))
        exterior.launch(self.fill,20*self.n,self.acc,I(self.n),self.compact,self.full_acc,
                        self.gn,self.sites,I(self.n))


def wave(beta, q, n, sign, *, velocity=False, layout=None):
    """sign=0 excites the alternating mode in either g or h*dt(g).

    Both are needed at |beta|=1. A defective zero-frequency block can
    preserve an initial displacement but grow linearly from a velocity.
    """
    q = np.array(q)
    beta = np.array(beta)
    tang = np.cross([0.,0.,1.],q)
    tang /= np.linalg.norm(tang)
    normal = np.cross(q,tang)/np.linalg.norm(q)
    pol = np.outer(tang,normal)+np.outer(normal,tang)
    jac = np.column_stack((beta,np.eye(3)))
    tensor = (jac.T @ pol @ jac)[TRI]
    # Project only the spatial tensor back onto the original TT polarization.
    weights = np.zeros((4,4))
    weights[1:,1:] = pol/np.sum(pol**2)
    projection = weights[TRI]*np.where(TRI[0]==TRI[1],1.,2.)/AMP
    omega = 2.*(sign*np.linalg.norm(q)-beta@q)
    if layout:
        if tuple(q)!=(0,1,0): raise ValueError('graded wave must run along y')
        y = graded_axis(n,layout)
        phase = 2*y[2:-2]
    else:
        phase = np.arange(n)*(4.*np.pi/n)
    u = np.zeros((20,n))
    u[0] = beta@beta
    u[1:4] = beta[:,None]
    if sign:
        u[:10] += AMP*tensor[:,None]*np.sin(phase)
        u[10:] = -AMP*omega*tensor[:,None]*np.cos(phase)
    elif velocity:
        u[10:] = AMP*tensor[:,None]*(-1.)**np.arange(n)*(n/(2*np.pi))
    else:
        u[:10] += AMP*tensor[:,None]*(-1.)**np.arange(n)
    grid = GradedLine(y,u) if layout else PeriodicLine(q,u)
    dt = grid.h/8
    grid.rhs(dt)
    grid.read()
    if sign:
        for _ in range(n):
            grid.step(dt)
        target = phase - n*dt*omega
        data = grid.read()
        err = projection@data[:10]-np.sin(target)
        derr = projection@data[10:]+omega*np.cos(target)
        return float(np.sqrt(np.mean(err**2+derr**2/(1.+omega**2))))
    peak = 0.
    peak_v = 0.
    norm_max = 0.
    if layout:
        norm0 = normal_norm(y,beta[1],projection@u[:10],projection@u[10:])
    for step in range(CHECKER_STEPS):
        grid.step(dt)
        if (step+1)%8==0:
            data = grid.read()
            f,v = projection@data[:10],projection@data[10:]
            peak = max(peak,float(np.max(np.abs(f))))
            peak_v = max(peak_v,float(grid.h*np.max(np.abs(v))))
            if layout:
                ratio = normal_norm(y,beta[1],f,v)/norm0
                norm_max = max(norm_max,ratio)
    if layout:
        if not 0.01<norm_max<1.000001:
            raise AssertionError((layout,beta,'normal norm',norm_max,ratio,peak,peak_v))
        return dict(peak=peak,scaled_peak_velocity=peak_v,
                    max_norm_ratio=norm_max,final_norm_ratio=ratio)
    if not (0.01<peak<2. and peak_v<8.):
        raise AssertionError((beta,q,'unstable or lost alternating wave',peak,peak_v))
    return dict(peak=peak, scaled_peak_velocity=peak_v)


def guards():
    result = {}
    # Diagonal entries of delta g against the analytic Minkowski reference.
    for name,delta,dt,expected in (
            ('degenerate',(1.,0.,0.,0.),.01,1),
            ('timelike_slice',(2.,-2.,0.,0.),.01,1),
            ('cfl',(0.,0.,0.,0.),1.,10)):
        u = np.zeros((20,16))
        u[[0,4,7,9]] = np.array(delta)[:,None]
        grid = PeriodicLine((1,0,0),u)
        grid.rhs(dt)
        result[name] = int(grid.fail.get()[0])
        if result[name]!=expected:
            raise AssertionError((name,result[name],expected))
    return result


def mixed_spectrum():
    """CPU frozen principal symbol. One Fourier direction, one periodic mesh.

    ADM beta=(.9,.9,0), alpha=1, gamma=I gives both axes full weight.
    D_x is the centered Fourier symbol i sin(k_x) for dx=1. Assemble the y
    operator from the actual production weights, including both mesh seams.
    Compare the mixed term before and after applying the y transport fix.
    """
    beta = .9
    kx = .7
    dx = 1j*np.sin(kx)
    lx = -4.*np.sin(kx/2)**2
    n = 32
    eye = np.eye(n)
    result = {}
    for layout,h in (('step',np.repeat([1.,2.],n//2)),
                     ('alternating',np.tile([1.,2.],n//2))):
        y = np.r_[0.,np.cumsum(h[np.arange(-2,n+1)%n])]
        table = gravity.background(np.arange(-2.,3.),y,100.,graded=True)
        def diff(scale,offset):
            return table[scale+'2'][2,2:-2,None]*(np.roll(eye,-offset,axis=0)-eye)
        dy = diff('ap',1)-diff('am',-1)
        ly = diff('lp',1)+diff('lm',-1)
        cg = ly+diff('wp',1)+diff('wm',-1)+diff('wpp',2)+diff('wmm',-2)
        transport = 2*dy+table['wa2'][2,2:-2,None]*ly
        diag = (lx-beta**2*dx**2)*eye+ly-beta**2*cg
        velocity = beta*(2*dx*eye+transport)
        def spectral_abscissa(mixed):
            a = diag-beta**2*dx*mixed
            matrix = np.block([[np.zeros_like(eye),eye],[a,velocity]])
            return float(np.max(np.linalg.eigvals(matrix).real))
        omitted = spectral_abscissa(2*dy)
        corrected = spectral_abscissa(transport)
        if not (omitted>1.e-4 and abs(corrected)<1.e-9):
            raise AssertionError((layout,omitted,corrected))
        result[layout] = dict(without_cross_correction=omitted,corrected=corrected)
    return result


def mixed_rhs():
    """Compare the CUDA linearized RHS to secant operators, including the z seam.

    Both transverse axes have 1:2 spacing jumps. A centered amplitude
    derivative cancels quadratic terms in the full GH kernel. For the flat
    reference with damping disabled every metric component has the same
    linearized wave operator, so use just delta g12 as the test field.
    """
    x = np.cumsum([0.,1,1,.5,1,.5,.5,1,.5])-3.
    y = np.cumsum([0.,.5,1,1,.5,.5,1,.5,1,1])-3.
    nx,ny,nz = len(x),len(y),7
    hz,dt = .75,.03
    beta = np.array([.9,-1.1,.95])
    rng = np.random.default_rng(291)
    f,v = rng.standard_normal((2,nx,ny,nz))
    inner = np.s_[2:-2,2:-2,:]

    def operators(field):
        cu = gu = lap = 0.
        for i,gaps in enumerate((np.diff(x),np.diff(y),np.full(nz,hz))):
            h = np.append(gaps,gaps[-1]) if i<2 else gaps
            h = h.reshape(tuple(-1 if j==i else 1 for j in range(3)))
            m = np.roll(h,1,i)
            pos,neg = np.roll(field,-1,i),np.roll(field,1,i)
            right,left = (pos-field)/h,(field-neg)/m
            cu = cu+beta[i]*(pos-neg)/(h+m)
            gu = gu+.5*beta[i]*(right+left)
            lap = lap+2*(right-left)/(h+m)
        return cu,gu,lap

    _,gf,lap = operators(f)
    cv,gv,_ = operators(v)
    expected = (lap-operators(gf)[0]+cv+gv)[inner]
    bg,kernel = graded_kernel(x,y,nz,hz)
    row = np.arange(nx*ny).reshape(nx,ny)[2:-2,2:-2]
    rows = exterior.indices(row.ravel())
    count = row.size*nz
    matter = cp.zeros((10,nx,ny,nz))
    rest = cp.zeros((10,nx,ny))
    monitor = cp.zeros(f.shape)
    fail = cp.zeros(1,dtype=cp.int32)
    result = {}
    for mode in (0,2):
        derivative = 0.
        for a in (AMP,-AMP):
            data = np.zeros((20,nx,ny,nz))
            data[0] = beta@beta
            data[1:4] = beta[:,None,None,None]
            data[5],data[15] = a*f,a*v
            u = cp.asarray(data)
            acc = cp.zeros_like(u)
            exterior.launch(kernel,count,bg,u,acc,matter,rest,F(dt),F(0),F(0),
                            monitor,fail,I(0),rows,I(count),I(mode))
            if fail.get()[0]:
                raise FloatingPointError('mixed graded gravity failed')
            value = acc[15].get()[inner]
            rhs = value/dt if mode==0 else (.5*a*v[inner]-value)*8/dt
            derivative = derivative+rhs/(2*a)
        np.testing.assert_allclose(derivative,expected,rtol=1.e-10,atol=1.e-10)
        result[str(mode)] = float(np.max(abs(derivative-expected)))
    return result


def double_jump_probe():
    """Stress the limit of the 1D energy estimate, not a pass criterion.

    Both coordinate axes jump between unit and double grid spacing.
    This includes a tiny periodic case with a weak growing mode.
    """
    result={}
    for n in (8,12,16,24):
        h=np.repeat([1.,2.],n//2)
        hm=np.roll(h,1)
        I=np.eye(n)
        forward=(np.roll(I,-1,axis=0)-I)/h[:,None]
        back=np.roll(forward,1,axis=0)
        def both(a):
            return np.kron(a,I)+np.kron(I,a)
        C=.9*both((h[:,None]*forward+hm[:,None]*back)/(h+hm)[:,None])
        G=.9*both(.5*(forward+back))
        L=both(2*(forward-back)/(h+hm)[:,None])
        M=np.block([[np.zeros_like(L),np.eye(n*n)],[L-C@G,C+G]])
        freq=np.linalg.eigvals(M)
        # Exclude the double zero mode of the periodic wave equation.
        osc=freq[abs(freq)>1.e-6]
        result[str(n)]=float(osc.real.max())
    return result


def verify():
    tests = []
    cartesian = (
            ((0.,0.,0.),(1,0,0)),
            ((1.,0.,0.),(1,0,0)),
            ((-1.,0.,0.),(1,0,0)),
            ((1.25,0.,0.),(1,0,0)),
            ((-1.25,0.,0.),(1,0,0)),
            ((.9,.9,0.),(1,1,0)),
            ((-.9,-.9,0.),(1,1,0)),
            ((1.1,-.6,.45),(1,1,1)))
    cases = [(b,q,None) for b,q in cartesian]
    cases += [((0.,b,0.),(0,1,0),layout)
              for layout in ('smooth','step') for b in (0.,1.,-1.,1.25,-1.25)]
    for beta,q,layout in cases:
        try:
            checker = wave(beta,q,32,0,layout=layout)
            checker_v = wave(beta,q,32,0,velocity=True,layout=layout)
            smooth = []
            for branch in (-1,1):
                errors = np.array([wave(beta,q,n,branch,layout=layout) for n in SIZES])
                if not np.isfinite(errors).all() or errors[-1]>.02:
                    raise AssertionError((branch,errors))
                order = None
                if errors[-1]>1.e-10:
                    order = float(np.log2(errors[-2]/errors[-1]))
                    if order<1.8:
                        raise AssertionError((branch,errors,order))
                smooth.append(dict(branch=branch,errors=errors.tolist(),order=order))
            tests.append(dict(beta=beta,q=q,layout=layout or 'cartesian',
                              checker=checker,checker_v=checker_v,smooth=smooth))
        except Exception as exc:
            raise RuntimeError(f'layout={layout}, beta={beta}, q={q}: {exc}') from exc
    return dict(guards=guards(),mixed_spectrum=mixed_spectrum(),mixed_rhs=mixed_rhs(),
                double_jump_growth=double_jump_probe(),
                sizes=SIZES,amplitude=AMP,dt_over_h=1/8,
                checker_steps=CHECKER_STEPS,cases=tests)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2,allow_nan=False))
