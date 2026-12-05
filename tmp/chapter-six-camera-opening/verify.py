from pathlib import Path
import gzip
import math
import os
import sys
import xml.etree.ElementTree as E

import cv2
import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-axis-flight'
cache=Path(os.environ['TEMP'])/'portal-ch6-camera-opening'
prev=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(prev))
from captions import captions
source=(prev/'verify.py').read_text('utf8')
exec(source[source.index('def track_rows'):source.index('before=w/')])
project=w.parents[1]/'剪辑/传送门.prproj'
assert track_rows(w/'before.prproj')==track_rows(project)
assert captions(w/'before.prproj')==captions(project)

def unit(a):return np.array([math.cos(a),math.sin(a)])
tilt=-.026
rotate=np.array([[math.cos(tilt),math.sin(tilt)],[-math.sin(tilt),math.cos(tilt)]])
scale=540/math.tan(math.radians(20))/(10.4+.50-.056)*5.76/800
def to_screen(p):return [1440,540]+scale*(rotate@(p-[400,450]))
A=np.array([403,267]); B=np.array([468,646])
hit=math.atan2(rotate[0,0],-rotate[0,1]); beta=math.pi/2-.052
impact=367+(.81-hit)/.009
images=[]
for k in [150,410]:
    im=Image.open(w/f'pr-{80532+k}.png').convert('RGB')
    eye=A+121*unit(hit) if k<impact else B+121*unit(beta)+unit(beta+math.pi/2)*.009*121*(k-impact)
    look=rotate@(-unit(hit if k<impact else beta))
    eye=to_screen(eye)
    # Identify the ink of the frame in a local box centered at the optical centre.
    x,y=np.rint(eye).astype(int);r=34
    crop=np.asarray(im.crop((x-r,y-r,x+r+1,y+r+1)))
    mask=(crop.max(2)<94).astype('uint8');n,labs,stats,c=cv2.connectedComponentsWithStats(mask)
    idx=next(i for i in range(1,n) if 36<=stats[i,2]<=49 and 15<=stats[i,3]<=27)
    ys,xs=np.nonzero(labs==idx);dots=np.column_stack((xs+x-r,ys+y-r))
    dist=(dots-eye)@look
    assert -3<dist.min()<3 and 17<dist.max()<23
    perp=np.array([-look[1],look[0]])
    near=dots[dist<4]@perp;far=dots[dist>15]@perp
    assert np.ptp(far)>35 and np.ptp(near)<17,(k,np.ptp(far),np.ptp(near))
    images.append(im.crop((x-145,y-165,x+145,y+110)))
for f in sorted(w.glob('pr-*.png')):
    k=int(f.stem[3:])-80532
    assert abs(rgb(f)-rgb(cache/'delivery'/f'f{k:04}.jpg')).mean()<4
sheet=Image.new('RGB',(582,275))
sheet.paste(images[0],(0,0));sheet.paste(images[1],(292,0))
sheet.save(w/'双门相机朝向.png')
print('Verified both view openings, edit points, captions and program frames.')
