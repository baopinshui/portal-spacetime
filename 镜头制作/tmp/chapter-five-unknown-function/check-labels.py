from pathlib import Path
import cv2
import numpy as np

w=Path(__file__).resolve().parent
old=cv2.imdecode(np.fromfile(w.parent/'chapter-five-hint-position/delivery/f0702.jpg',np.uint8),cv2.IMREAD_COLOR)
# Sample the bright interiors of the fixed letter strokes in each callout separately.
boxes=[(600,274,825,319),(910,274,1064,319),(1130,274,1295,319)]
masks=[old[y:z,x:r].min(axis=2)>238 for x,y,r,z in boxes]
assert min(np.count_nonzero(m) for m in masks)>120
low=1.0
for i in range(755):
    im=cv2.imdecode(np.fromfile(w/'delivery'/f'f{i:04d}.jpg',np.uint8),cv2.IMREAD_COLOR)
    for (x,y,r,z),mask in zip(boxes,masks):
        score=float((im[y:z,x:r].min(axis=2)[mask]>214).mean())
        low=min(low,score)
        assert score>.97,(i,x,score)
    if i>=20:
        assert np.count_nonzero(im[690:746,1030:1670].min(axis=2)>226)<100,(i,'tip')
print('All three labels checked across 755 frames, minimum match:',round(low,4))
