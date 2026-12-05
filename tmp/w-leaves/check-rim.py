from pathlib import Path
import cv2,numpy as np
p=Path('tmp/w-leaves')
# The square lies inside the upper optical rim in all six neighbouring frames.
patches=[cv2.imread(str(f))[42:68,121:183] for f in sorted(p.glob('encoded-rim-*.png'))]
assert len(patches)==6
residual=[np.abs(im.astype(float)-cv2.medianBlur(im,3).astype(float)).mean() for im in patches]
print('Encoded upper rim median residual, six consecutive frames:',[round(x,2) for x in residual]);assert max(residual)<2.4
