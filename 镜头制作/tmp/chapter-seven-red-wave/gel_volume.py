"""Displacement of the desk cube relative to its gravity-loaded rest shape."""
from itertools import product
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


def element(h, young, nu):
    signs = np.array(list(product([-1, 1], repeat=3)))
    mu = young / (2 * (1 + nu))
    lam = 2 * mu * nu / (1 - 2 * nu)
    D = np.diag([2 * mu] * 3 + [mu] * 3)
    D[:3, :3] += lam
    K = np.zeros((24, 24))
    for point in signs / np.sqrt(3):
        a = 1 + signs * point
        grad = signs * a[:, [1, 2, 0]] * a[:, [2, 0, 1]] / (4 * h)
        B = np.zeros((6, 24))
        for i in range(3):
            B[i, i::3] = grad[:, i]
        for row, (i, j) in enumerate([(0, 1), (1, 2), (2, 0)], 3):
            B[row, i::3] = grad[:, j]
            B[row, j::3] = grad[:, i]
        K += (h/2)**3 * B.T @ D @ B
    return K


def solve(folder, frames, length, rho, instant, relaxed, tau, speed, n=16, substeps=16):
    # Mirror the quarter cube in its two vertical symmetry planes.
    nu = .43
    dims = (n//2+1, n//2+1, n+1)
    ids = np.arange(np.prod(dims)).reshape(dims)
    corners = list(product([0, 1], repeat=3))
    nodes = np.stack([ids[i:i+n//2, j:j+n//2, k:k+n].ravel()
                      for i, j, k in corners], axis=1)
    dofs = (3 * nodes[:, :, None] + np.arange(3)).reshape(-1, 24)
    h = length / n
    K = sparse.coo_matrix((np.tile(element(h, instant, nu).ravel(), len(dofs)),
                           (np.repeat(dofs, 24, axis=1).ravel(), np.tile(dofs, (1, 24)).ravel())),
                          shape=(3*ids.size, 3*ids.size)).tocsr()
    mass = np.repeat(np.bincount(nodes.ravel()) * rho*h**3/8, 3)
    floor = 3*ids[:, :, 0].ravel()+2
    symmetry = np.r_[3*ids[0, :, :].ravel(), 3*ids[:, 0, :].ravel()+1]
    free = np.ones(K.shape[0], bool)
    free[np.r_[symmetry, floor]] = False
    weight = np.zeros_like(mass)
    weight[2::3] = -9.81*mass[2::3]
    fraction = relaxed / instant
    equilibrium = np.zeros_like(mass)
    equilibrium[free] = spsolve(K[free][:, free], weight[free]/fraction)
    support = (fraction*(K@equilibrium) - weight)[floor]
    assert np.min(support)>0 and np.isclose(support.sum(), -weight.sum())
    # Subtract the static equilibrium. The old support becomes a load that
    # is cancelled only while unilateral contact is active at that node.
    load = np.zeros_like(mass)
    load[floor] = -support
    u = np.zeros_like(mass)
    memory = np.zeros_like(mass)
    v = np.zeros_like(mass)
    v[3*ids[:, :, n//2+1:].ravel()+2] = speed
    v[3*ids[:, :, n//2].ravel()+2] = speed/2
    assert np.isclose(np.dot(v, mass)/mass[2::3].sum(), speed/2)
    frame_dt = .20/60
    dt = frame_dt/substeps
    decay = np.exp(-dt/tau)
    gain = -np.expm1(-dt/tau)*tau/dt
    result = np.zeros((frames, 256*((ids.size+255)//256), 3), dtype='<f4')
    for frame in range(1, frames):
        for _ in range(substeps):
            v += dt * (load - K@(fraction*u + (1-fraction)*memory)) / mass
            v[symmetry] = 0
            du = dt*v
            du[floor] = np.maximum(du[floor], -u[floor])
            v[floor] = du[floor]/dt
            u += du
            memory = decay*memory + gain*du
        result[frame, :ids.size] = u.reshape(-1, 3)/length
    top = result[:, ids[:, :, -1], 2]
    assert np.isfinite(result).all() and result[:, ids[:, :, 0], 2].min()>=0
    assert top.max()>.015 and top.min()<-.005
    assert abs(result[-1]).max() < .005
    result.tofile(folder/'gel-displacements.bin')
    print(f'gel top excursion {1000*length*top.min():.2f} .. {1000*length*top.max():.2f} mm, '
          f'last frame max {1000*length*abs(result[-1]).max():.3f} mm')
    return dict(n=n, texRows=result.shape[1]//256, poisson=nu, rate=frame_dt*60)
