from pathlib import Path
import io,subprocess,json,sys,time
from functools import lru_cache
import imageio_ffmpeg,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-dust-right'
dest=w.parents[1]/'剪辑/视频'
begin,cut,end=111371,111500,111663
names=['第七节_翻转尘埃倒带至滚转预位.mp4','第七节_尘埃法向入射滚转门与螺旋出射.mp4']
def smooth(u):
    u=min(1,max(0,u))
    return u**3*(10+u*(-15+6*u))

def frame(path):
    until=time.monotonic()+240
    while True:
        if path.exists():
            b=path.read_bytes()
            if b.endswith(bytes.fromhex('49454e44ae426082')):return Image.open(io.BytesIO(b)).convert('RGB')
        if time.monotonic()>until:raise TimeoutError(path)
        time.sleep(.25)

@lru_cache(5)
def old(k):return frame(prev/'flight-final'/f'f{k:04d}.png')
def source(i):
    u=min(1,max(0,i/74))
    return 1967+max(0,i)*np.exp(-max(0,i)/2)*(1-u)**2-676*smooth(u)

def rewind(i):
    pos=source(i)
    if i in [0,74]:return old(round(pos)).copy()
    a=int(np.floor(pos));im=Image.blend(old(a),old(a+1),pos-a)
    if abs(source(i+1)-source(i-1))>8:
        edges=Image.blend(old(round(source(i-.14))),old(round(source(i+.14))),.5)
        im=Image.blend(im,edges,.34)
    return im

def newbar():
    ref=prev/'strain-legend.png'
    bar=Image.open(ref).convert('RGBA')
    strip=Image.new('RGBA',(345,35))
    d=ImageDraw.Draw(strip);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    for x,s in ((23,'0'),(149,'7.19'),(276,'14.38')):
        d.text((x,3),s,anchor='mt',font=font,fill='white',stroke_width=2,stroke_fill=(32,38,47))
    bar.paste(strip,(0,71));return bar

def overlay(im,bar,opacity):
    if opacity<=0:return im
    alpha=bar.getchannel('A')
    if opacity<1:alpha=alpha.point(lambda p:round(p*opacity))
    im.paste(bar,(42,32),alpha)
    return im

def write(which):
    n=129 if which==0 else 163
    bar=Image.open(prev/'strain-legend.png').convert('RGBA') if which==0 else newbar()
    out=w/names[which]
    ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080',
        '-framerate','60','-i','pipe:0','-frames:v',str(n),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
        '-an','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)]
    with subprocess.Popen(ff,stdin=subprocess.PIPE) as enc:
        try:
            for i in range(n):
                if which==0:
                    if i<75:im=rewind(i)
                    else:
                        j=i-75;im=frame(w/'bridge-frames'/f'f{j:04d}.png')
                        if j>=46:
                            im=Image.blend(im,frame(w/'roll-frames/f0000.png'),smooth((j-45)/8))
                    opacity=1-smooth((i-56)/17)
                else:
                    im=frame(w/'roll-frames'/f'f{i:04d}.png')
                    opacity=smooth((i-5)/14)
                im=overlay(im,bar,opacity)
                enc.stdin.write(im.tobytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('编码失败')
        except BaseException:enc.kill();raise
    cap=cv2.VideoCapture(str(out))
    assert [cap.get(k) for k in [3,4,5,7]]==[1920,1080,60,n]
    cap.release()
    assert not (dest/out.name).exists()
    out.replace(dest/out.name)
    print(out.name,n)
if __name__=='__main__':write(int(sys.argv[1]))
