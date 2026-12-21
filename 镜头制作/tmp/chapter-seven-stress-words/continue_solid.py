from pathlib import Path
import sys
import numpy as np

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent / 'chapter-seven-plane-impact'))
from solve import OUT, FRAMES, END, mesh, simulate

halfway = 245
path = OUT / '弹性方块共动特写_后半程阻尼.npz'
if __name__ == '__main__':
    nodes, triangles, area, gradient, mass = mesh()
    positions, ball, stress, diagnostics = simulate(nodes, triangles, area, gradient, mass,
        FRAMES + 490, FRAMES + halfway, 55, 28.)
    with np.load(OUT / '碰撞历程.npz') as previous:
        for result, key in [(positions, 'solid_xy_m'), (stress, 'solid_von_mises_Pa'), (ball, 'ball_solid_xy_m')]:
            assert np.array_equal(result[:FRAMES], previous[key]), key
    assert diagnostics[-1, 3] > .4 and np.isfinite(stress).all()
    assert abs(diagnostics[:,1:3]-diagnostics[0,1:3]).max() < 1e-7
    assert abs((diagnostics[:,0]+diagnostics[:,5])/diagnostics[0,0]-1).max() < .005
    frames = np.arange(FRAMES, len(positions))
    np.savez_compressed(path, time_s=frames * (END / (FRAMES-1)), nodes=nodes,
                        triangles=triangles, mass_kg=mass, solid_xy_m=positions[frames],
                        ball_solid_xy_m=ball[frames], solid_von_mises_Pa=stress[frames],
                        damping_onset_frame=halfway, damping_ramp_frames=55, damping_rate_per_s=28.)
    print('Exact match of first', FRAMES, 'saved simulation frames. Extension:', path)
