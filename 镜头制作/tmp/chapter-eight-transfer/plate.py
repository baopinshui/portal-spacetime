from pathlib import Path
import sys,cv2
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'chapter-eight-curvature-clock'))
from lens import Lens,Image,np
def run():
    s=Lens(3840)
    s.view(9.55,1.65,103,.12,-2.015,0.)
    s.shoot(0.)
    pic=s.capture()
    d=s.report()
    print('invalid, hops, residual, shift',d.max(axis=(0,1)))
    assert np.isfinite(d).all() and not d[:,:,0].any() and d[:,:,2].max()<1e-3
    pic=cv2.resize(pic,(1920,1080),interpolation=cv2.INTER_AREA)
    Image.fromarray(pic).save(folder/'gate.png')
    Image.fromarray(pic).resize((960,540),Image.Resampling.LANCZOS).save(folder/'gate.jpg',quality=95)
if __name__=='__main__':run()

