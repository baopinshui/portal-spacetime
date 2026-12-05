from pathlib import Path
from fractions import Fraction
import av
import numpy as np
from PIL import Image

p=Path('tmp/embedding-return')
image=np.array(Image.open(p/'previous-overlay.png').convert('RGBA'))
dest=Path('剪辑/视频/第三节_静能公式退场.mov')
with av.open(str(dest),'w',options={'movflags':'+faststart'}) as c:
    s=c.add_stream('qtrle',rate=60)
    s.width,s.height,s.pix_fmt=1920,1080,'argb'
    for k in range(31):
        x=k/30
        alpha=1-x*x*x*(10+x*(-15+6*x))
        rgba=image.copy()
        rgba[:,:,3]=np.rint(image[:,:,3]*alpha).astype(np.uint8)
        frame=av.VideoFrame.from_ndarray(rgba,format='rgba')
        frame.pts=k;frame.time_base=Fraction(1,60)
        for packet in s.encode(frame):c.mux(packet)
    for packet in s.encode():c.mux(packet)
with av.open(str(dest)) as c:
    s=c.streams.video[0]
    assert s.frames==31 and s.average_rate==60
    print(dest,s.frames,s.format.name)
