from pathlib import Path
import os,sys,subprocess,tempfile
import cv2
import numpy as np
import imageio_ffmpeg

w=Path(__file__).resolve().parent
root=w.parents[1]
media=root/'剪辑/视频'
cv2.setNumThreads(3)
def ease(k,a,b):
    u=max(0,min(1,(k-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))
def load(path):
    frame=cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_COLOR)
    if frame is None:raise ValueError(path)
    return frame
def encode(name,width,height,length,frames):
    target=media/(name+'.mp4')
    if target.exists():raise FileExistsError(target)
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.staged.mp4',delete=False) as f:
        stage=Path(f.name)
    try:
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
            '-f','rawvideo','-pixel_format','bgr24','-framerate','60','-video_size',f'{width}x{height}',
            '-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1',
            '-c:v','libx264','-preset','fast','-crf','15','-g','120','-threads','8','-color_range','tv',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(stage)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            for frame in frames:enc.stdin.write(frame.tobytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError(name)
        cap=cv2.VideoCapture(str(stage))
        actual=[int(cap.get(k)) for k in (3,4,5,7)];cap.release()
        assert actual==[width,height,60,length],actual
        os.replace(stage,target)
        print(name,actual)
    finally:
        if stage.exists():stage.unlink()

def paper_frames():
    old=w.parent/'chapter-five-grid-orbit/delivery'
    new=w/'delivery'
    for k in range(1411):
        weight=ease(k,60,140)*(1-ease(k,1144,1190))
        if weight<1:doors=load(old/f'f{291+k:04d}.jpg')
        if weight>0:paper=load(new/f'f{k:04d}.jpg')
        if weight==0:yield doors
        elif weight==1:yield paper
        else:yield cv2.addWeighted(doors,1-weight,paper,weight,0)

def source_frames():
    cap=cv2.VideoCapture(str(media/'andrewglez/geodesic.mov'))
    # Use each decoded source frame, preserving the discontinuous portal crossing.
    # Gently release the slow motion after the incoming particle has shifted.
    image=None
    current=-1
    for k in range(369):
        u=max(0,min(1,(k-200)/80))
        integral=80*(u**3-.5*u**4)+max(0,k-280)
        frame=round(.23*k+(139-.23*368)/(368-240)*integral)
        while current<frame:
            ok,src=cap.read()
            assert ok
            current+=1
            if current==frame:
                ww=round(src.shape[1]*866/src.shape[0])
                # The source has a white field. Extend it into the side margins
                # of the exact same 1298 x 866 window as the preceding PDF.
                image=np.empty((866,1298,3),np.uint8)
                image[:]=np.median(src[:15,:30],axis=(0,1))
                x=(1298-ww)//2
                image[:,x:x+ww]=cv2.resize(src,(ww,866),interpolation=cv2.INTER_CUBIC)
        yield image
    assert current==139
    cap.release()
if sys.argv[1]=='paper':
    encode('第五节_纸面认同与非惯性门横向压强',1920,1080,1411,paper_frames())
else:
    encode('第五节_andrewglez原始测地线演示_慢放',1298,866,369,source_frames())
