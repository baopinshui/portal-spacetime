from finish import *
import numpy as np, cv2 as cv
from measure import measure
r=measure('flight.json')
assert np.all(np.diff(r[24:68,3])>0) and np.all(np.diff(r[69:336,3])<0)
assert np.max(np.diff(r[:,2]))<1e-8
for j,group in enumerate([frames,[f['chair'] for f in frames]]):
    a=np.unwrap(np.arctan2(*np.array([f['pos' if j else 'eye'][:2] for f in group]).T[::-1]))
    S=np.array([f['scale'] for f in group])
    err=abs(S-2**((a[0]-a)/(2*np.pi)))
    assert max(err)<1e-10 and abs(S[-1]-2)<1e-10
    print('Scale error',max(err))
print('omega between f80 and f306',(-60*np.diff(r[80:307,1])).min(),(-60*np.diff(r[80:307,1])).max())
print('plate vs rendered')
images=[]
for k in [0,21,57,110,205,355]:
    src=cv.imread('final/%03d.png'%k)
    side=np.frombuffer(sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',v2,'-frames:v','1','-f','rawvideo','-pix_fmt','bgra','-']),np.uint8).reshape(1080,1920,4)
    alpha=side[:,:,3:].astype(np.float32)/255.
    comp=np.round(src*(1-alpha)+side[:,:,:3]*alpha).astype(np.uint8)
    if k in (0,205,355):images.append(comp[153:488,:335])
    print(k,src.mean(axis=(0,1)).round(2))
cv.imwrite('plate.jpg',np.hstack(images),[cv.IMWRITE_JPEG_QUALITY,98])
