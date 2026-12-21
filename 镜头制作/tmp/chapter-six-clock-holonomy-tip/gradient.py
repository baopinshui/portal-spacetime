from pathlib import Path
import numpy as np
from PIL import Image
from build import w,root

asset=root/'剪辑/视频/第六节_参考时钟提示上方渐变暗底.png'
if __name__=='__main__':
    y=np.arange(1080)
    def smooth(top,bottom):
        u=np.clip((y-top)/(bottom-top),0,1)
        return u*u*(3-2*u)
    # Keep the backlit bookshelf and lamp subdued through the fourth baseline.
    # The longer second slope dissolves into the scene above the nearest dial.
    alpha=np.rint((247-11*smooth(0,249))*(1-smooth(238,391))).astype(np.uint8)
    plate=Image.new('RGBA',(1920,1080),(0,0,0,0))
    plate.putalpha(Image.fromarray(np.broadcast_to(alpha[:,None],(1080,1920)).copy()))
    plate.save(asset)
    out=w/'gradient-program'
    out.mkdir(exist_ok=True)
    proof=(w/'after.jsx').read_text('utf-8-sig').replace(w.name+'/after/',w.name+'/gradient-program/')
    (w/'gradient-proof.jsx').write_text(proof,'utf-8-sig')
