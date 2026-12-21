"""Independent checks of CUT_DUAL on the production CUDA transfer kernels.

For rigid translations the one-sided endpoint cells and full interior
cells tile a rectangular solid exactly. Its deposit should equal the
integral of each grid hat over the sharp rectangle, including the corners.
This is a weak statement. A pointwise step is a different reference.
"""
import argparse
import json
from pathlib import Path

import numpy as np

import geometry
from solver import Config, Mesh, Solver, cp, materials


PROBES = r"""
extern "C" __global__ void weights(const double *t, double *out, int count) {
    int a = blockDim.x*blockIdx.x+threadIdx.x;
    if (a>=3*count) return;
    int s = a/count-1;
    double d = t[a%count];
    out[a] = integrate(d,s);
    out[a+3*count] = variation(d,s);
}

// Observe the value and derivatives used by solids, including angular
// wrap and the choice of face for each phase. The reference g_01 is zero.
extern "C" __global__ void sampled(const double *U, const double *m,
                                 double *out, double D) {
    int n = blockDim.x*blockIdx.x+threadIdx.x;
    if (n>=PN) return;
    int x = n/Z/MY%MX, y = n/Z%MY;
    int center[3] = {x+OX,y+OY,n%Z};
    double h[3] = {DX,DY,DZ}, G[4][4] = {}, P[4][4][4] = {};
    Vec f;
    F3(i) {
        double d = MAT(i,n)/h[i];
        int shift = (int)floor(d+(i==2?0.:.5));
        center[i] += shift;
        f[i] = d-shift;
    }
    center[2] = (center[2]%Z+Z)%Z;
    sample(U,(x-(MX-1)*.5)*DX+MAT(0,n),(y-(MY-1)*.5)*DY+MAT(1,n),
           D,center,f,x,y,G,P);
    out[n] = G[0][1];
    F4(i) out[(i+1)*PN+n] = P[i][0][1];
}
"""


def hat(a,b):
    """Integrate hat and slope on [a,b] using two exact trapezoids."""
    l,r = np.maximum(a,-1.),np.minimum(b,0.)
    u,v = np.maximum(a,0.),np.minimum(b,1.)
    rising,falling = np.maximum(r-l,0.),np.maximum(v-u,0.)
    return ((2+l+r)*rising+(2-u-v)*falling)*.5,rising-falling


def peak(v):
    return float(np.abs(v).max())


def weights(module):
    # Include both representations of a half-grid crossing and every knot.
    f = np.r_[np.linspace(-.5,.5,257),np.random.default_rng(607).uniform(-.5,.5,250)]
    j = np.arange(-1,2)[:,None]
    t = f-j
    out = cp.empty((2,3,*t.shape))
    Solver.launch(module.get_function('weights'),3*t.size,
                  (cp.asarray(t),out,np.int32(t.size)))
    w,d = out.get()
    side = np.arange(-1,2)[:,None,None]
    width = 1.-.5*abs(side)
    c = t+.25*side
    W,D = hat(c-.5*width,c+.5*width)
    errors = dict(weight=peak(w-W/width),derivative=peak(d-D/width),
                  partition=peak(w.sum(1)-1.),gradient_sum=peak(d.sum(1)),
                  moment=peak((w*j).sum(1)-f-.25*side[:,:,0]),
                  moment_derivative=peak((d*j).sum(1)-1.))
    assert max(errors.values())<2.e-15,errors
    return errors


def axis(n,offset,count,shift):
    a = offset+shift-np.arange(n)
    b = a+count-1
    projected,derivative = hat(a,b)
    # Old method: give both endpoint nodes half the weight of a full
    # dual cell, leaving part of its support outside the sharp rectangle.
    old = hat(a-.5,b+.5)[0]-.5*(hat(a-.5,a+.5)[0]+hat(b-.5,b+.5)[0])
    return projected,derivative,old,((a<0.)&(b>0.)).astype(float)


def nodal(n):
    volume = np.ones(n)
    volume[[0,-1]] = .5
    center = np.arange(n,dtype=float)
    center[[0,-1]] += [.25,-.25]
    return volume,center


