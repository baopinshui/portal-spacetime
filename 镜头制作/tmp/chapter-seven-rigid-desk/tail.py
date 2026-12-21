"""Finish the outgoing rotation at a continuously increasing playback speed."""
from pathlib import Path
import sys

w = Path(__file__).resolve().parent
sys.path.insert(0, str(w.parent / 'chapter-seven-corner'))
from prepare import Capture, eng, transported, exterior, target, initial_timing, ease

start, last = 1000, 1167
t0 = float(initial_timing(start))
v0 = float(initial_timing.derivative()(start))
span = last - start
acceleration = 2 * (44.14 - t0 - v0 * span) / span**2
assert acceleration > 0
cap = Capture(eng / 'newmetric-08_rel_flip_edge_far_entry', w / 'live-outgoing')
for k in range(start, last + 1):
    frame = k - start
    tau = t0 + v0 * frame + 0.5 * acceleration * frame**2
    c = exterior(transported(tau)[0], tau)
    rest = target(c, 0)
    assert c['coordinateTime'] < 48
    c['state']['q'] = c['state']['q'].tolist()
    c['U'] = c['U'].tolist()
    tan = .96 + .24 - .37 + .41 + .53 * ease((k - 868) / 148)
    cap.add(c, c['coordinateTime'], rest, tan)
    cap.rows[-1]['uniforms']['uSolidCut']['args'][0][2] = 1.
cap.finish([1920, 1080])
