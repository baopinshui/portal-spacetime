"""Conditioning of the v7 material equations, independent of the gauge.

The reference test uses the frozen, four-dimensional action implementation
on the same FP64 inputs. test_adm_transfer.py independently differentiates
the action including moving footprints and the signed source.
"""
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
import pytest

if __package__:
    from . import solver, test_adm_transfer
else:
    import solver, test_adm_transfer


@pytest.mark.parametrize('ale', [False, True])
def test_frozen_rhs_stress_and_momentum(monkeypatch, ale):
    frozen = solver.HERE/'logs'/'full_13'/'source'
    if not (frozen/'elastic.cu').is_file():
        pytest.skip('local frozen v7 reference unavailable')
    with monkeypatch.context() as patch:
        patch.setattr(solver, 'HERE', frozen)
        old = test_adm_transfer.solver(ale)
    new = test_adm_transfer.solver(ale)

    rng = np.random.default_rng(865)
    u = rng.normal(scale=.008, size=new.U.shape)
    u[1:4] += np.array([.05, -.03, .02])[:, None, None, None]
    m = rng.normal(scale=.007, size=new.M.shape)
    m[3:] *= 8.
    for shift in (0., .8):
        f, material = u.copy(), m.copy()
        f[1] += shift
        material[3] -= shift
        target = f.copy()
        target[0] += .006
        target[1] += .014
        target[5] -= .004
        target[7] += .009

        def evaluate(s):
            s.U.set(f)
            s.M.set(material)
            s._matter(0.)
            s._check('comparison')
            clock = s.buf.get()[[42, 55, 56, 57, 58, 59]]
            rhs, stress = s.Macc.get()/s.dt, s.T.get()
            s.U.set(target)
            report = s.projected_velocity()
            assert report['max_scaled_defect'] < 1.e-11
            velocity = s.Macc[:3].get()
            # Check the updated canonical momenta independently by
            # differentiating the fixed-label action with complex steps.
            action = test_adm_transfer.Action(s)
            x = material[:3].reshape(3, -1).T
            v = velocity.reshape(3, -1).T
            g, = action.metric(x, target[:10])
            p = np.stack([action.value(g, x, v+1.e-24j*e).imag/1.e-24 for e in np.eye(3)])
            return rhs, stress, clock, velocity, p

        for a, b in zip(evaluate(new), evaluate(old)):
            np.testing.assert_allclose(a, b, rtol=4.e-12, atol=4.e-12)


def test_orthonormal_clock_and_rest_metric():
    """Synthetic local experiment without coordinate-grid interpolation error."""
    cp = solver.cp
    text = (Path(__file__).with_name('elastic.cu')).read_text(encoding='utf8')
    # Compile the actual ADM implementation ending just before RimHat.
    helpers = text.split('struct RimHat {', 1)[0]
    code = ('#define Z 8\n#define NX 9\n#define NY 9\n#define GN (NX*NY*Z)\n'
            '#define RIM_TRANSFER\n#define ADM_TRANSFER\n'+helpers+'\n#endif\n'+r"""
extern "C" __global__ void check_frame(const double* input, double* output){
    int i=threadIdx.x;
    AdmMetric m={};
    m.a2=m.l11=m.l22=m.l33=1.;
    double b=input[2*i],V=input[2*i+1];
    Vec r={};r[0]=V+b;
    Vec v,cov;
    double s=m.flow(r,v,cov);
    double* d=output+4*i;
    d[0]=s;
    d[1]=cov[0];
    if(!(s>0.))return;
    M3 U=inverse_lt(1.,0.,0.,1.,0.,1.);
    M3 H=gram3(m.spatial_frame(U,v,s));
    d[2]=H[0][0];d[3]=cholesky3(H);
}
""")
    check = cp.RawKernel(code, 'check_frame', options=('--std=c++17',))
    data = np.array([[1025., -1024.-2.**-34], [33554433., -33554432.0625],
                     [1025., -1024.], [1025., -1024.+2.**-34]])
    out = cp.zeros((len(data), 4))
    check((1,), (len(data),), (cp.asarray(data), out))
    result = out.get()
    with localcontext() as context:
        context.prec = 80
        weights = [Decimal.from_float(x)+Decimal.from_float(y) for x, y in data]
        expected = [float(Decimal(1)-v*v) for v in weights]
        # The two timelike inputs actually fail a sequential 4-D
        # contraction, even with correctly rounded final multiply-adds.
        for b, v in data[:2]:
            s = 0.
            for a, r in ((b*b-1., 1.), (b, v), (b*v, 1.), (v, v)):
                s = float((-Decimal(a)).fma(Decimal(r), Decimal(s)))
            assert s <= 0.
    np.testing.assert_allclose(result[:, 0], expected, atol=0., rtol=2.e-15)
    np.testing.assert_array_equal(result[:, 1], list(map(float, weights)))
    np.testing.assert_allclose(result[:2, 2], expected[:2], atol=0., rtol=2.e-15)
    np.testing.assert_array_equal(result[:, 3], [1., 1., 0., 0.])


@pytest.mark.parametrize(('case', 'code'), [('null', 5), ('spacelike', 5), ('fold', 6)])
def test_true_material_failure(case, code):
    s = test_adm_transfer.solver(False)
    q = s.mesh
    m = s.M.get()
    if case == 'fold':
        m[0, 0, q.mx//2, q.my//2, 0] = 1.1*q.dx
    else:
        m[3, 0, q.mx//2, q.my//2, 0] = 1. if case == 'null' else 1.000001
    s.M.set(m)
    s._matter(0.)
    assert s.fail.get()[0] == code