def translate(q,module,shift):
    shape = (2,*q.body)
    rng = np.random.default_rng(729)
    field = rng.normal(scale=.0003,size=(20,*q.shape))
    state = np.zeros((6,*shape))
    state[:3] = (shift*np.array([q.dx,q.dy,q.dz])).T[:,:,None,None,None]
    U,m = cp.asarray(field),cp.asarray(state)
    buf,heads,nxt = cp.empty((46,*shape)),cp.empty(q.gn,cp.int32),cp.empty(2*q.mn,cp.int32)
    cp.cuda.runtime.memset(heads.data.ptr,255,heads.nbytes)
    fail = cp.zeros(1,cp.int32)
    coeff = cp.asarray(materials(q.rx,q.ry,q.D,q.dx,q.dy))
    Solver.launch(module.get_function('solids'),2*q.mn,
                  (U,m,buf,heads,nxt,coeff,fail,np.float64(q.D)))
    assert fail.get()[0]==0
    out = cp.empty((10,*q.shape))
    stored = cp.empty((10,q.nx,q.ny))

    def deposit():
        Solver.launch(module.get_function('deposit'),q.gn,
                      (buf,heads,nxt,out,stored,np.int32(0)))
        return out.get()

    # Retain the real signed, nonuniform stress of both solids here.
    # Normalize by absolute contributions, even when the phases cancel.
    stress = buf[30:40].get()
    grid = deposit()
    vx,x = nodal(q.mx)
    vy,y = nodal(q.my)
    X = ((x+q.ox-.5*(q.nx-1))+shift[:,0,None])[:,:,None,None]*q.dx
    Y = ((y+q.oy-.5*(q.ny-1))+shift[:,1,None])[:,None,:,None]*q.dy
    norm = np.abs(stress).sum(axis=(1,2,3,4))

    def balance(g,s):
        return peak((g.sum(axis=(1,2,3))-s.sum(axis=(1,2,3,4)))/norm)

    conservation = dict(total=balance(grid,stress),
                        moment_x=balance(grid*q.x[:,None,None],stress*X),
                        moment_y=balance(grid*q.y[None,:,None],stress*Y))
    assert max(conservation.values())<1.e-13,conservation

    probe = cp.empty((5,*shape))
    Solver.launch(module.get_function('sampled'),2*q.mn,(U,m,probe,np.float64(q.D)))
    values = probe.get()
    # Compare scalar interpolation and deposition with nonuniform stress
    # weights before replacing the source. This tests every angular mode.
    adjoint_signed = abs(float((values[0]*stress[0]).sum()-(field[1]*grid[0]).sum()))/float(norm[0])
    assert adjoint_signed<1.e-16,adjoint_signed

    # Replace only the source components by two unit-density test solids.
    # Channel 2 assembles their signed difference in the same reduction.
    volume = vx[:,None,None]*vy[None,:,None]*np.ones(q.c.nz)
    source = np.zeros_like(stress)
    source[0,0],source[1,1] = volume,volume
    source[2,0],source[2,1] = volume,-volume
    buf[30:40].set(source)
    ab,both = np.split(deposit()[:3],[2])
    signed_err = peak(both[0]-(ab[0]-ab[1]))
    sampled = (values*volume).sum(axis=(2,3,4))
    rows = []
    for p,(dx,dy,_) in enumerate(shift):
        ax,gx,oldx,sx = axis(q.nx,q.ox,q.mx,dx)
        ay,gy,oldy,sy = axis(q.ny,q.oy,q.my,dy)
        exact = np.outer(ax,ay)[:,:,None]
        old = np.outer(oldx,oldy)[:,:,None]
        gx = np.outer(gx,ay)[:,:,None]/q.dx
        gy = np.outer(ax,gy)[:,:,None]/q.dy
        # Scalar virtual work and its rigid-translation derivatives. The
        # derivative in z vanishes after integrating a full periodic ring.
        ref = np.array([(exact*field[1]).sum(),(exact*field[11]).sum(),
                        (gx*field[1]).sum(),(gy*field[1]).sum(),0.])
        adjoint = peak(sampled[:,p]-ref)
        assert adjoint<1.e-14,adjoint
        sharp = np.outer(sx,sy)[:,:,None]
        area = (q.mx-1)*(q.my-1)*q.c.nz
        # At these two midlines the transverse extent of the translated
        # rectangle covers each entire hat, so corners cannot contribute.
        cutx,cuty = ab[p,:,q.ny//2],ab[p,q.nx//2,:]
        assert ay[q.ny//2]==ax[q.nx//2]==1.
        edge_error = max(peak(cutx-ax[:,None]),peak(cuty-ay[:,None]))
        edge_point = max(peak(cutx-sx[:,None]),peak(cuty-sy[:,None]))
        row = dict(projected_peak=peak(ab[p]-exact),old_projected_peak=peak(old-exact),
                   edge_projected_peak=edge_error,old_edge_projected_peak=max(peak(oldx-ax),peak(oldy-ay)),
                   edge_point_peak=edge_point,
                   relative_total=abs(float(ab[p].sum()/area)-1.),adjoint=adjoint,
                   point_peak=peak(ab[p]-sharp),point_relative_L1=float(abs(ab[p]-sharp).sum()/area))
        assert max(row['projected_peak'],row['relative_total'],edge_error)<1.e-14,row
        assert row['old_projected_peak']>1.e-3,row
        rows.append(row)
    assert signed_err<1.e-14,signed_err
    return dict(intervals=[q.mx-1,q.my-1],shift_cells=shift.tolist(),conservation=conservation,
                signed_adjoint=adjoint_signed,signed_superposition=signed_err,phases=rows)


def check():
    results = dict(description='Rigid translation of two sharp rectangles. '
                   'Projected errors use integrated hats. Point errors compare to nodal steps.',
                   levels=[])
    for r in (1,2,4):
        q = Mesh(Config(sx=8*r,sy=10*r,nz=8,mode=0,pad=.9,amp=0.))
        src = Path(__file__).with_name('elastic.cu').read_text(encoding='utf8')
        module = cp.RawModule(code=q.header+'#define CUT_DUAL\n'+geometry.cuda+src+PROBES,
                              options=('--std=c++17',))
        if r==1:
            results['weights'] = weights(module)
            results['crossing'] = translate(q,module,np.array([[.5,-.5,0.],[-1.5,1.5,-.5]]))
        shift = np.array([[r/3,-2*r/3,8.13],[-r/3,2*r/3,-1.28]])
        results['levels'].append(translate(q,module,shift))
    l1 = np.array([[p['point_relative_L1'] for p in row['phases']] for row in results['levels']])
    orders = np.log2(l1[:-1]/l1[1:])
    assert np.all((orders>.9)&(orders<1.1)),orders
    results['point_L1_orders'] = orders.tolist()
    return results


def test_cut():
    print(check())


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path)
    args = cli.parse_args()
    report = json.dumps(check(),indent=2,allow_nan=False)
    print(report)
    if args.out:
        args.out.write_text(report+'\n',encoding='utf8')
