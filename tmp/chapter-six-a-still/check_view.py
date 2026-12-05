from pathlib import Path
from PIL import Image
import numpy as np

def check_view():
    folder=Path(__file__).resolve().parent/'probe'
    files=sorted(folder.glob('f*.png'))
    assert [f.stem for f in files]==[f'f{k:04d}' for k in range(122,593)]
    coverage=1.
    factors=[]
    for path in files:
        raw=np.asarray(Image.open(path),dtype=np.int32)
        h,w=raw.shape[:2]; y,x=np.ogrid[:h,:w]
        cy=h/2+44*w/1920
        # Each selected ray has traversed the portal, as reported by the native tracer.
        inner=(x-w/2)**2+(y-cy)**2<(.14*w)**2
        crossed=raw[:,:,2]==255
        coverage=min(coverage,float(crossed[inner].mean()))
        bounds=[(364,389),(473,487),(571,596)]
        ratio=(256*raw[:,:,0]+raw[:,:,1])/16384
        values=[]
        for lo,hi in bounds:
            sample=(x>=lo*w/960)&(x<hi*w/960)&(abs(y-cy)<12*w/960)&crossed
            assert sample.sum()>50
            values.append(float(np.median(ratio[sample])))
        assert values[0]>1.15 and abs(values[1]-1)<.02 and values[2]<.9,(path,values)
        factors.append(values)
    assert coverage>.999,coverage
    return coverage,np.round(np.median(factors,axis=0),4).tolist()

if __name__=='__main__':print(check_view())
