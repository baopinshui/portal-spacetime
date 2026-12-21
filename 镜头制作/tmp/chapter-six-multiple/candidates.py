from pathlib import Path
import json,sys,cv2
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent
choice=int(sys.argv[1]) if len(sys.argv)>1 else 11
off=[0,.003,.006,.009,.012,.014,.0155,.0165,.017][choice]
tan=0
a=np.array(Image.open(w/'cache/probe'/f'f{choice:04d}.png'))
candidates=[]
for n in range(1,7):
    good=((a[:,:,0]==n)&(a[:,:,2]==0)&(a[:,:,1]==8)).astype('uint8')
    good[:250]=0;good[990:]=0
    if n==1:good[808:]=0
    distance=cv2.distanceTransform(good,cv2.DIST_L2,5)
    y,x=np.indices(good.shape)
    score=distance*(1-.0006*np.hypot(x-515,y-(820-31*n)))
    options=[]
    for _ in range(95 if n==6 else 24):
        iy,ix=np.unravel_index(np.argmax(score),score.shape)
        if score[iy,ix]<=0:break
        options.append([int(ix),int(iy)])
        rad=0 if n==6 else 6
        cv2.circle(score,(ix,iy),rad,0,-1)
    candidates.append(options)
(w/'candidates.json').write_text(json.dumps(dict(off=off,tang=tan,candidates=candidates)))
