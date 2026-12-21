from finish import *
from edgecheck import test
base=d/'readback';start=124212;stop=125231
file=d/'第八节_锥形孔与等大穿门_PR预览.mp4'
def wait_for(k):
    p=base/f'{k}.png'; timeout=time.monotonic()+120
    while time.monotonic()<timeout:
        if p.is_file() and p.stat().st_size>2048:
            with p.open('rb') as f:
                f.seek(-8,2)
                if f.read()[:4]==b'IEND':return p
        time.sleep(.08)
    raise RuntimeError(k)
rim=[];deltas=[];prev=None
with encoder(d/'pr-review.mp4',15) as out:
    for k in range(start,stop):
        im=still(wait_for(k))
        if 124615<=k<=124809:
            rim.append([test(im,k-124615,fold) for fold in [0,1,2]])
        reduced=cv2.resize(im[:970],(320,162),interpolation=cv2.INTER_AREA)
        if prev is not None:deltas.append((cv2.absdiff(prev,reduced).mean(),k))
        prev=reduced
        if reduced.mean()<20:raise RuntimeError(('dark frame',k))
        out.write(memoryview(im))
        if (k-start)%300==0:print('review',k,flush=True)
print('Check seam pixels in PR, threshold G-R > 5',np.sum(rim,axis=0),'peak',np.max(rim,axis=0))
print('Check largest differences',[(round(float(x),3),k) for x,k in sorted(deltas,reverse=True)[:6]])
proof(d/'pr-review.mp4',stop-start)
(d/'pr-review.mp4').replace(file)
