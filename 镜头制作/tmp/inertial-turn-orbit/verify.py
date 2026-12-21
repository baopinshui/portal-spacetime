from pathlib import Path
from time import sleep
from PIL import Image
import cv2,numpy as np
p=Path('tmp/inertial-turn-orbit')
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').split('a=get(')[0])
assert get(p/'before.prproj')==get(scancap.p)
frames=[28201,28202,28319,28435,28762,29150,29722]
for retry in range(40):
 try:
  thumbs=[Image.open(p/f'pr{i}.png').convert('RGB').resize((320,180)) for i in frames]
  break
 except OSError:
  if retry==39:raise
  sleep(.25)
out=Image.new('RGB',(1280,360))
for j,im in enumerate(thumbs):
 out.paste(im,(j%4*320,j//4*180))
 n=frames[j];src=Path('tmp/inertial-title/delivery/f0193.jpg') if n==28201 else p/'delivery'/f'f{n-28202:04}.jpg'
 ref=Image.open(src).convert('RGB').resize((320,180))
 diff=np.abs(np.asarray(im,dtype=float)[:135]-np.asarray(ref,dtype=float)[:135]).mean()
 assert diff<6,(n,diff)
out.save(p/'pr-review.jpg')
print('checked captions and 7 timeline frames')
