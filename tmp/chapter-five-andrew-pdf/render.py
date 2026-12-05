from pathlib import Path
import subprocess
import tempfile

import cv2
import imageio_ffmpeg
from PIL import Image
import numpy as np

w=Path(__file__).resolve().parent
root=w.parents[1]
source=root/'剪辑/视频/andrewglez/portalGR1_b.pdf'
target=root/'剪辑/视频/第五节_andrewglez原文_插值度规缓滚.mp4'
reference=root/'剪辑/视频/99f212f3-999b-4b92-aa36-34f518df5019.png'
width,height=Image.open(reference).size
assert (width,height)==(1298,866)
image_prefix=w/'metric'
subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-r','400','-png',
                str(source),str(image_prefix)],check=True)
page=np.asarray(Image.open(image_prefix.with_suffix('.png')).convert('L'))
# Original page coordinates in PostScript points. Both sides clear the full
# text measure, including the long framed metric and its closing definition.
view_width=462
scale=width/view_width
oversample=2
page_scale=400/72
left=(612-view_width)/2
box=(left*page_scale,0,(left+view_width)*page_scale,792*page_scale)
strip=np.asarray(Image.fromarray(page).resize((oversample*width,round(792*scale*oversample)),
    Image.Resampling.LANCZOS,box=box))
length=395
def position(frame):
    # Brief cosine ramps retain a steady reading speed through the body.
    t=frame/(length-1)
    ramp=.10
    def lead(s):
        return .5*(s-ramp/np.pi*np.sin(np.pi*s/ramp))
    passed=lead(t) if t<ramp else (1-ramp-lead(1-t) if t>1-ramp else t-ramp/2)
    return (87+114*passed/(1-ramp))*scale*oversample

assert not target.exists()
with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.staged.mp4',delete=False) as f:
    stage=Path(f.name)
try:
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo',
         '-pixel_format','gray','-video_size',f'{width}x{height}','-framerate','60','-i','pipe:0',
         '-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p',
         '-c:v','libx264','-crf','13','-preset','fast','-color_range','tv','-colorspace','bt709',
         '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(stage)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i in range(length):
            center=((strip.shape[1]-1)/2,position(i)+(height*oversample-1)/2)
            view=cv2.getRectSubPix(strip,(oversample*width,oversample*height),center)
            frame=cv2.resize(view,(width,height),interpolation=cv2.INTER_AREA)
            encoder.stdin.write(frame.tobytes())
            if i in (0,200,394):Image.fromarray(frame).save(w/f'window-{i}.png')
        encoder.stdin.close()
        if encoder.wait()!=0:raise RuntimeError('encode failed')
    cap=cv2.VideoCapture(str(stage))
    actual=[round(cap.get(x)) for x in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_COUNT)]
    cap.release()
    assert actual==[width,height,60,length],actual
    stage.replace(target)
    print(target,actual)
finally:
    if stage.exists():stage.unlink()
