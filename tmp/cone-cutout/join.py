from pathlib import Path
import cv2,numpy as np
from PIL import Image
d=Path('tmp/cone-cutout')
def frame(n):
 return np.asarray(Image.open(d/f'pr{n}.png').convert('RGB').resize((960,540),Image.Resampling.BOX)).astype('int16')
a,b=frame(26835),frame(26836)
delta=np.abs(a[:430,480:]-b[:430,480:]).mean()
print('Previous/current PR cut: mean right-view absolute change on 0..255 scale',round(delta,3))
assert delta<3
